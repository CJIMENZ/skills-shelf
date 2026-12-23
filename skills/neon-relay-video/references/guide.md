# Neon Relay | Studio pipeline v1

Notes from the first version of this format: a 51-second widescreen film and a 22-second stacked phone comparison. The films themselves and their source files are not part of this repository.

## What made this version work

Recognize the same jet and world instantly, then feel the change in how the camera sees them. Unreal establishes the geography and the distinctive reflections. The AI shots ask what a real camera crew could capture from inside that world. A viewer should see the difference with the labels hidden.

Keep the jet’s low, angular smoked canopy, pearl titanium panels and twin gold nacelles. Keep the runner’s charcoal helmet and orange scarf. Match the movement across shots. Let distance, angle, weather and focal depth change. Move from a high chase to puddle height, whip under the fuselage, then catch the exhaust in the distance. For the runner, try boots displacing snow or a gloved hand grazing wet ferns. Reject shots where the runner disappears behind scenery, even briefly.

## Recreate the comparison

Use the same JPEG as a design reference for both generators. Before spending anything, verify the incoming image is attached to the right input: in our service that was `reference_images` for MiniMax H3 and `images` for Gemini Omni 1.2 Flash. A start-frame connection can preserve the game look, so keep both endpoint frames free. The complete prompts are in [shots.csv](shots.csv).

> Live-action aerial cinematography, one uninterrupted practical stunt, photoreal from frame one. The reference is ONLY a design sketch for the subjects. Completely reconstruct it as real materials in a real location with natural depth and imperfect light. Change the camera position.

Follow with identity, location, one camera move, physical interaction, lens and light. Exclude text, logos, game graphics and internal cuts. Select a strong second or two from each take.

For each of eleven worlds we used one 16:9 H3 take at 2K for five seconds and one Omni Flash take at 1080p for three seconds: 22 takes. Recheck availability, pricing and approval before any run of your own. A third model was region-blocked for us and is absent from v1. We did not substitute another.

## Edit the movement

The first five worlds feature the jet. The remaining six pair it with the runner. The city opens with 24 frames of Unreal aerial, 35 H3, 35 Omni and 14 Unreal wing. The next world reverses the AI order, and a later one starts on H3, so the viewer cannot guess the source from its position.

- Wide film at 1920×1080 and 24 fps. Eleven 108-frame sequences and a 36-frame sign-off give 1,224 frames.
- Vertical comparison at 1080×1920 and 24 fps. Stack Unreal, H3 and Omni top to bottom. Choose independent in-points showing the best action for each model. Eleven 48-frame blocks give 528 frames.
- Use one shared score, Foley and timed synthetic passes. Mute generator audio. Deliver H.264 and AAC with BT.709 picture. Review labels, motion and sound on a phone.

## Keep it rebuildable

Save an offline edit package: the encoded picture segments, audio stems, edit decisions, prompts, source images and a file of hashes for the finished movies, plus a short restore note. Test the rebuild from a clean folder. The default rebuild should reuse the original encoded segments and remix the audio, and both movies should match the saved hashes. A fresh encode from individual frames can differ in bytes, so keep any change in a separate version.

Keep the game-engine project sources in their own archive. Inspect paths in old scripts before running them on scratch copies. Check rights and get release approval before distributing anything.
