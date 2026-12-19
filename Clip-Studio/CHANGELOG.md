# Changelog

## 1.1.0
- **Community-guidelines check:**
  - `post_text.py` now warns about words in titles, captions and hashtags that YouTube and TikTok tend to flag: kill/died, weapons, drugs, self-harm and unmasked swears. Each warning comes with a safer idea.
  - Clip titles are pitched safe from the start, e.g. "I Tried To Save The Furry" instead of "I Killed The Furry".
  - Covers thumbnails and the clip itself as well.
- **Post sheet:** every export now comes with a `<Clip-Title>.md`. It holds what happens, the title, captions and hashtags per platform, and a guidelines check, ready for whoever uploads.
- **Camera overlay moved 37 px lower** so the phone's front-camera cut-out doesn't cover the face. Captions follow it: margin 0.229, FilmCraft baseline y 309.
- **filmcraft:**
  - After any change, the edit is saved for your review before it is exported again.
  - New: creative moves (rewind, slow-mo, zoom with keyframes).

## 1.0.0
- First release of **Clip Studio** (previously published as Stream Clipper).
- **stream-clip:** clips YouTube and Twitch videos: indexes from captions or speech-to-text, pitches 3 clips, finds exact cuts, crops 9:16 following the host, camera-overlay layout for gaming streams, stitches and adds fades.
- **filmcraft:** builds rough edits in the live FilmCraft editor (gameplay, camera and captions on separate tracks) and learns your style from your changes.
- **captions:** Shorts/TikTok-style captions: ALL CAPS, the spoken word in yellow, under the facecam. Only the streamer's own speech.
- **censor-swearing:** beeps swear words on their own adjustable audio track, covering the whole word.
- **social-post:** uploads a finished clip to YouTube Shorts and TikTok as drafts, and to Instagram Reels on your word, with the title, description and your hashtags.
- **Accurate word timing:** whisper.cpp is installed by default and used for captions, beeps and cut points.
- One-line installers for Windows and Mac.
- **New licence:** install-and-use only. No redistribution, relisting, indexing or AI training. See LICENSE.
