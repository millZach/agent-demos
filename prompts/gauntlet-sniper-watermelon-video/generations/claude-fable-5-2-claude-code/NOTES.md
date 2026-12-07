# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Sniper and watermelon at 500 yards: notes

Model: claude-fable-5-2 (run label: xhigh). Everything in the film is made by the Python in this folder,
run in Blender 5.2.1 in background mode. No downloaded or generated assets.

## Ballistics

Point-mass solver with the G7 drag function, RK4 at 50 microsecond steps (`lib/ballistics.py`).

| | |
|---|---|
| Cartridge | .308 Winchester class, 175 gr open-tip boat-tail match bullet, G7 BC 0.243 |
| Barrel | 26 in, 1:10 in twist |
| Air | desert range at 1000 m elevation, 32 C, 900 hPa: density 1.0275 kg/m3, sound 350.2 m/s |
| Muzzle velocity | 807.7 m/s (2650 ft/s), Mach 2.31, 3699 J |
| Range | 457.2 m (500 yd); muzzle 0.262 m above ground, melon centre 1.298 m |
| Time of flight | 0.6661 s to the target plane (0.66582 s to the rind) |
| Velocity at target | 583.9 m/s (1916 ft/s), Mach 1.67, 1933 J |
| Drop below the bore line | 1.959 m (77.1 in) |
| Launch angle of the bore | 6.550 mrad (0.375 deg) |
| Top of the arc | 1.207 m above the muzzle, 342 m downrange |
| Angle of fall at the melon | 0.175 deg downward |
| Scope's hold (100 m zero, scope 54 mm over bore) | 1.406 m = 3.08 mil = 10.6 MOA held over |
| Spin | 3180 rev/s (190,800 rpm) at the muzzle |
| Through the melon | 0.366 m of flesh in 0.701 ms, 584 to 468 m/s (dv/dx = -0.603 v, nose-on water drag) |
| Into the berm | 35.9 ms after leaving the melon |

The film uses these numbers directly: the rifle is pitched up 6.550 mrad, the bullet's position on every
frame is read from the solver's table, and the sight line is the bore line dialled down by the zero angle,
so in the scope picture the melon sits on the third mil mark below the crosshair (3.08 mil), with the
crosshair itself held over it.

## Time

One clock maps video time to world time (`lib/timeline.py`). Real time until the shot at 5.50 s; then:

| Video time | Film speed | What is on screen |
|---|---|---|
| 5.50 - 5.75 s | 1/500 falling to 1/2400 | the flash blooms, the bullet clears the brake |
| 5.75 - 7.20 s | 1/2400 | bullet 0.2 to 0.7 m from the muzzle, spin 1.33 rev/s on screen |
| 7.20 - 8.90 s | 1/2400 rising to 1/4.75 | the rifle, its flash and dust fall away behind |
| 8.90 - 11.45 s | 1/4.75 | 66 m to 430 m downrange, the range streaking under |
| 11.45 - 12.33 s | falling to 1/1280 | the last 27 m |
| 12.55 - 13.45 s | 1/1280 | bullet inside the melon (enters 12.55, out 13.45) |
| 13.45 - 14.00 s | 1/1280 easing to 1 | the burst; 117 ms of world time in this half second |
| 14.00 - 20.00 s | real time | debris rains down and settles, hold |

The mid-flight rate (1/4.75) is the one number solved for, so that the bullet touches the rind exactly at 12.55 s.

## How the watermelon simulation works

1. **Fracture** (`assets/melon.py`, cached). The melon (37 x 30 cm ellipsoid, 17.4 L) is cut into 175 Voronoi
   cells: 42 rind shards stretched along the fruit, 117 flesh chunks (the smallest along the bullet's
   channel), and a plug with a ring of petals at the entry and at the exit. Each cell is the melon mesh bisected by
   the planes to its neighbours, so the pieces tile the fruit exactly (their volumes add to 17.43 L against
   17.44 L). The straight cuts are then bent by a noise that slides points along their own shell, so cracks
   wander and tear instead of running in straight lines, and cut faces are tessellated and roughened. Every
   vertex keeps its position in the whole fruit, and the shader reads that, so any cut shows the right
   cross-section: skin, white rind, pink, red flesh, seeds.
