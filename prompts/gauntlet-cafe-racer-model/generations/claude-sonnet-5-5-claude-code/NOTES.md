# Claude Sonnet 5.5 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-cafe-racer-model`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Ashcombe Sparrowhawk 650

An invented 1960s British cafe racer, built entirely from Python in Blender 5.2.1.
The maker (Ashcombe), the hawk badge, the tyre brand (Ferndale) and the plate
(SPK 650) are made up.

## Files

| File | What it is |
|---|---|
| `build.py` | `blender -b --python build.py` builds everything from an empty scene and writes `bike.blend` and `bike.glb` |
| `src/` | geometry kit, stroke alphabet, materials, one module per assembly, studio, glTF export |
| `render.py` | `-- stills` and `-- turntable` final renders |
| `encode.py` | frames to `turntable.mp4`, then checks it with ffprobe |
| `check.py` | floating parts, crossing surfaces, floor contact |
| `preview.py` | low resolution review views |
| `bike.blend`, `bike.glb` | the model |
| `hero.png`, `closeup-1.png` (engine), `closeup-2.png` (front wheel and brake), `closeup-3.png` (cockpit) | 2160x2700 stills |
| `turntable.mp4` | 12 s, 1080x1350, 30 fps, silent AAC track |
| `previews/` | what each review round looked at (`round1` to `round6`, then `finals_v1` to `finals_v3`, `finfix` and `tiles` for rounds 7 to 9) |
| `work/` | small probe and patch scripts used along the way; not needed to build or render |

## Model numbers

- Mesh objects: 1066, each named, in 20 sub-collections under `Cafe_Racer`
- Triangles: 1,820,653 (modifiers applied)
- Wheelbase 1.397 m, seat height 0.777 m, ground clearance 0.154 m, bar width 0.70 m
- Wheels: 19 in front (3.25-19), 18 in rear (3.50-18), 40 individually modelled spokes each, laced cross-3
- Chain: 108 separate links at exact 5/8 in pitch on 17 and 46 tooth sprockets
- Rake 26 degrees; the bike rests on its side stand at 9 degrees of lean

Proportions were set against the Triumph Bonneville T120 of the period as a
reference point (about 1.40 m wheelbase and 0.77 m seat height, from
en.wikipedia.org/wiki/Triumph_Bonneville_T120 and bikez.com). The design itself
is original.

## Rendering

Device: **NVIDIA GeForce RTX 5070 Laptop GPU, Cycles OptiX**, GPU only (every
render log prints and confirms it). OpenImageDenoise with albedo and normal
passes, AgX Medium High Contrast.

| Output | Size | Samples | Time |
|---|---|---|---|
| `hero.png` | 2160x2700 | 192 | 69 s |
| `closeup-1.png` | 2160x2700 | 192 | 81 s |
| `closeup-2.png` | 2160x2700 | 192 | 77 s |
| `closeup-3.png` | 2160x2700 | 192 | 79 s |
| `turntable.mp4` | 360 frames at 1080x1350 | 64 | 5.7 s per frame, 34.4 min |

Samples are a ceiling: adaptive sampling (threshold 0.012, at least 32) stops
earlier on clean pixels. The budget was set from timed test frames (about 6 s a
turntable frame, under 2 minutes a still).

**Total of all final rendering: 81 minutes**, counting three superseded sets of
stills and one turntable pass that was stopped at frame 190. The delivered set on
its own took 39.5 minutes. Some runs were two to four times slower than
others on this laptop (one hero render took 222 s against a usual 69 s); the
cause was outside these scripts and I did not look into it.

## Checks run on the finished files

- `blender -b --python build.py`: exit 0, no errors, writes `bike.blend` and
  `bike.glb`; same vertex fingerprint as the file the renders were made from.
- `bike.glb` re-imported: 1066 meshes, 1,820,653 triangles, same bounds.
- `check.py`: 1066 parts all connected to the frame, no floating groups, both
  tyres and the side stand on the floor.
- `turntable.mp4`: H.264 yuv420p, 1080x1350, 30 fps, 360 frames, 12.0 s, silent
  AAC track, index at the front. Decoded frame by frame: the bike stays at least
  25 px from every edge, no frame changes more than 1.12 times as much as its
  neighbours (no flicker spikes), the loop seam matches an ordinary frame step,
  and the empty backdrop varies by 0.17 to 0.30 grey levels.
- Stills: all four 2160x2700.

## Review rounds

1. **Round 1** (13 views): proportions held up. Faults: knee recess read as a shiny
   dish, sparkly brushed grain, zigzag paint at the tank tail, header colours too
   loud, bright front engine plate, brown tyre dust, uneven backdrop, weak contact
   shadows, washed-out dials, cables and pipes passing through fins and pedals,
   fork yoke into headlamp.
