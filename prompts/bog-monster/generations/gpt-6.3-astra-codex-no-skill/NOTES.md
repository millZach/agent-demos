# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`bog-monster`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** None. The skill was hidden from this run.

## Deliverables

- [Interactive viewer](index.html) with the walk and the attack
- [bog.glb](bog.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 26 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Skin colour, bark plates and back fins close to the drawing, a fist that closes and a convincing roar. The fingers look plugged into the palm, the teeth are thin, and the right forearm passes through the body for a moment after the swipe.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Bog

Choose **Attack** or **Walk** in Blender’s scene selector and press Space. Both scenes share mesh and armature data. Enable viewport overlays to see bones. F12 renders a lit preview.

**47,704 triangles** · 63 joints · one skinned mesh · two materials · about 2.9 m tall. The GLB embeds 2K color and normal maps plus 1K roughness. Each vertex follows at most two bones.

I fitted mesh cross-sections to the sheet, modeled the plates, face, claws, moss and fungi, then combined detail from the supplied painting with generated scales, keratin grain and baked contact shadows. I put the scar on the creature’s right and five mushrooms on its left. The four amber eyes have a little emission.

Both clips run in place at 24 fps. **Walk** loops over frames 1–33, repeating the first pose at 33. Move forward at about 0.76 m/s to match the planted feet. Blender frame 1 is time zero in the GLB.

#### Attack

| Frame | Pose |
| --- | --- |
| 1 | Relaxed stance |
| 7 | Crouch and load the legs |
| 13 | Rise, lifting both arms |
| 18 | Rear back with claws spread |
| 22 | Full roar, jaws open 54° |
| 25–26 | Hold and draw the right arm back |
| 28–30 | High windup, left fingers closing |
| 32–33 | Start right swipe, left fist closed at 33 |
| 34–35 | Claws sweep through the target |
| 36–38 | Follow through across the body |
| 40–42 | Weight low, fist held |
| 44–48 | Unwind and release the fist |
| 51–53 | Rise past neutral, close jaws |
| 56–61 | Arms, tail and moss settle |
| 65 | Opening stance |

#### Limits

The sheet omits the tail from the front and varies its height between views. I curled it right, visible between the legs. The mouth interior and undersides are inferred. Overlapping plates and moss can clip in deep bends. I checked both clips in Blender and against the exported skin. Target-engine performance is untested.
