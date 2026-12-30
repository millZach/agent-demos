# GPT-6.3 Astra (no skill, run 1): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** None. The skill was hidden from this run.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 24 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with no skill. The face does not move.
- Two reviewers who did not know which build was which gave this setup 4.4 out of 10 for hands and 6.3 for everything else, averaged over its two runs.
- It was not tested in a game engine.

## The agent's own notes

### Kite

**37,602 triangles** in the GLB, including the outlines. One skinned mesh, one unlit material, one embedded 2048 × 2048 PNG and 54 joints. The editable Blender file keeps the pieces separate and retains 1,188 buried head and hair triangles removed from the game mesh.

I built the geometry from the supplied turnaround with custom Python mesh sections and Blender 5.2. The fringe, clothing, reel, pouch and laces are modeled. I drew the eyes, fold shadows, seams and hand details into the UV atlas. The continuous forearm and hand meshes have three joints per digit.

I used the front view for the palm-forward rest pose, the portrait for facial features and the profile for depth. I set the character to 1.84 m including hair, with the reel on his right hip. Blender faces −Y and the GLB faces +Z.

#### Playback at 24 fps

The file opens on **Walk**. Press Space to play frames 1–24. Frame 25 repeats frame 1. The loop is in place, designed for about 1.32 m/s of forward travel. Toggle overlays to see the rig.

For **Hands**, select the Kite armature, choose Hands in the bottom Action Editor and set the scene end to 73. Each hold lasts 0.5 s. The GLB starts at t = 0.

| Both hands | Blender frames | GLB seconds |
|---|---:|---:|
| Spread wide | 1–13 | 0.00–0.50 |
| Fists | 21–33 | 0.83–1.33 |
| Index fingers pointing | 41–53 | 1.67–2.17 |
| Relaxed | 61–73 | 2.50–3.00 |

#### Limitations

Keep backface culling enabled for the inverted outlines. Use KHR_materials_unlit to preserve the painted colors. The expression and shadows are fixed. Some hair tips and bent knuckles look angular up close. Extreme new poses may clip clothing or gear. I checked the exported poses and loop against Blender, without testing a specific game engine.
