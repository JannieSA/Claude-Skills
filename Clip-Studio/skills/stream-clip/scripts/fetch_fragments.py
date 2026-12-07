"""Downloads only the seconds you need from a post-live / long YouTube stream.
Post-live DASH fragments are 1 second each, addressed by &sq=<second>.

  python fetch_fragments.py URL FROM_SEC TO_SEC OUT_DIR PREFIX [--parallel 4]

URL = a direct googlevideo URL from `yt-dlp -g -f "137+140" ...` (run once for video, once for audio).
Writes OUT_DIR/PREFIX.mp4 (time 0 = FROM_SEC). Keep --parallel at 4 or lower: more gets throttled.
"""
import argparse
import concurrent.futures as cf
import os
import sys
import time
import urllib.request


MAX_FRAGMENT = 5_000_000  # a 1-second 1080p fragment is well under 1 MB


class NotFragmented(Exception):
    pass


def fetch(url, path, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                size = int(r.headers.get("Content-Length") or 0)
                if size > MAX_FRAGMENT:
                    raise NotFragmented()
                data = r.read(MAX_FRAGMENT + 1)
            if len(data) > 1000:
                with open(path, "wb") as f:
                    f.write(data)
                return True
        except NotFragmented:
            raise
        except Exception:
            time.sleep(1 + i)
    return False


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("out_dir")
    ap.add_argument("prefix")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--passes", type=int, default=6)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    def name(i):
        return os.path.join(a.out_dir, f"{a.prefix}_{i:06d}.mp4")

    def ok(i):
        return os.path.exists(name(i)) and os.path.getsize(name(i)) > 1000

    for p in range(1, a.passes + 1):
        missing = [i for i in range(a.first, a.last + 1) if not ok(i)]
        if not missing:
            break
        print(f"pass {p}: {len(missing)} missing", flush=True)
        try:
            fetch(f"{a.url}&sq={missing[0]}", name(missing[0]))  # probe first: is this stream fragmented?
        except NotFragmented:
            sys.exit("This video is fully processed (not post-live), so it isn't served in 1-second pieces.\n"
                     'Use instead: yt-dlp -f "137+140" --download-sections "*START-END" --force-keyframes-at-cuts URL')
        with cf.ThreadPoolExecutor(a.parallel) as ex:
            list(ex.map(lambda i: fetch(f"{a.url}&sq={i}", name(i)), missing[1:]))

    got = [i for i in range(a.first, a.last + 1) if ok(i)]
    out = os.path.join(a.out_dir, f"{a.prefix}.mp4")
    with open(out, "wb") as dst:
        for i in got:
            with open(name(i), "rb") as src:
                dst.write(src.read())
    print(f"{a.prefix}: {len(got)} of {a.last - a.first + 1} fragments -> {out}")
