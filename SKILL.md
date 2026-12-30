---
name: anime-reel-studio
description: Turn an everyday story into a 20-45 second vertical anime reel (9:16) with a Japanese storyteller, Japanese subtitles plus a second language (Hebrew, English, any), music and sound. Opens a visual studio page where the member picks a story and characters (12 ready-made ones, or their own from photos), watches the storyboard with real voices, edits the words and approves every picture; then Kling 4.5 animates it through fal, Higgsfield or a Kling account. Includes onboarding and a demo that needs no keys. Use whenever someone wants an anime or manga reel, "my life as an anime", an anime storyboard, a funny couple, family, office or pet story in anime style, or says "anime studio", or gives a situation or photos to turn into one.
---

# Anime reel studio

One small everyday problem, told as the final battle of an anime. You lead; the member picks, edits and approves on a page.
`S` = `python "<this folder>/scripts/studio.py"` with its full path. On Windows set `PYTHONIOENCODING=utf-8`. Quote every path.
Talk in the member's language. Keep the technical side to yourself: they see choices, pictures and prices, not JSON.

**Two rules above all:**
1. **Say the price before every paid step and wait for a yes.** `clips` prints the price and sends nothing without `--go`.
2. **Real people only with their consent**, never public figures. Children are dressed, safe, in ordinary scenes. Photos stay on the member's computer, except that they are sent to OpenAI to draw the character: say so once, before the first photo.

## First time: the onboarding
When there is no project yet, or the member asks how this works:
1. Run `S start` (free): what is ready, what is missing.
2. In 3-4 sentences: what they get, that story, cast and script cost nothing, and what a whole reel costs (table below).
3. Offer two doors with AskUserQuestion: **see the demo** or **start my own reel**.
   - Demo: `S demo --lang he` (or `en`) in the background. It opens a finished sample, "The last slice", with invented characters. No keys. Its video is `examples/the-last-slice.mp4`: open it for them.
   - Own reel: go to step 1 below.
4. Missing keys: help with **one at a time, only when its step comes**. Set them as environment variables on their computer; never ask for a key in the chat. Which key does what: `references/setup.md`.

| Step | Needs | About (December 2026) |
|---|---|---|
| Story, cast page, script | nothing | free |
| Own character sheet | OPENAI_API_KEY | $0.25 each; ready-made ones are free |
| Storyboard, 8 pictures | OPENAI_API_KEY | $2 (`--quality medium`: about $0.50) |
| Voices, music, sounds | ELEVEN_API_KEY (music needs a paid plan) | part of the ElevenLabs plan |
| Video, about 36 s of clips | fal, Higgsfield or Kling | fal: $2.40 as a 480p draft, $8.90 in 1080p. Higgsfield: about 90 credits. Kling: about 540 credits |
| Two blind viewers | GEMINI_API_KEY, optional | $0.25 |

Prices change: `S clips` gives the current estimate for this reel, and the member's own account has the last word.

## 1. The page: story and cast
`S init "<folder>"` once, then **`S page "<folder>"` in the background**. It opens the studio in the browser and ends by itself when the member presses "Send to Claude"; then read its output.
Then `S apply "<folder>"`: ready-made characters, names, subtitle language and engine are taken over. It prints what is left for you.
- No browser here, or they want it on their phone: make it a claude.ai artifact, see `references/artifact.md`.
- They prefer to chat: ask the same things with AskUserQuestion and use `S library` and `S pick "<folder>" mochi`.

**Own characters:** put 2-3 photos in `cast/photos/`, add the person to `cast/cast.json` (`references/setup.md` has the shape), then `S sheet "<folder>" <id> everyday "<every garment>"`. Look at it full size: one person, recognisable, right clothes. **The member approves each sheet** before any storyboard.

## 2. The story: ask, then offer three endings
Read `references/story.md` first; it decides whether the reel is any good. Ask only what the page left open. You need: what happens, why it matters to them, what is typical of exactly these people.
Offer **three premises**, three lines each: who tells it, how it grows, **the last shot**. They pick, mix or reject. A punch they only half like is a reason to go on looking, not to go on working.

