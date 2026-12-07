# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-murmur-game`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# MURMUR: notes

Entry: claude-fable-5-2, reasoning effort xhigh. Model Gauntlet v1, event 3 of 5.

## Files

- `index.html`: the whole game, one self-contained file (Three.js r187 from the jsDelivr import map, nothing else loaded).
- `murmur-demo.mp4`: the whole `?demo=1` run, 1920x1080, 60 fps, H.264 yuv420p, AAC, faststart.
- `src/`: the source fragments `index.html` is built from (`node tools/build.mjs` concatenates them into the one file).
- `tools/`: capture and test harness (headless Chromium driver, frame capture, perf, screenshots).
- `shots/`: the review screenshots from each round.

## What I built

**The flock.** 20,000 starlings, simulated every frame on the GPU as boids.

- WebGPU path: three compute passes per frame. Clear a hashed uniform grid, bin every bird into it with atomics (131,072 cells, 16 birds a cell), then run the boid kernel: each bird reads the real neighbours in the 27 cells around it and applies separation, alignment and cohesion, plus steering toward the cursor.
- A full cell is weighted up to stand for everyone in it, so a packed flock still pushes back with the right force.
- WebGL2 fallback path (`?webgl=1`, or automatic when WebGPU is missing): the same kernel through transform feedback, with 96 sampled neighbours per bird per frame, because transform feedback has no atomics.
- Each bird also avoids the height field (terrain, towers, canyon walls), turbine towers and blades, and power lines by itself. A bird that touches any of them, or is inside a falcon's strike, becomes a falling, tumbling body and is gone for the level.
- Each bird is an instanced 15-triangle mesh. It banks from its own sideways acceleration, and its wingbeat rate follows its own speed.
- Far birds grow to a few pixels and fade in proportion, so the distant flock reads as smoke that darkens where it overlaps. A far bird's darkness follows the wing area it really shows, so a banking turn shows as a dark band moving through the flock.
- PACK, BLOOM and SPLIT change the kernel's parameters (speed, spacing, the shape the flock holds, how hard it flees a falcon); the shapes themselves come out of the simulation.

**Threats.** Falcons patrol, hang ahead of the flock, then stoop head-on at three times its speed at the densest part. They commit to a line; BLOOM or SPLIT after that opens the flock around the line. Turbines (40, turning, collided with at their true blade angles), power lines, glass towers, canyon walls. Gusts shove the flock sideways. In level 4 lightning strikes beside the flock and scatters it.

**Levels.** Four, each a route from a day roost to a night roost through gates of light, with insect swarms and falcon territory.

1. Reed Marsh at dusk: 6 gates, one falcon, a wooded gap that teaches PACK, swarms that teach BLOOM.
2. Coastal Wind Farm: 10 gates, 40 turbines, crosswind gusts, two falcons, one needle's eye between two rotors.
3. Glass City at blue hour: 8 gates, street canyons, power lines, the flock mirrored in the facades, three falcons.
4. Storm Canyon: 7 gates, a slot canyon in rain, lightning, gusts, four falcons, and a final gap for a PACKED flock.

**Presentation.** Procedural sky (three-band gradient, low sun, two cloud layers lit from below, haze that everything fades into), water that mirrors the sky and the flock, reeds, rain and turbine blades that answer the flock's wake, a chase camera that pulls back for BLOOM and drops in behind the spear for PACK with radial blur and a wider field of view, a slow-motion cut to ride behind a stooping falcon, and a roost funnel under the level-cleared card.

**Audio.** All synthesized with the Web Audio API in `MurmurAudio`: wing noise that follows density and speed, chirp beds, falcon cry, stoop whoosh, wind, turbine hum, rain, thunder, gate chimes, swarm swell, and an ambient pad that follows flock size and ducks out in slow motion. The same graph renders in an OfflineAudioContext for the video.

**Demo.** `?demo=1` plays level 4 from a pre-recorded input track (`src/55-demotrack.js`, one entry per 1/60 s frame: steering target and PACK, BLOOM, SPLIT buttons) on a fixed seed and fixed time step.

## Controls

