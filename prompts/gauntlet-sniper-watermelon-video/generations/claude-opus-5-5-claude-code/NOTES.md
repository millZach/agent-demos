# Claude Opus 5.5 — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `default`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Sniper and watermelon at 500 yards: notes

Everything in this film is made by the Python in `src/`. That covers the meshes, the procedural materials, the simulations, the reticle and the sound. I used no downloaded models, textures, HDRIs, fonts, images or audio, and no image, video, 3D or sound generators. The sky is Blender's built-in procedural sky shader.

## Pipeline

| step | script | output |
|---|---|---|
| ballistics | `src/ballistics.py` (numpy, G7 drag table, RK4) | `data/ballistics.json` |
| time map (slow-motion ramp) | `src/timemap.py` | `data/timemap.json` |
| scene build | `src/build_scene.py` → `build_env`, `build_melon`, `build_rifle`, `build_shooter`, `build_fx` | `scene.blend` |
| fracture + rigid bodies | `src/sim_melon.py` (Blender/Bullet) | `data/pieces.blend`, `data/rb.npz` |
| juice, mist, seeds, crumbs, dust | `src/particles.py` (numpy) | `data/particles/f####.npz` |
| keyframes | `src/animate.py` + `src/campath.py` | `anim.blend` |
| render | `src/render.py` (one Blender process, per-frame loop, GPU) | `renders/<pass>/main`, `scope` |
| post | `src/post.py` (scope reticle, mirage, eyepiece composite) | `renders/<pass>/post` |
| sound | `src/sound.py` (numpy synthesis) + loudnorm | `audio/mix.wav` |
| encode | `src/assemble.sh` | `final.mp4` |

The world uses metres. X runs across the range, Y downrange, and Z up. The muzzle sits at y = 1.205 m, and the melon's centre is 457.2 m (500 yd) beyond it, 1.22 m above the ground on a weathered 14 cm post.

## Ballistics (`data/ballistics.json`)

The load is a generic 6.5 Creedmoor round with a 140 gr (9.07 g) copper-jacketed hollow-point boat-tail match bullet: G7 BC 0.310, 24 in barrel, 1:8 in twist.

Conditions are a desert late afternoon: 32 °C, 92.5 kPa station pressure (about 750 m elevation), air density 1.056 kg/m³, speed of sound 350 m/s. Wind is a 0.7 m/s tailwind along the range, so wind drift is zero and the effect on drop is under 1 mm. The scope sits 2.0 in (50.8 mm) above the bore and is zeroed at 100 yd.

The model is a point-mass trajectory on the standard G7 drag table, integrated with RK4 at dt = 20 µs.

| quantity | value |
|---|---|
| muzzle velocity | **823 m/s (2700 ft/s)**, 3072 J |
| time of flight to 457.2 m | **0.632 s** |
| drop below the line of sight at 457 m | **1.283 m (50.5 in)** |
| scope hold (100 yd zero) | **2.81 mil (9.65 MOA)** |
| velocity at the target | 637 m/s (2091 ft/s), Mach 1.82, 1843 J |
| zero angle (bore above LOS) | 1.24 mrad |
| impact angle | 0.42° below the line of sight |
| spin at the muzzle | 4050 rev/s (243,000 rpm), modelled with about 3 % decay over the flight |

How the film uses these numbers:
- The bullet's world path is that trajectory table, laid along the real line of sight from the scope to the aim point. The aim point is the melon centre raised by the 1.283 m drop. The path therefore lands on the melon centre by construction, and I checked it numerically.
- The scope view looks exactly at the aim point. The reticle is drawn in post at the true mils-per-pixel for each frame's magnification (first focal plane), so the melon sits 2.8 mil under the crosshair, between the 2nd and 3rd holdover rows.
- The rifle is pitched by the line-of-sight slope plus the zero angle. The Mach cone's half-angle follows asin(1/M) along the flight.

## Time (the slow motion)

