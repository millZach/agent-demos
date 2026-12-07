# Claude Opus 5.5 — Build Notes

- **Prompt:** [`gauntlet-cafe-racer-model`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `default`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# Weycroft 650 café racer — notes

An invented 1960s British-style café racer ("Weycroft" is a made-up maker; tyres are "Corran
Racemaster", plate "WCR 642"). Every mesh, texture and letter comes from the Python in this folder.

## How to rebuild

    blender -b --python build.py        # empty scene -> bike.blend + bike.glb (about 6 s)
    blender -b bike.blend --python check.py            # interpenetration report
    ./final.sh && ./encode.sh                          # final renders + turntable.mp4

Files: `build.py` (entry), `layout.py` (all key dimensions), `lib.py` (mesh builders: revolve,
sweep, extrude, superellipsoid, fillets), `font.py` (my own stroke font, used for every letter on
the bike), `wheels.py`, `chassis.py`, `engine.py`, `drive.py`, `bodywork.py`, `controls.py`,
`materials.py`, `studio.py`, `render_preview.py` / `render_views.py` (test rounds),
`render_final.py`, `shots.json` (still cameras).

## Numbers

- Bike objects: **112** separate named meshes in 9 sub-collections of `Bike`
  (Frame, Suspension, Wheels, Engine, Exhaust, Drive, Bodywork, Controls_Cables, Lights_Instruments).
  Studio lives in its own `Studio` collection and is not exported to the GLB.
- Triangles (bike only): **1,540,478** (the two tyres with real tread geometry are ~0.6 M of that).
- Wheelbase 1.400 m, rake 26°, trail 84.5 mm, 64 mm yoke offset. 19 in front rim with 3.25-19 tyre,
  18 in rear rim with 3.50-18 tyre, both about 0.645 m overall diameter.
- Chain: 104 links of 5/8 in pitch on a 19T gearbox sprocket and 46T rear sprocket. The gearbox
  sprocket position is solved (like a chain adjuster) so a whole even number of links wraps exactly,
  with every pin sitting in a tooth seat on both sprockets.
- Wheels: 40 spokes each, laced cross-3 from alternate flanges, half leading / half trailing, heads
  alternately in and out, each spoke with its elbow, head and nipple.
- Bike leans 7.5° onto the side stand; the stand length is solved so its foot pad sits flat on the floor.
- Render device: **GPU, OptiX, NVIDIA GeForce RTX 4060** (printed by every render script, see logs/).
- Turntable: 1080x1350, 360 frames, 288 samples (adaptive, threshold 0.01) + OptiX denoise:
  **7.6 s per frame**, 2750 s (45.8 min) for 360 frames.
- Stills: 2160x2700, 512 samples + denoise: hero 52.6 s, closeup-1 61.5 s, closeup-2 61.8 s, closeup-3 57.0 s.
- Total final render time: 2988 s = **49.8 minutes** (budget was 90). A first final run was stopped
  after ~9 minutes when the collision check caught a shock touching a seat stay; counting that
  aborted run, the GPU spent about 59 minutes on final renders.
- Turntable verification: backdrop luminance in a fixed corner varied by 0.05/255 across 200
  frames (no flicker); first frame is a lit three-quarter view; H.264 yuv420p 1080x1350 30 fps,
  360 frames, 12.000 s, silent AAC track, moov atom before mdat (faststart).

### Render budget
Timed before committing: one turntable frame at 128 spp took ~4 s, at 256 spp ~6.5 s; the hero at
512 spp took 52 s. 360 frames x ~7.5 s at 288 spp ≈ 45 min plus four stills ≈ 5 min, which leaves a
wide margin under 90 minutes, so I spent it on samples to keep the turntable free of noise and
flicker (fixed seed, no animated noise pattern, clamped indirect light).

## Test rounds (all previews in `previews/`)

1. **Round 1** (`previews/r1`): first full build. The lighting was ~3 stops too hot: AgX was
   compressing a very bright scene so gloss black frame and black rubber read as silver-grey.
   Compared against real Tritons / featherbed twins: the engine was far too small for the frame
   (big empty gap between head and tank), and the tank was a thin flat-bottomed lozenge sitting on
   top of the frame. Fixes: lights cut to ~35%, darker world, brighter cream backdrop with its own
   wash light; engine enlarged (taller barrels and head, bigger fins, bigger cases and carbs) and
   raised so the rocker boxes sit ~9 cm under the rails; top rails narrowed and lowered; tank
   rebuilt with a tunnel over the rails and skirts that hang down over them, and made longer.
2. **Round 2** (`previews/r2`): proportions now read like a café racer. Wrote `check.py`
   (BVH triangle overlap test between every pair of meshes) and fixed what it found: tank skirt
   and nose passing through the rails, tank strap sinking into the tank, coils/HT leads running
   through the carburettors, fuel taps hitting the rails, megaphone straps through the brake
   pedal (replaced with header hangers to the frame), head-stock cups into the yokes, headlamp
   touching the bottom yoke. Added an oil tank and hoses to fill the empty rear frame bay.
   Clock faces were unreadable under the glass (glass blocked direct light and mirrored the
   backdrop) — switched the clock glass to a thin cover-glass shader (transparent + Fresnel
   reflection).
3. **Round 3** (`previews/r3`): framed the hero and the three close-ups, checked the clocks,
   tyre lettering, number plate (plate text was wider than the plate — shrunk), rear lamp,
   chain and sprockets, toned the heat blueing down from rainbow to straw/blue, made the cast
   crankcase less mirror-like, and timed the final renders.

## Decisions (made alone, logged here)

- Layout: chain and primary drive on the left, kick-start and timing cover on the right, front
  brake drum plate on the right (cable from the right lever), rear brake drum on the right with a
  rod from the right pedal, gear pedal on the left with a linkage rod. (Many real 1960s British
  bikes had gears on the right; I chose this to keep the brake rod and the chain on opposite sides.)
- Paint: polished aluminium tank with a gloss British-racing-green enamel band and gold pinstripes,
  matching green seat hump with pinstripes, gloss black enamel frame and swingarm, polished
  alloy mudguards, chrome headers and reverse-cone megaphones, brushed alloy rims.
- Lettering: no font files at all; `font.py` is a stroke font I drew on a 4x6 grid. Tyre
  sidewalls carry raised rubber lettering, clocks carry printed numerals, the plate is raised
  metal characters, the tank badges and the primary cover carry raised chrome WEYCROFT lettering.
- Render lock: final renders ran under `flock` on the shared render lock this machine uses, at
  `nice -n 19`, one at a time.
- The bike turns on a turntable (empty `Turntable`) while camera and lights stay fixed, so the
  seamless backdrop is always behind it; the stills use the same rig with the turntable set to a
  chosen angle.

## What was hardest

Getting the chain right: making the links land exactly on the sprocket teeth needed the pitch
polygon closure to be solved, not approximated. After that, the fuel tank: a single parametric
surface with knee cut-outs, a tunnel over converging frame rails and skirts that must clear
every rail, plus decals (badges, knee pads, strap) that conform to it. And the lighting: a
bright cream cyclorama makes everything glossy reflect cream, so black only reads as black when
the exposure is right.

## Known issues

- `check.py` lists 127 touching/intersecting pairs. I went through them: all are parts that
  are meant to be joined or inserted (axles through hubs and fork legs, stanchions in yokes,
  bolts through lugs, spokes into hub flanges and rim, tyres seated on rims, lettering embedded
  0.3 mm into the sidewall, decals sitting on the tank with their backs ~1 mm into it, cables
  entering their stops). No part passes through something it should not, as far as the check and
  the renders show.
- The GLB carries the geometry, hierarchy and base material values; the procedural shader
  details (pinstripes, heat blueing, dust, leather wear, cast texture) only exist in Cycles.
- Spokes are straight and cross without the slight bend real spokes have at the last cross.
- The tread grooves are displaced vertices, so groove walls are slightly sloped rather than sharp.
- The clutch cable crosses the left side of the engine in a free curve rather than being clipped
  to the frame.
- Front brake is a single-leading-shoe drum; no speedometer drive cable is modelled.
- The side stand is short (0.145 m) because it pivots right off the lower frame rail.
- In closeup-3 (rider's view) the headlamp is mostly hidden behind the clocks and top yoke; only
  the top of its chrome shell shows, as it would from the saddle.
- `check.py` final run: 127 pairs, all reviewed as intended joints (see logs/check_final.txt).
