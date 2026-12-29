# GPT-6.3 Astra (improved skill): build notes

- **Prompt:** [`swamp-gecko`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the improved skill.

## Approach

Scripted surfaces refined in clay renders, sampled again at low resolution with loops at the joints, then baked.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [gecko.glb](gecko.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 14 script files in their original folder layout. Paths were replaced with `/path/to/gecko`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap between the last and first frame.
- Every vertex is weighted, with at most four bones each.
- Two reviewers who did not know which model made it gave it 28.0 out of 40 on average. Its ranks were 4th and 3rd of five.

What we saw:

- The jaw, lids, tongue, toes and eight tail segments all move.
- The edge around the eye is ragged up close.
- The model is made of 53 separate pieces, and seams can show in extreme poses.
- It is the largest file of the five.

## The agent's own notes

### Mallow, a swamp gecko

I gave Mallow a round belly, a broad grin and oversized amber eyes. The pink water lily, gold spots and orange tail tip keep the character easy to follow from behind. I assumed a third-person camera and a creature about 55 cm long.

I built the shapes in Blender 5.2 with scripted surface modeling, refined them in clay and sampled the same surfaces at lower resolution with loops at the joints. Scale relief went into a tangent-space normal map. I painted the markings procedurally and baked ambient occlusion from the dense model.

- **13,596 triangles** in the GLB, 8,575 exported vertices, one skinned mesh and one material. The three embedded 2048² maps hold color, normals and packed occlusion/roughness/metallic.
- **Walk** runs in place at 30 fps. Press Space in Blender to play frames 1–32. Frame 33 repeats frame 1. Loop the 1.067 s clip in-game and move 8.2 cm per cycle at native scale. Forward is −Y in Blender and +Z in glTF.
- **Rig** has 51 bones and at most three influences per vertex. Toggle overlays with Shift+Alt+Z in Layout, then use Ctrl+Tab for Pose Mode. The walk uses baked rotations and pelvis motion. The eyes, lids, jaw, tongue, toes, flower and eight tail segments can all be posed.

I checked the exported poses against the original in a clean Blender scene. The layered parts can show seams in extreme poses, and the painted eye highlights stay fixed to the irises. Engine performance and lighting remain untested.
