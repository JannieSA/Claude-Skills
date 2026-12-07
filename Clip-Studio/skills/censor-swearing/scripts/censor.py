"""Censor swear words in a finished clip: finds each word with speech-to-text (word level),
then beeps (or mutes) just that word. Video is copied untouched.

  python censor.py IN.mp4 OUT.mp4 [--mode beep|mute] [--add word,word] [--skip word,word]
                   [--words words.srt] [--dry-run]
After writing, it transcribes the result again and lists any swear word still audible.

--words   reuse a word-level .srt instead of transcribing (e.g. from an earlier run)
--dry-run list what would be censored, write nothing
Writes OUT.mp4 and OUT.words.srt (the word timings, for checking).
Needs ffmpeg, whisper.cpp's whisper-cli (the stream-clip skill's check_setup.py --install puts it in)
and a whisper model (transcribe.py --download fetches one). Without whisper-cli it falls back to
ffmpeg's whisper filter, whose word times are rougher.
"""
import argparse, array, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "stream-clip", "scripts"))  # wordtimes.py


def find_model():
    cands = []
    for base in (os.environ.get("LOCALAPPDATA"), os.path.expanduser("~/.local/share"),
                 os.path.expanduser("~/Library/Application Support")):
        if base:
            d = os.path.join(base, "whisper-models")
            if os.path.isdir(d):
                cands += [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".bin")]
    cands.sort(key=lambda p: ("turbo" not in p, "large" not in p))
    if not cands:
        sys.exit("No whisper model found. Run the stream-clip skill's transcribe.py --download first.")
    return cands[0]


def load_patterns(add, skip):
    pats = []
    with open(os.path.join(HERE, "words.txt"), encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip().lower()
            if line:
                pats.append(line)
    pats += [w.strip().lower() for w in add.split(",") if w.strip()]
    skip = {w.strip().lower() for w in skip.split(",") if w.strip()}
    pats = [p for p in pats if p.rstrip("*") not in skip]
    # "word*" = the word plus anything after it; otherwise an exact word
    return [re.compile("^" + re.escape(p.rstrip("*")) + (".*" if p.endswith("*") else "") + "$") for p in pats]


def transcribe_words(src, out_srt):
    """Word times from whisper.cpp with DTW timestamps (the stream-clip skill's wordtimes.py),
    which land on the real word; ffmpeg's whisper filter can be a second or more early."""
    import wordtimes
    with open(out_srt, "w", encoding="utf-8") as f:
        for i, (s, e, t) in enumerate(wordtimes.words(src), 1):
            f.write(f"{i}\n{wordtimes._ts(s)} --> {wordtimes._ts(e)}\n{t}\n\n")


def read_srt(path):
    words = []
    for block in open(path, encoding="utf-8").read().strip().split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        ts = re.findall(r"(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if len(ts) != 2:
            continue
        a, b = [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in ts]
        words.append((a, b, " ".join(lines[2:]).strip()))
    return words


def envelope(src, rate=16000, hop=0.01):
    """10 ms RMS loudness of the audio, to tighten whisper's word edges."""
    pcm = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", src, "-vn", "-ac", "1",
                          "-ar", str(rate), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    s = array.array("h", pcm[: len(pcm) // 2 * 2])
    n = int(rate * hop)
    return [(sum(x * x for x in s[i:i + n]) / n) ** 0.5 for i in range(0, len(s) - n, n)], hop


def tighten(a, b, word, env, hop):
    """Whisper often stretches a word over the silence around it. Keep the loud part, capped to a
    sensible spoken length for the word."""
    cap = 0.2 + 0.09 * len(word)
    if b - a < 0.15:  # whisper sometimes gives a word no length: search around it
        a, b = max(0, a - 0.3), a + cap
    i0, i1 = int(a / hop), max(int(b / hop), int(a / hop) + 1)
    win = env[i0:i1]
    if not win:
        return a, min(b, a + cap)
    peak = max(win)
    loud = [i for i, v in enumerate(win) if v >= 0.3 * peak]
    s = a + loud[0] * hop
    e = min(a + (loud[-1] + 1) * hop, s + cap)
    return s, max(e, min(b, s + 0.12 + 0.06 * len(word)))  # never shorter than the word can be said


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--mode", choices=["beep", "mute"], default="beep")
    ap.add_argument("--add", default=""); ap.add_argument("--skip", default="")
    ap.add_argument("--words"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--pad", type=float, default=0.2, help="seconds the beep starts before each word (covers the sh/f hiss)")
    ap.add_argument("--hold", type=float, default=0.2, help="seconds the beep holds after each word")
    a = ap.parse_args()

    srt = a.words or os.path.splitext(a.out)[0] + ".words.srt"
    if not a.words:
        print("finding words ...")
        transcribe_words(a.src, srt)
    pats = load_patterns(a.add, a.skip)
    env, hop = envelope(a.src)
    hits = []
    for s, e, text in read_srt(srt):
        w = re.sub(r"[^a-z']", "", text.lower())
        if w and any(p.match(w) for p in pats):
            s2, e2 = tighten(s, e, w, env, hop)
            hits.append((max(0, s2 - a.pad), e2 + a.hold, text))
    for s, e, t in hits:
        print(f"  {s:7.2f}-{e:6.2f}  {t}")
    print(f"{len(hits)} word(s) to {a.mode}")
    if a.dry_run or not hits:
        if not hits and not a.dry_run:
            shutil.copy(a.src, a.out)
        return

    cond = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e, _ in hits)
    if a.mode == "mute":
        fc = f"[0:a]volume=volume=0:enable='{cond}'[aout]"
    else:
        fc = (f"[0:a]volume=volume=0:enable='{cond}'[q];"
              f"sine=frequency=1000:sample_rate=48000,volume=0.25,volume=volume=0:enable='not({cond})'[bp];"
              f"[q][bp]amix=inputs=2:duration=first:normalize=0[aout]")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", a.src, "-filter_complex", fc,
                    "-map", "0:v?", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", a.out], check=True)
    print("wrote", a.out)
    # verify: transcribe the censored result; any swear word still heard was mistimed
    chk = os.path.splitext(a.out)[0] + ".check.srt"
    transcribe_words(a.out, chk)
    left = [(s, t) for s, e, t in read_srt(chk)
            if any(p.match(re.sub(r"[^a-z']", "", t.lower())) for p in pats)]
    os.remove(chk)
    if left:
        print("STILL AUDIBLE (check by ear; move the beep onto the word):")
        for s, t in left:
            print(f"  ~{s:7.2f}  {t}")
    else:
        print("verified: no swear words left")


if __name__ == "__main__":
    main()
