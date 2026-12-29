# The video: Kling 4.5, three ways

The same model everywhere. Ask which account they already have.

| | fal | Kling account | Higgsfield |
|---|---|---|---|
| Needs | `FAL_KEY` | a credit pack, the Kling CLI | the Higgsfield connector |
| Price, December 2026 | $0.246 a second in 1080p, $0.066 as a 480p draft | 15 credits a second in 1080p | about 2.5 credits a second in 1080p |
| Draft, then 1080p with the same movement | yes, automatic | no | yes |
| Who runs it | `S clips` | `S clips --engine kling` | you, with the connector |

A clip is at least 3 seconds. A finished draft must be upgraded within 14 days.

## Kling account
Install once: `npm i -g @klingai/cli-global` (accounts from kling.ai) or `@klingai/cli-cn` (accounts from klingai.com, China). Ask which one; the wrong package can't log in. Then the member runs `kling login` and signs in in the browser. Never read or show the saved credentials.
"Too many requests" means nothing was sent; the tool waits and tries again. The queue can take 10-20 minutes.

## Higgsfield
`S clips "<reel>" --engine higgsfield` writes `clips/higgsfield.json`: for every shot `id`, `picture`, `prompt`, `seconds`, sometimes `end`.
1. Upload each picture with `media_upload`, PUT the file, `media_confirm`.
2. `estimate_video_cost` for one clip with `model: "kling_4_5_preview"`, `resolution`, `aspect_ratio: "9:16"`, `duration`. Tell the member the total and wait for the yes.
3. `generate_video` with the same params, the prompt, and `medias: [{"role":"start_image","value":"<media id>"}]` (`end_image` for `end`).
4. `jobs_wait`, download each result to `clips/<id>.mp4`, then `S cut`.

## Writing `motion`
The picture already shows what is there. Write only what changes: who moves and how, how the camera moves, and `Sound: ...`. The style, "one shot" and "no speech" are added by themselves.
- One action, perhaps two, in order: "He drinks, stops, looks over his shoulder."
- Say what stays still: "The toy never moves by itself." "Mouths stay closed." "Locked camera."
- Comedy likes a still camera and one small movement. Battles like wind, sparks and a creeping camera.
- Somebody who speaks: from behind, off screen, or with a cup in front of the mouth. The storyteller is only a voice, so nobody's lips have to fit.
- `"in": 0.8` skips the start of a clip, `"speed": 1.2` makes it faster, `"end": "board/x.png"` sets the last frame.
