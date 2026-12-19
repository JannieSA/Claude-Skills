---
name: social-post
description: Upload a finished clip to YouTube Shorts, TikTok and Instagram Reels from the user's own browser, with the title, description and hashtags filled in. YouTube and TikTok go in as drafts for the user to publish; Instagram has no web drafts, so it only posts on the user's word. Use when the user asks to post, upload, share or schedule a clip to Shorts, TikTok, Reels or "social media", or to write a clip's title, caption or hashtags.
---

# Post a clip to YouTube Shorts, TikTok and Instagram

Part of the Clip Studio set: the last step after stream-clip / filmcraft / censor-swearing / captions. Run scripts with `python` on Windows, `python3` on Mac.

## The rules (never bend these)
- **Drafts by default.** YouTube: upload, fill in the details, close the dialog: it stays a **Draft** in YouTube Studio. TikTok: **Save draft** (if the upload page has no such button, stop and ask). Only publish when the user says so in chat, for that clip and that platform.
- **Instagram has no drafts on the web.** Fill everything in, then stop before **Share** and ask: "Ready to share on Instagram: <caption>. Post it?" Share only on a clear yes.
- **The user signs in themselves.** Never type a password or a code. If a sign-in page appears, ask the user to sign in in that tab and say when done.
- **Browser:** the Claude app's built-in browser (its sign-ins persist between sessions), or Claude in Chrome if the user has it. First time: open one tab per platform on its sign-in page and let the user sign in to all three, then work tab by tab. Never ask for cookies or session tokens.
- Show the user the title, description and hashtags **before** the first upload of a clip. Change them on their word.

## 1. The words
1. Hashtags come from the user's settings file `videos/social-settings.json` in the working folder (not this skill folder, which updates replace):
   ```json
   {"signature_tags": ["#theirtag", "#theirothertag"], "default_tags": ["#gamerfails", "#funnymoments"]}
   ```
   If it's missing, ask the user for their own always-on hashtags once and save them there.
2. `python "${CLAUDE_SKILL_DIR}/scripts/post_text.py" --title "<clip title + 1 emoji>" --game <game tag, e.g. gtavi> --hook "<one punchy line>" --json <scratch>/post.json`
   - Order: **the game's tag first**, then the default tags, any `--tags` extras, and **the signature tags last**. YouTube shows the first three hashtags above the title, so the topical ones lead.
   - **The YouTube Shorts title also carries the first three topical tags** (game + defaults), e.g. `Lucia Got Launched 🚗💨 #gtavi #gamerfails #funnymoments`. The script adds them; YouTube wants them in the title as well as the description. The bare title (under 60 characters) is still what TikTok and Instagram use.
   - Keep it to about 5 hashtags. More looks spammy and Instagram caps the number per post.
