# Setup

## Keys
| Variable | For | Where |
|---|---|---|
| `OPENAI_API_KEY` | character sheets and the storyboard (GPT Image) | platform.openai.com |
| `ELEVEN_API_KEY` | Japanese voices, music, sounds, the transcript | elevenlabs.io (music needs a paid plan) |
| `FAL_KEY` | video on fal | fal.ai/dashboard/keys |
| Kling CLI | video on a Kling account, instead of fal | `references/video-engines.md` |
| Higgsfield connector | video with Higgsfield credits, instead of fal | claude.ai settings, connectors |
| `GEMINI_API_KEY` | the two blind viewers, optional | aistudio.google.com |

One video route is enough. Also needed: Python 3.10+ and `ffmpeg` on the PATH (Windows `winget install Gyan.FFmpeg`, Mac `brew install ffmpeg`). `pip install pillow` makes the page lighter.
Windows: `setx NAME "value"` in the member's own terminal, then restart Claude Code. Mac: `export NAME="value"` in `~/.zshrc`. The member types the key themselves; it never goes into the chat, a file in the project or a git repo.

## The project
```
my-anime/cast/cast.json   characters, "sub_lang", "engine", "logo"
my-anime/cast/photos/     private: real photos
my-anime/cast/sheets/     one picture per character and outfit
my-anime/reels/01-name/   one reel
```
## A character in cast.json
```json
"dana": {"name":"Dana","kind":"person","look":"a woman of about 40, short red hair, green glasses","photos":["dana1.jpg","dana2.jpg"],"voice":"EXAVITQu4vr4xnSDxMaL","outfits":{"everyday":"a yellow raincoat, blue jeans"}}
```
`kind`: person, child, animal, or voice (an unseen narrator). `look` never changes: hair, beard, eyes, marks, age. Clothes go in `outfits`: name every garment.
A pet drawn from photos can drift toward realistic fur. Redraw it from its own sheet: `S img cast/sheets/x.png "<same sheet, flat cel anime, one hard shadow tone, bold outlines>" --ref <old sheet> --size 2048x1152`.
A new reel: new clothes. `S sheet <project> dana winter "..."`, then `"wear":{"dana":"winter"}` in the episode.
`"logo":"brand/logo.png"` puts a logo top right.

## Voices
`S voices <project>` lists the ElevenLabs voices on their account. These premade ones work for everybody: Brian `nPczCjzI2devNBz1zQrb` (deep, storyteller), George `JBFqnCBsd6RMkjVDRZzb` (warm, older), Adam `pNInz6obpgDQGcFmaJgB` (man), Sarah `EXAVITQu4vr4xnSDxMaL` and Charlotte `XB0fDUnXU5powFXDhCwa` (women), Lily `pFZP5JQG7iQjIQuC4Bku` (young or old woman).
A native Japanese voice from the ElevenLabs library sounds better still: the member adds one to their account, and its id goes into `voice`. A cloned voice only with its owner's consent.
`direction` in the episode is the storyteller's manner: `[old ninja master, deep, slow, dry, dead serious]`. "Firm, resonant" works better than "whispering".
