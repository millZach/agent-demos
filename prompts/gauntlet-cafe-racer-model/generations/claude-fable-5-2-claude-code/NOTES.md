# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-cafe-racer-model`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Calder 650 café racer: notes

Entry by claude-fable-5-2 (reasoning effort xhigh). An invented 1960s British café racer, the "Calder 650",
built entirely by Python in Blender 5.2.1 on <build-host> (RTX 4060, 8 GB).

## Numbers

| | |
|---|---|
| Mesh objects | 229, each named, in 18 collections (plus two empties, `Bike` and `Steering`, that pose it) |
| Triangles | 831,872 (421,586 vertices) |
| Materials | 39, all procedural shader nodes |
| Wheelbase | 1.400 m (front axle x = +0.70, rear x = -0.70) |
| Build time | about 3 s for `blender -b --python build.py` |
| bike.blend / bike.glb | 10.0 MB / 20.3 MB |
| Render device | Cycles on the GPU: OptiX, NVIDIA GeForce RTX 4060 (printed by every render, `CYCLES DEVICE: OPTIX [...]`) |
| Denoiser | OpenImageDenoise on the GPU, albedo + normal guides |

Collections: Frame, Suspension, Mudguards, Controls, Wheel_Front, Wheel_Rear, Drive, Engine, Carburettors,
Ignition, Gearbox, Exhaust, Bodywork, Seat, Electrics, Cockpit, Headlamp, Cables. `work/objects.txt` lists every
object with its collection, triangle count and materials.

## Render times (seconds per frame)

| Render | Size | Samples | Seconds |
|---|---|---|---|
| turntable.mp4, each of 360 frames | 1080x1350 | 400 | 10.5 on average (9.9 fastest, 13.7 slowest) |
| hero.png | 2160x2700 | 1024 | 81.6 |
| closeup-1.png (engine) | 2160x2700 | 1024 | 120.7 |
| closeup-2.png (front wheel and brake) | 2160x2700 | 1024 | 111.2 |
| closeup-3.png (cockpit) | 2160x2700 | 1024 | 73.1 |

All the final rendering together: 69.6 minutes (turntable 63.1, stills 6.4), against the 90 allowed.

Budget: I timed full-size turntable frames first (5.3 s at 256 samples, 10.5 s at 400; after the material changes
of round 4, 11.3 s and 11.1 s at 400), then chose 400 samples with a 0.01 adaptive noise threshold, which put
360 frames at about 67 minutes, and gave the four stills 1024 samples each.

Every line of `render_times.txt` is one render as it happened, tests included, and `python times.py` adds it up.
Renders that are not in the final set (29.7 minutes): two earlier sets of the four stills and 61 turntable frames
from three runs that stopped early (all replaced after round 4 below), and the low-resolution tests of the rounds.

The final turntable run was stopped once, at frame 41, by this machine's memory guard: other jobs ran the RAM
short and `bl.sh` marks our render as the one to give way first. `final.sh` carried on from frame 42. The frames
either side of the stop match (`work/look/tt_41_43.png`).

## The turntable, checked

`turntable.mp4`: H.264 High, yuv420p, 1080x1350, 30 fps, 360 frames, 12.000 s, a silent AAC stereo track of the
same length, `moov` ahead of `mdat` (faststart), 13.7 MB. Against the rendered frames it measures 46.9 dB PSNR.

`framecheck.py` on the 360 frames (`logs/framecheck.log`), and what I looked at:

- **Noise.** Grain in the plain backdrop is 0.46 of one 8-bit level (worst frame 0.48). Full-size crops of the
  spokes, chain and tank on consecutive frames show no speckle or smearing.
- **Flicker.** The backdrop's brightness never steps more than 0.125 of a level between two frames, and no frame
  differs from its neighbours by more than 1.06 times the local trend.
- **Clipping.** In every frame the outer 8 pixels are backdrop only: the bike never touches the edge of frame
  (it fills at most 93 % of it).
