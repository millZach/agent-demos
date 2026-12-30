# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`clock-repairman`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** None. The skill was hidden from this run.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [clock.glb](clock.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 36 script files. Paths were replaced with `/path/to/build`, and older drafts the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- A good likeness in a light model. It carries two spanners and extra pouches, the palms have hard-edged colour patches, and the knee patches hardly show. The face does not move.
- The walk loops without a jump, the feet stay on the ground and every vertex follows a bone.
- It was not tested in a game engine.

## The agent's own notes

### Clockmaker

**39,834 triangles** · 55 joints · one skinned GLB mesh · three materials sharing one embedded 2048 × 2048 texture. Bind height is 1.83 m. Forward is −Y in Blender and +Z in glTF.

I modeled the turnaround in Blender 5.2.1 with shaped cross sections, tapered locks and separate fittings. I painted the face, fabric folds, palm lines and nails into the texture. Each bare forearm and hand is one continuous surface with three joints per digit. The working file keeps the outfit and tools separate.

#### Playback at 24 fps

Press Space for **Walk**. Frames 1–24 loop in place, with a closing key at 25. Use about 1.16 m/s forward movement in game.

For **Hands**, select the Clockmaker armature, switch actions in the bottom Action Editor and set the playback end to 73. Both hands hold each pose for 12 frame intervals.

| Pose | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0–0.500 |
| Fists | 21–33 | 0.833–1.333 |
| Point | 41–53 | 1.667–2.167 |
| Relax | 61–73 | 2.500–3.000 |

#### Decisions and limits

I used separate front and rear spanners and shortened the rear coil slightly. The face and lens glints are fixed. There is no outline shader. Tool mounts overlap the clothing, and extreme poses may clip. Both clips were checked after GLB import in Blender. Performance in the target game is untested.
