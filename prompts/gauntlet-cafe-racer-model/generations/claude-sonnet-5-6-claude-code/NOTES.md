# Claude Sonnet 5.6 (next) — Build Notes

- **Prompt:** [`gauntlet-cafe-racer-model`](../../prompt.md)
- **Model:** `claude-sonnet-5-6`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Ardent Kestrel 650 - 1960s cafe racer, built entirely from Python

Model: claude-sonnet-5-5, reasoning effort 30. Event 4 of 5 (Model Gauntlet v3).

## What is in this folder

| file | what |
|---|---|
| `build.py` | `blender -b --factory-startup --python build.py` builds the whole bike from an empty scene in about 1.2 s, saves `bike.blend` and exports `bike.glb`. Parts live in `lib/` (geometry helpers, dimensions, materials, one module per area of the bike). |
| `bike.blend`, `bike.glb` | the model (glb has the 160 bike objects, not the studio) |
| `render.py` | the G4 render driver (turntable frames, stills, timing, preview rounds) |
| `turntable.mp4` | 12 s, one full turn, 1080x1350, 30 fps, H.264 yuv420p, silent AAC track, faststart |
| `hero.png`, `closeup-1.png`, `closeup-2.png`, `closeup-3.png` | 2160x2700 stills (engine, front wheel and brake, cockpit) |
| `tools/` | my own preview, overlap-audit and encode scripts |

Everything is code: meshes are bmesh lathes, lofts and parallel-transport sweeps; textures are procedural shader nodes plus a few images painted with numpy
(heat-blue gradient, dial faces, tank badge, number plate, a stroke font I wrote for the lettering). No downloaded or generated asset of any kind.

## The numbers

- Objects in `bike.blend`: 175 (156 bike meshes, the cove backdrop, 6 reflection cards and flags, 7 lights, 1 camera, 4 empties). 12 collections: Frame, Engine, Exhaust, Front_End, Rear_End, Wheels, Bodywork, Controls, Drive, Lights_and_Instruments under `Ardent_Kestrel_650`, plus Studio.
- Triangles: 383,528 (197k vertices). 39 materials.
- Scale: real metres. Wheelbase exactly 1.400 m, rake 27 degrees, 3.25-19 front and 4.00-18 rear tyres, seat about 0.80-0.89 m, tank 0.58 m long. The bike leans 9 degrees on its side stand and is dropped so both tyres touch z = 0.
- Render device: Colab G4, OptiX on an NVIDIA RTX PRO 6000 Blackwell Server Edition (confirmed in the job log), OpenImageDenoise on the GPU with albedo and normal passes, AgX view transform.
- Seconds per frame, measured on the G4 (OptiX, denoised): turntable frame 1080x1350 at 256 samples 2.2-2.6 s (the timing frame); final frames at 512 samples average 4.2 s (4.05, 4.18 and 4.29 s in the three jobs). Stills 2160x2700: about 10 s at 256 samples, final at 1536 samples 50-55 s each (hero 49.9, engine 55.2, wheel 52.5, cockpit 54.4).
- G4 time for the final images: 4.6 min (stills) + 9.3 + 9.5 + 9.8 min (360 turntable frames in three jobs) = 33.2 min including upload and download. All G4 jobs of the whole event, including 11 short test jobs and one discarded earlier full pass (rendered before I found the side-stand bug below), add up to about 81 min, so even that stays under the 90 minute budget.

## Proportion checks (the main risk)

Compared against how a Norton Dominator / Triumph Bonneville style cafe racer is put together, from side, three-quarter and front previews each round:
- Wheels: 19 in front, 18 in rear, both about 0.66-0.67 m overall, as on a real Bonneville-class bike.
- Rake 27 degrees with 50 mm fork offset (trail about 113 mm), 1.40 m wheelbase.
- Engine: the first builds had the engine too small and a gap above the head to the tank. The cylinders, head and fins were enlarged and the head raised until the plug caps sit just under the tank, as on a real twin.
- Tank: knee cut-outs pull the lower flanks in behind the filler; the tank straddles the top tube through a tunnel.
- Seat: a long single hump, nose tucked under the tank tail, rear loop ends behind the hump.
- Clip-ons below the top yoke, clocks on stalks above the yoke, headlamp slung between the fork legs.

