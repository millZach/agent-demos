# GPT-6.3 Astra (with the skill): build notes

- **Prompt:** [`clock-repairman`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the Blender checklist skill with its notes on sculpting and hands, and used its ready-made hand.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [clock.glb](clock.glb), the finished model with textures, skeleton and both clips
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The hand shape comes from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 28 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Face, jaw and hair colour closer to the drawing, natural hands, clear knee patches and ink outlines. Eyelids and jaw can move. The back of the hair and the knuckles have hard corners, and the tools are hard to see from behind.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Clock repairman

**57,660 triangles** including 26,756 for outlines. One skinned mesh, two materials, one embedded 2048² PNG, 68 bones, up to four weights per vertex. Height is 1.83 m.

I modelled the sheet’s profiles, layered hair, clothing and tools in Blender 5.2 and painted cel shadows into a UV atlas. I adapted the Blender Studio hands (CC0) from the game asset kit, refined the wrists and knuckles, and keyed both hands. Thumb poses use Stewart Smith’s handy.js recordings (MIT, see [LICENSE.handy](LICENSE.handy)).

#### Playback at 24 fps

Press Space for **Walk**. Frames 1–24 loop in place at an equivalent 1.11 m/s. Frame 25 repeats frame 1. Enable overlays to see the rig.

Choose **Hands** in the Action Editor and set the scene end to **67**. Each hold lasts half a second, with six frames between holds.

| Both hands | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0–0.50 |
| Fists | 19–31 | 0.75–1.25 |
| Point | 37–49 | 1.50–2.00 |
| Relax | 55–67 | 2.25–2.75 |

#### Tradeoffs

- I mounted one set of tools around the hips. The wrench and pouches are less visible from behind than in the drawing.
- The crown is rounder. The fringe, jaw, wrists, knuckles and trouser folds are more angular. The fingers fan wider, with less thumb overlap in a fist. Brass highlights and skin shadows are simplified.
- Hair locks and the edges of the shoulders, collar and boots overlap. Deep bends can pinch the clothes. Sole outlines dip up to 4 mm below ground.
- Preserve unlit shading and backface culling. I reimported the GLB and checked both clips in Blender. The target game remains untested.
