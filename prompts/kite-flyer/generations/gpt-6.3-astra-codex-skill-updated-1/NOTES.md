# GPT-6.3 Astra (updated skill, run 1): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the updated skill and used its hand and forearm.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [kite-walk-fixed.glb](kite-walk-fixed.glb), the same model with the palms turned to the thighs in the walk. A second agent (Claude Opus 5.6) made this change
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The hand shape comes from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 46 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Picked as best overall of the eight. Its palms faced forward in the walk, so a fixed copy of the file is included.
- This build was not scored by the blind reviewers.
- It was not tested in a game engine.

## The agent's own notes

### Kite · Blender 5.2 · 24 fps

**49,189 triangles** including 20,923 for ink outlines. One skinned mesh in the GLB, three material groups, 67 bones and at most four bone influences per vertex. Two embedded PNGs carry the cel colours and hand detail. Keep backface culling and `KHR_materials_unlit` enabled.

**Walk** is selected when the Blender file opens. Press Space to play frames 1–24. Frame 25 repeats frame 1. The one-second loop stays in place. Move the character forward at 1.10 m/s for planted feet. Forward is −Y in Blender.

**Hands** can be selected on the Kite armature in the Dope Sheet’s Action Editor. Change the timeline end to 67 and start at frame 1. Both hands move together. Each transition takes six frames.

| Pose | Held frames in Blender | Time in GLB |
|---|---|---|
| Open wide | 1–13 | 0.00–0.50 s |
| Fists | 19–31 | 0.75–1.25 s |
| Point | 37–49 | 1.50–2.00 s |
| Relax | 55–67 | 2.25–2.75 s |

#### Construction and tradeoffs

I used the front view and portrait for the proportions, with the profile for depth. I chose a height of 1.84 m including hair. I built the surfaces from shaped cross-sections, swept the locks individually, drew the cel shading and seams in UV space, and used reversed shells for ink. I adapted the supplied hand kit, refined the fingertips and rigged each finger. Each bare forearm and hand is continuous and ends inside the sleeve. Covered body surfaces are omitted. The eyes, lids, brows, drawn mouth, hair, toes and gear have separate controls.

The sheet shows more of the pocket flaps from both sides than one fixed placement allows. I wrapped them around the thighs and put the reel on his right and pouch on his left. The pouch shows mostly its side from behind and the reel projects slightly farther forward. I kept the front view’s palm orientation. The crown, fringe, collar and boots are more angular. The eyes are a touch wider, and the fingers read a little shorter. The orange laces are brighter and the skin flatter. Painted folds stay fixed to the cloth. Moving gear casts no live shadow.

I reimported the GLB, compared both clips frame by frame with the saved scene and inspected the poses from multiple views. The knuckles bunch and the fingertips press into the palms in a fist. Overlapping locks, cuff interiors, pocket backs and inner trouser folds can intersect. Deep crouches and large reaches can cause clipping at the collar, sleeves and belt gear. Pose the Spool and Pouch bones for those moves. The largest ground clearance at a sampled step contact was 1.3 mm or less. No target engine was supplied for performance testing.

#### Hand credits

The Blender game asset skill supplies a hand derived from Blender Studio’s Human Base Meshes (CC0). Its thumb poses use recordings from handy.js. The required notice follows.


MIT License

Copyright © 2020–2021 Stewart Smith, https://stewartsmith.io

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