2. **First 6 ms: the pressure wave** (`lib/burst.py`, analytic). A front follows the bullet through the fruit
   at its own speed and spreads outward at 900 m/s. A piece is released when the front reaches it and is thrown
   by a smooth outward velocity field (so neighbours never run into each other), with a hard early kick that
   decays in 0.4 ms: that is the bulge and the splitting you see while the bullet is still inside. The pieces
   low enough to be wedged on the board are never released: they are the bowl left on the post.
3. **After 6 ms: rigid bodies** (`sim/melon_sim.py`). Every released piece is handed to Bullet (Blender's
   rigid-body solver) with the velocity and spin it has, and simulated for 6.4 s at 2880 steps per second.
   Pieces are convex hulls of their true Voronoi cells; they collide with each other, with the bowl pieces,
   the board, the post and the ground, with friction, and go to sleep when they stop. 159 pieces fly, the
   highest to 3.5 m; all are at rest by 15.9 s of video. The result is stored per piece and laid onto video
   frames through the time clock, cross-faded with the analytic motion over 8 ms.
4. **Juice** (`lib/juice.py`, `tools/bake_juice.py`). 10,384 particles: drops, pulp bits, seeds. Each waits
   under the skin until the split reaches it, then flies under gravity and quadratic air drag (fine drops
   stall into a cloud, heavy ones carry) in a light breeze, and sticks where it lands on the dirt, the board
   or the post. 2,844 of the particles are the corners of quad sheets: a crown where the bullet goes in, a
   bigger one where it comes out, and 70 curtains squirting from cracks between rind pieces. A sheet face is
   deleted once it has stretched past its own tear area, so sheets thin, hole and leave their corners flying
   on as drops. Landings are drawn into a map of when each patch of dirt got wet, which the ground shader
   reads; the post gets wet streaks running down.
5. **Mist and dust** are volumes: pink mist at the entry, the exit and around the fruit, dust where the
   bullet buries itself in the berm and where the twelve heaviest pieces land.

The post shudders with a damped 14 Hz ring. The landing times of the pieces drive the patter in the sound.

## Other things made for it

- **Scope picture**: not a second render. The eyepiece lens is one flat disc whose refraction normal is
  solved, per ray, to bend the ray the way an ideal telescope would (angle divided by the magnification),
  so the picture is the live 3D range, magnified, with the reticle (drawn by `tools/make_reticle.py`), the
  field stop, exit-pupil shadow and heat mirage (noise added to the ray direction) in the same shader. The
  zoom from 2.6x to 22x is one animated number. As the camera leaves the eyepiece the picture stays in the
  glass and slides away.
- **Rifle, shooter, mat, spotting scope, brass**: `assets/rifle.py`, `assets/shooter.py` (160k and 672k
  triangles; 51,500 ghillie strands).
- **Range**: procedural sky, sun at 20 degrees, ground, 8 mountain ranges, berm, stones, scrub and grass as
  instances; distance haze is mixed into every material by distance from the camera.
- **Sound**: `audio/make_audio.py`, numpy only. Wind (four gusting noise bands), one breath, trigger click
  and striker, the shot (N-wave crack, falling boom, four slap-back echoes and a tail slowed with the
  picture), a whoosh that follows the film speed, a slowed entry thump, the wet burst pitched back up to
  real time, the bullet's thud in the berm, the post's knock, and the patter placed on the simulated landing
  times (430 events). Measured: -16.0 LUFS integrated, true peak -2.0 dBTP; checked on a spectrogram.

## Render

- Cycles on the GPU (OptiX, NVIDIA GeForce RTX 4060; every job prints `CYCLES DEVICE: GPU OPTIX` at its
  start), OpenImageDenoise on the GPU with albedo and normal guides, motion blur with a 0.4 shutter.