- **Floating parts.** `floatcheck.py`: none of the 229 objects is more than 0.5 mm from another part. Both tyres
  and the stand foot meet the floor (tyres 1.5 mm into it, the foot at 0.0 mm).
- **Loop.** Frame 360 to frame 1 changes less than a typical pair of frames, so the clip repeats without a jump.
- I looked at frames 1, 100, 160, 215 and 275 at full size and at a sheet of eight frames taken from the .mp4.

## How it is built

- `build.py` starts from an empty scene (`read_factory_settings(use_empty=True)`), runs eight modules, poses the
  bike, saves `bike.blend` and exports `bike.glb`.
- `hp.py` holds the hard points every module builds to: axles, rake, fork line, crank and gearbox centres, frame
  tube paths, cable ends. That is what lets the separately written parts meet.
- `geo.py` is the mesh kit (tubes, lathes, prisms, lofts, bevels). `font.py` is a stroke font I wrote, so all
  lettering is geometry: no font files. `mats.py` makes every material from shader nodes.
- Modules: `chassis.py` (frame, swingarm, shocks, forks, yokes, mudguards, stand, footpegs, brake pedal),
  `wheels.py` (tyres, rims, spokes, hubs, drum brakes), `drive.py` (chain, gearbox sprocket), `engine.py`,
  `exhaust.py`, `body.py` (tank, seat, oil tank, rear light, number plate), `cockpit.py` (headlamp, clocks,
  clip-ons, levers), `cables.py`.
- `studio.py` is the cove and lights, `preview.py` the test-round renderer, `render.py` the final stills and
  turntable, `final.sh` the script that runs all the final renders in order and then `encode.sh`, the ffmpeg step.