2. **Round 2**: those fixed, and an automatic floating and crossing check added.
   It found real clashes: bottom yoke into the down tubes, tank into the top
   tubes, chain into a nut, wires through the rails and mudguard, hoses through
   the frame.
3. **Round 3** (14 views): clashes cleared. Still wrong: knee recess nearly
   invisible, messy gold shape at the tank tail, battery straps looking like
   stickers, plain top yoke, weak brake scoop.
4. **Round 4** (stills and turntable framing): stitched leather pads in the knee
   recesses, rounded paint panel, painted side cover, engraved top yoke, bigger
   scoop with a dark mouth. Found a horizon line in the backdrop and an empty
   upper third in the cockpit shot.
5. **Round 5** (half-size stills): backdrop made seamless, darker fin roots and
   more barrel fins, front tyre lettering moved out from behind the mudguard
   stays, cockpit reframed.
6. **Round 6** (extra angles, glb re-import, timing tests) before the finals.
7. **Round 7** (first full-size finals, read as crops): sliver-shaped shading
   faults across several barrel fins, a dark spot at the front mudguard tip and
   too much empty space above the cockpit. Fins are now built directly with flat
   faces and their own rounded rim, the mudguard has one continuous rolled edge
   and a broader tip, the cockpit is reframed, and all stills were rendered again.
8. **Round 8** (full-size crops of the second finals): engine number overrunning
   its plate into the timing cover, stair-stepped stitching on the knee pads,
   herringbone shading on the knee recess wall, tank badge letters crowding the
   rim. Fixed, checked as crops, and the stills rendered a third time.
9. **Round 9** (turntable frames while rendering): dark nicks in the number
   plate and badge lettering, caused by repeated points where glyph arcs join.
   Fixed in the stroke alphabet, turntable stopped at frame 190 and restarted,
   stills rendered again.

## Decisions made without asking

- British racing green with a double gold pinstripe, polished alloy below it,
  cognac leather for seat, tank strap and knee pads.
- Timing side (right) faces the camera in the hero shot; the turntable opens on a
  front three-quarter view.
- Side stand rather than an upright pose, so nothing is held up by magic.
- All lettering uses a stroke alphabet written for this project, so no font files.
- The turntable camera eases in and out (about 5.9 to 8.3 m) over the turn. A
  motorcycle is far wider side-on than end-on, and a fixed camera in a 4:5 frame
  left it small for most of the clip.
- The far backdrop is seen by the camera as a smooth cream gradient; lighting and
  reflections still come from the lit paper and soft boxes.
- GPU and process priority: OptiX device only, printed and confirmed in every
  log; Blender runs at Windows idle priority, one render at a time.

## What was hardest

- Packing: a twin, its frame, tank, yokes, cables, hoses and wiring share very
  little space. Getting tubes to meet at joints without anything else passing
  through anything took several passes with the crossing check.
- Making a concave knee recess read in polished aluminium, which mirrors a cream
  studio and hides its own shape.
- A seamless sweep: the lit floor and wall differ by almost two to one in linear
  light, which showed as a horizon.

## Known issues

- `check.py` still lists crossing surfaces. They are joints by construction:
  welds, bolts, tubes into tubes, cables into ferrules and adjusters, spokes into
  hubs and rims, tyre beads in rims, chain links overlapping at their pins, fork
  legs through yokes. The smallest grazes left (a throttle cable on its guide
  stalk, the loom on a coil clamp, the seat pan sunk 2 mm onto its rails) are not
  visible in any delivered image.
- `bike.glb` has no procedural shaders: materials are flat PBR with vertex colours
  for header blueing, tyre dust and leather wear. The tank pinstripe is assigned
  per face so it is slightly stepped, and the headlamp lens looks whiter.
- The model is not rigged: steering, wheels and levers do not move.
- The turntable does not fill the frame evenly. Side-on there is generous space
  above and below, because a 4:5 frame is limited by the bike's length. Near the
  dead-front and dead-rear views the bike is under half the frame width, because
  the camera only dollies part of the way in.
- In the dead-front view the chrome silencers reflect the cream studio and nearly
  merge with the backdrop.
- Tyre sidewall lettering is raised black on black and is faint at full-bike size.
- In the cockpit close-up the hardware around the top yoke reflects in the nose
  of the tank as small pale patches. They are true reflections, but at a glance
  they can look like marks in the paint.
- From the rider's seat the clocks hide most of the headlamp shell, as they do on
  the real thing, so the cockpit shot shows only its rim and the ammeter.
