# Frozen Battle

## Goal
Create a 45-second, 16:9 science-fiction space battle short film made entirely in code with Three.js.

## Story & Pacing
A fleet fights above a ringed gas giant. While the flagship exchanges heavy broadsides with enemy warships, a slug from an enemy capital ship breaks the flagship and time freezes. The camera flies through the frozen wreck, time rewinds to ride the slug back to the capital ship that fired it, and then time releases so the battle plays out.

| Time (s) | Shot |
|---|---|
| 0-7 | The engagement (flagship broadside, turrets firing, enemy escort destroyed) |
| 7-14 | The kill (capital-ship slug strikes at 10 s), then time grinds to a stop |
| 14-21 | Frozen: fly into the hull break |
| 21-28 | Frozen: weave out and around the wreck past a fighter caught mid-blast |
| 28-36 | Rewind: reassembly, then ride the slug back to the enemy capital ship |
| 36-45 | Release: the shot fires (36-38.4 s), then cuts to the impact and explosion |

## Visual Direction & Technical Constraints
- Film realism inspired by *Rogue One*'s final space battle: hard sunlight, large readable silhouettes, intricate procedural hull detail, structured volumetric fire, debris, and drifting crew.
- Every ship, planet, ring, fire volume, debris field, and light is built from code at load time (no external 3D models or textures; Three.js + system fonts only).
- Pure function of the battle clock so any frame renders deterministically and time freeze/rewind/release is exact.
- Playable live in the browser via a static web server (`film/index.html`) and renderable to 1080p film with synchronized battle-clock audio.
