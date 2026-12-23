# World contract (template)

One architect owns the contract. If your project has a live contract, that one wins; this shows what one must settle.

## Space
- Metres. +Y up, +X east, +Z south. The camera stands south and looks north, so the pretty side faces +Z.
- A zone has its own space: (0,0,0) is the centre of its plot, on the ground. The architect places it. Never add the world offset yourself. Plots are not rotated.
- Stay inside the plot; up to 40 m tall. The walking floor is flat at y = 0. List raised floors and ramps in `floors`, no steeper than 1 in 3.
- No ground bigger than the plot. A thin floor of your own is fine, top at y = 0.02.
- Leave an open way in, 6 m wide, on the plot's gate side, and 2 m aisles inside. People are 1.7 m tall, radius 0.3 m.

## Budget

| | Most |
|---|---|
| One asset | 50,000 triangles, textures 2048 px |
| Whole zone, repeats counted | 300,000 triangles |
| Whole zone, draw calls (separate meshes x materials) | 150 |
| Whole zone, download | 25 MB, aim for 10 |

Join small still parts that share a material. Repeat a thing with `instances`, not copies. 1024 px textures are enough for almost everything.

## Files
One folder holding `zone.json`, the `.glb` files and `preview.jpg`. File names: letters, digits, `-`, `_`, `.` only.
`.glb`: origin at ground centre, transforms applied, no cameras, no lights, textures inside the file as PNG, JPEG or WebP (no KTX2), standard PBR materials. Plain, meshopt or Draco compression.

## zone.json
```json
{
  "schema": 1, "id": "cafe", "name": "The Cafe", "status": "building",
  "spawn": { "position": [0, 0, 20], "facing": 180 },
  "assets": [
    { "file": "shell.glb", "position": [0, 0, -8], "rotation": [0, 90, 0], "scale": 1, "label": "Cafe" },
    { "file": "roof.glb", "position": [0, 0, -8], "roof": true },
    { "file": "tree.glb", "instances": [[4, 0, 2, 15, 1], [9, 0, -3, 80, 1.2]] },
    { "file": "cat.glb", "position": [6, 0, 4], "animation": "Walk" }
  ],
  "colliders": [{ "minX": -3, "maxX": 3, "minZ": -10, "maxZ": -9.7 }],
  "floors": [{ "minX": -4, "maxX": 4, "minZ": 0, "maxZ": 6, "y": 1.2, "yTo": 0, "axis": "z" }],
  "stations": [{ "id": "menu", "label": "Read the menu", "position": [5, 0, 5], "facing": 0, "text": "One or two short lines." }],
  "agents": [{ "position": [2, 0, 6], "facing": 90 }],
  "lights": [{ "position": [0, 3, 0], "color": "#ffc27a", "intensity": 20, "range": 10 }],
  "credits": [{ "what": "Shell", "by": "made in Blender for this zone", "license": "own work" }]
}
```
- Required: `id`, `name`, `spawn`, `assets`, `credits`.
- All angles are degrees. `facing` 0 looks south, 90 looks east. An instance is [x, y, z, turn, scale]; not for animated files.
- `status`: `ready` means the architect may load it. Until then it is left alone.
- `collide: true` blocks the asset's whole box. For a building people walk into, list its walls in `colliders` instead.
- `roof: true` hides a part while someone stands under it, because the camera looks down. Every building with an inside needs its roof, and anything hung from it, as separate files with this flag.
- At most 4 lights, no shadows. Prefer glowing materials.
- `credits`: every source and its licence. Nothing without a clear licence, and no real person's face or name without the owner's yes.

## The map
The architect keeps one `plots.json`: `id`, `job`, `name`, centre `x` and `z`, size `w` and `d`, `gate` side; `world: true` for a zone written in world coordinates, such as terrain. See `scripts/plots.example.json`. Both checkers read it, so a changed plot changes the check.
