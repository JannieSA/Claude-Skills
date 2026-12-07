"""Accurate word timings for short clips (captions, beeps), shared by the captions and censor-swearing skills.

Uses whisper.cpp's whisper-cli with DTW token timestamps (much tighter than whisper's default word
times, which can be a second off). The audio is processed in short overlapping windows, because long
runs skip quiet stretches and pull the first word after a gap too early.

  python wordtimes.py IN.mp4 OUT.srt [--start S] [--dur D]

As a module: words(src, start=0, dur=None) -> [[start, end, word], ...] (seconds from `start`).
Falls back to FFmpeg's whisper filter (rougher times) if whisper-cli isn't installed.
whisper-cli: Windows %LOCALAPPDATA%\\whisper-cpp\\whisper-cli.exe (check_setup.py --install puts it
there), Mac `brew install whisper-cpp`.
"""
import json, os, re, shutil, subprocess, sys, tempfile

WIN, HOP = 10.0, 8.0          # window length and step (s): 2 s overlap, words kept from the middle part


def find_cli():
    cands = []
    if os.environ.get("LOCALAPPDATA"):
        cands.append(os.path.join(os.environ["LOCALAPPDATA"], "whisper-cpp", "whisper-cli.exe"))
    for c in cands:
        if os.path.exists(c):
            return c
    return shutil.which("whisper-cli")


def find_model():
    cands = []
    for base in (os.environ.get("LOCALAPPDATA"), os.path.expanduser("~/Library/Application Support"),
                 os.path.expanduser("~/.local/share")):
        if base and os.path.isdir(os.path.join(base, "whisper-models")):
            d = os.path.join(base, "whisper-models")
            cands += [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".bin") and f.startswith("ggml")]
    cands.sort(key=lambda p: ("turbo" not in p, "large" not in p))
    if not cands:
        sys.exit("No whisper model found. Run the stream-clip skill's transcribe.py --download first.")
    return cands[0]


def dtw_preset(model):
    n = os.path.basename(model)
    if "large-v3-turbo" in n: return "large.v3.turbo"
    for k in ("large-v3", "large-v2", "large-v1", "medium", "small", "base", "tiny"):
        if k in n:
            return k.replace("-", ".") + (".en" if ".en" in n else "")
    return None


def _window_words(cli, model, wav, tmp, k):
    out = os.path.join(tmp, f"w{k}")
    args = [cli, "-m", model, "-f", wav, "-l", "en", "-nfa", "-ojf", "-of", out, "-np"]
    preset = dtw_preset(model)
    if preset:
        args += ["-dtw", preset]
    subprocess.run(args, capture_output=True, check=True)
    d = json.load(open(out + ".json", encoding="utf-8"))
    words = []
    for seg in d.get("transcription", []):
        for t in seg.get("tokens", []):
            txt = t.get("text", "")
            if txt.startswith("[_") or not txt.strip():
                continue
            at = t.get("t_dtw", -1)
            at = at / 100 if at is not None and at >= 0 else t["offsets"]["from"] / 1000
            if txt.startswith(" ") or not words:
                words.append([at, txt.strip()])
            else:
                words[-1][1] += txt          # continuation of the word, or punctuation
    return words


def words(src, start=0.0, dur=None):
    cli = find_cli()
    if not cli:
        return _ffmpeg_words(src, start, dur)
    model = find_model()
    tmp = tempfile.mkdtemp()
    try:
        wav = os.path.join(tmp, "all.wav")
        cut = (["-ss", f"{start:.3f}"] if start else []) + (["-t", f"{dur:.3f}"] if dur else [])
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", *cut, "-i", src, "-vn", "-ac", "1",
                        "-ar", "16000", wav], check=True)
        total = os.path.getsize(wav) / 32000.0
        out, k, t0 = [], 0, 0.0
        while True:
            last = t0 + WIN >= total
            w = os.path.join(tmp, f"c{k}.wav")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{t0:.3f}", "-t", f"{WIN:.3f}",
                            "-i", wav, w], check=True)
            lo = t0 + (1.0 if k else 0.0)                 # keep words from the middle of each window
            hi = total + 1 if last else t0 + WIN - 1.0
            for at, txt in _window_words(cli, model, w, tmp, k):
                at += t0
                if lo <= at < hi and not re.fullmatch(r"[\*\[\(].*[\*\]\)]", txt):
                    out.append([at, txt])
            if last:
                break
            k += 1; t0 += HOP
        out.sort()
        res = []
        for i, (at, txt) in enumerate(out):
            nxt = out[i + 1][0] if i + 1 < len(out) else total
            res.append([at, min(nxt, at + 0.15 + 0.07 * len(txt)), txt])
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _ffmpeg_words(src, start, dur):
    model = find_model()
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(model, os.path.join(tmp, "m.bin"))
        cut = (["-ss", f"{start:.3f}"] if start else []) + (["-t", f"{dur:.3f}"] if dur else [])
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", *cut, "-i", os.path.abspath(src), "-vn",
                        "-af", "whisper=model=m.bin:language=en:queue=10:max_len=1:destination=w.srt:format=srt",
                        "-f", "null", "-"], cwd=tmp, check=True)
        res = []
        for block in open(os.path.join(tmp, "w.srt"), encoding="utf-8").read().strip().split("\n\n"):
            l = block.strip().split("\n")
            ts = re.findall(r"(\d+):(\d+):(\d+)[,.](\d+)", l[1]) if len(l) >= 3 else []
            if len(ts) == 2:
                a, b = [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in ts]
                t = " ".join(l[2:]).strip()
                if t and not re.fullmatch(r"[\*\[\(\-].*", t):
                    res.append([a, max(b, a + 0.08), t])
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _ts(t):
    return f"{int(t // 3600):02}:{int(t % 3600 // 60):02}:{int(t % 60):02},{int(round(t % 1 * 1000)) % 1000:03}"


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--dur", type=float)
    a = ap.parse_args()
    ws = words(a.src, a.start, a.dur)
    with open(a.out, "w", encoding="utf-8") as f:
        for i, (s, e, t) in enumerate(ws, 1):
            f.write(f"{i}\n{_ts(s)} --> {_ts(e)}\n{t}\n\n")
    print(f"{len(ws)} words -> {a.out}")
