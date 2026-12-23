---
name: content-recipe
description: Write a runnable RECIPE.md beside every finished video so a fresh agent can rebuild it with no chat history. Use when a cut is approved, archived or handed off, or when asked "how was this made", "rebuild this", "make another like this".
---

# Content recipe

Why: build scripts kept only in a chat session are lost with it; that happened to us. A video with no recipe cannot be re-edited.
Done = a fresh agent, given only the folder, reproduces the cut and the SHA-256 matches, or the recipe says which step is not byte-stable.

## RECIPE.md template
```
# RECIPE: <title> (<file>, sha256 <hash>)
Approved: <date>, by owner with sound (yes/no) | Line: <line>
Output: <WxH, fps, seconds, LUFS>
Inputs: script <path>; voice <ElevenLabs voice id, take ids, credits>; assets <paths>
Tools pinned: <ffmpeg, node, python venv, library versions>
Rebuild (copy-paste, in order):
  1. <command>   # what it writes, minutes
Check: <your check command>; compare sha256
Not reproducible: <steps and why>
Cost: <credits>, <wall minutes>, cost per usable minute
Change one thing: <the 1-2 commands to redo for a new headline/voice>
```

## Example (made up)
```
# RECIPE: THE PAPER BOAT (exports/paper-boat-v3.mp4, sha256 <64 characters>)
Approved: 2026-05-04, by owner with sound (yes) | Line: Rainy Day Shorts
Output: 1080x1920, 24 fps, 480 frames, 20.0 s, -14.1 LUFS, -2.8 dBTP
Inputs: script scripts/paper-boat.md; voice audio/read-02.wav (0 new credits); assets assets/boat.glb
Tools pinned: ffmpeg 7.1, node 23, three 0.187.0, .venv (numpy pillow scipy)
Rebuild:
  1. node render.mjs --cut 3        # build/picture.mov, 6 minutes
  2. python3 mix.py --cut 3         # build/mix.wav, 1 minute
  3. bash join.sh 3                 # exports/paper-boat-v3.mp4
Check: ffprobe exports/paper-boat-v3.mp4; compare sha256
Not reproducible: h264 bytes may differ between ffmpeg builds; audio packets match
Cost: 0 credits, 8 wall minutes, 24 per usable minute
Change one thing: headline -> edit titles.json, then steps 1 and 3
```

## Prove it worked
Give only the folder to someone who did not make the video and let them follow the recipe. Until that has been done, say "rebuild not tested" at the top. This template has been filled in from real files, but we have not yet run a full rebuild from one.
