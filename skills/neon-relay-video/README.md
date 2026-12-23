# neon-relay-video

A workflow for one video format: the same scene shown as game-engine footage and as AI-generated live-action footage, cut together so the viewer feels the camera change. It covers planning the shots, routing the reference image so the AI does not just copy the game look, cutting, and keeping the edit rebuildable.

## Use it when

- You have a scene built in Unreal Engine (or any 3D tool) and want photoreal AI shots of the same subject.
- You want a side-by-side or stacked comparison for a phone.

## What is in the folder

- `SKILL.md`: the seven steps.
- `references/guide.md`: what made the first version work, frame counts and delivery settings.
- `references/shots.csv`: the 22 prompts we used, one per take, with the model, the input the image was attached to, resolution and length.
- `references/plan.csv`: a blank planning sheet with the columns we track.
- `agents/openai.yaml`: display information for Codex.

## What is not here

The films, the reference images named in `shots.csv`, the game project and the music are not included. Job identifiers, credit counts and internal source-frame paths were removed from `shots.csv`. The prompts are complete.

## What to know

- The most useful finding: attach the design image as a *reference*, not as a start frame. A start frame carries the game look straight through. If the result still looks rendered, check that routing before you rewrite the prompt.
- Model names and input names are the ones our service used at the time. Check yours.
- Generation costs money. The skill says to price it, get approval for that exact scope, and start with one difficult pair before the rest.

## How we use it

The first version covered eleven worlds with two AI takes each. It produced a 51-second widescreen film and a 22-second stacked phone comparison, both at 24 frames per second. A third model was blocked in our region; we left it out rather than swap in something else. The whole edit was saved as an offline package with a restore note and hashes for both finished movies, so a rebuild can be checked against them.
