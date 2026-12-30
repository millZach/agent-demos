# GPT-6.3 Astra (with the skill): build notes

- **Prompt:** [`canal-lamplighter`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the Blender checklist skill with its notes on sculpting and hands, and used its ready-made hand.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [lamp.glb](lamp.glb), the finished model with textures, skeleton and both clips
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The hand shape comes from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 37 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Hands, face, ponytail and gold trim closer to the drawing, a coat that follows the leg, and a face that can blink and talk. The ribbon ends look like thick tubes, the hair and boots have hard corners, and there is a small dark gap inside the fist.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Lamplighter

**67,964 triangles** including 30,512 for outlines. The GLB has two skinned meshes, three draw primitives, a 74-bone rig, up to four weights per vertex and one embedded 2048 × 2048 PNG. Height including hair is 1.72 m.

I built the body, swept hair locks, costume and gear from measured sections of the sheet using Python in Blender 5.2.1. I painted cel shadows into the atlas and adapted the skill’s hand and forearm mesh (Blender Studio Human Base Meshes, CC0). The rig includes eye bones, 15 finger joints per hand, keyed cloth and gear, and Blink.L, Blink.R and Talk morphs.

#### Playback at 24 fps

**Walk** opens in Blender. Press Space for frames 1–24. Frame 25 repeats frame 1. The in-place cycle lasts one second. Move the character forward at about 1.06 m/s at normal playback speed. Forward is −Y in Blender and +Z in glTF.

**Hands** lasts three seconds. Select Lamplighter, choose Hands in the Dope Sheet’s Action Editor, and set the timeline to 1–73. Both hands hold each pose for 0.5 s. GLB times start at zero.

| Pose | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0.000–0.500 |
| Fists | 21–33 | 0.833–1.333 |
| Point | 41–53 | 1.667–2.167 |
| Relax | 61–73 | 2.500–3.000 |

#### Use and limits

- Keep backface culling and unlit materials for the ink outlines. The lantern glow is painted. Add a game light if it needs to illuminate the world.
- The profile, ponytail tips, bow and boots are more angular than the drawing. The fringe exposes more ear, the wrists taper more, and Open spreads the thumbs deliberately. The hip partly hides the lantern from behind.
- The walk keeps a fairly straight arm swing and the hem can look stiff at high knee lift. Closed fingertips press into the palms. Clothes overlap at hidden joins. Deep bends or new motions may need keys on the coat, hair and gear to avoid clipping.
- Verified both clips after GLB reimport, including the loop seam and stationary holds. Performance in the target game is untested.

<details>
<summary>Thumb pose credits and handy.js license</summary>

```text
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
