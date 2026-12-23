---
name: zone-for-a-web-world
description: Build one walkable place (a cafe, farm, chapel, museum, garden) for a browser 3D world made with three.js, as a folder of .glb models and a zone.json that fits a shared contract, stays inside a triangle budget and passes two checkers. Use when asked to add a zone, room, building, plot or area to a web world, when several workers each build one part of the same 3D world, when a zone is turned down or fails its check, and when setting up the contract and map for a new world. Skip for Unreal scenes, video renders, a single model with no world to join, and changes to the world's own engine code.
---

# Build a zone for a web world

Many workers can build one world at the same time if each owns one plot and all obey one contract. One architect owns the contract, the map and the loading. You own a folder. On our first night 14 of 17 zones were joined this way within hours, and the world averaged 116 frames a second on a fast desktop Mac.

## 1. Read first

- The world's live contract and `plots.json`. If there is no contract yet, start from `references/world-contract.md` and get the architect to fix the map before anyone models.
- Your row in the map: `id`, size, and **gate side**. Use the `id` exactly; without it the zone has no plot.
- The project's list of models it already has. Reuse before modelling.
- What the place is for. Take names, colours and words from the real source and note where you read them.

## 2. Plan the plot

Work in your own space: (0,0,0) is the centre of your plot, in metres. Do not add the world position; the architect does.

Draw the walk before the building: gate, 6 m opening, path, door, aisles 2 m wide, things to stop at. The pretty side faces the camera (+Z) while the gate may be on another side; then run a path round to the door.

Split the budget before modelling: 50,000 triangles for one file, and for the whole zone 300,000 with repeats counted, 150 draw calls, 25 MB. For scale, a finished walk-in cafe took 185,618 triangles, 132 draws and 6.6 MB from 23 files; a chapel with a courtyard took 155,564, 76 and 10.5 MB.

## 3. Build by script

Write one Blender Python script that makes every file, so a fix is an edit and a rerun.

- Origin at ground centre, transforms applied, no cameras or lights in the file, textures inside it.
- Join still parts that share a material. Use `instances` for anything repeated: pews, lamps, trees.
- **Anything with an inside: roof and hanging parts are separate files with `"roof": true`,** and walls are `colliders` boxes. `collide: true` on a building blocks its whole box, doorway included.
- Glowing materials instead of lights; four lights at most.
- A line in `credits` for every source. Nothing without a clear licence. No real person's face or name without the owner's yes.
- Run Blender at low priority and one or two at a time if other work shares the machine.

Keep `"status": "building"` until step 5 is finished.

## 4. Two checkers

`$SKILL` is the folder this file is in. Use the project's own checkers if it has them, since those know its latest rules; these copies are for a new world.

```bash
export WORLD_PLOTS=/path/to/plots.json
python3 "$SKILL/scripts/validate_zone.py" "<zone folder>"
node    "$SKILL/scripts/validate-zone.mjs" "<zone folder>"
```

The first (the tester's) looks deep into each file and runs the second as well. The second (the architect's) decides what gets loaded, and also walks from the gate to the spawn. They were written separately from the same contract, so one can catch what the other misses. If they disagree, the stricter one wins, and tell the architect.

- `FAIL`, `TURNED DOWN` or `MUST FIX`: fix it in the build script, never by loosening a checker.
- `ONLY ONE CHECKER RAN`: not a pass yet. Usually `node` is missing.
- A warning can be right on purpose: "lowest point is not at the ground" is expected for an awning, a lamp or a roof. Say which ones you kept and why.

## 5. Look at it and walk it

The checkers do not know whether it is ugly, or whether you can reach anything past the spawn.

- Make a small preview page served on 127.0.0.1, and take pictures from outside, inside and above. Open the pictures and look at them.
- Test the walk with the `colliders`: from the spawn to **every** station and every agent spot. In both example zones something had ended up unreachable and had to move. A preview page that lets you walk through walls does not prove this.
- Save the best picture as `preview.jpg`.

Then set `"status": "ready"`.

## 6. Hand over

Tell the architect the folder path. If it is turned down, an `ARCHITECT-NOTE.md` appears in your zone folder: fix, run both checkers, set `ready` again. Leave notes that others put there, and say if one is out of date.

`RESULT.md`: what is in the place, the numbers from the checker, the picture, a table of files with source and licence, what you ran and only read, and the gaps. Always say whether it has been seen **inside the real world**; the preview has its own light.

## For the architect

- Publish the contract before the builders start, and add to it by date. Do not move a plot once someone is building.
- Load zones into a **copy** of the world, only when they say `ready`, and keep one status table: loaded, waiting, triangles, draws, MB.
- Load a zone as the visitor gets near. Measure frame rate in each zone and in the whole world, on a desktop and at phone size. The joined world is slower than any one zone: on our first night the phone-size test ran at about 24 frames a second.
- Do not film a tour until the zones are joined.

## What needs the owner's yes

Building, checking and previewing on your own machine need none. These do: changing the live world or restarting it, putting any of it online, buying or generating models with paid tools, using a real person's likeness, and using private characters anywhere public.
