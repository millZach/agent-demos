# Claude Sonnet 5.6 (next) — Build Notes

- **Prompt:** [`gauntlet-deadlight-zombie-shooter`](../../prompt.md)
- **Model:** `claude-sonnet-5-6`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# DEADLIGHT - NOTES

Model Gauntlet v3, event 3 (game). Model: claude-sonnet-5-5, reasoning effort 30 (medium). Work folder: this directory.
Deliverables: `index.html` (the whole game, one file, 615 KB), `zombie-demo.mp4` (the `?demo=1` run, captured on the Colab G4), this file, `PROGRESS.md`.

Run it: open `index.html` (needs network once, three.js r0.187 is loaded from the jsdelivr CDN import map). `?demo=1` plays the scripted 30 s run. `?gl=1` forces the WebGL2 backend. `?bench=1&n=160` is the 160-zombie stress scene. Source is in `src/`, `node build.mjs` concatenates `src/FILES.txt` into `index.html`.

## What was built

DEADLIGHT is an original top-down 3D zombie shooter in one self-contained `index.html`. Everything is generated in code: geometry, textures, animation, effects, music and sound. No external assets, fonts, audio, mocap or AI generation. Three.js r0.187 is the only dependency.

- Renderer: `WebGPURenderer` with automatic WebGL2 fallback (`?gl=1` forces WebGL2). The scene renders into a half-float MSAA target, then a self-written post chain: 5-level bloom, vignette, film grain, chromatic aberration, exposure, grading, damage and low-health effects, all in TSL. Characters are instanced part meshes; particles are CPU-driven; lights come from a pool.
- Simulation (`src/40`-`45`): fixed 60 Hz, seeded mulberry32 RNG, no `Math.random`, own sin/cos/atan2/exp built from IEEE arithmetic so every JS engine gives the same bits. Pure JS, also runs in node (`tools/simload.mjs`).
- Navigation: flow fields on a 0.5 m grid (one to the nearest player, one to the latest noise), re-solved when the navigation grid changes (barricades, wrecked cars).
- Perception: sight (cone, range, line of sight against walls), sound (gunfire, explosions, running, breaking glass), light (the flashlight and fires draw the dead). The dark hides zombies from the player: they only show inside the flashlight cone, fire light or street light.
- Combat: bullets sweep against per-part hitboxes (head, torso, arms, legs); limbs come off, crawlers crawl, heads pop; armour per weapon (the brute shrugs off pistol and SMG).
- Characters: every zombie type, the boss and the player are a 12-joint code skeleton posed each frame (walk, run, lunge, attack, stagger, crawl, climb through windows, burn, ragdoll corpses).
- Weapons: Pistol, Shotgun, SMG, Hunting rifle, Molotov. Pickups: ammo, medkit, weapon upgrade.
- The dead: Shambler, Runner, Brute, Spitter, Bloater, and THE LAMPLIGHTER (boss, wave 10).
- Modes: Survival (map, 3 difficulties, loadout), Endless, Co-op (keyboard + pad, or two pads), Sandbox (spawn anything, give weapons, god mode, hitboxes, flow field view, slow motion).
- Maps: Main Street (night, rain, a burning wreck, lamps you can shoot out, church bell) and County Hospital (corridors, red emergency light, dormant dead).
- Audio: pure Web Audio synthesis (81 sounds plus a generative score per map), positional, with reverb, rain and fire beds.
- Persistence: blood decals, bodies, casings, scorch marks, broken glass and smashed barricades/cars stay for the whole run.
- UI: title, map select with loadout, wave cards, HUD with radar, pause, game over, dawn victory.
- Controls: WASD move, mouse aim, LMB fire, Shift sprint, Space roll, V shove, R reload, 1-5 / Q switch, G throw Molotov, F flashlight, E interact, P/Esc pause. Gamepad: left stick move, right stick aim, standard button layout.

## How each finish criterion was checked