`timemap.py` defines the playback rate r = dτ/dv, where τ is physical time and v is video time. The rate is smooth in log space:
- 0–5.38 s: real time.
- 5.38–5.50 s: ramps down. The shot happens at 5.50 s, when the bullet leaves the muzzle at τ = 0.
- 5.5–6.9 s: 1/2000 speed. The spin reads at about 2 rev/s (24° per frame) and the brake gas and flash develop.
- 6.9–8.6 s: ramps up to a cruise of about 1/4.9 speed so the 457 m of range slides by.
- 10.9–12.55 s: ramps back down to 1/2000.
- 12.95 s: impact. 13.84 s: the bullet exits the far side, 0.45 ms of physical time after entry.
- 13.93–14.5 s: eases back to 1x over about half a second while the melon bursts.
- 14.5–20 s: real time. The debris rains down and settles, and the shot holds.

The virtual camera behaves like a high-speed camera. Its exposure is never longer than about 1/2500–1/3000 s, so motion blur and particle streaks are short.

## Watermelon simulation

The melon is a 40 × 28 × 27 cm ellipsoid (15.1 kg) with a flattened, yellow ground spot. Its procedural Crimson-Sweet striping is computed from a stored rest-position attribute. One material shades the outer skin, the pale rind, the red flesh and the seed band, chosen by depth below the original surface. Every fragment therefore shows the right layers on its broken faces.

1. **Fracture** (`sim_melon.py`):
   - **Rind:** 75 shards plus the bottom cap. They are made by assigning a 320 × 160 surface mesh to seed points with an anisotropic, noise-perturbed distance, so the shards come out irregular and elongated along the stripes. Seeds are denser around the entry and exit wounds. Each patch is solidified into a closed shell 1.8–2.5 cm thick.
   - **Flesh:** 64 chunks. These are 3D Voronoi cells of the inner volume, cut with bmesh bisect-and-fill, and denser along the bullet path and downstream.
2. **Launch (cavity model):** each piece starts moving once the bullet has passed its depth, after a 0.25 ms pressure rise. The velocity has three parts:
   - a radial part from the wound track, growing strongly toward the exit side;
   - an axial part along the bullet's direction;
   - about 1.3 m/s of lift, plus noise.

   The entry side lags by up to 0.5 ms, so the exit blows out first. Total launch kinetic energy is about 100 J, roughly 5 % of the bullet's 1843 J; the rest leaves with the bullet and goes into the liquid.
3. **Rigid bodies:** Bullet physics runs at 240 Hz × 8 substeps (1920 Hz) for 6.4 s of physical time.
   - **Ground:** a 50 × 50 m collision mesh made from the same height function as the rendered terrain.
   - **Post:** kinematic, animated with the same damped 6.5 Hz shudder that is rendered.
   - **Pieces:** convex hulls with a 0.8 mm margin, friction 0.85 and restitution 0.06. They collide with each other, the post and the ground.

   Initial velocities go in through the kinematic-to-dynamic hand-off. The bottom cap is held by the post for the first 0.28 s while the flesh above it blows out, then released, and it stays on the post. All pieces settle by about 4.6 s after impact. In the checked run, none ended below the ground.
4. **Liquid and small debris** (`particles.py`, about 200k particles): bulk droplets, 24 coherent juice sheets that tear apart as they spread, an exit plume at 15–110 m/s, entry back-splash, fine mist, about 260 seeds, about 900 flesh crumbs, dust kicked up where each rigid piece lands, and dust lifted by the muzzle brake.
   - Forces are gravity, Schiller–Naumann drag (so mist hangs and drifts) and the breeze.
   - Juice that hits the ground or the post sticks as a splat (it renders as a flattened wet drop). Seeds and crumbs bounce with restitution and friction until they come to rest.
   - Particles render as GN instances, stretched along their velocity by the camera's exposure.

## Render

