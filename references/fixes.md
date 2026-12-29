# Repairs without paying again

## Narrated method: change `episode.json`, then `S cut "<reel>"`
| Problem | Change |
|---|---|
| Subtitle covers a face or the joke | `"finish":{"sub_y":{"05":1180}}` (default 1500, smaller is higher) |
| The line comes too early or late | `"wait": 1.2` on the shot |
| A shot feels long or short | `"s"` on the shot (never shorter than its line) |
| The clip starts slowly | `"in": 0.8`, or `"speed": 1.2`. If the clip is too short for that, its last frame is held |
| Music too loud or soft | `"finish":{"music":{"trial":0.3}}` (default 0.45) |
| The clip's own sound is wrong | `"sound": 0` on the shot (default 0.45) |
| A line too quiet | `"vol": 1.3` on the shot |
| A sound is missing | `"fx":{"prompt":"plastic toy falling on wood","at":0.4,"vol":0.8}`, then `S music "<reel>"` |
| Another piece of music | change the text in `cues`, then `S music "<reel>" trial` |
| A time jump or a new person | `"card":{"ja":"三日後","sub":"Three days later","s":2}` |
| A wrong word in a line | new `ja`, then `S say "<reel>" 04` |
| Storyteller's own recording | `"file":"my/line4.wav"` on the shot, then `S say "<reel>" 04` |

Cents, not dollars: one new picture (`S board "<reel>" 04`; the old one is kept as `04_before.png`). A new picture needs its clip again.

## Talking method (Happy Wan): change `"finish"`, then `S finish "<reel>"`
| Problem | Fix |
|---|---|
| Subtitle over a mouth or the product | `"sub_y": {"11": 1640}` (default 1440; 1120 when the mouth is low) |
| Subtitle comes too early or late | `"times": {"7": [19.4, 22.6]}` |
| A line is too quiet next to the others | `"line_gain": {"3": 6}` in dB. Measure first: the voice of the take varies line to line |
| Wrong word, and the mouth isn't seen (narrator, back of the head, an object speaking) | `"dub": [{"line": 2, "mute": [4.3, 7.45], "at": 4.72}]` lays the clean recording over it. `"file"` for another recording, `"vol"` for its volume |
| Wrong word with the mouth in view | try a dub, but check the lips: a short recording over a long scream breaks the sync. **Transcribe the take's own voice first**: often it already says the right words, and `line_gain` is the better fix |
| A sound is missing (a phone buzz, a baby crying) | `"sfx": [{"file": "sfx/cry.mp3", "at": 38.6, "vol": 0.32}]` (ElevenLabs sound effects make them) |
| A time jump | `"cards": [{"from": 40, "to": 45, "ja": "四時間後", "sub": "Four hours later"}]` |
| A bad second (extra hand, someone appears twice) | cover it with a finished 1080x1920 clip: `"over": [{"file": "fix/hold.mp4", "at": 6.66, "to": 7.66}]`. Often the shot before, held in slow motion (`setpts=3*PTS` + `minterpolate`), is enough |
| A phone screen that matters | compose it: a picture of the phone with a flat green screen, key it, put real content inside, lay it over with `"over"`. Text stays sharp |
| Whole mix louder or softer | `"gain": 1.5` in dB. Music levels: `"battle"`, `"divine"`, `"take_bg"` |
| Logo | `"logo": "brand/logo.png"` in `cast.json` (a path inside the project). Top right |

## One bad scene
Don't render everything again.
1. Fix its picture (GPT Image with the old one as `--ref`, naming the fault).
2. Make a new folder with an `episode.json` holding only the shots from the hard cut onwards (the same sheets and scene pictures keep faces and light the same). Cut its voices from `voice.wav` or record them again, `build`, `render`.
3. `S splice <reel> <frame of the cut> <new take.mp4> <new folder>`, then `finish` there.

## Longer than 45 s
Split at a hard cut into two folders with their own `episode.json`, render each, join the takes with ffmpeg (both 480x854, 24 fps, same audio format), then `sound` and `finish` on the joined take.

## After any change of the ending
Run `S view "<reel>"` again. An "improvement" once dropped the ending score from 6 to 5.
