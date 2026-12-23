---
name: local-h3-video
description: Generate AI video clips with sound locally on the Apple Silicon Mac using MiniMax H3 in ComfyUI, at no per-clip cost. Use when asked to make, render or test a generated video clip, shot or scene locally, or to run a queue of shots overnight. Not for code-rendered video (Remotion, Hyperframes) or cloud video models.
---

# Local H3 video

Renders text-to-video and image-to-video clips, with a generated stereo audio track, on the Mac's GPU. One clip at a time: the GPU cannot run two renders at once.

## Where things are

- ComfyUI: `~/ComfyUI-h3` (v0.47.3, own Python 3.12 venv, port 8288). Override with `COMFY_ROOT`.
- Models: `~/ComfyUI-h3/models` (about 37 GB, MiniMax H3 pruned Q5 GGUF, Qwen3-VL Q4 text encoder, Parasyte Turbo LoRA, video and audio VAEs).
- Output: `~/ComfyUI-h3/output/video/<tag>_0000N_.mp4`.
- This skill's scripts work from any location.

If `~/ComfyUI-h3` does not exist, this skill cannot render. See `references/setup.md` to rebuild the install.

## Steps

1. **Preflight.** Run `sh scripts/preflight.sh`. If swap is above about 5 GB, or LTX Desktop, Draw Things or Ollama models are loaded, ask the owner before quitting anything, and expect a slow render if they stay open.
2. **Start ComfyUI** with `sh scripts/start_comfy.sh`. It does nothing if port 8288 already answers.
3. **Write the prompt** to a text file. See "Prompt shape" below.
4. **Render** with `python3 scripts/h3_render.py --prompt-file shot.txt --tag shot01`. The script blocks until the clip is saved and prints the output path and wall time. Run it with a long timeout or in the background; never start a second render while one is running.
5. **Check the result.** Run `ffprobe` on the file, pull a few frames with `ffmpeg` and look at them, and report the measured time. A queued job is not a finished clip.

## Options

| Flag | Default | Notes |
|---|---|---|
| `--seconds` | 5 | Clip length at 24 fps. |
| `--aspect` | 9:16 | Also 16:9, 1:1, 4:3, 3:4, 3:2, 2:3, 21:9. |
| `--mp` | 0.2 | Megapixels. 0.2 gives 352×608 portrait; 0.4 gives 480×864 and roughly doubles the time. |
| `--steps` | 8 | Matches the Turbo LoRA. Leave at 8 for real clips. |
| `--seed` | random | Fix it to reproduce a take. |
| `--first-frame`, `--last-frame` | none | Image-to-video. Use the last frame of the previous shot to keep a character consistent. |
| `--tag` | clip | Output filename prefix. |
| `--smoke` | off | 1 second, 2 steps. Proves the pipeline in about 2.5 minutes; the picture is not representative. |

## Prompt shape

The model follows a three-part prompt best: one line of camera and look, one line of scene overview, then a storyboard with second ranges. Put spoken lines in quotes inside the storyboard; the model generates the voice. Say "no lettering anywhere in frame" unless text is wanted. The full demo prompt is in `assets/macmax_api.json` under node 144.

## Measured on one Mac (M4 Max, 64 GB)

- 5 s, 352×608, 8 steps: 22 min 39 s, measured once while other video and agent jobs were also running and swap reached about 21 GB.
- Smoke (1 s, 2 steps, with a first frame): 150 s.
- A 48 GB M5 Pro is published at 6 min 54 s for the same 5 s clip, so a quiet machine should be much faster. That has not been measured here yet.

## Known limits

- FP8 model files do not load on Apple's GPU backend; use GGUF files only.
- Do not add EasyCache or Spectrum nodes with the Turbo LoRA; the upstream guide found visible artifacts.
- 720p has not been tried. Raise `--mp` in small steps and watch swap.
- Reference-to-video, shot chaining with motion context, and the 1080p export block exist in the GUI workflow ("MacMax" in ComfyUI's workflow list) but are not wired into `h3_render.py`.
- Model weights and node packs carry their own licenses. Check them before commercial use.
