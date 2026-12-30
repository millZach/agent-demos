# GPT-6.3 Astra (checklist and hand, run 1): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the checklist and used its ready-made hand.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [LICENSE.handy](LICENSE.handy), the MIT notice for the thumb poses. Keep it with the model. The hand shape comes from Blender Studio's Human Base Meshes (CC0)
- [src](src), the run's own 59 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with the checklist and its ready-made hand. A heavier fringe than the drawing.
- Two reviewers who did not know which build was which gave this setup 6.6 out of 10 for hands and 6.9 for everything else, averaged over its two runs.
- It was not tested in a game engine.

## The agent's own notes

### Kite flyer

I modeled the character in Blender 5.2, using the turnaround for proportions and the portrait for the face. Individual hair locks and layered clothing carry painted cel shadows. I adapted the skill’s CC0 Blender Studio hands, joined them to the forearms, painted the nails and creases, and adjusted the finger poses from Stewart Smith’s handy.js data. Keep the [MIT notice](LICENSE.handy) with the asset.

**40,585 triangles** including 17,604 for ink outlines. The 1.84 m character uses one skinned mesh, three materials, 64 bones, up to four weights per vertex and two embedded PNGs (2048² and 1024²). Keep unlit shading and backface culling enabled.

#### Playback at 24 fps

**Walk** opens ready to play in Blender. Press Space to loop frames 1–24. Key 25 matches key 1. Advance the character at 1.20 m/s in game. Enable overlays to see the rig.

**Hands** is a separate action. Select Kite, choose Hands in the Action Editor and set the scene end to 67. Each hold lasts half a second.

| Both hands | Blender frames | GLB seconds |
| --- | --- | --- |
| Open wide | 1–13 | 0.00–0.50 |
| Fists | 19–31 | 0.75–1.25 |
| Point | 37–49 | 1.50–2.00 |
| Relax | 55–67 | 2.25–2.75 |

#### Limits

I followed the front and rear arm positions, so the hand appears edge-on in profile. The fringe is heavier, curled fingers more angular and pockets broader from the side. Thin outlines can fade at distance. Walk has some overlap at the hair roots and inside the collar. Extreme poses can pinch the sleeves or bring the reel into the thigh.

I reopened the Blender file and reimported the GLB to check the loop, foot plants, gear clearance, finger contact and holds. Game performance and shading remain untested in the target engine.
