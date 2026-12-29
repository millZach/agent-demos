# GPT-6.3 Astra (new checklist, run 1): build notes

- **Prompt:** [`harbour-pilot`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the new 829-word checklist, ran its clipping script and used three outside reviewers, one after another.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [pilot.glb](pilot.glb), the finished model with textures, skeleton and walk
- [viewer.glb](viewer.glb), the same model with its textures packed smaller without loss, for the web viewer
- [src](src), the run's own 33 script files. Paths were replaced with `/path/to/pilot`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the feet stay on the ground.
- Every vertex is weighted, with at most 4 bones each.
- In 24 sampled walk frames the upper sleeves meet the coat sides in 24, the trouser legs touch in 19 and the spyglass dips in 8.
- In a deep crouch and a run the leg comes through the front of the coat.
- Four reviewers who did not know which build was which gave it 24.9 out of 40 on average, and 5.5 out of 10 for the hands.

What they saw:

- The nails are well shaped and the rope coil is the most believable of the four.
- A hard colour line shows where the fingers and thumb join the palm.
- Hair paint fades over the temples so it looks see-through, and the loose strands look like thick worms.
- A raised line crosses the top of each sleeve.
- The boots have a raised tongue and lumpy heels.

## The agent's own notes

### Harbour pilot

**46,628 triangles · 67 bones · 1.73 m.** Built from scratch in Blender 5.2.1 with scripted quad surfaces, shaped facial features and continuous palm-to-finger topology. I blended projections of the supplied painting with custom fabric, salt wear and metal finishes. The GLB has two skinned meshes, one material and three embedded 2048² textures. Relief comes from painted height detail, with ray-cast occlusion packed alongside roughness and metalness.

Press **Space** in Blender to play `Walk`. Frames 1–32 loop at 30 fps, with frame 33 matching frame 1. In game, loop 1.0667 seconds and move forward at 0.90 m/s. The Blender file keeps parts editable. Enable overlays to see the skeleton. Eye, jaw, finger, boot toe and gear bones use FK. Blink.L and Blink.R are shape keys.

**Known limits**

- I followed the front and back palm orientation. Hands appear edge-on in profile. A tight fist can pinch the thumb web and square off the knuckles.
- The jaw and neck are fuller, eyes softer, hair chunkier and rope farther forward. Knit detail, cloth folds, teeth and boot seams are simplified. Painted shading remains, and brass and cuffs can look brighter.
- Hidden skin is omitted. Sleeves, trouser tops, boot panels, vent and gear overlap at joins. Cloth is keyed. Deep crouches, twists or reaches can require clearance adjustments.
- Verified Blender playback and GLB reimport. Target game performance and lighting are untested.
