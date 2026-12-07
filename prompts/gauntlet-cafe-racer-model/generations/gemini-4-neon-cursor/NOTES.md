# Gemini 4 Neon (xhigh) — Build Notes

- **Prompt:** [`gauntlet-cafe-racer-model`](../../prompt.md)
- **Model:** `gemini-4-neon`
- **Harness:** `cursor`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-20`

## Original Build / Review Notes

# ALDER 650 MONZA — Model Gauntlet Event 4 Notes

## Model & Scene Summary
- **Subject:** Original 1960s British café racer ("ALDER 650 MONZA"), built 100% procedurally in Blender 5.2.1 Python (`build.py` + modular `parts/` scripts).
- **Scale:** Real-world metres; wheelbase 1.410 m, 18-inch rims (`r = 0.2286 m`), 650 mm tyres resting cleanly on `Z = 0.000`, 25.5° fork rake, 0.742 m horizontal café racer bone line.
- **Object count:** 299 named mesh objects organized into `Wheels`, `Chassis`, `Engine`, `Bodywork`, and `Cockpit` collections (excluding studio cyclorama, lights, and cameras).
- **Triangle count:** 160,842 triangles.
- **Textures (100% code-generated in pure Python + NumPy, packed into `bike.blend`):**
  - `speedo.png` (1024×1024): ALDER Chronometric 0–140 MPH dial with `04821` odometer
  - `tach.png` (1024×1024): ALDER 0–9 RPM ×1000 dial with crimson 7–9 redline
  - `tyre_sidewall.png` (2048×2048): Radial bump map with raised `"ALDER ROADMASTER • 4.00 - 18 • NYLON • BRITISH MADE"` lettering
  - `tank_badge.png` (1024×512): Winged gold & British Racing Green `"ALDER 650 MONZA"` tank crest
  - `number_plate.png` (1024×640): Pressed black & silver British rear plate `"ALD 650"`

## Render Device & Performance
- **Render engine:** Cycles with OptiX denoising (`use_animated_seed = False`, `use_persistent_data = True` for turntable).
- **Render device:** `GPU BACKEND: OPTIX USING: ['NVIDIA GeForce RTX 5070 Laptop GPU'] DENOISER: OPTIX`
- **Final 2160×2700 stills (144 samples, adaptive threshold 0.015):**
  - `hero.png`: 60.07 s
  - `closeup-1.png` (engine, f/2.8 DoF): 62.42 s
  - `closeup-2.png` (front wheel & TLS drum brake, f/2.8 DoF): 62.74 s
  - `closeup-3.png` (cockpit clocks/bars/headlamp, f/3.2 DoF): 56.79 s
- **Final 1080×1350 turntable (360 frames @ 30 fps, 64 samples, adaptive threshold 0.015):**
  - Total: 2,195.5 s (36.6 min) — **6.10 s/frame** average.
- **Total final rendering time:** ~40.6 minutes (well within the 90-minute GPU budget).

## Iterative Review Rounds
1. **Round 1 (288 objects, 156k tris):** Built complete motorcycle and rendered 7 diagnostic angles. Identified ~2.5 stops of studio overexposure washing out tyres/enamel/leather, opaque Cycles glass shadows darkening the clock faces, horizontally mirrored right-sidewall tyre lettering (`RETSAMDAOR`), front brake cooling scoop clipping the right fork slider, slightly narrow cylinder fins, and a minor mudguard-plate overlap.
2. **Round 2 (299 objects, 158k tris):** Rebalanced studio softboxes + added glossy-only negative-fill studio flags for rich metallic contrast, implemented transparent-shadow architectural glass on the clocks and headlamp lens (making both dials razor-sharp), fixed sidewall lettering arc orientation, moved the TLS brake cooling scoop cleanly ahead of the fork leg with brass wire mesh, beefed up the 650cc parallel twin cooling fins, added fuel petcocks/lines & battery box, lengthened the fuel tank to meet the leather seat seamlessly, and repositioned the rear number plate.
3. **Round 3 (299 objects, 161k tris):** Added subtle luminous warmth to the upper cyclorama cove for a true seamless warm gallery cream backdrop, replaced per-face tank/tail paint borders with infinite-resolution UV-driven procedural shader nodes for razor-sharp double gold pinstripes, pushed spark plugs onto the outer head flanks so the ribbed white ceramic insulators pop, rotated tyre sidewall text +18° so `"ALDER ROADMASTER"` sits cleanly centered in `closeup-2.png`, shortened the rear mudguard arc and cleared the rear tyre so `"ALD 650"` is 100% unobstructed, and tuned hero/turntable framing.

## What Was Hardest
- Balancing studio lighting and metallic reflections in a bright warm cream cyclorama without blowing out the floor or losing dark contrast on chrome/polished aluminium; glossy-only studio negative-fill flags and a gentle cove emission ramp solved both simultaneously.
- Getting the 36-spoke 2-cross tangential lacing, real 530 individual-link roller chain geometry around exact 17T/42T sprocket pitch circles, and non-mirrored radial sidewall tyre bump lettering all aligned mathematically without floating or clipping.
- Making transparent instrument glass show crisp reflections while keeping the recessed Smiths clock faces bright and 100% legible in Cycles (requiring a `Light Path -> Is Shadow Ray` transparent bypass).

## Known Issues
- The procedural UV shader pinstripes on the fuel tank and tail cowl (`Mat_Tank_Composite` and `Mat_Tail_Composite`) use Blender shader node networks; while they render cleanly in `bike.blend`, the exported `bike.glb` simplifies complex procedural MixShader nodes to base PBR materials as expected for glTF 2.0.
- The front brake cooling scoop's fine brass mesh grille is partially recessed inside the shadow cavity from the direct 3/4 side angle (`closeup-2.png`), though visible on close inspection.