- Test tools: `check.py` lists parts from different modules whose surfaces intersect, `floatcheck.py` lists parts
  that touch nothing, `framecheck.py` measures the turntable frames (size, edges, grain, flicker, jumps, loop),
  `glbcheck.py` imports the .glb again and counts it, `blendlist.py` lists the .blend, `round.sh` runs one test
  round. `bl.sh` starts Blender at low priority with factory settings (no add-ons but Blender's own) once enough
  memory is free.
- Helpers: I split the modelling between five forks of myself (same model, same effort), one per group of
  modules, each working only in this folder, and did the layout, integration, materials, studio and all the
  looking and judging of the assembled bike myself.

## Decisions

- **The maker.** "Calder", a made-up name: Calder 650 on the tank badges, CALDER cast into the primary cover and
  brake plates and printed on the clocks. Tyres are "Fellmoor Roadracer", also invented. Number plate 652 CLD.
- **Layout.** A pre-unit 650 twin (separate gearbox) in a duplex cradle frame whose top rails and downtubes cross
  beside the headstock. Rake 26 degrees, trail 97 mm, 19 inch front wheel (3.25-19) and 18 inch rear (4.00-18).
- **Wheels.** 40 spokes each, laced cross-2 on the drum flanges and cross-3 on the small rear flange, heads
  alternately inside and outside the flange, a nipple for every spoke at the rim.
- **Chain.** 102 links of 5/8 inch pitch on 46 and 19 tooth sprockets. `hp.py` slides the gearbox about 3 mm
  until the chain closes on a whole, even number of links, so every pin is exactly one pitch from the next.
- **Pose.** The bike stands on its side stand, leaning 8.95 degrees, with the bars turned 16 degrees to the left.
  `build.py` solves the lean so both tyres and the stand foot touch the floor (tyres sunk 1.5 mm, as if loaded).
- **Finish.** Polished aluminium tank with a green enamel centre band, gold pinstripes and a leather strap;
  black enamel frame; green enamel headlamp shell; chrome exhausts with heat blueing over the first 25 cm from
  the ports; brushed aluminium oil tank; satin alloy brake plates on cast hubs; brown leather seat with
  tuck-and-roll pleats and real stitches; light dust in the tyre grooves.
- **Three metals, kept apart.** Chrome is darker, faintly blue and mirror-sharp (it reflects about two thirds of
  the light). Polished aluminium is whiter and carries the soft haze buffing leaves. Cast aluminium (crankcase,
  gearbox, hubs, head, yokes) is a matt mid grey with a sand-cast grain.
- **Studio.** A cream cove whose wall wraps only the far side, like a real cyclorama, so chrome and black enamel
  have something dark to reflect. One large overhead light, a wall wash, key and fill strips, a rim light.
- **Turntable camera.** The camera stays still at 0.50 m (axles are at 0.33 m) and the bike turns once. Because
  the bike is three times longer than it is wide, the lens breathes slowly between 126 and 224 mm so the bike
  fills the frame end-on as well as side-on; it never fills more than 93 % of the frame. Frame 361 would be
  frame 1 again, so the clip loops.
- **Stills.** Hero: three-quarter front from 35 degrees off the nose, 3.3 m away and a little above the tank, at
  f/16 so the whole bike is sharp. Close-ups at f/2.4 (engine), f/2.8 (front wheel) and f/4 (cockpit).
- **glTF.** Procedural nodes cannot travel in a .glb, so the exporter step unhooks them and each material exports
  its flat colour, metalness and roughness.
- **Only Blender's own add-ons.** `bl.sh` starts Blender with `--factory-startup`, so nothing installed on this
  machine is loaded; the only add-ons used are Cycles and the glTF exporter that ship with Blender.

## Test rounds

Each round: build, render low-resolution previews from several angles, look, compare with how real café racers
are built, fix. Previews are in `work/prev/`.

1. **Round 1** (`r1_*`, `r1c_*`: both sides, front-left, rear-right, engine both sides, cockpit, both wheels,
   top). The engine's top end was too small for the frame, with an empty gap under the tank: barrels, head and
   rocker boxes enlarged to real 650 proportions. The shock springs looked like stacked washers: rebuilt as
   round-wire coils. Megaphone hangers were long bright straps: replaced with short brackets. Black enamel
   rendered grey and the tyres looked dusty brown: materials fixed. Backdrop was tan, not cream: relit.
   The clutch and throttle cables cut into the frame rails: rerouted beside them with ties.
2. **Round 2** (`r2_*`: both sides, engine both sides, rear wheel). Proportions now right: wheel size, rake and
   the engine filling the cradle. The cast name on the polished primary cover could not be read: given a
   black-filled panel. The right side of the engine was plain: crankshaft end cap, oil pressure release valve,
   drain plug and breather hose added.
3. **Round 3** (`r3_*`, `r3b_*`, `r3d_*`, `r3tt_sheet.png`: the four final shots at low resolution, eight frames
   round the turntable, and four detail views). The dial faces were washed grey by reflections: dial black made
   matt and the glass given a low index. Close-up framing and depth of field tuned. Turntable lens made to
   breathe after the end-on frames came out tiny.
4. **Round 4** (`r4_*`, `r5_*`, `r6_*`, `r6v_*`, `r6_tt_sheet_*`, `r7_*`, `cam_*`, `sheet_*`: seven views, the
   four final shots, eight frames round the turntable, fourteen framing tests). I came back to the finished
   stills after a break and they failed the brief's material list: the polished alloy tank, mudguards and engine
   covers were as mirror-bright as the chrome exhausts, and the cast cases and hubs were nearly white, so the
   bike read as "chrome everything". Fixed in `mats.py` (see "Three metals" above) and compared side by side
   with the earlier stills (`work/final_v1/`, `work/look/c1_tank_v1_v2.png`). Two shots were weak as well. The
   hero left the bike small in the frame, seen from axle height: moved in from 4.6 m to 3.3 m and up from 4.5 to
   10 degrees. The cockpit close-up hid the headlamp behind the clocks and cut the tank out: reframed from the
   rider's left so both clocks, the top yoke, a clip-on with its lever and grip, the headlamp shell and rim, and
   the tank's stripe and strap are all in it. The polished top yoke burnt out to white under the overhead light:
   yokes changed to as-cast alloy. Everything final was rendered again from this build.

`check.py` was run on every round. On the final build it reports 39 touching pairs between modules, and I went
through all of them: each is a joint (axle through the fork lugs, bolts through tubes, pipes on their unions,
cables seated in their ferrules, brackets on the mudguard).

A late check after round 3: I wrote `floatcheck.py`, and it found two parts inside the headlamp touching nothing:
the lens sat 0.5 mm clear of the chrome rim and the reflector 1.0 mm clear of the shell. I added the rubber
gasket a real lamp has round the glass and seated the reflector's flange in the shell. `floatcheck.py` reports
229 objects, none floating, on the final build.

`glbcheck.py` imports `bike.glb` into an empty scene: 229 mesh objects, 831,872 triangles, 39 materials, the same
as `bike.blend`, at the same scale (2.08 m long, 1.05 m high).

## What was hardest

- **Making separately built parts meet.** Frame, engine, wheels and cables only line up because every one of
  them reads the same hard points. The first assembly still had cables inside frame tubes and a speedometer
  drive cutting a fork leg.
- **Proportions.** The first engine had all its parts and still looked wrong, because its barrels and head were
  too small for the frame (barrels 115 mm tall, now 128; head 85 mm, now 95; fins widened to 235 and 250 mm).
  That only showed in a side view of the whole bike.
- **Bright metal on a cream backdrop.** A fully wrapped cove makes chrome look white and black enamel look
  grey. Opening the camera side of the cove and removing the paint's own gloss under the clear coat fixed the
  black. Telling chrome, polished alloy and cast alloy apart took a fourth round: in a white room all three
  reflect the same white unless their reflectance and haze really differ.
- **Readable clocks.** Thin raised numerals under a glass dome vanish under big soft lights.
- **A closed chain.** Getting 102 pins exactly one pitch apart round two sprockets needed a solver.

## Known issues

- The green enamel band and its gold pinstripes run along the top of the tank, so they show in the cockpit
  close-up and from above but hardly at all in the hero or from turntable height, where the tank is bare alloy.
- In the cockpit close-up the top yoke is almost as bright as the backdrop. It holds its shape but shows little
  of its cast grain.
- The tyres read as warm dark grey, not black: rough rubber under cream light, plus the dust.
- Engine mounting studs pass straight through the frame tubes with nuts outside; there are no welded lugs.
- Fork stanchions and the steering stem are modelled only where they can be seen (they stop inside the yokes
  and gaiters).
- The clocks sit 18 mm further forward than first laid out, to clear the top yoke, and the headlamp bowl is
  shallow (112 mm) to clear the lower yoke.
- Glass on the clocks, headlamp lens and bulb casts no shadow, and the clock glass has an unrealistically low
  refractive index (1.12). Both are there so the dials and reflector stay readable.
- No wiring harness, no chain guard, no horn. The kick-start pedal is modelled folded.
- The turntable's lens zooms slowly as the bike turns (see Decisions). It is a real camera move, not a fault,
  but the bike's size in frame is not constant.
- The .glb carries flat material values only (see Decisions), so it looks plainer than the renders.
- Blender's glTF exporter prints `ERROR MeshOptimizer is not available` during the build. That is an optional
  compression library missing from this Blender install; the export itself completes (`glbcheck.py` above).
- The work was interrupted twice (07:48 to 08:31 and 09:50 to 11:48) and in between waited three times, about
  50 minutes in all, for memory or for another job to leave the graphics card, which cannot run two renders at
  once. PROGRESS.md has the times. Nothing in the result depends on it: every final image comes from one build
  and one run of `final.sh`.