Mouse steers. Hold left click to PACK, hold right click to BLOOM, Space to SPLIT. `1` to `4` pick a level, `R` retries, `Esc` returns to the menu, `M` mutes, `T` switches cursor steering off and on, `H` hides the HUD.

URL switches: `?demo=1`, `?level=N`, `?auto=1` (scripted hand flies any level), `?nosteer` (cursor steering off), `?webgl=1` (force the WebGL2 fallback), `?birds=N`.

## Measured

Machine: <build-host>, NVIDIA GeForce RTX 4060 (desktop card, 8 GB), Chromium 152 headless, WebGPU on Vulkan (adapter `nvidia lovelace`, not a fallback adapter), 1920x1080, **20,000 birds**.

**Frame rate, `?demo=1` in realtime** (`node tools/perf.mjs --url "?demo=1" --seconds 34`):

| Run | Average | Median frame | 99th percentile | Frames over 20 ms | Worst frame |
|---|---|---|---|---|---|
| about 03:19, vsync on | 60.0 fps | 16.7 ms | 16.8 ms | 0 of 2,040 | 16.8 ms |
| 03:38, vsync on, final build | 57.8 fps | 16.7 ms | 16.8 ms | 4 of 1,908 | 900 ms |
| about 03:19, vsync off | 445 fps | 1.8 ms | 7.9 ms | 13 of 15,147 | 36 ms |

- Headless Chromium caps animation frames at 60 Hz, so 60 fps is the ceiling of the vsync rows. With the cap off the game averages 2.2 ms a frame, about seven times faster than 60 fps needs.
- The 03:38 run, and one at 03:37 that averaged 43.8 fps with a 1.1 s stall, were taken while another job's Blender render was using this machine (load average 10 to 11 on 16 cores, swap in use). The median and 99th percentile stayed at one 60 Hz frame; the stalls are the few frames in the right-hand columns. I could not get a quiet machine again before finishing, so the clean 03:19 row is from an earlier build with the same simulation and rendering cost.
- Level 2 with all 40 turbines, vsync off, under that same load: 251 fps average, median 3.3 ms.
- WebGL2 fallback (`?webgl=1`, ANGLE on the same card): the demo clears, 1.0 to 1.9 ms per simulated and rendered frame in stepped mode.

**Console.** Every harness run on WebGPU ended with 0 page errors and 0 warnings. The WebGL2 run logged 8 driver performance warnings about pixel readback (from the screenshot grabs), no errors.

**Finish criteria, and how each was checked**

1. *Opens with no console errors, 60 fps, 20,000 birds.* Above.
2. *Real neighbour simulation.* `?level=1&nosteer` for 45 s on the final build (`shots/nosteer/sheet.jpg`): with cursor steering off all 20,000 birds stayed together as one cloud (extent stayed within 18 to 28 m by 7 to 15 m by 5 to 9 m RMS), flew about 860 m, turned round at the edge of the world, flew back and turned again. In the frames taken during the turns the flock changes shape and is unevenly dark, with a dense dark lobe on one side. I judged this from twelve stills, not from watching it move, so "turns in waves" is supported by the stills and the kernel, not by my having seen the ripple travel.
3. *PACK, BLOOM and SPLIT change shape and speed, and each is needed.* `node tools/playtest.mjs` drives real mouse and key events: cruising 50 m/s; PACK 86 m/s and half the width; BLOOM 24 m/s and three times the width; SPLIT tears the flock and it rejoins. Level 4 with the scripted hand:

   | Run | Birds lost | Time (par 30.0) | Stoops dodged | Rating |
   |---|---|---|---|---|
   | everything | 328 | 23.7 s | 1 of 1 | One Mind |
   | no PACK | 5,244 | 31.9 s | 2 of 4 | Together |
   | no SPLIT | 817 | 23.8 s | 0 of 1 | One Mind |
   | no BLOOM | 663 | 21.6 s | 0 of 1 | One Mind, but no feeding |

