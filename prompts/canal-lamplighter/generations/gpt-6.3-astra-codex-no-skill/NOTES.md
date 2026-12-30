# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`canal-lamplighter`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** None. The skill was hidden from this run.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [lamp.glb](lamp.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 29 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- A pretty face and the right outfit in a light model. The fingers are plain tubes with almost no nails, the thumb floats over the fist, and the leg goes straight through the coat when it bends far. The face does not move.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Lamplighter

**42,984 triangles** · 64 bones · one skinned GLB mesh · two materials · one embedded 2048 × 2048 PNG

I built the meshes in Blender 5.2 from the supplied turnaround. I traced the expression as original vector artwork, shaped the hair in tapered locks and painted the cloth shadows. Each forearm, palm, finger web and thumb forms one continuous skin. Keep vertex colors enabled alongside the texture. The lantern glass uses emission.

I chose a height of 1.806 m including the ponytail and a resting pose based on the front view. The roll sits diagonally on her left rear hip. The lamp hangs on her right. The rig uses forward kinematics with three joints per digit and secondary bones for the coat, sash, lamp and ponytail.

#### Playback at 24 fps

**Walk** is an in-place, one-second loop. The Blender file opens on frames 0–23. Frame 24 repeats frame 0 in the action. Press Space to play.

**Hands** runs for three seconds. Select Vesper in the Outliner, choose Hands in the Dope Sheet’s Action Editor and set the scene end to 72. Both hands move together.

| Pose | Hold frames | Start time |
| --- | --- | --- |
| Open wide | 0–12 | 0.000 s |
| Fists | 20–32 | 0.833 s |
| Point | 40–52 | 1.667 s |
| Relax | 60–72 | 2.500 s |

#### Limits

The smile and gaze are painted and fixed. Hair locks and layered garments overlap at their joins. The coat opens wider during the stride than in the standing drawing. New poses may need manual adjustments to the cloth and gear. I tested both clips in Blender and after GLB reimport. Performance in the target game is untested.
