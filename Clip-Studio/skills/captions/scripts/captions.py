"""Short-form captions (Shorts / TikTok / Reels): accurate word timing (whisper.cpp DTW, via the stream-clip
skill's wordtimes.py), grouped into short one-line chunks, swear words masked (S***), karaoke highlight.

1) Transcribe and chunk (first draft, to proofread):
     python captions.py clip.mp4 out
     python captions.py --part 01.mp4,0,1,9.1 --part 02.mp4,9.1,1,6.2 ... out
   (--part = media file, where it starts on the timeline, source in-point, duration; seconds)
   Writes out.words.srt (every word + time), out.srt (caption chunks) and out.ass.
2) After proofreading/editing the text (only the streamer's own lines), re-time it to the words:
     python captions.py --from-srt edited.srt out [--fc-steps out.fc.jsonl]
   Keeps your text, takes each word's time from out.words.srt, and rewrites out.srt / out.ass.
   --fc-steps also writes FilmCraft commands that build the karaoke captions as text graphics.
Options:
  --max-words 3 --max-chars 16      chunk size          --no-mask   keep swear words as spoken
  --pos top|bottom --margin 0.18    placement (fraction of height from that edge)
  --size 0.046 --font Montserrat    font size (fraction of height) and font
  --width 608 --height 1080 --fps 60
  --fc-track 2 --fc-baseline 272 --fc-size 46   FilmCraft: video track index and text baseline y
"""
import argparse, difflib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SWEAR_LIST = os.path.join(HERE, "..", "..", "censor-swearing", "scripts", "words.txt")
sys.path.insert(0, os.path.join(HERE, "..", "..", "stream-clip", "scripts"))
import wordtimes  # noqa: E402

YELLOW, WHITE = "#FFE14A", "#FFFFFF"


def read_srt(path):
    out = []
    for block in open(path, encoding="utf-8").read().strip().split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        ts = re.findall(r"(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if len(ts) == 2:
            a, b = [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in ts]
            out.append([a, b, " ".join(lines[2:]).strip()])
    return out


def ts(t, sep=","):
    t = max(0, t)
    return f"{int(t // 3600):02}:{int(t % 3600 // 60):02}:{int(t % 60):02}{sep}{int(round(t % 1 * 1000)) % 1000:03}"


def write_srt(path, items):
    with open(path, "w", encoding="utf-8") as f:
        for i, it in enumerate(items, 1):
            f.write(f"{i}\n{ts(it[0])} --> {ts(it[1])}\n{it[2]}\n\n")


def swear_patterns():
    pats = []
    if os.path.exists(SWEAR_LIST):
        for line in open(SWEAR_LIST, encoding="utf-8"):
            line = line.split("#", 1)[0].strip().lower()
            if line:
                pats.append(re.compile("^" + re.escape(line.rstrip("*")) + (".*" if line.endswith("*") else "") + "$"))
    return pats


def mask(word, pats):
    core = re.sub(r"[^a-z']", "", word.lower())
    if core and any(p.match(core) for p in pats):
        return re.sub(r"[A-Za-z']+", lambda m: m.group(0)[0] + "*" * (len(m.group(0)) - 1), word, count=1)
    return word


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def chunk(words, max_words, max_chars, gap=0.35):
    """Group timed words into one-line captions: break at sentence ends, pauses or size limits.
    Returns [[start, end, text, [word starts]]]."""
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or len(" ".join(x[2] for x in cur + [w])) > max_chars
                    or w[0] - cur[-1][1] > gap or re.search(r"[.!?]$", cur[-1][2])):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    caps = []
    for g in groups:
        text = " ".join(x[2] for x in g)
        if not caps or re.search(r"[.!?]$", caps[-1][2]):
            text = text[:1].upper() + text[1:]
        caps.append([g[0][0], g[-1][1], text, [x[0] for x in g]])
    return settle(caps)


def settle(caps):
    """Captions stay up at least 0.5 s, never overlap, and tiny gaps close so nothing flickers."""
    for i, c in enumerate(caps):
        nxt = caps[i + 1][0] if i + 1 < len(caps) else c[1] + 0.6
        c[1] = min(max(c[1], c[0] + 0.5), nxt)
        if nxt - c[1] < 0.25:
            c[1] = nxt
    return caps


def retime(caps, words):
    """Keep the caption text (proofread), take each word's start from the timed words.
    Words that don't match are spread between their matched neighbours."""
    toks = [(ci, t) for ci, c in enumerate(caps) for t in c[2].split()]
    a = [norm(t) for _, t in toks]
    b = [norm(w[2]) for w in words]
    times = [None] * len(toks)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = words[blk.b + k][0]
    # a caption with no matched word at all (speech-to-text missed it) keeps its own times
    for ci, c in enumerate(caps):
        idx = [i for i, (cj, _) in enumerate(toks) if cj == ci]
        if all(times[i] is None for i in idx):
            for k, i in enumerate(idx):
                times[i] = c[0] + (c[1] - c[0]) * k / len(idx)
    # other unmatched words (e.g. "cubes" heard as "queue") sit between their matched neighbours
    known = [i for i, t in enumerate(times) if t is not None]
    for i in range(len(toks)):
        if times[i] is None:
            prev = max([j for j in known if j < i], default=None)
            nxt = min([j for j in known if j > i], default=None)
            if prev is not None and nxt is not None:
                span = (times[nxt] - times[prev]) / (nxt - prev)
                times[i] = times[prev] + span * (i - prev)
            else:  # no anchor on one side: keep the caption's own time
                ci = toks[i][0]
                times[i] = caps[ci][0] if prev is None else times[prev] + 0.3
    out = []
    for ci, c in enumerate(caps):
        st = [times[i] for i, (cj, _) in enumerate(toks) if cj == ci]
        st = [max(st[0], s) for s in st]  # monotonic inside a caption
        for k in range(1, len(st)):
            st[k] = max(st[k], st[k - 1] + 0.08)
        words_in = c[2].split()
        end = st[-1] + 0.15 + 0.07 * len(words_in[-1])
        out.append([st[0], end, c[2], st])
    out.sort(key=lambda x: x[0])
    return settle(out)