4. *All four levels can be cleared.* The scripted hand (`?level=N&auto=1`) cleared each one on the final build:

   | Level | Gates | Time | Par | Birds lost | Stoops dodged |
   |---|---|---|---|---|---|
   | 1 Reed Marsh | 6 of 6 | 78.0 s | 90 | 9 | 1 of 1 |
   | 2 Coastal Wind Farm | 10 of 10 | 87.5 s | 96 | 23 | 2 of 2 |
   | 3 Glass City | 8 of 8 | 62.4 s | 74 | 2,541 | 1 of 3 |
   | 4 Storm Canyon (`?demo=1`) | 7 of 7 | 23.7 s | 30 | 317 to 582 | 1 of 1 |

   A person has not played them. The mouse and keyboard path is covered by the playtest in item 3 only.
5. *Falcons, bird loss, feeding, slow motion, roost funnel.* All appear in the demo run and in `shots/`. Feeding bringing birds back showed in an earlier level 1 run: 26 lost before the second swarm, 0 after it. In the demo the flock has lost nothing when it reaches the swarm, so the swarm is swallowed but no birds return.
6. *murmur-demo.mp4.* ffprobe on the final file: H.264 High, yuv420p, 1920x1080, 60/1 fps, 1,863 frames, 31.05 s, 23.1 Mbit/s, bt709 tv range; AAC 48 kHz stereo 193 kbit/s; `moov` before `mdat` (faststart); 86.3 MB. Proof of the hardware GPU is in `tools/gpucheck.txt`. Audio measures -14.8 LUFS integrated, true peak -2.9 dBFS. Encoded luma (video range): first frame 99, average 101.5, darkest frame 73.5; 8 frames (0.13 s) sit below 78, all while the falcon is inside the flock and birds fill the frame. I looked at a contact sheet cut from the encoded file (`shots/final/sheet.jpg`).
7. *NOTES.md.* This file.

**Review rounds.** Seven rounds of capture, look, fix on level 4 (`shots/r0` to `shots/r7`), plus one each on levels 1 to 3, the WebGL2 fallback and steering-off. The main things each round changed: haze and washed-out light (r0); the flock collapsing to a thread, falcon kills, camera (r1); bird visibility from behind, storm palette, card position (r2, r3); sky, steering squeeze, lightning bolt not reaching the ground (r4, r5); flock density, falcon bite, final gap width (r6, r7).

## Decisions I made

- **Three.js r187**, the newest release on npm when I built, pinned in the import map (`three/webgpu` and `three/tsl`). All shaders and compute kernels are written in TSL.
- **Source in fragments, shipped as one file.** I wrote the game as `src/*.js` and a template; `tools/build.mjs` joins them into `index.html`. Only `index.html` is needed to play.
- **Neighbour search.** A hashed grid built with atomics on WebGPU; sampled neighbours on the WebGL2 fallback. Brute force over 20,000 birds would be 400 million pairs a frame.
- **One creature.** On top of the boid rules each bird feels a soft ellipsoid around the flock's centroid, whose size depends on PACK, BLOOM or neither. That term is global; separation, alignment and cohesion are local, between real neighbours.
- **Scale.** Birds are drawn about three times life size (1.3 m wingspan) so 20,000 of them read on a screen. Speeds are 24, 50 and 86 m/s for BLOOM, cruising and PACK.
- **Mouse.** The cursor works like a stick: its offset from the screen centre sets how hard the flock turns and climbs.
- **CPU view of the flock.** The position buffer is read back every frame (320 KB) for the count, centroid, extents and densest spot. Camera, gates, falcons and the HUD use that.
- **Falcons** attack head-on along the flock's line of flight and commit to a straight line 0.42 s before impact. That is when slow motion (quarter speed) and the falcon camera start. A stoop counts as dodged when it takes fewer than 150 birds.
- **Ratings.** One Mind: cleared under par. Together: cleared over par. Scattered: not cleared (fewer than half at the roost, or the flock below a tenth at any time). Par times are set a little above the scripted hand's times.
- **Feeding.** Each swarm calls back up to 900 lost birds.
- **HUD in a 2D canvas** over the game canvas, so the capture contains it.
- **Slow motion has soft framing bands, not black bars,** and level 4 is exposed up a little, to keep the video from going near-black.
- **Capture method.** The video is not a realtime screen recording. Headless Chromium renders on the RTX 4060 through Vulkan; the game is stepped one 1/60 s frame at a time and each frame is read straight off the WebGPU canvas texture, with the HUD canvas composited on top. The sound is the game's own audio engine, rendered offline from the per-frame state and events logged during that same run, then muxed by ffmpeg. Realtime frame rate is measured separately (below).
- **Shared render lock.** I did not take the lock file that lives outside this folder, because the brief limits me to this folder. I checked GPU load before long runs and ran one job at a time.
- **Helpers.** Two forks of myself (same model, same effort) built the capture harness and the audio engine while I planned the game. I wrote the rest.

