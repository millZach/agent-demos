# GPT-6.3 Astra (checklist, run 1): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the checklist.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 34 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with the checklist. Ink outlines and moving hair, but flat palms up close.
- Two reviewers who did not know which build was which gave this setup 5.4 out of 10 for hands and 7.1 for everything else, averaged over its two runs.
- It was not tested in a game engine.

## The agent's own notes

### Kite flyer

I built the mesh and rig in Blender 5.2 from the supplied turnaround. I used the portrait for the face and fringe, the profile for depth, and the front view for the arm spread and belt layout. Each bare forearm continues through the palm into five jointed digits. The hair locks, rolled cuffs, pockets, reel and laces are modeled. Hidden anatomy under clothing is omitted.

The GLB has **48,112 triangles** including 22,278 for the ink outlines, 64 bones, at most four weights per vertex, and one embedded 2048 × 2048 painted atlas. The character stands about 1.81 m tall. Keep backface culling and KHR_materials_unlit enabled for the drawn look.

#### Playback at 24 fps

**Walk** loops in place. Press Space in Blender to play frames 0–23. Frame 24 repeats frame 0. Move the game character forward at about 1.10 m/s at normal playback speed.

**Hands** plays once over three seconds. In Blender select the Kite armature, switch Walk to Hands in the bottom Action Editor and set the scene end to 72.

| Both hands | Hold frames |
| --- | --- |
| Open wide | 0–12 |
| Fists | 20–32 |
| Point with index fingers | 40–52 |
| Relax | 60–72 |

#### Limits

The views disagree on wrist rotation and gear placement. Fingers overlap more in profile, the reel is visible from the pouch side, and the pouch flap faces forward. Close up, the palms look flatter, the hair tips and folds more angular and the boots a little bulkier than in the painting. Hair, strap ends and clothing layers overlap at their attachments. Deep crouches and high reaches can pinch fabric or push gear into the thighs. Adjust the pouch and reel bones for those poses. When making new grips, lead the opening with the thumb to keep it clear of the index finger.

I reimported the GLB and checked both clips and the packed Blender file. Performance and appearance in the target game engine remain untested.
