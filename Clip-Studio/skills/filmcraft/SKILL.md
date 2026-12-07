---
name: filmcraft
description: Build rough edits in the live FilmCraft video editor (bridge mode), save them for the user to review, and learn the user's editing style by comparing their changes with the baseline. Use when a clip should be built in FilmCraft, when the user says they edited a FilmCraft project ("check my changes"), or when FilmCraft needs to be started or connected.
---

# FilmCraft rough edits

FilmCraft is a desktop video editor with a command line and an MCP server. These steps work on Mac and Windows. The helper is `"${CLAUDE_SKILL_DIR}/scripts/filmcraft.py"` (written `FC` below). It uses only Python's standard library; run it with `python` on Windows and `python3` on Mac (written `py` below).
- The Windows install folder is `C:\Program Files\ArtCraft\FilmCraft`.
- The Mac location is assumed to be `/Applications/FilmCraft.app/Contents/MacOS` but hasn't been checked on a real Mac. If the script says FilmCraft isn't found, look for `filmcraft-cli` and set `FILMCRAFT_HOME` to its folder.

## Connecting (once per computer, when the user wants FilmCraft)
`py FC setup` creates the private control token, readable only by this user. It then registers the `filmcraft` (headless) and `filmcraft-bridge` (live app) servers with Claude for every project. Tell the user to restart Claude afterwards.
- Run `setup` again after a plugin update if the bridge stops working: it refreshes its own stable copy.
- To connect just one folder instead, use `py FC write-mcp <folder>`.

**Token rule:** never print, paste or log the token, and never put it on a command line or in a project file. The helper passes it through the environment only. To check it, report its length and that it exists, never its value.

## Each session
- **Starting the live app:** FilmCraft must be closed first. Ask the user to save and close it, then run `py FC start`. Never kill the app.
- **Driving it:**
  - With the `mcp__filmcraft-bridge__*` tools loaded, use those.
  - Otherwise use `py FC cli <args>`, e.g. `cli inspect` or `cli run steps.jsonl --keep-going`.
  - Put multi-step commands in a `.jsonl` file (one JSON command per line) and use `run`: it avoids shell quoting problems.
  - The `mcp__filmcraft__*` tools are headless: they don't touch the live app.
- **Time:** 254016000000 ticks per second. Commands also accept `seconds`, `frame` or `timecode`.

## Recipe: a 9:16 rough edit
1. `file.import` each source section from the clip's `media/` folder.
2. `file.newSequence {width:608,height:1080,fps:<source fps: 30, or 60 for most Twitch>}`, named "<Clip Title> (rough)".
3. `timeline.place {item,track:"V1",audioTrack:"A1",seconds,insert:false,sourceIn:{seconds},duration:{seconds}}` for each section. Clips round to whole frames.
4. Crop to follow the host: `effects.setParam {clip,effect:"motion",param:"position",value:[304-(cropCentreX-960),540]}`.
5. Joins: `sequence.applyVideoTransition {clip,effect:"cross_dissolve",frames:8,edge:"out",align:"center"}` plus a `constant_power` audio transition.
6. Fades:
   - Audio fade-in: an audio transition on the first clip, `edge:"in"`, `align:"start"`, 15 frames.
   - **End fade: `dip_to_black`.** A cross_dissolve at the end fades to transparent, which shows white.
   - Clean audio ending: `timeline.trim {clip:<audio>,edge:"out",deltaFrames:-N,linked:false}` plus a 2-frame audio transition.
7. Check frames: `playhead.set`, then `file.exportFrame`. exportFrame uses the playhead and ignores `time`. The CLI `render` only works headless.
8. **Save** with `file.saveAs` to `videos/<date>_<Clip-Title>/<Clip-Title>.fcproj`. Before saving, copy the media into the clip's `media/` and `media.relink`, so the project never points at a scratch folder. Media paths are stored relative to the project, so the folder is portable.
9. **Don't export unless the user asks.** When asked: `file.exportMedia` with H.264 CRF 18, AAC, the sequence size and fps, `wait:true`, into the clip folder as `<Clip-Title>_9x16_608x1080.mp4` (stream-clip skill, section 6).
10. Moving and resizing clips: `timeline.move {moves:[{clip, track, time:{frame}}], insert:false, linked:false}` and `timeline.trim {clip, edge:"out", mode:"regular", deltaFrames, linked:false}`. A razor on an existing edit does nothing. `sequence_inspect` output is large: save it and parse it with a script.

## Learning the user's style
1. Right after building the rough edit, save `inspect sequence` to the scratch folder as `rough_baseline_sequence.json`. If the scratch folder was cleared, take it again from the saved project **before** the user edits.
2. When the user says they've edited it: inspect the sequence again. Compare clips, start times, durations, `sourceIn`, effects and transitions with the baseline. For a visual check, take a screenshot of the Timeline panel.
3. Tell the user what changed in plain words. Record the pattern (e.g. "prefers hard cuts over dissolves", "trims 0.5s tighter at the start") in `videos/learned-notes.md`, and apply it next time.
