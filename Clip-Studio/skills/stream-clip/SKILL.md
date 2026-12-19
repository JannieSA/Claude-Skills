---
name: stream-clip
description: Find the best moments in long-form YouTube or Twitch videos and livestreams (VODs) and cut them into vertical Shorts / TikTok / Instagram Reels (9:16) or 16:9 clips, including stitching several sections into one clip. Use when asked to clip a video or stream, index a stream, find a moment, make "content for Shorts/TikTok/Instagram", or make a short/reel from a YouTube or Twitch URL.
---

# Stream → short clips (YouTube and Twitch)

Works on Mac and Windows. Helper scripts are in `${CLAUDE_SKILL_DIR}/scripts/` and use only Python's standard library.
- Run them with `python` on Windows and `python3` on Mac, written `py` below. Always quote the script path.
- If Python is missing, use the **python-setup** skill first.
- **Before the first clip in a session**, run `py "${CLAUDE_SKILL_DIR}/scripts/check_setup.py"`. If anything is missing, tell the user in plain words what it is, ask, then run it again with `--install`.
- On Windows, refresh PATH in each new shell: `$env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')`
- Most users are not technical. Keep explanations short and free of jargon.

**Notes file:** `videos/learned-notes.md` in the working folder holds this user's channel notes (where the host sits, what alerts look like, clips already made). Read it first if it exists. Add new learnings there, never in this skill folder: skill folders get replaced on updates.

## ★ The standard (follow it unless the user says otherwise)

**"Content for Shorts / TikTok / Instagram / Reels"** means:
- **Framing:** the 16:9 source as **9:16 at native height**: no upscale, no blur background, no overlays.
  - 1920x1080 → **608x1080** (`crop=608:1080:X:0`); H.264 needs even sizes.
  - Other sizes: width = height × 9/16, rounded to an even number (720p → 406x720, 2160p → 1216x2160).
- **The crop follows the host, naturally.** Think of a calm camera operator, not a jittery tracker:
  - **Hold still** while they stay roughly in place. Leans and gestures inside the dead zone (±15% of the crop width) never move the frame.
  - **Pan only when they really shift:** a smooth 0.8s ease-in-out, starting just after the move. Pans never overlap, never leave the frame, and never chase hands.
  - How:
    1. Sample the face centre x every 2s from contact sheets with a 10% grid (`drawgrid=w=iw/10:h=ih/10`; each column = 192px at 1080p).
    2. Run `py "${CLAUDE_SKILL_DIR}/scripts/crop_path.py" --keys "t:x,t:x,..."` (t = seconds from the clip start).
    3. Use the printed expression as `crop=608:1080:'<expr>':0`. For a stitched clip, make one path per section.

    A static result is correct when the host stayed put.
- **Fades, once per finished clip:** 0.5s audio fade-in, 0.5s audio fade-out, 0.5s video fade to black at the end. No video fade-in.
- **Frame rate:** keep the source's (30, or 60 for most Twitch streams).
- **Intro/outro:** none unless the user asks for one.

**Every clip carries its context.** Never cut just the punchline:
- Start **a few seconds before the trigger** (the donation, the question, the setup line).
- End **after the reaction plays out**. If unsure, err longer.

**Length:** a finished clip is **30–90s, never more than 90s**. Stitch sections together to cut dead space (reading chat, "let me find it", tech trouble).

**Stitching:** each section keeps its own context padding. Join the sections **first**, then fade in and out **once** on the finished clip.
- Default join: a **0.25s crossfade** (`xfade=transition=fade` plus `acrossfade`).
- A hard cut is fine on a natural pause or a scene change; add a 20–30ms audio fade at the join.
- Always cut on sentence ends or pauses, never mid-word.

**Avoid clipping** third-party video or music played on stream (copyright claims), and intro/outro music.

**Always propose before cutting:** index the video and **pitch 3 clip ideas** (title, times, why it works, rough length). **Wait for the user to pick.**

