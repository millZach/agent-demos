# Claude Sonnet 5.5 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Event 5: one shot, 500 yards, one watermelon

Model: claude-sonnet-5-5, reasoning effort xhigh. Built alone, no helper agents.

## Files
- `final.mp4` 1080x1350, 30 fps, 20 s (600 frames), H.264 yuv420p + AAC, faststart.
- `contact-sheet.png` 12 frames across the video.
- `target/target.png` the target picture of the impact, made first.
- `renders/preview.mp4`, `renders/preview2.mp4` the two low-quality whole-video passes (rendered small and
  scaled up).
- `scripts/` everything that makes the picture and the sound.

## Test rounds
Target picture first, then twelve rounds of stills (`frames/r1` to `frames/r12`, 127 pictures), two whole
low-quality passes, a timing test, the final render, and a check of the final frames for flicker, popping
and floating pieces. The main faults found by looking, all fixed:
- The shock-wave effect bent the bullet's outline.
- The ground under the ride had no detail to show speed.
- The magnified scope view showed a mountain face as mottled blobs.
- Juice sheets had blue patches, the first mist looked like red fog, and the flesh did not look like flesh.
- Dust motes looked like confetti on the dark berm.
- No spray showed at the exit until late.
- A whistle in the wind sound stood out on the spectrogram as a single tone.

## Ballistics (scripts/ballistics.py, point mass with the G7 drag curve)
| | |
|---|---|
| Cartridge | 6.5 Creedmoor, 140 gr boat-tail hollow-point match, G7 BC 0.315 |
| Bullet | 9.07 g, 6.71 mm, 34.4 mm long, 1:8 right-hand twist |
| Muzzle velocity | 826 m/s (2710 fps), Mach 2.37, 3095 J |
| Air | 29 C, 905 hPa (900 m altitude), 15 % RH, 1.041 kg/m3, sound 348.8 m/s |
| Range | 457.2 m (500 yd) |
| Time of flight | 0.626 s |
| At the target | 645.5 m/s (2118 fps), Mach 1.85, 1890 J |
| Sight height, zero | 6.5 cm, 100 yd |
| Drop | 1.205 m below the 100 yd zeroed line of sight, 1.775 m below the bore line |
| Scope hold | 2.64 mil (9.07 MOA) |
| Highest point | 0.48 m above the muzzle-to-melon chord, at 238 m |
| Spin | 4065 rev/s (243,900 rpm), Miller stability 2.06, spin drift 4.4 cm |

The bullet's path in the ride is the solved trajectory. The through-scope picture is aimed so the melon
sits 2.64 mil under the centre crosshair (the "reticle held above it for drop"). No dialling or zeroing
is shown.

## Time
- 0 to 5.5 s real time. Shot at 5.5 s.
- 5.5 to 14.0 s slow motion. The rate ramps: about 1/14000 at the muzzle, about 1/4 through the middle of
  the flight so 457 m fits in the beat, about 1/2600 as it passes through the fruit.
- 11.9 s the nose touches the rind, 13.75 s the bullet is clear of the far side.
- 14.0 to 14.75 s the rate eases back to real time, then real time to 20 s.

## How the watermelon simulation works (scripts/melon_geo.py, sim_melon.py, sim_sheets.py)
- Geometry: a rind shell cut along jagged Voronoi cracks (55 pieces) and the flesh broken into rough
  chunks (150), 205 closed meshes, 13.5 kg in all. 20 of them are the bottom cap that stays on the post.
- Rigid bodies: my own position-based solver (numba). Each piece has surface points for exact ground
  and post contact and inner spheres for piece-to-piece contact. Gravity, drag, friction, damping on
  wet contact, sleeping. The post rocks and rings down, and the cap rides it.
- Opening: for the first 1.1 ms the cracks open on an analytic path (bulge toward the exit, spall at
  the entry), then the solver takes over with the same velocities.
- Liquid: about 16,000 tracer particles (spall, exit jet, burst droplets, pulp crumbs, seeds) with
  quadratic drag that stop on the ground, the post or a piece, plus 8 thin liquid sheets on analytic
  tracer grids that stretch and tear. Fine mist is composited as depth-tested sprites.
- Ground: a wetness map records where and when juice and pieces land and darkens the sand there.
- Checked at the end of the run: no piece more than 12 mm into the ground (worst 6.3 mm, which reads as
  settled into sand) and none floating.
- Overlap check (`scripts/check_overlap.py`, frames 420 to 599): no piece measures more than 10 mm inside
  another (deepest about 9 mm; the same test reads 8 mm on the intact fruit, so that is about its noise
  floor), and no more than 1.7 mm inside the post. Pieces touch through inner spheres, not exact surfaces,
  so small interlocks are possible.

## Picture
- Blender 5.2.1 in background mode at below-normal priority, Cycles with OptiX on the NVIDIA GeForce
  RTX 5070 Laptop GPU (the log prints the device), OpenImageDenoise on the GPU with albedo and normal
  passes, adaptive sampling, motion blur.
