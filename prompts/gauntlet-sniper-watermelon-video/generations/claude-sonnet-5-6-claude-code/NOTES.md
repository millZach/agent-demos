# Claude Sonnet 5.6 (next) — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `claude-sonnet-5-6`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Sniper and watermelon: notes

Model: claude-sonnet-5-5, reasoning effort 30. Everything (meshes, textures, sky, sims, sound) is made by code in `src/`; nothing is downloaded or generated.
Final film: `final.mp4` (1080x1350, 30 fps, 600 frames, H.264 yuv420p, AAC, +faststart), `contact-sheet.png` (12 frames).

## 1. Ballistics (src/ballistics.py, numbers in ballistics.json)

Cartridge: .308 Winchester, 175 gr (11.34 g) copper-jacketed boat-tail match bullet, G7 BC 0.243, 7.82 mm, rifle 1:10 twist.
Point-mass G7 drag integration with air at 30 C, 97.8 kPa (density 1.124 kg/m3, speed of sound 349 m/s), zero at 100 yd, scope 55 mm over the bore.

| quantity | value |
|---|---|
| muzzle velocity | 792.5 m/s (2600 fps) |
| muzzle energy | 3561 J |
| spin at the muzzle | 3120 rev/s (187,200 rpm) |
| range to the melon | 457.2 m (500 yd) |
| time of flight to 457.2 m | 0.6912 s (vacuum: 0.5769 s) |
| velocity at the melon | 552.7 m/s = Mach 1.58 (energy 1732 J) |
| drop below the line of sight at 457.2 m | 1.524 m |
| drop below the bore line | 2.086 m |
| scope hold | 3.333 mil = 11.46 MOA (1.524 m / 457.2 m) |
| bore elevation over the line of sight | 1.35 mrad (zero at 91.4 m); bore pitch 6.26 mrad above horizontal |
| apex of the arc | 1.352 m above ground at 313.5 m (bore at 0.292 m, melon centre at 1.070 m) |

How the film uses them:
- The bullet in the slow motion shot follows the table `trajectory` in ballistics.json (2659 samples of time, range, height, speed); the camera follows that very arc, so what you see in the 6-12.5 s chase is the real drop.
- Through the scope the picture is a second Blender camera (the "A" camera, lens 20 to 1375 mm equivalent) that looks down the line of sight; the reticle is a mil-dot pattern (1-5 mil dots) drawn in code at the true angular scale of that lens. The melon sits 3.33 mil below the crosshair, i.e. the shooter holds 3.33 mil high, as computed.
- Time map (src/timeline.py): shot at 5.5 s, bullet touches the rind at 12.5 s (0.69099 s after the muzzle), leaves the far side at 14.0 s, back in real time at 14.5 s. The slow-motion factor (sim seconds per video second) is 1/150 from the shot, rises to 0.178 for the mid flight, then drops to 3.9e-4 for the 0.585 ms it takes the bullet to cross the melon (1.5 s of video), then eases to 1.0 over 0.5 s (14.0-14.5 s) while the melon bursts.
- Inside the melon the bullet slows by exp(-1.3/m x depth): 552.7 m/s in, 389 m/s out, crossing time 0.585 ms (0.27 m of flesh).

## 2. The watermelon simulation