## What was hardest

- **Keeping the flock a believable density.** The first PACK collapsed into a thread. Each grid cell holds 16 birds, a packed cell held about 150, so every bird saw a tenth of its neighbours and separation faded exactly when it was needed. The fix was to weight a full cell up to its true count, make separation stiffen sharply at close range, and keep it out of the acceleration clamp.
- **Steering without squeezing.** Steering every bird at one point funnels the flock onto that point. Birds now share one heading toward the target, and the front of the flock answers first.
- **Far birds.** A bird seen from behind is two edge-on wings: nothing to rasterize. Below about 20 pixels of wingspan a bird turns its wings toward the viewer, grows to a minimum size and fades by the area it would really show.
- **A fair SPLIT.** A split only saves you if the gap contains the falcon's line. That decided how falcons attack (head-on, along the line of flight) and when they commit.
- **Capturing from a real GPU with no screen.** Under the flags that give headless Chromium the RTX 4060, `drawImage` of a WebGPU canvas returns black. The harness reads the canvas texture directly.

## Known issues

- **Frame rate is measured on this machine's desktop RTX 4060 only.** I had no laptop GPU to test on. The headroom figure above is the evidence I can offer for a mid-range laptop card; it is not a measurement on one.
- **The demo is not bit-exact.** Seed, inputs and time step are fixed, but the order in which the GPU bins birds into grid cells varies, so the number of birds lost in level 4 differed between runs (317 to 582 in my runs) and the stoop, strike and roost frames moved by a frame or two.
- **PACK is not a hard lock on level 4.** Without it the scripted hand still cleared, losing 26% of the flock and missing par. The final gap punishes an unpacked flock; it does not stop it.
- **BLOOM is not needed to clear level 4.** It is the only way to feed, and one of the two ways to dodge a stoop.
- **Level 3 is rough on the flock.** Even the scripted hand loses about 13% to facades and wires, more than in level 4.
- **The flock's outline is tidy.** The soft ellipsoid that holds the flock together gives it a regular egg shape in steady flight. Banding and deformation show mostly while it turns, splits or is struck.
- **WebGL2 fallback is coarser.** With sampled neighbours a BLOOM spreads less and separation is softer. It plays and clears the demo, but the WebGPU path is the real one.
- **Reflections are a projection, not ray-traced.** The flock is mirrored onto water and onto the two facades of the street it is in. Other objects are not mirrored; water and glass otherwise reflect only the sky.
- **Wake responses are built but not checked one by one.** Reeds bend away from a low flock, rain is dragged and thrown aside around it, water ruffles beneath it and turbines spin faster as it passes. I saw the flock's reflection on water and on the glass facades in screenshots (`shots/l3b/sheet.jpg`); I did not isolate the reed, rain or turbine response in a screenshot.
- **The menu's level list sits over the attract flight,** so the flock can pass behind the text.
- **Light is baked.** Terrain shadowing is computed once per level; the flock casts no shadow.
- **Audio was balanced by meters and spectrograms.** Nobody listened to it, including me.
- **Mouse only.** Two buttons are needed. No touch or gamepad input.
- **The level-cleared card covers the lower part of the funnel** while the birds are still pouring.
- **Level load blocks for a second or two** while terrain is built on the CPU.
- **Small HUD labels** (gates, par, level name) are thin at 1080p.
- **Level 1 has a quiet last stretch:** about seven seconds between the last gate and the roost.