def ass_time(t):
    t = max(0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def bgr(hexcol):
    h = hexcol.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def states(caps):
    """Karaoke states: (start, end, caption text in caps, highlighted char range)."""
    out = []
    for a, b, text, st in caps:
        toks = text.upper().split()
        st = list(st) + [b]
        for i in range(len(toks)):
            s, e = st[i], (st[i + 1] if i + 1 < len(toks) else b)
            if e - s < 0.03:
                continue
            start = len(" ".join(toks[:i])) + (1 if i else 0)
            out.append((s, e, " ".join(toks), start, start + len(toks[i])))
    return out


def write_ass(path, caps, w, h, pos, margin, size, font="Montserrat"):
    fs = round(h * size)
    align = 8 if pos == "top" else 2
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{fs},{bgr(WHITE)},{bgr(YELLOW)},&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,{max(1, fs // 22)},{max(2, fs // 14)},{align},20,20,{round(h * margin)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    hl, back = "{\\c" + bgr(YELLOW) + "&}", "{\\c" + bgr(WHITE) + "&}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for s, e, line, i0, i1 in states(caps):
            f.write(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{line[:i0]}{hl}{line[i0:i1]}{back}{line[i1:]}\n")


def write_fc_steps(path, caps, fps, track, baseline, size, width, font="Montserrat"):
    """FilmCraft commands: one text graphic per karaoke state (white caption, spoken word yellow)."""
    tpf = 254016000000 // fps
    ev = []
    for s, e, line, i0, i1 in states(caps):
        fs_, fe = round(s * fps), round(e * fps)
        if ev and fs_ < ev[-1][1]:
            ev[-1][1] = fs_
        if fe - fs_ >= 2:
            ev.append([fs_, fe, line, i0, i1])
    with open(path, "w", encoding="utf-8") as f:
        for fs_, fe, line, i0, i1 in ev:
            if fe - fs_ < 2:
                continue
            f.write(json.dumps({"id": "graphics.newText", "params": {
                "text": line, "position": [width // 2, baseline], "size": size, "font": font, "fontStyle": "Bold",
                "seconds": (fe - fs_) / fps, "time": fs_ * tpf, "track": track}}) + "\n")
            f.write(json.dumps({"id": "graphics.set", "params": {"layer": 0, "props": {
                "align": "center", "fill_color": WHITE.lower(), "stroke": True, "stroke_width": 2, "shadow": True}}}) + "\n")
            f.write(json.dumps({"id": "graphics.setCharStyle", "params": {
                "layer": 0, "start": i0, "end": i1, "style": {"color": YELLOW.lower()}}}) + "\n")
    return len(ev)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="[clip.mp4] out  (out = path without extension)")
    ap.add_argument("--part", action="append", default=[])
    ap.add_argument("--from-srt", metavar="EDITED.srt")
    ap.add_argument("--fc-steps", metavar="OUT.jsonl")
    ap.add_argument("--max-words", type=int, default=3); ap.add_argument("--max-chars", type=int, default=16)
    ap.add_argument("--no-mask", action="store_true")
    ap.add_argument("--pos", choices=["top", "bottom"], default="bottom")
    ap.add_argument("--margin", type=float, default=0.18)
    ap.add_argument("--size", type=float, default=0.046); ap.add_argument("--font", default="Montserrat")
    ap.add_argument("--width", type=int, default=608); ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--fc-track", type=int, default=2); ap.add_argument("--fc-baseline", type=int, default=272)
    ap.add_argument("--fc-size", type=int, default=46)
    a = ap.parse_args()
    out = a.inputs[-1]
    pats = [] if a.no_mask else swear_patterns()
    wfile = out + ".words.srt"

    if a.from_srt:
        words = read_srt(wfile) if os.path.exists(wfile) else []
        for w in words:
            w[2] = mask(w[2], pats)
        caps = retime([c for c in read_srt(a.from_srt)], words) if words else \
            [[c[0], c[1], c[2], [c[0]]] for c in read_srt(a.from_srt)]
    else:
        words = []
        if a.part:
            for p in a.part:
                f, tl, sin, dur = p.rsplit(",", 3)
                tl, sin, dur = float(tl), float(sin), float(dur)
                for s, e, t in wordtimes.words(f, sin, dur):
                    if s < dur - 0.05:
                        words.append([tl + s, tl + min(e, dur), t])
        else:
            words = wordtimes.words(a.inputs[0])
        words.sort()
        for w in words:
            w[2] = mask(w[2], pats)
        write_srt(wfile, words)
        caps = chunk(words, a.max_words, a.max_chars)

    write_srt(out + ".srt", caps)
    write_ass(out + ".ass", caps, a.width, a.height, a.pos, a.margin, a.size, a.font)
    for c in caps:
        print(f"{c[0]:6.2f}-{c[1]:6.2f}  {c[2]}")
    print(f"{len(caps)} captions -> {out}.srt / .ass")
    if a.fc_steps:
        n = write_fc_steps(a.fc_steps, caps, a.fps, a.fc_track, a.fc_baseline, a.fc_size, a.width, a.font)
        print(f"{n} FilmCraft caption graphics -> {a.fc_steps}")


if __name__ == "__main__":
    main()
