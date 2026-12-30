# GPT-6.3 Astra (updated skill, run 2): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the updated skill and used its hand and forearm.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The hand shape comes from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 57 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with the updated skill. A close face and arms, with an odd second pocket flap and trousers that bunch in a crouch.
- This build was not scored by the blind reviewers.
- It was not tested in a game engine.

## The agent's own notes

### Kite flyer

**47,494 triangles** including 19,702 for outlines. The GLB has one skinned mesh, two materials, a packed 2048² atlas and 70 joints with up to four influences per vertex. Use unlit shading with backface culling on.

I built the character from the turnaround and portrait in Blender 5.2 with Python, shaping mesh sections, sweeping hair locks and painting cel shadows. I adapted the skill’s CC0 Blender Studio hands, continuous through the forearms, and tuned 30 finger joints. See [LICENSE.handy](LICENSE.handy) for the thumb pose credit.

#### Playback at 24 fps

The 1.80 m character faces −Y in Blender and +Z in glTF. **Walk** plays in place on frames 1–24. Frame 25 repeats frame 1. Move forward at 1.04 m/s.

On the selected Kite rig, choose **Hands** in the Action Editor and set the scene end to 67. Transitions take 0.25 s. Enable viewport overlays and In Front to see the bones.

| Both hands | Blender frames | GLB seconds |
|---|---:|---:|
| Spread wide | 1–13 | 0–0.50 |
| Fists | 19–31 | 0.75–1.25 |
| Point | 37–49 | 1.50–2.00 |
| Relax | 55–67 | 2.25–2.75 |

#### Choices and limits

The left pouch looks narrower from behind. The right reel can line up with the wrist in projection. Fingers spread wider than the sheet on purpose. Hair tips, jaw shadow, sleeve rolls, trouser folds and laces are simplified.

Fingertips press lightly into the palms. Hair and clothing overlap at joins. Extreme bends can pinch sleeves or knees. Pose Reel and Pouch with deep crouches to prevent clipping. Both files were checked in Blender. Game performance is untested.