## 3. The script
`S new "<folder>/reels/01-name" "Title"`, then fill `episode.json`. `examples/demo/reels/01-the-last-slice/episode.json` is a complete one that works: copy its shape.
Every shot: `id`, `s` seconds, `cast` (who is in the picture), `act` (the picture), `motion` (what moves, the camera, the sound), and when there are words `who`, `ja`, `sub`. `cue` names a piece of music from `cues`; neighbours with the same cue share it, no cue means silence. Optional: `fx` (one sound), `card` (a text such as "three days later"), `wait` (seconds before the line), `tag` (how this line is said).
- 7-10 shots of 2.5-4 s, the last 5-7 s. A shot grows by itself if its line needs more room.
- Japanese: short, natural, in the storyteller's own way of talking. The second language is what people read: spoken, short, no full stops, a break at a natural place with `\n`.
Show it as a table (shot, seconds, picture, subtitle). **First and last shot first**, then the rest. Wait for the OK.

## 4. The storyboard
`S board`, `S say` and `S music` on the reel can run side by side. Then `S still` makes `animatic.mp4`: the pictures with the real voices, music and subtitles.
- Read what `say` heard. `<- CHECK THIS LINE` usually means doubled or misread words: reword it a little, then `S say "<reel>" 02`.
- **Look at every picture yourself** before the member does: hands and arms, faces, clothes, the same person twice, text that sneaked in. Redraw with a clearer `act`: `S board "<reel>" 03,07`.
- With a Gemini key: `S view "<reel>" animatic.mp4`. Two viewers who know nothing score it. If either has to guess the punch, or ending clarity is under 7, fix the story now; here it costs almost nothing.

Then **`S page "<reel>"` in the background** again. The member plays the storyboard, changes subtitles, reorders, approves, or asks for a redraw with a note. Read the output, `S apply "<reel>"`, do what it lists, and open the page again until every shot is approved.

**Voice check.** `S say` hears every line back with the shared Sparta voice check (Japanese is compared letter by letter, since kanji and kana differ) and records a failing line again on its own. It is the same check in every Sparta skill that speaks (`scripts/voicecheck/`, details in `VOICE-CHECK.md` there; it runs the `ai-voice-audio` copy when that one is newer). It listens back (ElevenLabs Scribe v3, or Gemini with only `GEMINI_API_KEY`), shows a table `line | wrote | heard | problem | fix`, retakes only the failing lines (2 rounds at most), and saves the spelling that fixed a word to `~/.voice-check/pronunciation.json`, so it comes out right next time. Rows marked (listen) pass but need one listen (two readings, stress). Add a spelling by hand with `vc.mjs say "word=spelling"`; keep a flagged take the user listened to with `vc.mjs accept --audio <file>`. Cost: under $0.01 for a 45 s film. `S clips --go` and the talking method's `render` refuse voices that did not pass (`--skip-voice-check` only if the member listened and keeps them).

## 5. The video
The approved pictures are the first frames, so nothing changes its look. Choose the engine with the member (`references/video-engines.md`), all of them Kling 4.5:
- **fal** (default): `S clips "<reel>" --draft` prints the draft price. After the yes, again with `--go`. Then `S cut`, watch it together, and `S clips "<reel>" --go` turns the same drafts into 1080p with the same movement.
- **Kling account:** `S clips "<reel>" --engine kling`, then with `--go`.
- **Higgsfield:** `S clips "<reel>" --engine higgsfield` writes the plan for its connector.

Run it in the background. It never pays twice for an unchanged shot, and a command that stopped halfway can simply be run again. One bad clip: improve its `motion`, then `S clips "<reel>" 05 --go`. The same prompt again: add `--again`.

## 6. Finish and check
`S cut "<reel>"` makes `out.mp4` (1080x1920). `S check "<reel>"` gives the transcript, loudness and picture sheets: look at `chk_all.jpg` and `chk_subs.jpg` full size. `S view "<reel>"` once more.
Fixes that cost nothing are in `references/fixes.md`. Then show it and be honest: say what you checked, and that voices and humour need their ears.
Before they post: everybody shown agrees, and a visible brand is mentioned once.

## The other method: characters who really talk
For a scene that lives on dialogue with lip-sync, Happy Wan makes up to 45 s in one take, much cheaper (about $2.25 list price in 480p) but with less control per picture. `S new ... --talking`, then `references/happy-wan.md`. Suggest it only when the story needs people talking to each other.

## More
- `references/story.md`: finding the story and the punch, tested
- `references/setup.md`: keys, `cast.json`, voices
- `references/video-engines.md`: fal, Kling, Higgsfield, and writing `motion`
- `references/artifact.md`: the page as a claude.ai artifact
- `references/fixes.md`: repairs without paying again
- `references/style-guide.md`: the look, camera and sound
