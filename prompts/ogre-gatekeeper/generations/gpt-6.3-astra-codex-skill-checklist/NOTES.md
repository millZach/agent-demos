# GPT-6.3 Astra (checklist skill): build notes

- **Prompt:** [`ogre-gatekeeper`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the 587-word checklist.

## Approach

One continuous body with separate fingers and toes, layered cloth and hardware, all built by custom mesh scripts. Paint from the sheet was projected on, and unseen areas were filled with procedural detail. Maps are 3072 for colour, 2048 for normals and 1536 for occlusion, roughness and metal.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [ogre.glb](ogre.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 24 script files. Paths were replaced with `/path/to/ogre`. A copy of OpenCV that the run unpacked beside them is left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the feet stay on the ground.
- Every vertex is weighted, with at most 4 bones each.
- In the walk the skirt cuts into a thigh in up to 7 of 24 sampled frames. The lantern and keys cross the skirt.
- Nothing tore or collapsed in run, reach, crouch and twist poses.
- Four reviewers who did not know which build was which gave it 26.6 out of 40 on average.

What we saw:

- The lids close cleanly and the jaw opens without tearing. There are no teeth or tongue inside.
- The hands are one joined form, and the shoulders slope like the picture.
- The skirt is too pink, and the hands are tan instead of green.
- The detailed face paint stops at the temple, so the side of the head looks plain and blurry.
- Skin pokes through the big toenails, and the shoulder plate is one smooth dome without its lower layer.

## The agent's own notes

### Ogre gatekeeper

**49,934 triangles** in the exported GLB. One skinned mesh, one double-sided material, 87 joints and at most four influences per vertex. Rest height is 2.724 m.

#### Playback

Press Space in Blender to preview **Walk**. The timeline plays frames 1–36 at 24 fps. Frame 37 repeats frame 1. Loop the 1.5 s clip in game and move the character forward at about 0.68 m/s for planted feet. The root stays in place. Toggle viewport overlays with Shift+Alt+Z to see the armature.

#### Build

I modeled the continuous body, face, individual digits, layered cloth and hardware from the supplied turnaround with custom mesh scripts and Blender 5.2. I projected paint from the sheet, including the face portrait, and filled unseen areas with procedural detail. The packed maps are 3072² base color, 2048² tangent-space normal and 1536² combined occlusion, roughness and metallic. Relief comes from texture heights and occlusion from the modeled surfaces.

I used one lantern on his right and one key ring on his left, hung toward the front. The rear drawing shows both again, so the straight rear view differs. The lantern uses painted panes. The beard is modeled in locks and the hems are cut into the mesh.

#### Checks and limits

I reopened the working file, reimported the GLB, inspected the turnaround and tested the walk, blink, jaw, head turn, reach, crouch, twist and run poses. The walk endpoints coincide. Toe roll dips under the floor by up to 0.18 mm. Performance in the target engine is untested.

The rig uses FK bones. Pose the hem, armor and accessories with the limbs for new actions. Deep bends can cause cloth or strap intersections, and a hard head turn can push the beard into the sash. The mouth has a simple dark interior. Some surface shading is painted in, and the hems, fingers, ears and beard show less detail than the portrait up close.