1. **Pre-fracture (src/fracture.py)**: the melon (ellipsoid 0.38 x 0.27 x 0.27 m with a flat bottom on the post) is cut into 104 convex chunks with a Voronoi tessellation, cells that are too big split again. Each chunk keeps tagged faces: outer (rind, striped green shader), and cap faces (red flesh with a white pith band and a few seeds, from a procedural 3D shader).
2. **Phase 1, 0 to 3 ms after impact (src/simlib.py)**: analytic. The rind swells ~10 % around the entry point, then lets go; chunks fly out in a radial flow biased along the bullet path, with 9 chunks that stay (glued to the post top, the "wet rind" that is left holding the bottom of the rind).
3. **Phase 2, 3 ms to 4 s (src/sim_chunks.py)**: a Blender rigid-body bake at 1 ms per frame (12 substeps, 24 solver iterations, split impulse) with convex-hull collision shapes between all chunks, the post (box that tilts and shudders) and the ground; friction, bounce and damping set per chunk. 4001 frames are baked and read back as poses.
4. **Juice and spray (src/particles.py)**: numpy particles with gravity, quadratic drag, light breeze and ground/post sticking: 18,500 droplets (rendered as small stretched capsules), 3,600 mist points (volume), 9,000 impact-dust points (volume). Landed drops leave red stain discs on the ground.
5. **Checks (src/verify_phys.py, phys_check.json)**: deepest chunk-into-ground overlap 1.6 mm, chunk-into-post 0.000 mm, chunk-into-chunk at most 2.1 mm, and 0 of 618 checked pairs overlap by more than 1 cm. Nothing passes through anything.
6. **Dust, recoil and debris** follow gravity too: the brake's side jets lift 7,000 dust points that fall back and settle; the rifle recoil is an analytic rise and settle (3.6 cm back along the bore, 21 mrad muzzle climb, back to rest within about a second of real time), keyed on the same slow-motion clock, not a solver; the dust at the post settles during the hold.

## 3. Render

- Blender 5.2.1, Cycles on the Colab G4: `NVIDIA RTX PRO 6000 Blackwell Server Edition`, OptiX (printed in every job log: `CYCLES DEVICES: OPTIX [...]`). All final frames were rendered on it through `gpu.py`.
- Denoiser: OpenImageDenoise on the GPU (albedo and normal passes, accurate prefilter). The OptiX denoiser could not be used on the G4 (its weights file `nvoptix.bin` is missing there).
- Final settings: 1080x1350, 256 samples (scope pass 1080x1080, 256 samples), AgX view transform, motion blur (shutter 0.5), depth of field on the cinematic camera.
- Timing frames first (96 samples, 1080x1350, 15 frames spread over all parts, job `tim1`): 2.1-5.3 s per frame, mean 3.4 s (scope 3.3-4.8 s, shooter 2.3 s, chase 2.1-2.5 s, burst and hold 4.5-5.3 s). From that I set 256 samples for every frame: predicted about 7 s per frame, 70 min for 600 frames.
- Measured on the final 256-sample render (seconds per frame, mean): frames 0-99 (scope pass included) 5.1 s, 100-299 4.9 s, 300-449 4.7 s, 450-599 (burst, spray, dust volumes) 9.9 s. That is 61 min of render for the 600 frames; the four GPU jobs of the first pass took 9.7 + 17.8 + 12.6 + 26.0 min of wall time including scene build, simulation and download.
- After looking at the finished frames I re-rendered frames 88-181 and 380-471 (five extra jobs, 37 min) because a frame-difference scan found a focus jump at 3.0 s, a camera target jump at 14.0 s and a sun-glare pop at 14.03 s; I fixed each in code first. The 600 frames in final.mp4 are therefore the first pass with those frames replaced. Total G4 job time for the final: about 103 min, under the 2.5 h budget. Every Cycles log line says `CYCLES DEVICES: OPTIX [... 'NVIDIA RTX PRO 6000 Blackwell Server Edition' ... True]`.
- Pipeline of one frame: scope picture pass (camera A, only for 0-4 s, linear EXR with mirage, haze, vignette and reticle made in the compositor) -> that picture is mapped onto the ocular disc of the main scene -> cinematic pass (camera B) with compositor effects (heat-mirage displacement, shadowgraph ripples around the bullet, glare) -> PNG -> ffmpeg. Aerial haze is done in the materials (per ray, from the camera distance) so it does not depend on screen-space depth.
- Sound (src/audio.py): numpy/scipy synthesis at 48 kHz stereo: wind, breath following the torso motion, scope whirr, three trigger clicks (the break at 5.455 s), the shot (crack + boom + reverb tail + berm echoes at +2.8 s and +4.3 s + a slowed copy that rides the slow motion), slow-motion whoosh (5.8-12.5 s), entry thunk, wet bursts, 394 debris-patter events taken from the actual ground contacts of the simulation, droplet ticks. Mixed with a compressor and soft limiter to -16.0 LUFS integrated, true peak -0.6 dBFS (also measured on the finished final.mp4: I -16.0 LUFS, LRA 5.6 LU) and checked with a spectrogram (`out_t3/spec.png`). I cannot listen: the check is numerical.