## Folders and saving
```
videos/<YYYY-MM-DD>_<Clip-Title>/            e.g. videos/2026-11-30_Best-Fan-Question/
  <Clip-Title>.fcproj                        editor project (if FilmCraft is used): source items + one "<Clip Title> (rough)" sequence
  media/src_<h-mm-ss>_to_<h-mm-ss>.mp4       the source sections the clip uses
```
- Date = the stream's date (`upload_date`). Clip-Title = the topic of the clip as you pitched it, Title-Case-With-Hyphens. **Never use the stream's own title.**
- **Pitch titles that pass community guidelines from the start.** The title becomes the folder, the post sheet and the upload title. No kill/killed, dead/died, murder, shoot, gun, blood, drugs, self-harm or unmasked swears. Name the setup, not the violent outcome: "I Tried To Save The Furry", not "I Killed The Furry", which got flagged. See social-post, step 1.4.
- **Nothing else goes in the folder.** Transcripts, captions, indexes, chat, test renders and baselines go in a temporary/scratch folder.
- **Export only when the user asks.** The export comes with one more file, so the extras are:
  - `<Clip-Title>_9x16_608x1080.mp4` (or `_9x16_1080x1920.mp4` for a final upload, or `_16x9_1080p.mp4`).
  - `<Clip-Title>.md`, the post sheet. It holds:
    - the video file and its format
    - game and source (stream number and date)
    - "What happens" (2–4 sentences of context, using the user's actual lines)
    - title and description/caption
    - hashtags from social-post's `post_text.py`, signature tags last
    - per-platform layout and notes (thumbnail moment, "don't change the hashtags")

  **The post sheet's wording must pass community guidelines** (social-post step 1.4). This covers the title, "What happens", the caption and the hashtags. Run `post_text.py` and clear every WARNING it prints. Describe events in soft words: "the furry didn't make it", not "dies"; quote swears masked (S***, F***). Add a "Guidelines check" line to the sheet's notes saying it was checked, and naming any word the user chose to keep.

  Write the post sheet with every export, and update it when the clip changes. It is what an uploader (the user, or a bot picking the folder up from Drive) reads. Keep personal details and viewers' usernames out of it.
- Keep the working folder tidy. Send deletions to the Recycle Bin / Trash, never permanent deletes.
- With FilmCraft installed, build the clip as a rough edit in the editor (see the **filmcraft** skill) and save it. Without it, render with FFmpeg (section 5) and show the user before saving anything as final.

## 1. Index a video (before proposing clips)
**YouTube: use its own captions whenever they exist.** They're instant and need no processing.
1. `yt-dlp --skip-download --write-info-json URL`. Check `automatic_captions` for `en-orig` (the original speech captions) and `subtitles` for manual ones.
2. If captions exist: `yt-dlp --skip-download --write-auto-subs --write-subs --sub-langs "en-orig,live_chat" --sub-format json3 URL`, then `py "${CLAUDE_SKILL_DIR}/scripts/transcript.py" <file>.json3 transcript.txt`.
3. Live chat replay: `py "${CLAUDE_SKILL_DIR}/scripts/parse_chat.py" <file>.live_chat.json OUT_DIR` lists super chats and the busiest minutes. Chat times run about 9s early versus on-screen alerts.

**Twitch, or YouTube with no captions** (e.g. a stream that just ended): speech-to-text is needed; see section 2.

Then read the whole transcript, write `index.md` (a timestamped topic table) in the scratch folder, flag music and third-party clips as "avoid", pitch 3 clip ideas and wait.

## 2. Speech-to-text (only when there are no captions)
**The model is picked automatically. Don't ask the user about models.**
- Computer with an NVIDIA graphics card or an Apple chip: the accurate **turbo** model for everything.
- Ordinary computer: the quick **base** model for the full video, which is enough to find context. Then re-run turbo on just the 1–2 minute sections being clipped, for exact cut points (`--model turbo`).

Steps:
1. Get the audio:
   - YouTube: `yt-dlp -f 140 -o audio.m4a URL`
   - Twitch: `yt-dlp -N 8 -f Audio_Only -o audio.mp4 URL`. `-N 8` fetches 8 pieces at once; without it, a 2-hour VOD took over 10 minutes.
2. `py "${CLAUDE_SKILL_DIR}/scripts/transcribe.py" --estimate <audio>` prints the model this computer will use and a rough time.
3. **Ask permission in plain words and wait**, e.g. "This video has no captions, so I need to transcribe it. That'll take about 20 minutes. OK?" Never start without a yes.
4. `py "${CLAUDE_SKILL_DIR}/scripts/transcribe.py" <audio> out.srt`. The model downloads on first use (141 or 547 MB) into a shared folder. Then `py "${CLAUDE_SKILL_DIR}/scripts/transcript.py" out.srt transcript.txt`.
- Engine: FFmpeg's whisper filter on Windows, whisper.cpp (`whisper-cli`) on Mac. The script picks automatically.
- **Word-accurate times** (captions, beeps, tight cut points): `scripts/wordtimes.py IN OUT.srt [--start S --dur D]`, or `wordtimes.words()` from Python. whisper.cpp with DTW timestamps, 10 s windows; within about 0.1 s of the spoken word. whisper.cpp is part of the default setup: `check_setup.py --install` installs it if missing (Windows: the official GitHub release zip, sha256-checked, to `%LOCALAPPDATA%\whisper-cpp`; Mac: Homebrew).

## 3. Locate the moment and get the footage
1. Cheap text sources first: transcript, chat replay, chapters.
2. Visual scan: download the region at low resolution (YouTube `-f 134`, Twitch `-f 360p`), make timestamped contact sheets and look at them:
   `ffmpeg -i in.mp4 -vf "fps=1/10,scale=320:-1,drawtext=fontfile=FONT:text='%{pts\:hms\:OFFSET}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.7,tile=5x6" sheet_%02d.png`
   - FONT: Windows `C\\:/Windows/Fonts/arial.ttf`; Mac `/System/Library/Fonts/Supplemental/Arial.ttf`.
   - OFFSET = the second where the file starts. Narrow down with fps=2, then fps=6.
3. **Download just the section** (Time 0 of the file = START):
   - YouTube: `yt-dlp -f "137+140" --download-sections "*START-END" --force-keyframes-at-cuts URL`
   - Twitch: `yt-dlp -N 8 -f "1080p60/1080p/best[height<=1080]" --download-sections "*START-END" URL`
4. **YouTube streams still processing** (`post_live`): `--download-sections` breaks there. Fetch 1-second fragments instead:
   - Get the URLs with `yt-dlp -g -f "137+140" URL` (two lines: video, then audio).
   - Run `py "${CLAUDE_SKILL_DIR}/scripts/fetch_fragments.py" <url> FROM TO OUT_DIR v` (again with `a` for audio).
   - Mux: `ffmpeg -i v.mp4 -i a.mp4 -c copy -map 0:v -map 1:a src.mp4`.

   The script stops with advice if the video isn't fragmented.
5. Work files go in a scratch folder. Copy only the final source sections into `media/`.

**Twitch notes:**
- VOD URLs look like `twitch.tv/videos/<id>`. The player time = VOD seconds.
- **VODs expire** (often after 7–60 days): clip soon, or save the audio and sections early.
- Twitch Clips (`twitch.tv/<channel>/clip/...`) download the same way.
- Gaming streams often have a small facecam over gameplay. Check the layout on a few frames first. If the host is a facecam box, the clip can be made **with camera** (the camera-overlay layout, see Alternate layouts) or **gameplay only** (plain centre crop). Use the user's default (see "Output: the user's default" below).
- **The camera box can move** when the streamer changes game or platform (console versus PC). In the notes file, record its position per setup (game + platform). On each new stream, check which setup it is, and measure and preview again if it's new.
- No captions and no chat replay are available for Twitch VODs, so speech-to-text is always step one. A 2-hour stream's audio (`-f Audio_Only`) is about 300–350 MB.
- **Alerts and sound redeems are in the audio.** Speech-to-text writes them down as if the streamer said them. Before using a quoted line, look at the contact sheet at that moment: an alert popup on screen means it is alert audio, so leave it out.
- **On-screen overlays (viewer banners, "breaking news" redeems) can be the best payoff**, but a 9:16 crop usually cuts them off. For that section, shrink the gameplay and stack the overlay (scaled to 608 wide) under it.
- **Scene changes:** the stream may switch to a full-screen camera scene (intro, outro, "just chatting"). Use a follow crop of the face there, in both layouts. Don't open a section on a pause menu or map.

## 4. Find exact cut points
- YouTube captions: `py "${CLAUDE_SKILL_DIR}/scripts/caption_words.py" <file>.json3 START END` prints word timings. **These run 0–0.4s EARLY** versus the audio.
- Whisper .srt: phrase-level times (the full-stream pass uses 20s chunks, too coarse for cuts). For cut points, run whisper again on **only the downloaded sections** with a short chunk, `-af "whisper=model=<turbo .bin>:language=en:queue=3:destination=fine.srt:format=srt"` (about 3s precision; slower, roughly 0.8x real time on a fast GPU, so keep it to the sections being cut). Add the section's start time to its timestamps.
- Confirm every cut with `silencedetect=noise=-32dB:d=0.2` and put it inside a real pause. If there's no pause, use 0.1s loudness steps (`asetnsamples` + `astats`) to find the end of the word.
- **Ending when the next words follow immediately:** cut the audio about 60ms after the last word (`afade=t=out:st=<wordEnd>:d=0.06`). Let the video run 0.5s longer and fade to black over the silence.
- Trim asides mid-story to tighten the clip and stay under 90s. Join on a pause.

## Output: the user's default, unless they say otherwise
Check the notes file for the user's default. If none is recorded, ask once and record the answer. Make only that one version, never every combination unasked. The choices:
1. **Framing:** with camera (camera overlay) or without camera (gameplay only), for a facecam stream.
2. **Output:** a rough edit built in FilmCraft for them to finish (filmcraft skill), or a quick draft rendered here (FFmpeg, section 5).
Censor swearing (censor-swearing skill) and add captions (captions skill) if that's the user's standard.

**The full pipeline for a gaming stream clip** (what a finished clip went through, Dec 2026):
1. Index, pitch 3 ideas, wait for the pick (sections 1–3).
2. Cut points from accurate word times (`scripts/wordtimes.py`, section 4). Sections get 1 s handles.
3. FilmCraft rough edit (filmcraft skill): gameplay V1, camera V2, captions V3; 15-frame cross dissolves between sections; 0.5 s dip to black + audio fade at the end.
4. Swear beeps on their own audio track A2 over muted A1 pieces, so the user can adjust them (censor-swearing skill). Beeps start ~0.2 s before the word and hold 0.2 s after: the "sh"/"f" hiss comes before the word time.
5. Captions of **the streamer's speech only** (captions skill): game characters, NPCs, cutscenes and alerts get none.
6. The user reviews and edits in FilmCraft. Compare with the baseline and record what they changed.
7. Export when asked (section 6), then post when asked (social-post skill).

**Lessons from real clips:**
- End on the in-game payoff, not on a stream outro or a viewer overlay. Users cut those; aim nearer 60 s than 90 s.
- Player characters in story games (GTA and similar) talk a lot in full scripted sentences. Speech-to-text writes them down as if the streamer said them; leave them out of captions and quotes.
- Viewer alerts and TTS redeems also land in the transcript. Check the screen at any quoted line.

## 5. Render with FFmpeg (no editor, or an export the user asked for)
Encode: `-c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart`. Keep the source frame rate.

**Single section** (D = duration):
```
-ss START -t D -i src.mp4
-vf "crop=608:1080:X:0,setsar=1,fade=t=out:st=D-0.5:d=0.5"
-af "afade=t=in:st=0:d=0.5,afade=t=out:st=D-0.5:d=0.5"
```
**Stitched:**
- Crop each section into its own stream (`trim`/`atrim` + `setpts=PTS-STARTPTS`).
- Chain the joins with `xfade=transition=fade:duration=0.25:offset=<running length - 0.25>` and `acrossfade=d=0.25`.
- Apply the outer fades to the joined result only. Total = sum of the sections minus 0.25 × the number of joins.

**Check before showing the user:**
- `ffprobe` for size and duration.
- A frame strip: start, trigger, peak, each join, final fade.
- `max_volume` on short windows at the start, end and joins.

## 6. Export and post (only when the user asks)
- From FilmCraft: `file.exportMedia {path:"videos/<date>_<Clip-Title>/<Clip-Title>_9x16_608x1080.mp4", format:"h264", audioCodec:"aac", width:608, height:1080, fps:<sequence fps>, bitrateMode:"crf", crf:18, h264Profile:"high", range:"entire", burnCaptions:false, wait:true}` (a 64 s clip took ~20 s). Caption graphics on V3 are part of the picture; a turned-off caption track stays out.
- Check: `ffprobe` (size, fps, duration), a frame strip with the captions and the camera, and that the last frame is black.
- Posting to YouTube Shorts, TikTok and Instagram: the **social-post** skill (drafts first).

## Alternate layouts (only if asked)
- **Camera overlay (gaming, the preferred "with camera" layout):** gameplay fills the 608x1080 centre crop, and the facecam sits small and centred at the top.
  1. Find the camera **video inside its frame**: zoom on the box with a fine grid (`crop` around it, `scale=2x:flags=neighbor,drawgrid=w=20:h=20`). Crop inside the border and above any name tag or banner, so no frame graphics show: `CW:CH:CX:CY`.
  2. `[0:v]split[g][c];[g]crop=608:1080:656:0[base];[c]crop=CW:CH:CX:CY,scale=370:-2[pip];[base][pip]overlay=x=(W-w)/2:y=51` (370 wide ≈ 61% of the frame width). It sits 51 px down (not at the very top) so the front-camera island on phones does not cover the face (user, 12 Dec 2026). It covers the top centre of the game HUD, which is fine.
  3. Full-screen camera scenes (outro) get no overlay.
  4. **In an editor (FilmCraft), keep camera and gameplay on separate video tracks** so each can be adjusted: gameplay on V1 (section files cropped to 608x1080), the camera on V2 (its own section files, the camera crop only, at Motion position [304,145] with the padded camera file, i.e. 37 px lower than the old [304,108], clear of the phone camera island), plus a soft drop shadow under the camera. **The shadow needs room:** FilmCraft clips it to the clip's own frame, so make the camera files ProRes 4444 with a transparent border (`format=yuva444p10le,pad=iw+60:ih+60:30:30:color=black@0`, `-c:v prores_ks -profile:v 4`), then Drop Shadow at distance 12, softness 18, opacity 90 (the defaults of 5/0/50 are invisible). Only bake the two together for a finished FFmpeg render.
- **Stacked (facecam above, gameplay below)**, only if asked:
  1. Find the camera box as above (inside the frame, no name tag): `CW:CH:CX:CY`.
  2. Camera on top: `crop=CW:CH:CX:CY,scale=608:-2`.
  3. Gameplay below, filling the rest (1080 − camera height H): `crop=W:1080:(1920-W)/2:0,scale=608:H` where W = 608 × 1080 / H.
  4. `vstack` the two. Render a preview frame and show the user before cutting.

  Use this when the host is a small facecam over full-screen gameplay, where the plain centre crop would cut them off.
- **Blur-fill:** a 1200x1080 crop scaled to 1080x972 at y=474, over `scale=-2:1920,crop=1080:1920,boxblur=30:3,eq=brightness=-0.10`.
- **Tight upscaled:** `crop=608:1080:X:0,scale=1080:1920`.
