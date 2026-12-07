---
name: censor-swearing
description: Beep (or mute) swear words in a video or audio clip, word by word, keeping the video untouched. Use when the user asks to censor, bleep, beep or mute swearing or profanity in a clip, Short, Reel or TikTok, or wants a "clean" / family-friendly version.
---

# Censor swearing

Finds every swear word with word-level speech-to-text, then beeps just that word (a 1 kHz tone) or mutes it. The picture is copied as-is, so it is quick.

## Run it on the finished clip
```
python "${CLAUDE_SKILL_DIR}/scripts/censor.py" clip.mp4 clip_censored.mp4
```
(Mac: `python3`.) Options:
- `--mode mute` for silence instead of a beep. **Beep is the default.**
- `--add word,word` / `--skip word,word` for this run only. `word*` also catches longer forms.
- `--dry-run` lists what it would censor and writes nothing.
- `--words file.srt` reuses the word timings from an earlier run. Each run also writes `<out>.words.srt`. Use it when re-rendering the same edit in another layout: same timeline, same words.

It prints every censored word with its time. Show the user that list.

## The word list
`scripts/words.txt`: one word per line, `#` for comments. It covers the common strong English words and a few Afrikaans ones. Mild words (damn, hell, crap, ass) are **not** censored unless the user asks: add them with `--add`, or permanently in words.txt.

## How it times words
- Word times come from the stream-clip skill's `wordtimes.py`: whisper.cpp (`whisper-cli`, always installed by `check_setup.py --install`) with DTW timestamps, over 10 s windows. These land on the real word; FFmpeg's whisper filter was up to 2 s early and is only the fallback. The model is the one the stream-clip skill downloads.
- Whisper often stretches a word over the silence around it, and sometimes gives a word zero length. The script keeps only the loud part (from a 10 ms loudness scan), caps the length to what the word could take to say, then starts 0.2 s early and holds 0.2 s past the word (`--pad`, `--hold`). The word time marks the vowel, but the "sh" or "f" hiss starts up to 0.3 s before it, and the user could hear "Sh…" and "Fff…" before tighter beeps. To place a beep by hand, look back from the word time for 3.5 kHz+ hiss (`highpass=f=3500` loudness vs a 500 Hz band) and start the beep there.
- Game and NPC voices are caught too, if they swear clearly.

## Checks
- **It verifies itself:** after writing, it transcribes the censored file again and prints any swear word still audible. Whisper's word times can be off by up to about a second after a long noisy or quiet stretch (seen: a beep landed on "Oh" before "shit"). To re-time a miss: `python wordtimes.py clip.mp4 out.srt --start <t-2> --dur 4` and add the start to the times. Then test-mute the candidate window and transcribe again: the word should be gone.
- Speech-to-text can mishear. If the user hears a word that was missed, add it with `--add` (or tell them the time from `<out>.words.srt`).
- Censor the **final** render (after joins and fades).
- **In an editor project (FilmCraft), make the censoring editable:** a beep file (`sine=frequency=1000:duration=2`, volume 0.25, saved as **.m4a**, since FilmCraft misreads WAV) on **A2**, one clip per word, trimmed to the word. Underneath, razor A1 at each beep's start and end (`timeline.razor {time, track:"A1"}`, which leaves the video uncut), set those pieces to -96 dB (`clip.audioGain`), and name them "SWEAR muted" / "BEEP". The user can then slide or resize both.
- Editor timelines with centred transitions (sections back to back) are longer than an FFmpeg crossfade render, so map each beep by section: FC time = section start on the FC timeline + (time - section start in the render).
