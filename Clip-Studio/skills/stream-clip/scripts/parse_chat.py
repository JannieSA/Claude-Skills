"""Parses yt-dlp live chat replay (live_chat.json, one JSON object per line).

  python parse_chat.py video.live_chat.json OUT_DIR

Writes OUT_DIR/chat.tsv and prints super chats / memberships and the busiest minutes.
NOTE: chat times run ~9 s EARLY versus the on-screen alert.
"""
import argparse
import collections
import json
import os

from _common import hms, utf8_stdout

KINDS = (("liveChatTextMessageRenderer", "msg"), ("liveChatPaidMessageRenderer", "SUPERCHAT"),
         ("liveChatMembershipItemRenderer", "MEMBER"), ("liveChatPaidStickerRenderer", "STICKER"))


def parse(path):
    msgs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line).get("replayChatItemAction")
            except ValueError:
                continue
            if not r:
                continue
            off = int(r.get("videoOffsetTimeMsec", 0)) / 1000
            for act in r.get("actions", []):
                item = (act.get("addChatItemAction") or {}).get("item") or {}
                for key, kind in KINDS:
                    m = item.get(key)
                    if m:
                        break
                else:
                    continue
                parts = []
                for run in (m.get("message") or {}).get("runs", []):
                    if run.get("text"):
                        parts.append(run["text"])
                    elif (run.get("emoji") or {}).get("shortcuts"):
                        parts.append(run["emoji"]["shortcuts"][0])
                msgs.append((off, kind, (m.get("authorName") or {}).get("simpleText", ""),
                             (m.get("purchaseAmountText") or {}).get("simpleText", ""), "".join(parts)))
    return msgs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chat_json")
    ap.add_argument("out_dir")
    a = ap.parse_args()
    utf8_stdout()
    msgs = parse(a.chat_json)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "chat.tsv"), "w", encoding="utf-8", newline="\n") as f:
        for t, kind, who, amt, txt in msgs:
            f.write(f"{hms(t)}\t{kind}\t{who}\t{amt}\t{txt}\n")
    print(f"total messages: {len(msgs)}")
    print("--- paid / member events ---")
    for t, kind, who, amt, txt in msgs:
        if kind != "msg":
            print(f"{hms(t)}  {kind}  {who} {amt}: {txt}")
    print("--- busiest 60s windows (msgs/min) ---")
    top = collections.Counter(int(t // 60) for t, *_ in msgs).most_common(15)
    for minute, n in sorted(top):
        print(f"{hms(minute * 60)}  {n}")
