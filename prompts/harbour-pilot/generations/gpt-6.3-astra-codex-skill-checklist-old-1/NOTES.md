# GPT-6.3 Astra (old checklist, run 1): build notes

- **Prompt:** [`harbour-pilot`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the old 587-word checklist.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [pilot.glb](pilot.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 32 script files. Paths were replaced with `/path/to/pilot`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the feet stay on the ground.
- Every vertex is weighted, with at most 4 bones each.
- In 24 sampled walk frames the spyglass dips into the clothes in 14 and the rope in 11.
- In a deep crouch and a run the leg comes through the front of the coat.
- Four reviewers who did not know which build was which gave it 23.1 out of 40 on average, and 3.6 out of 10 for the hands.

What they saw:

- The belt, buckle and spyglass are crisp, and the jumper cables have a good scale.
- The nails sit off the fingertips, and the thumb looks plugged into the palm.
- The paint on the cheeks, neck and coat is stretched into streaks, with a hard dark band across the neck.
- The hair is made of thick, flat ribbons.
- The open mouth shows a plain strip for teeth.

## The agent's own notes

### Harbour pilot

**49,376 triangles** in the GLB. Three skinned meshes share one double-sided material and three embedded 2048 × 2048 maps. The 66-bone rig uses up to four weights per vertex.

#### Playback

Press Space in Blender to play **Walk**. Frames 1–24 loop at 24 fps. Frame 25 repeats the first contact and closes the one-second GLB clip. The root stays put. Move the character forward at **1.056 m/s** at normal playback speed. The Blender rest pose matches the front view. Use the Portrait shape keys for each blink and JawOpen, and the eye bones for gaze.

#### Construction and limits

I built the mesh from the supplied views in Blender 5.2, assuming a height of 1.76 m in boots. I used the portrait and cloth swatches for the paint, generated fine relief normals from height detail, and ray-baked occlusion into the red channel of the roughness and metalness atlas. The depth, hidden surfaces and opposite profile are inferred. I chose the open palms in the front view for the bind pose.

The clothing replaces hidden anatomy. The head and hands are separate, and the boots have toe bends. Hair locks, trouser folds and some edges look angular up close. Painted shading remains on the face. The coat and gear follow bones. Pose them with the legs for deep crouches and long strides to avoid clipping. During toe roll the sole dips less than 1 mm below the floor. Tested in Blender after GLB reimport. Target-engine performance is unmeasured.
