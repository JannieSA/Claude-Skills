---
name: captions
description: Add short-form closed captions (Shorts / TikTok / Reels style) to a clip: word-timed speech-to-text grouped into short punchy chunks, swear words masked, placed above the bottom safe zone. Use when the user asks for captions, subtitles, closed captions or on-screen text of what's said, in a clip or in a FilmCraft edit.
---

# Captions for short-form clips

`scripts/captions.py` turns speech into captions: word-level speech-to-text (the stream-clip skill's `wordtimes.py`: whisper.cpp with DTW timestamps, so the highlight lands on the spoken word), grouped 1–3 words at a time (about 16 characters, one line), with swear words masked (`s***`, `f******`) using the censor-swearing skill's word list. It writes:
- `out.srt`: for an editor's caption track (FilmCraft `captions.import`).
- `out.ass`: styled, to burn in with FFmpeg.
- `out.words.srt`: every word with its time, for checking.

Run with `python` on Windows, `python3` on Mac.

## The standard (modelled on popular gaming Shorts/TikToks; until the user says otherwise)
- **Look:** ALL CAPS, Montserrat Bold (Arial Black if missing), white with a soft dark shadow and a thin outline. **The word being spoken turns yellow** (#FFE14A), one word at a time (karaoke). 1–3 words per caption, always one line.
- **Placement depends on the layout:**
  - **With a facecam (stacked or camera overlay): hang the captions right under the camera**, on the seam between camera and gameplay (top anchor, margin = camera bottom + about 10 px, e.g. 0.23 for the camera overlay, which ends at y=239 of 1080). Don't cover the face.
  - **No camera:** keep the bottom 18% clear (the app's own text and buttons), bottom anchor, margin 0.18. The right edge has buttons on TikTok and Reels, so keep captions centred and short.
- **Caption only the streamer's own speech.** Leave out game characters, NPCs, cutscenes, police radio, viewer alerts and TTS. When proofreading, check each line: whisper often marks a speaker change with a leading "- "; a popup or cutscene on screen at that moment, or a line that doesn't fit what the streamer is doing, means it's not them. In games with a talking player character (GTA and similar), that character speaks in full, polished, scripted-sounding sentences ("I may not have a brain, gentlemen, but I have an idea"), while the streamer reacts in short bursts; leave those lines out, and check the facecam: a still mouth means it's the game. Speech-to-text can't tell the voices apart. Ask the user about lines you can't be sure of.
- Swear words are masked (`S***`), matching the audio beeps. Don't caption sound effects or tags (`*Gunshot*`, `[Music]`).
- Optional hook: a big 2–4 line title over the first 2–4 seconds, upper middle, with 1–2 key words in yellow.

## Steps
1. Make the captions:
   - A finished clip: `python "${CLAUDE_SKILL_DIR}/scripts/captions.py" clip.mp4 <out>`
   - An edit built from sections: `--part FILE,TIMELINE_START,SOURCE_IN,DURATION` per section, in seconds. Use the section files in the clip's `media/` folder, so the captions line up with the edit's timeline.
   - Needs whisper-cli (stream-clip's `check_setup.py --install`). Without it the times fall back to FFmpeg's whisper filter, which can be up to 2 s off.
2. **Proofread** `<out>.srt` against what was said, into a copy (`<out>_edited.srt`). Speech-to-text mishears names and slang. **Delete every line that isn't the streamer** (NPCs, cutscenes, radio, alerts). Fix words; keep the times roughly right.
3. **Re-time** to the real speech: `captions.py --from-srt <out>_edited.srt <out> [--pos top --margin 0.229]`. It keeps your text and takes each word's time from `<out>.words.srt` (matched word by word; unmatched words are spread between their neighbours; a line with no match keeps its own times). Writes `<out>.srt` and `<out>.ass`. **Write the edited .srt in short chunks (≤16 characters, ≤3 words per block) with swears already masked (S***, F***)**: `--from-srt` keeps each block as one caption, so a long proofread line runs off a 608-wide frame, and words you unmask stay unmasked.
4. **FilmCraft (the default), with the yellow word highlight:** add `--fc-steps <out>_fc.jsonl --fc-track <index>` to step 3. It writes one text graphic per word-state (`graphics.newText` at `[304, 309]`, size 46, Montserrat Bold, then `graphics.set` white + outline + shadow, then `graphics.setCharStyle` yellow on the spoken word), in whole frames (`--fps 60`). Run it in one call with the filmcraft skill's `cli run <out>_fc.jsonl`. Track index: 0 = V1, 1 = V2, 2 = V3. **New builds put captions on V3** (gameplay V1, camera V2). Baseline 272 sits just under a camera overlay ending at y=202. To redo captions, `timeline.delete` the old graphics on that track first (ids from `sequence_inspect`), then run the new steps. To fix a word, the user edits that graphic's text.
   - Plain caption track instead (no per-word yellow): upper-case the .srt, `captions.import {path, name:"Captions", language:"en"}`, `captions.setStyle {track, font:"Montserrat", fontStyle:"Bold", size:50, color:"#ffffff", background:false, align:"center", anchor:"top"|"bottom", margin, outline:3, outlineColor:"#000000"}`.
   - Check frames with `render_frame` at the longest captions: text that wraps is too big.
5. **Burning in with FFmpeg** (quick draft): `-vf "ass=<out>.ass"` (copy the .ass next to the video and run from that folder; filter paths can't hold `:`). If FFmpeg complains about Fontconfig, add `:fontsdir=<fonts folder>`. Options: `--pos top|bottom --margin 0.18 --size 0.046 --font Montserrat --width 608 --height 1080`.
