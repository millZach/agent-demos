# GPT-6.3 Astra (no skill, run 2): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** None. The skill was hidden from this run.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 32 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with no skill. The lightest of the eight, with no ink outline and a face that does not move.
- Two reviewers who did not know which build was which gave this setup 4.4 out of 10 for hands and 6.3 for everything else, averaged over its two runs.
- It was not tested in a game engine.

## The agent's own notes

### Kite flyer

**33,996 triangles** in the GLB. One skinned mesh, one material, one embedded 2048 × 2048 colour atlas and 54 bones. Up to four bone influences per vertex.

I built the character from scratch with Python and Blender 5.2, using the supplied turnarounds for proportions and the portrait for the face. I chose a height of 1.80 m including the hair. The swept locks, collar, cuffs, pockets, reel, pouch and boot laces are geometry. I drew the eyes, smile, fold shadows, palm creases and nails on the atlas. Each bare forearm flows into a continuous hand mesh with three bones per digit.

#### Playback at 24 fps

**Walk** is active in Blender. Play frames 1–24. Frame 25 repeats frame 1 for the exported one-second loop. The root stays in place. Move the character forward at about 1.26 m/s to match the stride.

**Hands** runs for three seconds. Choose it in the Action Editor and set the scene end to 73. Both hands hold each pose for half a second.

| Pose | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0.00–0.50 |
| Fists | 21–33 | 0.83–1.33 |
| Index fingers pointing | 41–53 | 1.67–2.17 |
| Relaxed | 61–73 | 2.50–3.00 |

#### Checks and limits

I reimported the GLB and compared both clips frame by frame with the saved Blender file. The expression and hair are fixed. The profile fringe and trouser folds differ slightly from the drawing. The GLB relies on game lighting for shading and has no silhouette outline pass. Extreme poses beyond these clips may cause clipping around the belt gear and layered clothes. I haven't tested it in the target game.
