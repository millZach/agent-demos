# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`boat-builder`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** None. The skill was hidden from this run.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [woman.glb](woman.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 23 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- A good likeness from the front, a well-made shirt collar and the lighter model. The skin smears at the side of the face, the ear is flat, the thumbs are straight tubes, and the knee goes through the apron in a run or a crouch. The face does not move.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Boat builder

**48,620 triangles** in one skinned mesh. The 64-bone rig includes three joints per finger, forearm twist, toes, braid, apron panels and tool mounts. I chose a height of about 1.75 m in boots and a palm-forward A-pose for binding.

I built the geometry from scratch against the supplied views, including a wooden mallet and two chisels. I projected details from the reference onto the fitted surfaces and generated the hands’ skin detail and unseen areas procedurally. Both files embed three 2048 × 2048 maps in one material for base color, tangent-space normals and combined occlusion, roughness and metalness.

#### Playback at 24 fps

The Blender file opens on **Walk**. Press Space to play. I hid the bones in Layout for a clean preview. The Animation workspace shows the rig. Frames 1–27 form an in-place cycle with the first pose repeated at 27. For a moving character, start near 1.15 m/s. The GLB loop is 1.083 seconds.

To preview **Hands**, choose it from the Action Editor at the bottom and set the scene end to 73 in Output Properties. The GLB starts each clip at time zero.

| Both hands | Blender frames held | GLB seconds |
| --- | --- | --- |
| Spread wide | 1–13 | 0–0.50 |
| Fists | 21–33 | 0.83–1.33 |
| Index fingers extended | 41–53 | 1.67–2.17 |
| Relaxed | 61–73 | 2.50–3.00 |

#### Limits

The face has a fixed expression and gaze. The hair uses textured locks and a braided mesh. Up close, individual locks can look angular and some reference shading remains in the textures. The apron, tools and braid use bone animation, so other poses may need clearance adjustments. Small overlaps remain under the straps and where the tools meet the apron. I checked both clips in Blender and reimported the GLB. No game engine was specified or tested.
