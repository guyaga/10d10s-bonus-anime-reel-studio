# The talking method: Happy Wan

One take of up to 45 s with lip-sync. Order: `S new "<reel>" "Title" --talking`, fill `episode.json` (`examples/talking-example.json` is a complete one), draw the places and the last scene with `S img fig/NAME.png "<prompt>" --ref <sheet>` (1152x2048), then `S board`, `S say`, `S build`, the price and the member's yes, `S render` and `S music`, `S sound`, `S finish`, `S check`, `S view`.
The shape that works: vow, battle, **silence** (`"mark":"silence"`), **goddess** (`"mark":"divine"`), fall, and a last shot that turns it around. 10-13 shots of 2.5-4 s, the last one 6-8 s. One speaker per shot, at most about 12 Japanese characters. Fix every `TIGHT` warning from `build`, and read `prompt.txt` as the director before paying.

## The prompt and the pictures

`S build` writes the prompt in this shape. Know it, so you can read `prompt.txt` as a director and fix the `act` lines in `episode.json`.

```
TONE: style, genre. Japanese voices, real sound effects, no music. Only the person speaking moves their lips.
CAST: one sentence per person: look and every garment.
Anime editing: each time range is its own shot, joined by clean hard cuts.
0-4s: place, light, framing, who is left and right. Action. The narrator says, "line."
4-7.4s: Hard cut to ...
...
REFERENCES: Image 1 is Dan, shown full body, face and side profile. ... Audio 1 is the recorded performance of all the lines, in this order: keep its voices, its words and its timing.
EXCLUDE: only failures you have seen, or that would ruin the joke.
```

## Why it works
- **Time ranges** control the seconds. Changes land within about half a second.
- **One line per shot, speaker named, line in quotes**, even though the recording is attached.
- **The voice track is recorded first** (ElevenLabs, Japanese) and placed on the beats: the lips follow it.
- Describe a place once, where it first appears. Name every picture by its position.
- Say what stays shut, hidden or still: "The box appears only from 11 seconds on." "The front of the card is never seen."
- Leave 0.5 s between the last word and any action that uses the mouth.
- Say "whole head stays in the picture" before anyone jumps or floats.

## Strong and weak
**Strong:** 45 s in one generation · the same faces and clothes across places · lip-sync from the voice track, shouted or whispered · stunts · comedy played straight · hard cuts between anime shots.
**Weak:** two people speaking at once (it queues them) · "no music" is often ignored (the split in `sound` removes it) · isolated one-word lines can slur · a strict profile or true overhead · extra hands when a hand rests under a chin or on a table.

## Pictures
- **One sheet per character** (full body, face, profile, plain background, one outfit). A second outfit is a second sheet.
- **Places empty**, at the right time of day. The model copies sizes from the place picture: a stall drawn with giant soaps gave giant soaps.
- **The last scene with everybody in place.** Write where each hand is. A hand under the chin plus a hand holding a card gave a woman three hands.
- **Count arms in every scene picture before rendering.** "Everybody has exactly two arms" in the prompt is not enough: the video copies a third forearm from the picture.
- **Real products:** redraw the shop photo as an anime prop with the same design; say its size in centimetres; make a close-up for a hero object.
- Two people in identical clothes can swap. Name hair and side again when they come back.
- Animals and invented characters are drawn as hard cel anime, like the people. Real photos as scene references pull toward realistic fur.

## Several versions of one person
Four copies of the hero worked: one line-up sheet of the versions, one picture with everybody in place, added under `"extra"` in `episode.json` with a `voice`. One close-up each; few group shots.

## Plant the twist
If something was "there all along", the first shot must allow it: hands that are supposed to hold the keys can't be shown empty.

## Price and time (December 2026)
fal list price per second: 480p $0.05, 720p $0.10, 1080p $0.20. fal runs a 50% offer at the time of writing. A 45 s take takes 8-18 minutes. A higher resolution is a **new take**, not a sharper copy of the draft: approve at 480p, and `finish` delivers it at 1080x1920.


## On Higgsfield instead of fal

Higgsfield offers the same model as `happy_wan` (December 2026: 2-45 s, 480p/720p/1080p, up to 50 reference images and audio references, 9:16). Use it when the member has Higgsfield credits and no fal key. It runs through the Higgsfield connector in Claude, not through `studio.py`.

1. `S build <reel>` as usual. You need `prompt.txt`, `voice.wav` and the image list in `job.json`.
2. Upload every image in `job.json` (in the same order) and `voice.wav` to Higgsfield: `media_upload`, then a PUT of the file, then `media_confirm`. Keep the ids in order.
3. Price it with `estimate_video_cost` and tell the member before going on.
4. `generate_video` with `model: "happy_wan"` and params:
   - `prompt`: the full text of `prompt.txt`
   - `duration`: the reel length in whole seconds (as in `job.json`)
   - `resolution`: `"480p"` for the draft
   - `aspect_ratio`: `"9:16"`
   - `generate_audio`: true
   - `medias`: each image as `{"role": "image_references", "value": <id>}` **in the order of job.json** (the prompt says "Image 1 is ..."), and the voice as `{"role": "audio_references", "value": <id>}`.
5. Wait for it (`jobs_wait`), download the video and save it as `take.mp4` in the reel folder.
6. Go on with `S music`, `S sound`, `S finish`, `S check`, `S view`.

Without `FAL_KEY`, `S sound` separates the voices with ElevenLabs instead and drops the take's own background sounds; the music carries the reel. Add important sounds back with `"sfx"`.
