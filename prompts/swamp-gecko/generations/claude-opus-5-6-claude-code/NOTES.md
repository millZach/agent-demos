# Claude Opus 5.6 (no skill): build notes

- **Prompt:** [`swamp-gecko`](../../prompt.md)
- **Model:** `claude-opus-5-6`
- **Harness:** `claude-code`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** The skill was hidden for the whole run, and the session log has no mention of it.

## Approach

The body was designed as a smooth mathematical form, and a clean mesh was fitted over it with loops round the eyes and mouth. Colour and skin bumps were worked out from each point on the body.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [gecko.glb](gecko.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 29 script files in their original folder layout. Paths were replaced with `/path/to/gecko`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap between the last and first frame.
- Every vertex is weighted, with at most four bones each.
- Two reviewers who did not know which model made it gave it 32.0 out of 40 on average. Its ranks were 1st and 2nd of five.

What we saw:

- The body is one continuous skin.
- The pattern is cut at the back of the thigh.
- The heels sit about 2 mm below the ground at two moments in the walk.
- Toes and eye rims show straight edges up close.

## The agent's own notes

### Swamp gecko

**5,106 triangles**, 1 mesh, 1 material, 42 bones, at most 4 bones per vertex. `gecko.glb` is 3.3 MB.

#### Files
- `gecko.glb`: the game model, with textures, skeleton and the `Walk` clip.
- `gecko.blend`: the Blender 5.2 working file. Press Space to play the walk. Textures are packed inside.

#### Using it in the game
- About 1.26 m long and 0.49 m tall, standing on the ground at the origin. Scale it to suit. It faces +Z in glTF (-Y in Blender).
- `Walk` is one stride: 24 frames at 30 fps, 0.8 s, looping, walking on the spot. Move the character at **0.273 m/s** at normal playback speed and scale 1 and the feet will not slide. If you scale the model or the playback, scale the speed by the same amount.
- Textures: 2048 colour, 2048 normal, 1024 occlusion/roughness. For mobile, halve them first.

#### Animating it
- Feet: move the `ctrl_hand` and `ctrl_foot` circles. The `pole_` crosses aim the elbows and knees.
- Everything else (hips, spine, head, jaw, tail, tongue, belly) is posed directly on its bone.
- Blink: rotate `lid_up` -50 degrees and `lid_lo` +28 degrees on local X. Full mouth open: rotate `jaw` -26 degrees on local X.
- The rest pose has the mouth closed and the tongue in. The panting tongue belongs to the walk only.

#### Design decisions
- Four-legged, so it still reads as a gecko and not a generic lizard mascot.
- Big head, heavy sleepy eyelids, wide grin, pinched waist, turnip-shaped tail nearly as wide as the body. It has real eyelids because fat-tailed and leopard geckos do.
- The back is what a third-person camera sees, so the boldest pattern is there: dark saddles that turn gold down the tail.
- Swamp touches: damp skin and bits of duckweed stuck to its back. They are painted on, so they cost no triangles.
- The walk is a waddle: hips and shoulders twist against each other, the belly jiggles, the tail trails behind, and the tongue flops out on its left side.

#### How it was made
All shapes, textures and motion come from my own Python scripts in `src`, with no downloaded models or images. The body was designed as a smooth mathematical form, then a clean mesh was fitted over it with proper loops round the eyes and mouth. Colour and skin bumps were calculated at each point's place on the body, so patterns run across the texture seams. Blender did the unwrapping, rig, walk and export. `src/all.sh` rebuilds everything.

#### Checked
On the exported `gecko.glb`, not just the Blender scene:
- Planted feet move at exactly 0.273 m/s with no sideways slip, and the last frame matches the first.
- The Khronos glTF validator reports 0 errors. Its 1 warning is about the skinned mesh sitting under the skeleton node, which is how Blender exports it.
- It loads and plays in three.js. I did not test it in Unity, Unreal or Godot.
- Blink, wide-open mouth, tail curl, crouch, stretch and a high step were posed and looked at in `gecko.blend`.

#### Known faults
- Very close up, the toes, tongue tip and eye rims show straight edges. That is the price of the low triangle count.
- There is a small dark fold at the outer corner of each eye, visible only from a few centimetres.
- The heels sit about 2 mm below the ground at two moments in the stride.
- The mouth lining is simple: no teeth, and the tongue is a separate piece inside.
- The catchlight is painted on the eyeball, so it moves with the eye, and strong lights add a second highlight.
- Only the walk is animated. There is no idle, run or jump, and no lower-detail version for distance.
