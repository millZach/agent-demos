# GPT-6.3 Astra (first skill): build notes

- **Prompt:** [`swamp-gecko`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the first version of the skill.

## Approach

A sculpt in Blender, a low-poly mesh with loops at the joints, then scales and shading baked from the sculpt.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [gecko.glb](gecko.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 35 script files in their original folder layout. Paths were replaced with `/path/to/gecko`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap between the last and first frame.
- Every vertex is weighted, with at most four bones each.
- Two reviewers who did not know which model made it gave it 23.8 out of 40 on average. Its ranks were 5th and 5th of five.

What we saw:

- There is no jaw bone, so the smile is fixed.
- Both reviewers ranked it last.
- This run led to the skill changes used in the later runs: list every moving part first, make the mouth a real opening, and test bends before unwrapping.

## The agent's own notes

### Ripple, the swamp gecko

**14,176 triangles** including the water lily. The GLB has one skinned mesh, 8,233 vertices, one material and 29 bones. Each vertex uses at most four weights.

I designed the lily and orange tail tip to stand out from behind. I sculpted Ripple in Blender 5.2, fitted loops around the joints, baked the scales and occlusion, and painted the markings procedurally. Both files embed 2048² color and normal maps and a 1024² occlusion, roughness and metalness map.

**Press Space in Blender** to play frames 1–32 at 30 fps. Frame 33 repeats frame 1. In game, loop `Walk` and move forward at 0.172 m/s. The in-place cycle lasts 1.067 seconds. Ripple measures about 1.05 m front to back and faces −Y in Blender, +Z in glTF.

Enable viewport overlays to see the rig. The Face mesh has separate left and right blink controls. The lily is removable in Blender. F12 renders the studio view.

The smile is fixed and each foot’s toes flex together. The walk assumes level ground. I checked the GLB against Blender across the cycle. Performance in the target game remains untested.
