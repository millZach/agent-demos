# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`swamp-gecko`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** The skill was hidden, and the session log has no mention of it.

## Approach

Scripted mesh rings shaped into a low, round body, with the markings painted into one 1024 texture by code. No separate high-detail sculpt and no normal map.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [gecko.glb](gecko.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 36 script files in their original folder layout. Paths were replaced with `/path/to/gecko`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap between the last and first frame.
- Every vertex is weighted, with at most four bones each.
- Two reviewers who did not know which model made it gave it 28.8 out of 40 on average. Its ranks were 3rd and 4th of five.

What we saw:

- It cannot blink.
- The head is a separate piece from the body.
- Toes on a foot curl together.
- It has the smallest file of the five.

## The agent's own notes

### Pip the swamp gecko

Press **Space** in Blender to play **Walk**. Frames 1–32 loop at 30 fps. Frame 33 closes the GLB cycle. Enable looping in the game and move Pip forward **0.1968 m per cycle** (0.1845 m/s at 1×). The root stays in place. Forward is −Y in Blender and +Z in glTF.

I modeled Pip from scratch in Blender 5.2.1 with scripted mesh rings, shaped the mouth and toe pads, and painted a custom UV atlas procedurally. I chose a low, round belly and broad grin. The gold-tipped tail and bobbing water lily make Pip recognizable from behind. The lily is removable. Pip measures about 82 cm front to back at rest.

**Game model** — 13,828 triangles, 9,027 exported vertices, three meshes, two materials and one embedded 1024 × 1024 PNG. The GLB uses 34 joints with at most three weights per vertex.

**Posing** — Select Pip, enter Pose Mode and enable Viewport Overlays. Move the paw rings and diamond bend controls. Rotate the toes, spine, tail, jaw, eyes and flower. The GLB contains the baked motion. The eight IK helpers and preview studio stay in Blender.

**Limits** — Toes curl together per foot. Eye glints are painted. Extreme poses can stretch the markings or clip the lips, shoulders or lily. I checked every frame against the exported model and a fresh Blender import. Performance in the target game is untested.