| # | Criterion | Result and evidence |
|---|-----------|---------------------|
| 1 | Opens with no console errors; 60 fps at 1920x1080 with 150 zombies on a real GPU browser | Chrome for Testing 158.0.8127.107 on the Colab G4. GPU: **NVIDIA RTX PRO 6000 Blackwell Server Edition**, driver 580.82.07. WebGL renderer string: `ANGLE (NVIDIA, Vulkan 1.4.312 (NVIDIA NVIDIA RTX PRO 6000 Blackwell Server Edition (0x00002BB5)), NVIDIA)`. Stress scene `?bench=1&n=160` (160 zombies alive, viewport 1919x1079): WebGPU **60.00 fps**, 1202 frames, avg 16.67 ms, p99 16.8 ms, max 16.8 ms, min 59.5 fps. WebGL2 fallback: 60.00 fps, 901 frames, max 16.8 ms. Zero page errors and zero GPU validation errors in all G4 runs. The whole demo run (1674 frames) had no frame over 20 ms. Real headroom: rAF unthrottled gives 359 fps avg (2.8 ms, p99 8.4 ms, one 25.9 ms hitch); GPU-bound time with `queue.onSubmittedWorkDone` is about 0.9 ms per frame on WebGPU and 0.73 ms on WebGL2. Files: `gpu-out/final1/out/bench_*.json`, `gpu_webgpu.json`, `gpu_gl.json`, `gpu.txt`, `chrome.txt`. |
| 2 | Five weapons, five types plus boss, feel distinct | Hand-checked in screenshots and the headless matrix (every verb used by a bot). Weapons differ in rate, spread, pellets, recoil, shake, sound, tracer, penetration and ammo (pistol 12 rounds with infinite reserve, shotgun 9 pellets with heavy knock and dismemberment, SMG 13 shots/s with bloom, hunting rifle 105 damage that pierces 4 targets, Molotov thrown pool fire). Types differ in speed, size, armour, behaviour (runner rush, brute smashes cars/barricades, spitter acid arc and pool, bloater chain burst, shambler pack, the boss with a second phase below 50 percent hp: shock rings, charges, bigger summons). The demo video shows all of them. The boss (wave 10) was only checked in sandbox and in short headless runs, not played through. |
| 3 | Determinism: state hash after scripted run compared across two runs | FNV hash of the whole sim at ticks 600, 1200 and 1568. Node replay x2 (`tools/demo_verify.mjs`): `5a688457 / 669f2509 / 6b9ab0b2`, equal to the hashes recorded when the demo was generated. G4 Chrome WebGPU run 1, run 2 and the capture run itself: identical. G4 Chrome WebGL2: identical. Also Chromium WebGL2 on the laptop: identical. So node = V8 in Chrome on the G4 = laptop. Files: `gpu-out/final1/out/hash_run1.json`, `hash_run2.json`, `hash_run3_gl.json`, `demo_info.json`. |
| 4 | Survival, Endless, Co-op (keyboard and gamepad), Sandbox on both maps and all three difficulties | `tools/matrix.mjs` runs every map x mode x difficulty (and two-player co-op with a second input) for 60 simulated seconds with a bot, checking for exceptions, NaN and runaway state, and replays each twice to compare hashes: all pass. UI flows (title, select, pause, game over, victory) were smoke-tested in Chromium with zero errors. Gamepad input is read through the Gamepad API (two pads, or pad plus keyboard and mouse) and fed through the same input structure the matrix uses; **no physical gamepad was plugged in**, so pad handling (deadzones, button map) was checked only against synthetic pad state. |
| 5 | Gore, bodies, casings, scorch marks, barricade damage persist | Visible in the video frames (blood pools, piles of bodies, scorch under the Molotov, planks flying from the barricade, the door left open at the end) and in the code: casings are kept in pools of 700 brass and 260 shells (only the oldest is recycled), blood decals and bodies stay for the run, and barricade planks (`opens[].planks`) and wrecked cars are part of the sim state, so they persist and also feed the nav grid. |
| 6 | `zombie-demo.mp4` | 1920x1080, 60 fps, H.264 High yuv420p, AAC 48 kHz stereo 193 kb/s, `moov` before `mdat` (faststart), 32.18 s, 1931 video frames (1930 captured), 127 MB (31 Mb/s). Captured from the real GPU Chrome on the G4 (WebGPU, WebGL string above), kiosk fullscreen, no browser UI. Game sound recorded from the PulseAudio monitor (mean -19.3 dB, peak -1.7 dB). First frame is the lit street with the DEADLIGHT title card (viewed, not black). Duplicate-frame check on 60 consecutive frames: 0 dup-like of 59. |
| 7 | NOTES.md | This file. |

