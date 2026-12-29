# GPT-6.3 Astra (new checklist, run 2): build notes

- **Prompt:** [`harbour-pilot`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the new 829-word checklist, ran its clipping script and used three outside reviewers, one after another.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [pilot.glb](pilot.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 28 script files. Paths were replaced with `/path/to/pilot`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the feet stay on the ground.
- Every vertex is weighted, with at most 4 bones each.
- In 24 sampled walk frames the rope dips into the clothes in 13, a loose hair strand in 4 and the upper sleeves meet the coat sides in 3.
- In a deep crouch and a run the leg comes through the front of the coat.
- Four reviewers who did not know which build was which gave it 28.6 out of 40 on average, and 6.5 out of 10 for the hands.

What they saw:

- The head holds up from every angle, with proper ears, soft hair and a clean blink.
- The fingers and thumb blend into the palm, and the nails are set in.
- The finger joints are painted as rings.
- The sleeve tops are puffed and stand above the shoulder line.
- Pale streaks show under the arms, and the rope looks like a flat slab from the side.

## The agent's own notes

### Harbour pilot

**49,670 triangles · 29,875 exported vertices · 70 joints · 1.74 m in boots**

#### Play and pose

In Blender, press Space over the timeline. **Walk** plays in place at 24 fps over frames 1–28. Frame 29 repeats first contact for interpolation. Loop the full 1.167-second GLB clip and move the character forward at **0.87 m/s**. The root stays fixed.

Use Rest Position for the reference stance. The hands follow the front and back drawings and turn inward for the walk. Enable overlays and In Front to see the bones. The portrait mesh has `Blink.L`, `Blink.R` and `Speak` shape keys.

#### Build and limits

I measured the supplied views and built the meshes, weights and gait from scratch with Python and Blender 5.2.1. I projected paint from the drawing, added knit, hair, rope and wear patterns, generated normals and baked occlusion.

Blender keeps 21 editable parts with packed 4K colour and 2K detail maps. The GLB shares one material across two skinned meshes with embedded 2K colour, 1K normal and 1K occlusion/roughness/metallic maps. I reimported it and verified the loop. Game performance is unmeasured.

- Close-ups show some texture stretch on the jaw and sleeves, angular hair and boot seams, and fixed painted highlights.
- Covered skin is omitted. Layers overlap at seams. The rope, loose hair and upper sleeves can brush adjacent surfaces during the walk.
- Cloth and gear use bones. Deep bends and overhead reaches may need manual adjustments to avoid clipping. Tight fists can overlap at the thumb. The mouth interior suits small openings.
