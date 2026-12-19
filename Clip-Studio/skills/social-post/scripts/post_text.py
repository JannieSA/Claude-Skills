"""Builds the title, description and hashtags for a clip, for YouTube Shorts, TikTok and Instagram.

  python post_text.py --title "Bank Job Gone Wrong" --game gtavi [--hook "line"] [--tags a,b]
                      [--settings videos/social-settings.json] [--json out.json]

Hashtag order: the game's tag, the default tags, any extra --tags, then the user's signature tags
LAST. YouTube shows the first three hashtags above the title, so the topical ones lead.
The YouTube Shorts title also carries the first three topical tags (game + defaults), e.g.
"Bank Job Gone Wrong #gtavi #gamerfails #funnymoments" (kept within the 100-character limit).
The user's own tags live in their working folder (videos/social-settings.json), never in this skill:
  {"signature_tags": ["#mytag", "#myothertag"], "default_tags": ["#gamerfails", "#funnymoments"]}

It also checks the title, hook and hashtags for words that YouTube and TikTok tend to flag or
limit (violence, death, weapons, drugs, self-harm, unmasked swearing) and prints a WARNING with a
safer idea. Real example: "I Killed The Furry" was flagged; "I Tried To Save The Furry" was fine.
"""
import argparse, json, os, re, sys

LIMITS = {"youtube_title": 100, "youtube_description": 5000, "tiktok_caption": 2200,
          "instagram_caption": 2200, "instagram_hashtags": 5}


# word stem -> safer idea. Matched at the start of a word, case-insensitive.
RISKY = {
    "kill": "tried to save / took out / wiped out / lost",
    "murder": "took out / wiped out",
    "dead": "down / wrecked / game over",
    "death": "game over / the end",
    "die": "went down / didn't make it / RIP",
    "dying": "falling apart / on its last legs",
    "suicid": "(leave it out)",
    "self-harm": "(leave it out)",
    "shoot": "chase / showdown",
    "shot": "hit / tagged",
    "gun": "(leave it out)",
    "blood": "(leave it out)",
    "stab": "(leave it out)",
    "bomb": "blew up / boom",
    "terror": "chaos",
    "hostage": "(leave it out)",
    "kidnap": "took for a ride",
    "drug": "(leave it out)",
    "cocaine": "(leave it out)",
    "weed": "(leave it out)",
    "massacre": "chaos / wipeout",
    "fuck": "mask it (F***) or leave it out",
    "shit": "mask it (S***) or leave it out",
}


def guideline_warnings(*texts):
    """Words in the title/hook/hashtags that platforms tend to flag, each with a safer idea."""
    found = []
    blob = " ".join(texts).lower()
    for stem, idea in RISKY.items():
        if re.search(r"(?<![a-z])" + re.escape(stem), blob) and stem not in [f[0] for f in found]:
            found.append((stem, idea))
    return [f'"{stem}..." can get the post flagged or limited; try: {idea}' for stem, idea in found]


def tag(t):
    t = re.sub(r"[^0-9A-Za-z_]", "", t.strip().lstrip("#"))
    return "#" + t.lower() if t else ""


def build(title, game, hook, extra, settings):
    tags = [tag(game)] + [tag(t) for t in settings.get("default_tags", ["#gamerfails", "#funnymoments"])]
    tags += [tag(t) for t in extra]
    sig = [tag(t) for t in settings.get("signature_tags", [])]
    # topical tags first, signature tags always last, no repeats
    order = list(dict.fromkeys(t for t in tags if t and t not in sig)) + list(dict.fromkeys(t for t in sig if t))
    line = " ".join(order)
    hook = (hook or "").strip()
    # YouTube Shorts: the first three topical tags (game + defaults) go in the title as well
    yt_title = title.strip()
    for t in [t for t in order if t not in sig][:3]:
        if len(yt_title) + 1 + len(t) <= LIMITS["youtube_title"]:
            yt_title += " " + t
    yt_title = yt_title[:LIMITS["youtube_title"]]
    desc = (hook + "\n\n" if hook else "") + line
    cap = (title.strip() + (" - " + hook if hook else "")).strip()
    ig_tags = [t for t in order if t not in sig][:max(0, LIMITS["instagram_hashtags"] - len(sig))] + sig
    return {
        "warnings": guideline_warnings(title, hook, line),
        "hashtags": order,
        "youtube": {"title": yt_title, "description": desc[:LIMITS["youtube_description"]]},
        "tiktok": {"caption": (cap + "\n\n" + line)[:LIMITS["tiktok_caption"]]},
        "instagram": {"caption": (cap + "\n\n" + " ".join(ig_tags))[:LIMITS["instagram_caption"]]},
    }


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", required=True)
    ap.add_argument("--game", required=True, help="the game's hashtag, e.g. gtavi")
    ap.add_argument("--hook", default="")
    ap.add_argument("--tags", default="", help="extra hashtags, comma separated (go before the signature tags)")
    ap.add_argument("--settings", default=os.path.join("videos", "social-settings.json"))
    ap.add_argument("--json")
    a = ap.parse_args()
    settings = {}
    if os.path.exists(a.settings):
        with open(a.settings, encoding="utf-8") as f:
            settings = json.load(f)
    else:
        print(f"(no {a.settings}: no signature hashtags; ask the user for theirs and save them there)\n")
    out = build(a.title, a.game, a.hook, [t for t in a.tags.split(",") if t.strip()], settings)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2, ensure_ascii=False)
    for w in out["warnings"]:
        print("WARNING (community guidelines):", w)
    if out["warnings"]:
        print()
    print("HASHTAGS  ", " ".join(out["hashtags"]))
    print("\nYOUTUBE title:\n" + out["youtube"]["title"] + "\nYOUTUBE description:\n" + out["youtube"]["description"])
    print("\nTIKTOK caption:\n" + out["tiktok"]["caption"])
    print("\nINSTAGRAM caption:\n" + out["instagram"]["caption"])