## 4. Work log in short (rounds)

- Target impact still first (`target-impact.png`, frame 434 of the film: the burst just after the exit), then the rest was aimed at it (the final burst camera is a little different from the hero camera). The target picture was produced after the first two bring-up renders of the world and the melon, not before any rendering: the order was ballistics and time map, scene modules, melon simulation, hero frame, then the full driver.
- Stills rounds on the G4 of the key moments (scope, shooter, flash, chase, impact, hold): r1, r2, r3, r4 and the full-size timing round `tim1`, with many small local looks between them (round 1 found the scope disc black, round 2 the flash and fog colour, round 3 the droplets and the head inside the camera, round 4 the horizon speckle and the bland chase). Quick whole-video passes before the final: lq1 (all 600 frames at 540x675, 20 spp, 15.6 min) and lq2 (every third frame, 200 frames, after the camera rework). The final render came after those.
- Decisions I made on my own: bullet spin shown at 2 rev per video second (the real 3120 rev/s would be 21 rev/s at the slowest-motion start and aliased otherwise); the muzzle flash and gas are stylised emissive/volume blobs; the camera rides behind and beside the bullet rather than exactly alongside so the horizon, the ground and the markers read; haze moved into the materials after a screen-space version gave pixel noise along the horizon.

## 5. What was hardest

1. The scope picture: a second camera rendered per frame, composited with mirage and a mil-dot reticle at true scale, then mapped onto a lens inside the main scene without black or blown frames (the Blender 5.2 compositor node API changed: options became sockets, node groups are scene properties).
2. Making the bullet chase look like range sliding underneath: in slow motion the real scenery is a smear, so the camera offset, lens, f-stop and corridor scatter (stones and tufts along the line of fire) had to be tuned until ground, horizon and markers read.
3. The melon: getting a believable burst from a two-phase model (analytic 3 ms, then rigid bodies) with no visible hand-over and no penetrations.
4. The horizon: a screen-space fog mask gave salt-and-pepper pixels along the horizon; moving the haze into the materials fixed it.

## 6. Known issues (honest list)

- The shooter is hidden by the ghillie as the brief wants, but the straw reads as a mound, the glove is simple, and the camera brushes the straw between about 4.2 and 4.7 s (a few heavily blurred frames).
- The scope's front lens has a coated, tinted look and a weak reflection; it is not a true mirror image of the range.
- Spin is shown as a cheat (2 rev/s); the rifling is modelled as shallow grooves and reads as fine lines on the jacket only when the bullet is large in frame.
- The muzzle flash is a stylised emissive blob and the brake's side jets show as a soft veil of kicked dust that is faint against the sand; the shot is filmed from beside the muzzle so the rifle itself is only partly in frame.
- The chase beat (6-12 s) is mostly defocused sand, markers and tufts: range slides underneath as streaks, not as readable detail. The shock-wave ripples are faint, shadowgraph-style rings and wake, not a full cone.
- Droplets and mist collide with the ground and post but not with chunks. Impact dust and the muzzle dust are coarse point volumes, softer than real dust.
- The hold (16-20 s) is quiet: dust drifts away, the wet rind sits on the post top, pieces rest on the dirt; juice stains on the ground are round blotches (flat discs), not wet films.
- The camera whips fast between 3.0 and 3.6 s (out of the eyepiece through the straw) and between 4.9 and 5.5 s (hand to muzzle); both are heavily motion blurred. Frame differences there are large but smooth (no isolated pops; the scan in the last re-render found none).
- Frames were denoised one by one (no temporal denoise); small shimmer in thin grass blades may remain.
