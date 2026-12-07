"""Builds an ffmpeg crop-x expression that follows the subject like a calm camera operator.

  python crop_path.py --keys "0:980,2:990,4:1010,..." [--src-w 1920 --crop-w 608]

--keys  "t:x,..." = subject centre x (source pixels) at clip time t (seconds), read from
        timestamped contact sheets (sample every 1-2 s).
Behaviour:
  * rolling median (--smooth samples): a single lean or gesture never triggers a pan
  * dead zone: drift smaller than dead_zone * crop_w never moves the frame
  * eased pans: cosine ease-in-out over --pan-sec, never overlapping
  * clamped: the crop never leaves the frame
Prints the expression, for use as  crop=CROP_W:H:'<expr>':0
"""
import argparse
import math


def build(keys, src_w=1920, crop_w=608, dead_zone=0.15, pan_sec=0.8, smooth=3):
    def limit(x):
        return round(min(max(x - crop_w / 2, 0), src_w - crop_w))

    pts = sorted((float(t), float(x)) for t, x in (k.strip().split(":") for k in keys.split(",") if k.strip()))
    if smooth > 1:
        h = smooth // 2
        sm = []
        for i, (t, _) in enumerate(pts):
            win = sorted(x for _, x in pts[max(0, i - h): i + h + 1])
            sm.append((t, win[len(win) // 2]))
        pts = sm
    first = sorted(x for _, x in pts[:3])
    cur = limit(first[len(first) // 2])
    moves, busy_until = [], -1.0
    for t, x in pts[1:]:
        target = limit(x)
        if abs(target - cur) <= dead_zone * crop_w:
            continue
        s = max(t, busy_until)
        moves.append((s, s + pan_sec, cur, target))
        busy_until, cur = s + pan_sec, target

    def num(v):
        return f"{v:g}"

    expr = str(cur)
    for s, e, a, b in reversed(moves):
        expr = (f"if(lt(t,{num(s)}),{a},if(lt(t,{num(e)}),{a}+({b}-{a})*(0.5-0.5*cos(PI*(t-{num(s)})/{num(pan_sec)})),{expr}))")
    return expr


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keys", required=True)
    ap.add_argument("--src-w", type=int, default=1920)
    ap.add_argument("--crop-w", type=int, default=608)
    ap.add_argument("--dead-zone", type=float, default=0.15)
    ap.add_argument("--pan-sec", type=float, default=0.8)
    ap.add_argument("--smooth", type=int, default=3)
    a = ap.parse_args()
    print(build(a.keys, a.src_w, a.crop_w, a.dead_zone, a.pan_sec, a.smooth))