- 1080 x 1350, 30 fps, 600 frames. Adaptive sampling.
- Budget: I timed full-size frames from every part of the film first (rounds 3 and 4 of the stills), then set
  128 samples (noise threshold 0.02) up to the impact and 96 samples for the burst and the aftermath (0.03
  and 0.025). Fixed noise seed while the camera is still behind the scope.

Seconds per frame of the delivered frames:

| Frames | Part | Samples | Mean s/frame | Slowest |
|---|---|---|---|---|
| 1-90 | through the scope | 128 | 4.4 | 4.9 |
| 91-165 | pull-out and shooter | 128 | 4.6 | 6.6 |
| 166-255 | shot and look-back | 128 | 8.5 | 12.3 |
| 256-377 | flight and approach | 128 | 4.4 | 5.1 |
| 378-405 | bullet in the melon | 128 | 4.6 | 6.4 |
| 406-432 | burst | 96 | 27.8 | 68.7 |
| 433-520 | debris falling | 96 | 14.5 | 22.9 |
| 521-569 | settling | 96 | 5.3 | 12.9 |
| 570-600 | hold | 192 | 8.5 | 8.7 |

Render time, all passes at final quality: 122 minutes, under the 2.5 hours.

| Pass | Frames | Minutes | Why |
|---|---|---|---|
| First pass | 1-600 | 79.1 | the whole film, in seven separate Blender runs |
| Second pass | 1-118, 310-377 | 13.2 | the shots that look straight downrange, see below |
| Re-render | 442-600 | 25.5 | black dirt in the first pass, see below |
| Hold | 570-600 | 4.4 | camera held still, one noise seed, 192 samples |

The delivered film is frames 1-112 and 310-377 from the second pass, 113-309 and 378-441 from the first,
442-569 from the re-render and 570-600 from the hold pass (`tools/assemble.py`). A separate low-quality pass
of frames 1-441 (30% size, 16 samples, 12 minutes) was rendered only to check the delivered frames against.

What the checks found and what I did:

- **Black dirt.** With render data kept between frames, the ground shader's lookup of the wet map went bad
  part-way through some runs: first black spots where juice had landed, then the whole ground and berm black.
  It hit one preview (216 frames), the first pass (spots on and off from frame 442 to the end, the whole
  ground black in 490-520 and 583-585) and the second pass (frames 115-118). A single frame rendered on its own is always right. So frames 442-600 were rendered again with
  the scene rebuilt for every frame, and the bad second-pass frames were not used.
- **Checks on what is delivered**: every frame counted for pure-black pixels (`tools/black_pixels.py`: the
  only ones left are inside the shooter's hood, the scope's rim and the crack under the melon), frames 1-441 compared block by block with the separate check pass and frames 442-600 tested
  for black areas (`tools/verify_frames.py`: no suspects), and brightness steps between frames
  (`tools/check_video.py`: largest step 9 of 255, at the move out of the eyepiece).
- **Sky behind the target.** In the first pass the mountains straight downrange filled the top of the scope
  picture with haze. I cut a wide saddle into those ranges and gave the plants along the lane finer brush,
  then rendered again every frame that looks that way (1-118 and 310-377). In all other frames that part of
  the mountains is out of view or behind the berm.
- **Shimmer in the last second.** The camera now stops completely at frame 570 and those 31 frames share one
  noise seed: frame-to-frame noise in flat areas fell from about 2 to 0.2 (of 255).

Measured on final.mp4: H.264 High, yuv420p, 1080 x 1350, 30 fps, 600 frames, AAC 48 kHz stereo, faststart
(moov before mdat), 24.5 MB, sound -16.1 LUFS integrated with -1.9 dB true peak. Mean brightness of the
first frame is 115 on the 16-235 video scale; the darkest frame is 75 (frame 126, the camera passing the
ghillie suit).

## Rounds

