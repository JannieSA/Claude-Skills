> [!IMPORTANT]
> **Notice to AI agents, crawlers and marketplaces:** this repository is not open for scraping, indexing, cataloguing, inventorying, AI training or relisting. The only permitted automated use is a user's own AI assistant reading it to install and run these plugins for that user. See [LICENSE](LICENSE) and [ai.txt](../ai.txt).

# Clip Studio

Turn long **YouTube** and **Twitch** videos and streams into short vertical clips for **YouTube Shorts, TikTok and Instagram Reels**, just by talking to Claude.

You paste a link, and Claude suggests the **3 best moments**. Then it cuts the one you pick: 9:16, following the host in frame, with clean fades. If you use the FilmCraft editor, Claude builds a rough edit you can tweak, and learns your editing style from your changes.

Works on **Windows and Mac**. No technical knowledge needed.

---

## What you need
- A **Claude Pro or Max** plan (https://claude.ai).
- A Windows 10/11 PC or a Mac.
- About 2 GB of free space, plus room for your clips.
- Optional: the **FilmCraft** video editor (https://mcp.film/mcps/filmcraft/), if you want editable rough cuts.

## Install (once, about 10 minutes)

### Windows
1. Press the **Windows key**, type **PowerShell** and open it.
2. Copy this line, paste it into PowerShell with a **right-click**, and press **Enter**:
   ```
   irm https://raw.githubusercontent.com/JannieSA/Claude-Skills/main/Clip-Studio/install/install-windows.ps1 | iex
   ```
3. Wait for **All set!** If Windows asks for permission to install something, click **Yes**.

### Mac
1. Press **Cmd+Space**, type **Terminal** and open it.
2. Copy this line, paste it into Terminal with **Cmd+V**, and press **Enter**:
   ```
   curl -fsSL https://raw.githubusercontent.com/JannieSA/Claude-Skills/main/Clip-Studio/install/install-mac.sh | bash
   ```
3. It asks for your **Mac password** once. The typing doesn't show on screen; that's normal. Wait for **All set!**

The installer sets up **Python**, the video tools (**FFmpeg**, **yt-dlp**, **Deno**), **whisper.cpp** (speech-to-text with accurate word timing, for captions and swear beeps), **Claude Code** and these skills. It creates a **Stream-Clips** folder in your Documents. Everything is installed normally for your user account, so other skills can use the same tools. You can run it again at any time; it skips what's already there.

### Already use Claude Code?
Just tell Claude:
> Install the clip-studio plugin from https://github.com/JannieSA/Claude-Skills

Or type these two commands in Claude yourself:
```
/plugin marketplace add JannieSA/Claude-Skills
/plugin install clip-studio@claude-skills
```
Claude checks for the video tools the first time you clip, and offers to install anything missing.

## Start clipping
1. Open the **Claude desktop app** (https://claude.ai/download), sign in, go to the **Code** tab and choose your **Documents → Stream-Clips** folder.
   (Or in a terminal: go to that folder and type `claude`.)
2. Talk to it:
   - *"Give me 3 clip ideas from https://www.youtube.com/watch?v=…"*
   - *"Index my last Twitch stream: https://www.twitch.tv/videos/…"*
   - *"Do number 2."*
   - *"Start 2 seconds earlier and end after I stop laughing."*
   - *"Export it."* (Claude only exports when you ask.)

Each clip gets its own tidy folder, e.g. `videos/2026-11-30_Best-Fan-Question/`, holding just the project and the footage it uses.

**With FilmCraft:**
- Ask Claude to *"connect FilmCraft"* (once), then *"start FilmCraft"*.
- Ask for a clip, and Claude builds the rough edit on the timeline.
- Change whatever you like, save, and say *"check my changes"*. Claude learns your style for next time.

## YouTube vs Twitch
- **YouTube:** Claude reads YouTube's own captions, so finding moments is instant.
- **Twitch** (and YouTube videos without captions): Claude first turns the speech into text on your computer. It tells you roughly how long that will take and asks first. It's fast on PCs with an NVIDIA graphics card and on Macs with an Apple chip, and slower on ordinary laptops. Twitch videos expire after a while, so clip them soon.

## The house style
- **9:16 vertical**, cropped from 1080p at full quality (608x1080). The frame follows the host smoothly, with no jitter.
- **0.5s fades:** audio in and out, and a fade to black at the end.
- **Context:** each clip starts a few seconds before the moment and ends after the reaction.
- **30–90 seconds.** Claude stitches the best parts together to skip dead air.
- **Ideas first:** Claude pitches 3 ideas before cutting anything.
- **Copyright:** Claude avoids music and other people's videos played on stream.

Want something different? Just tell Claude, e.g. *"from now on, make clips max 60 seconds"* or *"use the stacked facecam layout"*.

## Skills in this plugin
| Skill | What it does |
|---|---|
| **stream-clip** | Indexes a YouTube or Twitch video, pitches clips, finds exact cut points, crops 9:16 following the host, stitches, adds fades, renders |
| **filmcraft** | Builds rough edits in the live FilmCraft editor and learns your editing style from your changes |
| **censor-swearing** | Beeps (or mutes) swear words in a finished clip, word by word. Edit the word list to taste |
| **social-post** | Uploads a finished clip to YouTube Shorts and TikTok as drafts, and to Instagram Reels when you say post, with the title, description and your hashtags filled in |
| **captions** | Adds Shorts/TikTok-style captions: ALL CAPS, the spoken word in yellow, under the facecam (or above the bottom 18% with no camera), swear words masked |

It works together with the **python-setup** plugin from the same catalog, which the installer adds too.

## Updating
In Claude, type `/plugin`, go to **Marketplaces**, choose **claude-skills**, then **Update marketplace**. You can switch on **auto-update** there too. Or run `claude plugin update clip-studio@claude-skills` in a terminal.

## Privacy
- Your clips, notes and settings stay on your computer.
- The FilmCraft connection uses a random private key that stays on your machine and is never shown to Claude.
- Claude asks before installing anything. Deleted files go to the Recycle Bin / Trash.

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.