- Cycles on the GPU: OptiX, NVIDIA GeForce RTX 4060 (8 GB). Every render log prints `RENDER DEVICE: OPTIX ['NVIDIA GeForce RTX 4060']` (see `logs/final.log`).
- 1080 × 1350, OptiX denoiser (albedo + normal), adaptive sampling, AgX Medium High Contrast. Blender runs in background mode under `nice -n 19`.
- Aerial haze is a shader-level aerial-perspective group, with a sun-dependent colour, on every surface. The heat mirage in the scope is a time-varying displacement warp applied in post.
- Seconds per frame and samples: see "Final render" below.
- **Target picture first:** `target/target_impact_v1.png` was rendered from the first sim pass, before any test round, as the look to aim at: a backlit burst on the post, rind with white edges, flesh chunks and juice. Test rounds: `renders/r1` (18 frames), `r2` (34), `r3` (14), `r4` (14). Each was reviewed and fixed; the findings are in PROGRESS.md. Then a low-quality full pass (`renders/preview`, 600 frames at 34 % size and 12 spp) checked motion and timing before the final.

## Final render

- **Budget test** (`logs/timing.log`): I rendered 10 frames from every part of the film at full resolution and 64 spp. They took 6.5–14.4 s each, mean 9.6 s, so 600 frames would take about 100 min. I raised the samples to **80 spp** (adaptive, OptiX denoiser), which I estimated at about 115 min, under the 2.5 h cap.
- **Final** (`logs/final.log`, `renders/final/times_0_599.json`): 600 frames took **6115 s = 1 h 42 min, a mean of 10.2 s per frame** (min 5.2, max 27.7). Frames 90–112 render two cameras. For about 40 minutes the GPU was shared with another user's Blender job that started at the same time, and that pushed those frames to 14–16 s.
- Reviewing the finished frames turned up a white, out-of-focus disc as the camera moved off the brake. A process of elimination traced it to the Mach-cone shell, which refracts at a grazing angle when seen from 15 cm or more beside it, right next to the muzzle. I fixed it in two passes: I re-rendered frames 164–196 with the muzzle smoke's glow turned down, then re-rendered frames 173–193 and 329–334 with the cone hidden whenever the camera is inside it, or more than 15 cm beside it near the muzzle. That was 60 extra frames, about 10 minutes, all from the same `anim.blend` settings.

## Sound
- Everything is synthesised in `src/sound.py` with numpy and scipy.
  - **Wind:** decorrelated noise beds with gusts, muffled during slow motion.
  - **Breath:** band-passed noise envelopes, an inhale from 3.25 s and an exhale from 4.35 s.
  - **Trigger break:** a click plus spring ring at 5.40 s.
  - **Shot (5.5 s):** a supersonic crack and N-wave, a blast boom with a sub-bass sweep and a 1.7 s tail, plus terrain echoes at +0.95, 1.65, 2.7 and 3.9 s.
  - **Slow-motion whoosh (5.8–14 s):** fluttering at the visible spin rate.
  - **Wet burst at impact:** thump, splat, squelch and spray.
  - **Debris:** 254 thuds placed at each rigid piece's simulated landing time, mapped through the time map, plus droplet patter driven by the particle sim's splat counts.
- **Mix:** a look-ahead limiter, then two-pass `loudnorm` in linear mode. The final.mp4 audio measures **−15.8 LUFS integrated, −1.6 dBFS peak** (ffmpeg `ebur128`). The spectrograms are `audio/spectrogram_raw.png` and `audio/spectrogram_final.png`; the events sit at their times, and AAC cuts off around 18 kHz.

