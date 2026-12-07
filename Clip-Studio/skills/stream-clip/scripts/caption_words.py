"""Prints word-level caption timings from a YouTube json3 file between two stream times,
one line per ~3 s, so cut points can land on sentence breaks.

  python caption_words.py captions.json3 1:49:10 1:50:15

NOTE: YouTube caption word times run 0-0.4 s EARLY versus the audio. Confirm cuts with silencedetect.
"""
import argparse
import json

from _common import parse_time, utf8_stdout

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json3")
    ap.add_argument("start")
    ap.add_argument("end")
    a = ap.parse_args()
    utf8_stdout()
    lo, hi = parse_time(a.start), parse_time(a.end)
    with open(a.json3, encoding="utf-8") as f:
        data = json.load(f)
    words = []
    for e in data.get("events", []):
        for s in e.get("segs") or []:
            t = (e.get("tStartMs", 0) + s.get("tOffsetMs", 0)) / 1000
            w = s.get("utf8", "").strip()
            if lo <= t <= hi and w:
                words.append((t, w))
    line, buf = None, []
    for t, w in sorted(words):
        if line is None:
            line = t
        if t - line >= 3:
            print(f"{line:9.2f}  {' '.join(buf)}")
            line, buf = t, []
        buf.append(w)
    if buf:
        print(f"{line:9.2f}  {' '.join(buf)}")