## Test rounds (each one: previews from several angles, look, fix)

1. Local Cycles/EEVEE previews from the side and three-quarter: engine too small, gap to tank, tyre dust looked like mould (now fine noise), knee pad was a black rectangle, badge text clipped, headlamp shell cut into the head tube.
2. First G4 timing renders: OptiX denoiser would not start (switched to OpenImageDenoise on GPU), relative output paths failed, lights were about 8x too bright, wall looked grey-brown.
3. Backdrop and framing: wall brightened with a wash light, the camera was looking at the wrong side of the cove for the stills (now every still turns the bike instead of walking the camera round it, so the cream cove is always behind), turntable fit rewritten to use real vertices.
4. Clearance round. A BVH overlap audit over all 156 parts found: number plate cutting into the rear tyre (moved back on longer arms), swingarm cross brace passing through the tyre (moved ahead of it), kick-start lever crossing the brake pedal and the pedal pad hitting the right header (pedal re-routed), plate text mirrored (UV fixed). A second audit measured the gap of every part to its nearest neighbour: nothing floats (largest gap 10 mm, a baffle nested inside its silencer).
5. Look round. Black reflection flags and a lower ambient world so the chrome gets dark edges instead of melting into the cream; knee pad was z-fighting the tank because it snapped to ring vertices (now interpolated on the real faceted surface); cast alloy darkened; three closeups recomposed; turntable starts on the front three-quarter so the thumbnail is a hero angle.
6. Final audit before the last renders. A first full pass at 640/2048 samples was nearly rendered (stills and two thirds of the turntable) when a lowest-point-per-part check showed the side-stand foot 8.6 cm below the floor (the lean maths had a sign error, so the stand passed through the studio floor and would have stuck out under the bike in the glb). Fixed in `lib/rear.py` and `build.py` (foot now sits exactly on z = 0 with a visible pad), the bike was rebuilt, and every still and all 360 turntable frames were re-rendered at 1536/512 samples so every deliverable shows the fixed model. The earlier frames were discarded.

## Checks run on the finished files

- `build.py` from an empty scene (`blender -b --factory-startup`): exit code 0, no tracebacks, about 1.2 s. `bike.glb` re-imports into a clean Blender with 156 meshes and 383,344 triangles.
- Overlap audit (`tools/audit.py`, BVH triangle tests on every pair of parts) and floating audit (`tools/audit4.py`, gap from every part to its nearest neighbour): the remaining overlaps are the intended ones (nuts in plates, tubes in lugs, rollers in link plates, tread lugs in the carcass, tank pad skirt in the tank); no part floats; lowest point of every part is at z = 0 (tyre tread lugs sink 3.5 mm, the stand foot pad sits flat).
- `turntable.mp4`: ffprobe says h264, yuv420p, 1080x1350, 30 fps, 360 frames, 12.000 s, plus an AAC stereo 48 kHz track (silent), moov atom before mdat (faststart). First frame mean luma 214 of 255, so it is not black.
- Turntable frames (`tools/checkframes.py`, all 360): no frame has anything of the bike touching the border (so no clipping), the frame-to-frame difference curve is smooth (it moves between 1.5 and 11.8 with the camera dolly and never jumps more than 0.7 between neighbours), and the seam from frame 359 back to frame 0 has the same difference (5.4) as ordinary neighbours (5.2). Looked at a six-frame montage pulled from the encoded mp4 and at 100 percent crops of neighbouring frames (60/61 from the first pass, 200/201 from the final one): no visible noise, flicker or floating part.
- Stills: all four are 2160x2700, opaque RGB PNG.

