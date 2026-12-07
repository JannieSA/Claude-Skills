"""Turns captions into a readable transcript: paragraphs of up to --para seconds, each prefixed [h:mm:ss].

  python transcript.py captions.en-orig.json3 transcript.txt     (YouTube captions via yt-dlp)
  python transcript.py speech.srt transcript.txt [--offset 0]    (whisper output)

Times are stream seconds, the same as the YouTube player.
"""
import argparse
import json
import re

from _common import hms


def json3_events(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for e in data.get("events", []):
        segs = e.get("segs")
        if not segs:
            continue
        txt = re.sub(r"\s+", " ", "".join(s.get("utf8", "") for s in segs)).strip()
        if txt:
            yield e.get("tStartMs", 0) / 1000, txt


def srt_events(path, offset=0.0):
    with open(path, encoding="utf-8-sig") as f:
        blocks = f.read().replace("\r", "").split("\n\n")
    for b in blocks:
        lines = b.strip().split("\n")
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        h, m, s = lines[1].split(" --> ")[0].replace(",", ".").split(":")
        txt = " ".join(lines[2:]).strip()
        if txt:
            yield int(h) * 3600 + int(m) * 60 + float(s) + offset, txt


def paragraphs(events, para=30):
    out, start, buf = [], None, []
    for t, txt in events:
        if start is None:
            start = t
        if t - start >= para and buf:
            out.append(f"[{hms(start)}] {' '.join(buf)}")
            start, buf = t, []
        buf.append(txt)
    if buf:
        out.append(f"[{hms(start)}] {' '.join(buf)}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--para", type=int, default=30)
    ap.add_argument("--offset", type=float, default=0.0, help="seconds to add (srt made from a section)")
    a = ap.parse_args()
    ev = srt_events(a.src, a.offset) if a.src.lower().endswith(".srt") else json3_events(a.src)
    lines = paragraphs(ev, a.para)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {a.out} ({len(lines)} paragraphs)")