## Verification
- `final.mp4`: H.264 High, yuv420p, 1080×1350, 30/1 fps, 600 frames, 20.000 s, AAC LC 48 kHz stereo, `moov` before `mdat` (faststart). The first frame's mean luma is 66 out of 255 (the scope picture), so it is not black.
- `contact-sheet.png`: 12 frames from 0.00 s to 19.67 s.
- Flicker check: per-frame mean luma over all 600 frames. The only sign-alternating jump bigger than 3 is at frame 286 (a scrub's shadow sliding under the bullet at 4.7 m per frame). The luma in the final hold (frames 480–599) varies with a standard deviation of 0.4.
- Rigid bodies: no piece ends below the terrain, the bottom rind stays on the post, and everything is still by 4.5 s after impact (the largest motion over the last 0.1 s is 4 mm).

## What was hardest

- **One continuous camera across six orders of magnitude of time.** The same move has to show a breath in real time, a 1 ms muzzle event at 1/2000x, 457 m of range at about 1/5x, and a 0.45 ms penetration, with no cuts. That took a log-space time map and three camera tracks (world, bullet-relative, melon-relative) blended by smooth weights. The bullet-relative offsets also needed monotone easing: a Catmull-Rom overshoot had made the bullet drift out of frame during the cruise.
- **The pull-out from the scope with no cut.** The scope picture is a second render. It is warped into the projected eyepiece-lens ellipse of the moving main camera, then faded as the camera goes off-axis.
- **Making the rigid-body burst behave.** In early runs pieces flew 10 m or more, thin shells tunnelled through the ground, and the bottom rind slid off the post. The causes were GImpact shapes, a zero-thickness far plane and a BOX collider centred on the wrong origin. Convex hulls, a thick far box, a bigger collision mesh, and holding the bottom cap for the first 0.28 s fixed it.
- **Blender 5.2 API changes.** Geometry-node modifier inputs are now `modifier.properties.inputs.<id>.value`. Random Value has a single output. Quaternion keys need sign continuity. The sky texture uses a different sun-rotation convention.

## Known issues

- **Recoil is real but tiny on screen.** Slow motion starts at the shot, so the rifle has moved only about 0.5 mm when the camera leaves for the bullet. What reads as the shot is the flash, the brake jets and the gas.
- **The ghillie reads as a jute mound.** The prone body under it is made of metaball blobs, so the person's shape is soft and mostly hidden. The strands are round hair curves, not flat frayed burlap. The gloved hand is also metaballs with a cloth texture: it reads at the trigger, but it is simple.
- **Brake dust is subtle.** At 1/2000x the dust from the brake blast only begins to lift before the camera leaves.
- **Juice particles are one-way coupled.** Droplets collide with the ground and the post but not with the flying rind shards, which you can't see at this speed. Rigid flesh chunks don't squash when they land.
- **Heat mirage is only in the scope picture**, as a post-process warp. The other shots have shader haze but no refractive shimmer.
- **The Mach cone is slightly exaggerated** (a refractive shell at IOR 1.003) so that the air ripple shows at all.
- **Pieces scatter widely.** Their median landing distance is about 4 m and one outlier travelled about 30 m. The final hold frames the post and the near debris field, so many rind shards land outside the frame.
- **There are no separate floating dust motes.** The dust hanging in the air comes from the distance haze, the brake dust and the impact dust.

## Decision log

- I chose 6.5 Creedmoor 140 gr match because it is the archetypal 500-yard precision load, and its numbers can be checked against published tables: about 2.8 mil and about 0.63 s.
- The sun is low (9.5°) on the shooter's left, a little behind him. That gives long shadows across the range, a side-lit melon in the scope, and a backlit burst in the impact shot.
- Slow motion starts exactly at the shot (bullet exit at 5.50 s). As a result the recoil is shown physically: the rifle has only moved about 0.5 mm when the camera leaves it. The flash, brake jets and dust are what read in that beat.
- I picked a hollow-point boat-tail rather than a polymer tip so the whole bullet reads as copper jacket with engraved rifling.
- The bullet passes through and exits, as the brief asks, and stops at the berm.
- The scope picture is rendered by a second camera at the eye point. Post-processing adds the reticle, the eyebox vignette and the mirage, and composites that picture into the projected eyepiece lens during the pull-out, so there is no cut.
- I didn't use the shared `~/Projects/effort-compare` render lock, because the gauntlet rules forbid touching other folders. Instead I checked `nvidia-smi` and `ps` for other Blender jobs and ran one render at a time.
