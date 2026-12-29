# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`storm-courier-heroine`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** The skill was hidden, and the session log has no mention of it.

## Approach

Custom mesh sections and swept hair locks, rigged and animated by script. The face, folds and highlights were painted into one 2048 texture by code. Reversed shells around the model draw the ink lines.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [heroine.glb](heroine.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 24 script files. Paths were replaced with `/path/to/heroine`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the lowest foot stays on the ground.
- Every vertex is weighted, with at most three bones each.
- Hands do not pass through the bag or the legs in the walk.
- Nothing tore or collapsed in run, reach, crouch and twist poses.
- Two reviewers who did not know which build was which gave it 27.3 out of 40 on average.

What we saw:

- The face, line work and hands are the closest to the drawing.
- She cannot blink, and her expression is fixed.
- The bag strap stands off the shoulder and back.
- In profile the hair juts to a point at the back.
- A few orange triangles show on the black collar.
- In one frame of the walk the trouser legs brush each other.

## The agent's own notes

### Heroine

I built the figure from the supplied turnaround with custom mesh sections and swept hair locks, then rigged and animated it in Blender 5.2. I used the close-up for the painted face and inferred depth, hidden seams and the satchel attachment from the other views. Rest height is about 1.67 m including the raised hair strand.

The GLB has **39,922 triangles** including the outlines, one skinned mesh, 47 bones and one embedded 2048 × 2048 color atlas. Keep backface culling and the unlit material enabled. Reversed shells draw the ink contours.

Press Space in Blender to preview **Walk**. Frames 1–32 play at 30 fps. Frame 33 repeats frame 1. The exported 1.067 s loop stays in place for a controller moving at about 1 m/s. Toggle overlays to see the bones.

I reimported the GLB and checked all walk keys against the working file. The face has a fixed expression. The braid, collar, strap and bag overlap in places and may clip in wider poses. Shading is painted. Target-engine performance is untested.
