# GPT-6.3 Astra (with the skill): build notes

- **Prompt:** [`boat-builder`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-30`
- **Skill:** It loaded [Mesh Wizard](https://github.com/millZach/Mesh-Wizard) with its notes on the head and hands, and used the ready-made head, hand and forearm.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [woman.glb](woman.glb), the finished model with textures, skeleton and both clips
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The head, hand and forearm shapes come from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 55 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Changed after the build

Two faults that came from the skill were repaired in the finished GLB. Everything else is as the agent built it.

- A hard colour line went round each arm below the sleeve, because the arm's picture ended at the elbow and started again. The picture is now mirrored past the elbow.
- The mouth opened with square corners. The jaw weights at the corners are now blended.

Both are fixed in the skill as well. The scripts in `src` are from before the repair.

## Checked by a separate agent

- A face closer to the picture from the front and the side that can blink and open its mouth, natural hands and wrists in every pose, and an apron that follows the leg. The hair is heavy and looks like carved wood, the collar is plain, the boots are square, and the fist has a small gap under the thumb.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Shipwright

**64,560 triangles · 75 bones · 24 fps · 1.73 m at rest.** Both files embed textures. The GLB uses one skinned mesh, six materials and up to four bone weights per vertex.

**Walk** plays in place. Loop Blender frames 1–24. Frame 25 repeats frame 1. Set the game to loop the clip and move forward at 1 m/s to match the footfalls.

**Hands** runs for three seconds. With Shipwright selected, choose Hands in the Action Editor and set the end to 73.

| Both hands | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0–0.500 |
| Fists | 21–33 | 0.833–1.333 |
| Point | 41–53 | 1.667–2.167 |
| Relax | 61–73 | 2.500–3.000 |

I fitted the draft Mesh Wizard head and smooth hands (Blender Studio CC0 bases) to the sheet. I built the clothing, braid, boots and tools, using reference colours and generated surface relief. I followed the front pose, with an ash mallet on her right and two chisels on her left.

**Editing** · Enable overlays to edit the rig. Rotate Hand.L and Hand.R for wrist roll. The front apron follows the thighs. Key the hem, braid and tools for new actions.

**Known limits**

- The hair has heavier waves, wirier strands and a gap at the nape. Eyes, nostrils and jaw are sharper, the upper lip thinner and neck smoother.
- Finger spread, wrist angle and nail rims differ. Tendons are softer. Fists compress at the knuckles, with fingertip contact inside the palm.
- Cuffs, collar and apron are stiffer, with gaps under straps and pocket. Trouser folds repeat. Boots have squarer toes, heavy laces and simpler tread. Tools sit forward and are less visible from behind. Shirt, leather, wood and skin can look lighter.
- Covered skin is omitted. Layer edges overlap at seams, thighs, boots and gear. Deep squats and high strides can clip the apron or cuffs. The braid can enter the shirt in a crouch. Adjust its bones for bends and strong head turns. The mouth interior is simple.

<details>
<summary>Thumb pose licence from handy.js</summary>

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

</details>