- EXR out, then my own compositor (scripts/post.py): distance haze, heat mirage, dust, smoke and mist
  sprites, shock-wave refraction round the bullet, bloom, an AgX-style tone map, vignette, dither, and
  the mil reticle.
- Final render: 600 frames at 1080x1350 in 82 minutes, mean 8.2 s a frame (median 7.8, 4.3 to 15.5).
  By part: through the scope 4.8 s, shooter 7.3 s, ride 7.2 s, fruit 9.5 s, burst and aftermath 10.8 s.
  Samples are adaptive with a ceiling of 128 to 192 and a noise threshold of 0.011 to 0.012, set after
  timing one frame from each part. Compositing took about another 6 minutes on the CPU.

## Sound (scripts/audio.py)
Synthesised sample by sample: desert wind, one breath in and out, trigger break, shot crack and boom
with a long echo tail, slowed-down drone and rush while riding with the bullet, wet entry, burst, and a
patter whose timing comes from the simulation's own landing events.
Measured with ffmpeg ebur128 on the delivered file: -16.2 LUFS integrated, loudness range 15.6 LU, true peak
-1.3 dBFS. Spectrogram of the delivered audio: `data/spectrogram.png`.

## Decisions I made (unattended, so none were asked)
- The brief's "ask nothing" overrides my usual habit of asking before user-facing choices.
- 6.5 Creedmoor: a real, common match load with clean published numbers.
- The apparent bullet spin is slowed to 13 degrees a frame so the rifling can be read (a high-speed
  camera would strobe the real 4065 rev/s anyway).
- The muzzle flash and smoke run on their own slow clock, so they stay readable while the bullet's clock
  is 14,000 times slow.
- The middle of the flight is a speed ramp. Holding extreme slow motion for all 457 m would need minutes.
- The ease back to real time takes about 0.75 s rather than exactly 0.5 s, lingering where the fruit
  comes apart.
- Shutter: half a frame in general, 0.7 during the fast part of the ride so the ground streaks instead of
  flickering, 0.34 in the real-time burst for a crisp high-speed-camera look. None through the scope.
- Rifle and shooter are hidden in the through-scope frames (the lens is past them).
- The scope picture gets a little extra contrast and colour, as good glass would show.
- A low pass in the far mountains behind the target, so the magnified view reads berm, ridge, sky.
- The melon sits end-on to the camera in the impact shots (long axis across the shot).
- Flesh pieces get a ragged surface at render time, pushed inward only, so it cannot create overlaps.
- Rifle, optic and spotting scope are my own designs with no maker's marks.

## Outside material
None. No downloaded or generated models, textures, HDRIs, images, fonts or sounds. Every mesh, material,
pixel and sample comes from the code in `scripts/`. Tools used: Blender, ffmpeg, Python with numpy,
scipy, Pillow, numba and OpenEXR (numba and OpenEXR installed into `./pylib`).

## What was hardest
- Keeping a 6.7 mm bullet and a 457 m range in one unbroken camera move. The clock has to run 14,000 times
  slow at the muzzle, ramp hard through the middle and slow again at the fruit, with the camera locked to
  the bullet inside every shutter opening.
- A bug that took a while to find: Cycles measures its mist pass from the mid-shutter camera, so while the
  camera flew with the bullet the compositor thought the bullet was a metre away and bent its outline with
  the shock-wave effect. The compositor now puts the true distance back from the bullet's known shape.
- Making the pieces collide without firing each other off. Interlocked fragments that start overlapping
  have to part gently, or the overlap solver launches them like springs.
- Thin liquid sheets with no thickness reflected the sky by total internal reflection (blue patches in
  red juice) until their refraction was turned off.
- Flesh that reads as watermelon. The first version looked like marbled meat, then like red gemstones.

## Known issues
- The middle of the flight (about 8.4 to 11.1 s) is a speed ramp, roughly 1/4 speed, not extreme slow
  motion, and the near ground is streaked there.
- The liquid is tracer droplets, thin sheets and sprite mist, not a fluid solver: drops do not merge or
  splash, they stop where they land.
- The flesh lumps are more alike in size and shape than a real burst, and the bottom cap left on the post
  has a clean, predetermined rim.
- The air ripples round the bullet are faint, especially where the background behind them is smooth.
- The pull-back out of the scope is a composite: the last through-scope picture shrinks onto the front
  lens of the 3D scope and fades into the lens's own reflection.
- The shooter and gloves are simpler than a photograph under close inspection, and the trigger finger is
  partly hidden by the bolt knob.
- The far mountains are plain under haze, and the low pass behind the target is sculpted for the view.
- Juice droplets closer than 22 cm to the lens are left out so they do not smear across it.
- The first spray out of the far side is added in the compositor (depth-tested droplets), not by the
  simulation, whose exit jet only shows once it clears the bulging rind.
- All sound is synthesised; nobody has judged it by ear. It was checked by spectrogram and loudness meter
  only.