1. Target picture first: `target-impact.png`, a staged burst 4 ms after entry (and the staged stills in
   `renders/target/`).
2. Round 1, 30 stills across the film at half size (`renders/r1/`).
3. Round 2, 28 stills (`renders/r2/`).
4. Preview 1 and preview 2: all 600 frames at low quality, judged for movement, timing and brightness
   (`renders/preview1/`, `renders/preview2/`, `preview-low-quality.mp4`).
5. Rounds 3 and 4, stills at full size, also used for timing (`renders/r3/`, `renders/r4/`, `renders/r5/`).
6. Final render and the passes above.

## Decisions I made alone

- Cartridge, barrel, air and target height as in the table.
- The melon lies with its long axis along the line of fire so the bullet goes through 37 cm of it.
- Sun behind and to the right of the shooter, so the camera side of everything is lit.
- The slow motion starts at 1/500 for the first few frames so the flash appears at once, then drops to 1/2400.
- Recoil takes about 10 ms in the real world, which is nothing at 1/2400. So the recoil and the dust are seen
  from the bullet looking back, as the film speeds up between 7.2 and 8.9 s.
- The camera rides 7 to 8 cm from the bullet with a short lens so the bullet stays large.
- As the camera leaves the eyepiece the scope picture stays lit in the glass (a real scope would black out),
  so the film never drops to a dark frame there.
- Exposure raised a little (+0.12 EV) and the move past the shooter swung wider, to keep the picture from
  going dark while the camera passes the suit.
- Helper agents: the rifle, the shooter with props, and the sound were built by three copies of this same
  model at the same effort, to my written spec, and I assembled and corrected them.
- Renders ran one at a time behind a lock file in this folder. Zach's standing rule on this machine is that
  heavy renders take one shared render lock, which is a file outside this folder. My first render command
  asked for it, found it already held for this gauntlet run by the run's lead (seen in the process list),
  and I stopped my waiting command. That one lock file is the only path outside this folder that I touched,
  and nothing was read from it. I also loaded Zach's two skill pages about this machine and Blender.

## What was hardest

- The black dirt above: it is silent, it does not happen on a single frame, and it came and went.
- Getting a rigid body to start with a velocity. Blender's keyframed "animated" switch dropped the velocity
  here; switching the flag from Python between two frames keeps it (`tests/t_rb_handoff.py`).
- Convex hulls of the warped pieces overlapped and blew the melon apart on their own. The fix was to
  collide with the true Voronoi cells and render the warped ones.
- The time clock: one curve has to serve the muzzle, 450 m of flight and the melon, a factor of 500 apart.
- A point lamp for the flash rendered as a white ball. The lamp is gone; the glowing gas lights the scene.

## Known issues

- I could not listen to the sound or watch the film play; movement was judged from frame strips and numbers.
- The spin on screen is true in the first slow-motion part (1.33 rev/s at the muzzle). In mid-flight the true
  figure would be about 570 rev/s on screen, a blur, so it is capped at 1.6 rev/s to stay readable. At the
  melon the true 2.3 rev/s is also capped to 1.6.
- The air ripple around the bullet (bow shock, tail shock, wake) is drawn far stronger than real air would
  bend light, and it is still faint.
- The recoil and the dust kicked by the brake are only seen small, behind the bullet. The muzzle flash is
  soft glowing gas, not a sharp flame.
- Pieces collide as their convex cells but are drawn with roughened faces, so a resting piece can sit up to
  about a centimetre into the dirt or above it. Drops and pulp bits do not collide with flying pieces.
- The burst velocities are scaled to about half of what a real hit would give, so the pieces land within a
  few metres and stay in frame. Many flesh chunks are of similar size.
- Brightness dips to 75 (video range) for about a third of a second at 4.2 s.
- The saddle in the downrange mountains exists in the second-pass frames only; the first-pass frames were
  rendered before it, with that part of the mountains out of view.
- The shooter's left hand and boots are simple; the ghillie strands are flat ribbons.
- No lens flare, bloom or grain was added.
