# GPT-6.3 Astra (checklist skill): build notes

- **Prompt:** [`storm-courier-heroine`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the 587-word checklist version of the skill.

## Approach

Measured the turnaround, then built the meshes from cross-sections and curves by script. Face and clothes were painted by code into one 2048 texture, with only the clean shadows the style would draw. Seven face shapes cover blinks, gaze and mouth opening.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [heroine.glb](heroine.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 38 script files. Paths were replaced with `/path/to/heroine`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the lowest foot stays on the ground.
- Every vertex is weighted, with at most three bones each.
- The left fingertips brush the trouser pocket in 2 of 24 sampled walk frames.
- Nothing tore or collapsed in run, reach, crouch and twist poses.
- Three reviewers who did not know which build was which gave it 32.7 out of 40 on average.

What we saw:

- All three reviewers ranked it first.
- The hair keeps its rounded shape and layered locks from the front, side and back.
- Blinks, four gaze directions and an open mouth all work.
- The trouser shadows look blotchy next to the drawing.
- The chin is blunter than in the drawing, and the collar edges are a little ragged.

## The agent's own notes

### Courier

**45,290 triangles** including the ink outlines. The GLB has two skinned meshes, a 61-bone FK rig, seven facial shapes and one embedded 2048 × 2048 PNG. Height is 1.76 m including the hair.

**Walk** runs in place. Press Space in Blender to play frames 0–31 at 30 fps. Frame 32 repeats the starting pose in the GLB. Move forward at **1.18 m/s** for a 1.26 m stride. Forward is −Y in Blender and +Z in glTF.

I measured the turnaround, built the meshes from cross-sections and curves with Python and Blender 5.2, painted the face and clothes on a shared texture and keyed the walk. The working file keeps the parts separate and the texture packed. Enable viewport overlays to see the bones. The Portrait mesh controls blinks, gaze and mouth opening.

Keep unlit shading and backface culling enabled for the outlines. For a fresh glTF export, include frame 32 and connect the texture through a Background node to Material Output in place of the Cycles backface mix.

Hair tips, folds and boot tread are angular up close. Clothing replaces hidden anatomy. The neck and wrists overlap at the joints. Extreme expressions can stretch the illustrated features, and large poses may need manual hair and satchel adjustments to avoid clipping.

I reimported the GLB in Blender. The loop closes exactly and all 33 sampled poses matched the working file within 0.004 mm. Performance in the target game is untested.