## Decision log

- Invented maker: "Ardent", model "Kestrel 650", a stylised bird badge on the tank (painted by code). Plate "ARD 650" on a UK-style yellow rear plate. The tyre is "ARDENT ROAD SPORT 3.25-19" / "KESTREL ROAD SPORT 4.00-18 REAR" (real stroke-font geometry, raised on the sidewall).
- Colours: British racing green tank with gold pinstripe and a bare polished lower tank, black frame, brown leather seat, chrome and polished alloy.
- Frame: tubes are swept along fillet paths and end in lugs, plates and gussets; head tube, top tube, down tube, cradle, seat rails and rear loop all meet at shared points.
- Wheels: 36 spokes per wheel, 3-cross lacing, outer and inner flange holes alternate, each spoke has its own nipple; the rim, hub, drum, backing plate (with cooling scoop and brake arm) and tyre are separate objects. The rear tread is individual lugs, the front is ribbed.
- Chain: a closed path of tangents and arcs round the 19T and 46T sprockets; 114 links on a 5/8 in pitch with plate pairs, rollers and pins. The sprocket centre distance is solved so the chain closes on an even link count.
- Cables follow routes from lever to part (brake to the front drum arm, clutch to the case, throttle to a junction and two carbs).
- Studio: cream cove cyclorama, one big key softbox, a fill, an overhead box, two rim strips, a backdrop wash, emissive strip cards (reflection only, hidden from the camera) and three black flags (reflection only). Soft contact shadows come from the area lights; no shadow-catcher trick.
- Turntable: the Turntable empty rotates the bike, the camera stays on the -y side of the cove. Camera height 0.60 m (axle height is 0.33 m), 85 mm lens, dolly distance fitted per frame to the real vertices with a 7 percent margin and then smoothed with a 5-harmonic low-pass so the move glides without ever clipping the bike.
- Stills use the same trick: the bike is turned and the camera placed on the cove side. Close-ups use depth of field (f/4 to f/6.3 on a 36 mm sensor, focus on a named empty).
- Sampling: timed a 1080x1350 frame at 256 samples (2.2-2.6 s) and a 2160x2700 still at 256 samples (about 10 s), then set 512 samples for the 360 turntable frames (about 4.2 s each, 25 min) and 1536 samples for the stills (about 52 s each) so the whole final pass fits well inside the 90 minute budget. Fixed sample count with no adaptive sampling so every frame gets the same noise, denoised.
- Encoded with ffmpeg libx264 (crf 15, slow), yuv420p, 30 fps, a silent stereo AAC track, `-movflags +faststart`; frame 0 is the front three-quarter.

## What was hardest

Getting the proportions to read as a real bike while every part also stays separate and clear of its neighbours. The chain closing on whole links, 72 spokes laced without crossing the hub, the tank tunnel over the top tube and the dial faces being readable were each a few rounds. The biggest time sink was the studio: a cream room full of chrome reflects cream everywhere, so metal looked white until I added black reflection flags and cut the ambient light.

## Known issues

- The tank rear end and the seat nose overlap by about 1 cm, and the top tube ends inside the tank tail (hidden). Not visible in any shot.
- Fork gaiters are smooth folds, not fabric simulation; the brake cables are plain tubes with ferrules.
- Spokes are 3.5 mm thick, so at 1080x1350 the finest ones are about one pixel wide. The 512-sample denoised frames hold them steadily from frame to frame (checked), but a very sharp eye may see them thin out at grazing angles.
- The glTF export prints a "MeshOptimizer is not available" log line; the file is written and loads. Procedural noise bumps do not survive glTF, so in the glb the metals are flat PBR values, painted images and colours are kept.
- Clock faces are readable in close-up 3 (rev counter 0-8, speedometer to 120) but the glass reflects a bright card, which washes part of the speedometer.
- No engine internals; the cases are cast shells with covers, bolts and screws.
