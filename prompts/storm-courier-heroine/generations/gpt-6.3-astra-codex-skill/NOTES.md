# GPT-6.3 Astra (workflow skill): build notes

- **Prompt:** [`storm-courier-heroine`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the 1,064-word workflow version of the skill.

## Approach

Forms built from cross-sections and curved strands, checked as dense clay renders, then sampled as lighter surfaces with extra loops at the joints. Shading, contact shadows and seams were baked into one 2048 texture. The eyes, nose and smile were sampled from the reference close-up. A separate mesh draws the ink lines.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [heroine.glb](heroine.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 43 script files. Paths were replaced with `/path/to/heroine`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the lowest foot stays on the ground.
- Every vertex is weighted, with at most three bones each.
- Hands do not touch the bag or the legs in the walk.
- Nothing tore or collapsed in run, reach, crouch and twist poses.
- Three reviewers who did not know which build was which gave it 25.2 out of 40 on average.

What we saw:

- Left and right blink controls work and close cleanly.
- The hood, bag and boot soles are better modelled than in the other build.
- The braid goes nearly black from the side and back, because dark shading was baked into the texture.
- The front hair sits like a separate band in profile.
- There are dark smudges beside the pocket studs and faint streaks on the cheeks.

## The agent's own notes

### Heroine

**49,349 triangles** in the GLB. The character uses 37,102 and the optional ink silhouette uses 12,247. Two skinned meshes share a 47-bone rig. Each vertex has at most three bone influences. One 2048 × 2048 PNG is embedded in both files.

I built the forms in Blender 5.2.1 on the build host from custom cross-sections and curved strands, checked dense clay views against the supplied turnaround, then sampled lighter surfaces with extra loops at joints. I used the supplied portrait for the eyes, nose and smile, and baked the cel shading, contact shadows, seams and highlights into the color atlas. I chose a relaxed A-pose and a height of about 1.75 m including the hair.

#### Playback

Press **Space** in Blender. The in-place **Walk** plays frames 1–24 at 24 fps. Frame 25 repeats frame 1. In game, loop the one-second clip and start with forward motion of 1.04 m/s. Blender forward is −Y. Enable viewport overlays to see the selected rig. The lids object has independent `Blink.L` and `Blink.R` shape keys.

#### Limits

Keep backface culling enabled on the ink mesh and use unlit materials for the intended colors. The gaze and smile are painted. The braid and satchel have bones, with no collision simulation. Strong head turns or deep bends may need manual adjustments to prevent clipping. The bangs, fingers and folds show some faceting up close.

I reimported the GLB in a clean Blender scene, checked the textures, skinning, blinks and walk, and verified matching loop endpoints. I haven't tested a specific game engine.