## Decisions log

- **Engine layout**: sim and rendering are separate; the sim is plain JS with no DOM or three.js so the same file runs in node. All randomness goes through one seeded generator that the sim owns.
- **Deterministic math**: `Math.sin/cos/atan2/exp` are not bit-identical across engines, so the sim uses own implementations built only from `+ - * /` and `sqrt`. This is what made node == Chrome hashes. Rendering and audio may use native math.
- **Demo = recorded inputs, not a replayed camera**: a bot plays the scenario once (`tools/demo_gen.mjs`), its inputs are stored as 9 bytes per tick (base64, `src/46_demo_data.js`), and `?demo=1` feeds them to the sim. Scenario script `src/45_demo_script.js` spawns the beats (pack, runners, brute, spitter, bloaters, barricade) at fixed ticks. Camera moves in the demo (barricade look, last-kill swing) are view-only and never touch the sim, so the hashes are unaffected.
- **Wave pacing and spawns**: waves spawn from edge/building spawn points. After a bug where waves never ended (spawns inside blocked cells or outside the map), the sim now runs a BFS over the nav grid at level start (`fixSpawns`), moves unreachable spawns to the nearest reachable cell or drops them, clamps jittered group positions to the map, and relocates any zombie that is out of bounds or has had no path for more than 4 s (`relocateZombie`). Demo hashes did not change.
- **Rendering**: instanced per-part meshes instead of skinned meshes (150+ zombies in few draw calls); CPU particles; a pool of real point lights for flashlight/fires/lamps and baked-looking fakes for the rest; shadow maps only on a few lights (the flashlight spot uses 1024x1024), the rest are unshadowed.
- **Textures**: all drawn in code onto canvases at boot (brick, asphalt, tile, concrete, wood, grime, blood) with normal maps derived from height. A helper agent (my own model) wrote the texture module and the audio module; I integrated and tuned both.
- **Audio**: 81 synthesised sounds, a generative score per map, convolution reverb from generated impulse responses. Master gain 0.8 after the first capture peaked at 0 dB.
- **G4 browser flags**: `--use-angle=vulkan --enable-features=Vulkan,VulkanFromANGLE,DefaultANGLEVulkan,WebGPU --enable-unsafe-webgpu --ignore-gpu-blocklist`, `--kiosk`, `--force-device-scale-factor=1`. The GPU process failed on Xvfb with the default flags (`vkCreateSwapchainKHR failed: -13`, sometimes exit 8704), so captures use `--disable-gpu-sandbox --disable-gpu-watchdog` plus a launcher that starts Chrome with a fresh profile, waits for the game's ready flag and the wanted backend, and retries up to 6 times (`launchReady` in `tools/g4_common.mjs`). `--headless=new` crashed the GPU process (exit 139), so everything runs headed inside Xvfb.
- **Video capture design**: tried (1) ffmpeg `x11grab` from Xvfb: only about 6.5 fps because Xvfb is software-composited; (2) tab capture with `getDisplayMedia`: about 49 fps video with duplicate frames, and audio capture would not start; (3) **CDP `Page.startScreencast`**: 60 distinct 1080p JPEG frames per second at any quality, which is what the final video uses (quality 92, written to disk as numbered files). Audio is recorded in parallel from the PulseAudio `cap.monitor` source. A beacon (white flash plus 1 kHz beep played through the game's own audio context) marks the same instant in both streams, and the audio start is shifted accordingly (+20 ms fine tune). The final encode: lanczos scale 1919x1079 to 1920x1080, full range to video range, libx264 medium crf 20, GOP 120, AAC 192k, `-movflags +faststart`.
- **Why the video once looked 25 fps**: my first assembly used the ffmpeg concat demuxer with per-frame durations, which produced fake duplicates. The raw screencast had 60 unique frames per second the whole time. The fix was an image sequence at `-framerate 60`; `tools/dupstat.py` measures duplicate frames in the raw frames and in the finished mp4 (0 of 59 in both).
- **Frame pacing numbers**: rAF rate on the G4 is not the same as GPU time (Chrome throttles rAF to the vsync of the virtual display), so GPU cost is measured by awaiting `device.queue.onSubmittedWorkDone()` per frame batch (`window.__gpuTime`).
- **Viewport 1919x1079**: Chrome kiosk on the Xvfb 1920x1080 screen reports 1919x1079 inner size. Frames are scaled up by one pixel to 1920x1080 at the end.
- **Dawn and barricade camera**: the dawn cinematic lifts and rotates less than first built, because the first version put a rooftop in front of the camera. The barricade beat blends the camera 45% toward the door with zoom 0.86 so the door and the player are both visible.
- **Fonts**: no web fonts allowed; the title uses `Impact, 'Arial Black', sans-serif`. On the G4 Linux box Impact is not installed, so the video shows the bold sans fallback.
- **Render-look-fix rounds** (never called done from code alone):
  1. Round 1 (G4 captures look1/probe5): barricade beat hid the player under the HUD, wound blobs looked like tomato-red spheres, asphalt tiled visibly, the dawn view was blocked by a roof, the pause menu left the wave card up, audio clipped. Fixed with the camera cue, smaller darker wounds, 7 m asphalt tile with weaker normal, a lower dawn camera tilt, pause cleanup and master gain.
  2. Round 2 (cap7): the first frame still showed a loading veil; the opening card faded too early; the barricade beat framing was off. Fixed with a capture that waits for 150 rendered frames and a faded-out veil, the card fade at 1.25 s over 1 s, and the camera weight/zoom/offset tuning.
  3. Round 3 (final1, viewed frames 0, 8, 14, 17, 20, 23, 30 of the finished mp4): title card readable, rain and puddle reflections, flames, acid, bodies and blood persist, outro card legible. No further changes needed; shipped.
- **Tools kept in `tools/`**: `demo_gen.mjs`, `demo_verify.mjs`, `matrix.mjs`, `simtest.mjs` (sim checks in node); `shot.mjs`, `play.mjs`, `browse.mjs` (local Chromium looks); `g4_*` (G4 capture, hash, bench; `g4_final.sh` is the whole final job). Superseded diagnostics were deleted.

## Hardest parts

1. **Cross-engine determinism with a real renderer attached.** Making the sim bit-identical across node, laptop Chromium and the G4's Chrome meant replacing every transcendental function, keeping iteration order fixed (arrays and ids, no object-key order), keeping the render side from ever writing into the sim, and proving it by hash at three checkpoints on four engines.
2. **Getting a true 60 fps, sound-synced capture out of a headless GPU box.** The G4 has no display. Xvfb gave a working WebGPU context only with specific flags and retries, x11grab and tab capture both failed to give 60 unique frames, and a bad ffmpeg assembly made good frames look like 25 fps. It took the screencast route, a beacon for A/V sync, and measuring duplicates at every stage to settle it.
3. **Waves that never ended.** Some spawn points ended up in unreachable pockets or out of the map, and a zombie that cannot path just stands there forever, so the wave counter froze. Needed the reachability pass and the stuck-zombie watchdog.
4. **Making the demo hit every beat deterministically.** The 30 s script has to stage ten set pieces from a recorded bot; getting the brute to smash the car, the bloaters to chain and the last kill to land at the end of the wave meant tuning spawn ticks and then regenerating the recording.

## Known issues

- Gamepad support was not tried on a physical pad; only synthetic pad state was fed in.
- The final video was captured at 1919x1079 and scaled to 1920x1080 (one pixel of resampling).
- `zombie-demo.mp4` is large (127 MB) because it is a high-quality encode of 1080p60 with rain and film grain.
- Zombies read small at the default camera zoom (a wide view was chosen so the flashlight cone and a pack both fit).
- Cars are plain boxy models; the County Hospital map is quite dark by design (emergency lighting) and is the less polished of the two maps.
- Impact is not available on the G4, so the video title card uses the fallback bold sans; on a machine with Impact it will look heavier.
- A/V offset in the video was estimated from the beacon (about two frames, weak correlation) and fine-tuned by ear to +20 ms; it should be within a few frames, not frame-exact.
- Needs network the first time for the three.js import map (jsdelivr). Offline play would need the module files vendored.
- The boss fight was not played through in a full 10-wave Survival run; waves 1-10 were exercised only by the headless bot and sandbox spawns.
- The WebGPU path only ran on the G4 and in the WebGL2 fallback on the laptop; no other browsers (Firefox, Safari) were tried.