3. Title = the clip's pitched title, Title Case, one emoji at most, under 60 characters so it isn't cut off on phones. The hook = one line in the streamer's voice: what happens, not a spoiler of the punchline.
4. **Stay inside community guidelines.** YouTube and TikTok read titles, captions, hashtags and thumbnails automatically. Violent or graphic words there get a clip flagged, age-limited or shown to fewer people, **even when it's obviously a game**. Real example: "I Killed The Furry" was flagged; renamed "I Tried To Save The Furry", it was fine.
   - **Keep out of the title, hook, caption and hashtags:**
     - kill/killed, murder, dead/die/died, death, shoot/shot, gun, blood, stab, bomb, terror, hostage, kidnap, massacre;
     - drugs;
     - suicide or self-harm (never, not even as a joke);
     - unmasked swears;
     - slurs, and jokes aimed at a real group of people.
   - **Tell the setup, not the violent outcome:** "I Tried To Save The Furry", "The Getaway Didn't Go To Plan", "Lucia Got Launched". The irony makes a better hook anyway.
   - `post_text.py` prints a **WARNING** line for risky words, with a safer idea. Never ignore one: rewrite, or show the user and let them decide.
   - **Thumbnails and the first frames** count too: no gore, weapon close-ups or a body as the cover frame. Pick a funny or action moment.
   - **The clip itself:** swears stay beeped and masked in captions. Real-world violence, real people's names and viewers' usernames stay out.
   - On YouTube, mark the "altered or synthetic content" box No for game footage (it isn't); "made for kids" is No.

## 2. The file
- The finished export: `videos/<date>_<Clip-Title>/<Clip-Title>_9x16_608x1080.mp4` (H.264, AAC, 9:16, under 90 s).
- **The user picks the file.** The built-in browser can't attach files, and Claude in Chrome's `file_upload` stops at 10 MB (a 60 s clip is ~75 MB). Put the full path on the clipboard (`Set-Clipboard -Value '<path>'` on Windows, `pbcopy` on Mac) **right before** asking: pages can overwrite the clipboard when clicked. Then: "Click <button>, press Ctrl+V and Enter in the file box." Never squeeze the clip below good quality to get around this.
- TikTok labels a 608x1080 upload "540P" (it goes by width). It plays fine; scale to 1080x1920 for TikTok only if the user asks.

## 3. YouTube Shorts (drafts)
1. Open `https://studio.youtube.com`. Check the channel avatar is the user's channel (ask if they have more than one).
2. **Create → Upload videos**, give it the file. A vertical video under 3 minutes becomes a Short by itself; no #shorts tag needed.
3. Details: **Title** (click, Ctrl+A, type), **Description**. **The channel's upload defaults pre-fill the description** (a gear list, credits, other hashtags). Clear it all (click, Ctrl+A, Delete) before typing, or the default's hashtags come first and get shown above the title. Tell the user once that they can change the defaults in Studio → Settings → Upload defaults. Audience: **"No, it's not made for kids"** (often already set by the channel default). Altered content: **No**, unless it is.
4. **Never press Escape** in the upload dialog: it saves and closes it. Closing (X / "Save and close") leaves the video as a **Draft**, which is what we want. Don't press Publish or Save on the Visibility page.
5. Check or fix it on `studio.youtube.com/video/<id>/edit` (the id is in the Short's link): the page says "This video is in a draft state". **Save** there only saves the details; it stays a draft.
6. Check: Content → Shorts/Videos list shows the clip as Draft with the right title.

## 4. TikTok (drafts)
1. Open `https://www.tiktok.com/tiktokstudio/upload`.
2. Give it the file; wait for the upload to finish.
3. Dismiss the "New editing features" tip (Got it). The **Description** box is a contenteditable (find it with `document.querySelector('[contenteditable="true"]')`, scroll it into view, click it). Ctrl+A, Delete to clear the file name, type the caption, Return Return, then each `#tag ` **with a trailing space, one at a time** so the suggestion list never swaps a tag. Read the text back with JavaScript.
4. Cover: leave the default unless the user picked one. Who can watch: leave as is. Leave AI-generated content off.
5. Wait for "Uploaded (xx MB)", then press **Save draft** (not Post). It opens TikTok Studio → Content → Drafts. TikTok: drafts are only visible to you, open on any computer, max 30, **deleted after 60 days**. Tell the user that.
6. Check: the Drafts tab lists it with the full caption.

## 5. Instagram Reels (posts on the user's word only)
1. Open `https://www.instagram.com`. Hover the left sidebar to show labels, then **Create new → Post**, and the user picks the file (**Select from computer**).
2. Crop: open the crop menu (bottom left), **Original** (same as 9:16 for our clips). **Next**. Edit step (cover, trim, sound): leave, **Next**.
3. "New reel": click **Add a caption...**, type the caption, **Shift+Return** twice for the blank line, then the hashtags. Check that **Add AI label** and **Schedule content** are off (read the switches' `checked`).
   - Instagram web **can schedule** (Schedule content). It's the nearest thing to a draft: offer it if the user wants it out later without posting now.
4. **Stop. Ask the user** with the exact caption. On a clear yes, read the caption back once more, press **Share**, and wait: the dialog shows "Sharing" for about a minute for a 75 MB clip, then "Your reel has been shared" (poll the dialog text; click **Done**). Check it on `instagram.com/<account>/reels/`. Without a yes, close the dialog (Discard) and say so.

## 6. Afterwards
- Tell the user where each one is (YouTube Studio → Content, Drafts; TikTok Studio → Drafts; Instagram posted or not) and what's left for them (press Publish / Post).
- Record in `videos/learned-notes.md` under the clip: platforms, draft or posted, date, the final title and hashtags, and anything the upload pages did differently from this skill (update the skill's notes there, not here).
