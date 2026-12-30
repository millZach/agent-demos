# GPT-6.3 Astra (checklist and hand, run 2): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the checklist and used its ready-made hand.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The hand shape comes from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 28 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with the checklist and its ready-made hand. The best hand model of the first six.
- Two reviewers who did not know which build was which gave this setup 6.6 out of 10 for hands and 6.9 for everything else, averaged over its two runs.
- It was not tested in a game engine.

## The agent's own notes

### Kite flyer

**49,340 triangles** in both files, including 22,158 for the ink outlines. The GLB contains three skinned meshes, one packed 2048 × 2048 colour atlas, 60 bones and seven facial shape keys. Maximum four influences per vertex. Height including hair is 1.85 m.

I measured the turnaround for the body and used the portrait for the face and hair. I built the forms in Blender 5.2 with Python, drew the cel shading, seams and highlights in UV space, and removed buried geometry. Each bare hand and forearm is a continuous mesh. The supplied hand kit uses Blender Studio’s CC0 Human Base Meshes and handy.js thumb poses. I fitted the arms to its wrist rings and adjusted the curls and thumb spread.

#### Playback at 24 fps

The file opens on **Walk**. Press Space in the viewport. Frames 1–24 loop, with a matching endpoint at 25. The walk stays in place. Move the character forward 1.0584 m per second for planted feet. Blender faces −Y.

For **Hands**, select the Kite rig, choose Hands in the bottom Action Editor and set the scene end to 67. Both hands move together. Each hold lasts 12 frame intervals with six intervals to change poses.

| Pose | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0.00–0.50 |
| Fists | 19–31 | 0.75–1.25 |
| Point | 37–49 | 1.50–2.00 |
| Relax | 55–67 | 2.25–2.75 |

#### Decisions and limits

- I used the front and back arm spread for the bind pose. The side drawing turns the hand and lowers it over the pocket. The hip pouch has one wraparound flap. The side-mounted pockets look narrower from front and rear.
- The hair tips, knuckles, cuffs and boots are more angular than the drawing. The fringe covers more of the ear in profile. Fine ink lines, the smile and the winding texture soften at game distance.
- Fingertips press slightly into the palms in fists. Hair, shoulder seams and trouser folds overlap locally. Deep crouches or high reaches can pinch the cloth. The walk has a deliberate arm swing. The hand can line up with the reel in a rear view, but no hand-to-gear intersection was found in 96 walk samples.
- Keep backface culling enabled and use glTF unlit support. Shadows are painted and stay fixed as the light moves. The rig is FK. The eyes, blinks and mouth are on the Expression mesh.
- Checked the packed Blender file and reimported GLB, including loop closure and both hands. The target game engine and hardware were unavailable for performance testing.

<details>
<summary>Hand pose licence · hands/LICENSE.handy</summary>

```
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

```

</details>
