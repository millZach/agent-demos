# Gemini Helium Mega Swarm (antigravity-swarm) — Build Notes

- **Prompt:** [`crimson-coupe-blender-swarm`](../../prompt.md)
- **Model:** `gemini-helium-swarm` (10 `Gemini Helium (XHigh)` builder agents + 1 `Gemini Neon (XHigh)` judge)
- **Harness:** `antigravity-swarm`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-18`

## Approach & Architecture

### 1. Multi-View Studio Reference Pack & Orthographic Blueprint
Before launching the Blender swarm, the coordinator generated and verified a mutually consistent 6-image reference pack (10.0/10.0 ground truth) of an unbranded deep metallic crimson mid-engine sports coupe:
- Hero Front-Left 3/4 studio photograph
- Dead-on Front Elevation, Dead-on Left Side Profile, Dead-on Rear Elevation, and Rear-Left 3/4 studio photographs
- Aligned 4-view Orthographic Technical CAD Blueprint (`TOP`, `SIDE`, `FRONT`, `REAR`, 4412 × 1895 × 1225 mm, wheelbase 2575 mm)

### 2. 10-Worker Gemini Helium (XHigh) Mega-Swarm + Gemini Neon (XHigh) Judge
Each agent owned strictly non-overlapping files under `src/` and collaborated directly over the shared swarm board:
- **`spec-architect`** (`src/car_spec.py`, `src/surf_utils.py`, `spec/measurements.json`): Extracted dimensional ratios and spline curves directly from the blueprint and studio references; built Blender 5.2 Class-A lofting/SubSurf utilities.
- **`studio-shaders`** (`src/materials.py`, `src/studio_env.py`, `src/cameras.py`): 26 PBR Principled BSDF materials (ruby-to-garnet clearcoat metallic flop, 2×2 carbon twill, brushed radial brake steel, architectural LightPath glass), 360° seamless cool-grey studio cyclorama with Blender 5.2 Light Linking, and 5 pinhole-calibrated cameras.
- **`render-assembler`** (`src/assemble.py`): Headless Cycles GPU (`OPTIX` on RTX 4060, AgX color management, OptiX denoising) assembly pipeline plus automated side-by-side comparison sheets, silhouette IoU, and edge-F1 diagnostics.
- **7 Parallel Subsystem Builders**: `body-shell` (`body_shell.py`), `front-fascia-lights` (`front_fascia.py`, `headlights.py`), `greenhouse-roof` (`greenhouse.py`), `side-aero-mirrors` (`side_details.py`), `rear-fascia-lights` (`rear_fascia.py`, `taillights.py`), `wheels-brakes` (`wheels_brakes.py`), and `interior-cabin` (`interior.py`).
- **`neon-judge`** (`Gemini Neon XHigh`): Read-only visual judge scoring every round strictly out of 10.0 against all 5 reference views across a 7-part weighted rubric and routing millimeter-level fixes back to individual owners until verified ≥ 9.5/10 at full 1080p high-sample resolution.

## Score Progression Across 10 Iterative Rounds

| Round | Resolution / Samples | Mean IoU | Mean EdgeF1 | Neon Judge Score | Key Milestone |
|---:|---|---:|---:|---:|---|
| 1 | 1280×720 / 64 spp | 0.860 | 0.608 | **4.94 / 10.00** | First full assembly (0 errors, 450k verts); harsh studio glare & rough fenders |
| 2 | 1280×720 / 64 spp | 0.878 | 0.454 | **6.22 / 10.00** | Domed obsidian roof, clear glass, smooth rear corner wrap; underexposed overshoot |
| 3 | 1280×720 / 64 spp | 0.886 | 0.583 | **7.61 / 10.00** | Balanced luminous crimson & studio exposure; cameras centered within 0–6 px |
| 4 | 1280×720 / 64 spp | 0.886 | 0.569 | **8.00 / 10.00** | `Scale_h=1.000x` Side/Rear, exact 164-RGB side floor, wheels 0.94, dead-on exhausts |
| 5 | 1280×720 / 64 spp | 0.886 | 0.595 | **8.61 / 10.00** | BVHTree flush snapping squashed all 3 R4 regressions; 4/5 floors within 1 RGB |
| 6 | 1280×720 / 64 spp | 0.884 | 0.580 | **8.83 / 10.00** | Wheels locked at 0.98/1.00, 48° teardrop-D intake, rounded rear hips & ducktail |
| 7 | 1280×720 / 64 spp | 0.885 | 0.591 | **9.31 / 10.00** | Floating headlight bug & lower-hood smile kink eliminated; all 5 floors seamless |
| 8 | 1280×720 / 64 spp | 0.885 | 0.594 | **9.43 / 10.00** | Unbroken C-pillar roof arc; held 0.07 short to eliminate micro headlight/door glitches |
| 9 | 1920×1080 / 192 spp | 0.884 | 0.602 | **9.49 / 10.00** | All geometry locked at 9.5–9.8; held 0.01 short for rear `Softbox_Hood_Key` glare |
| **10** | **1920×1080 / 192 spp** | **0.885** | **0.599** | **9.62 / 10.00** | **Blender 5.2 Light Linking resolved rear glare — CERTIFIED ≥ 9.5/10!** |

## Final Weighted Rubric Breakdown (Round 10 — 9.62 / 10.00)
1. **Proportions, Silhouette, Stance & Overhangs:** `2.42 / 2.50`
2. **Body Shell Class-A Surfacing & Seams:** `1.89 / 2.00`
3. **Front Fascia, Grille, Splitter, Headlights & Hood Vents:** `1.19 / 1.25`
4. **Side Profile, Greenhouse, 4-Slot Louvers, Side Duct, Mirrors & Interior:** `1.22 / 1.25`
5. **Rear Fascia, Ducktail, C-Loop Taillights, Corner Vents, Diffuser & Exhausts:** `0.96 / 1.00`
6. **Wheels, Tires, Cross-Drilled Rotors & Canary-Yellow Calipers:** `0.98 / 1.00`
7. **Paint Metallic Crimson Shader, Studio Cyclorama, Lighting & Cameras:** `0.96 / 1.00`

## Deliverables & Scene Stats
- **Meshes / Vertices:** `277` procedural Blender meshes, `553,539` vertices, `0` module errors
- **Final Render Time:** `77.08 s` total for all 5 views at `1920×1080`, `192` samples (Cycles OPTIX on RTX 4060)
- **Source Package:** [`src/`](src/) (`src/assemble.py` entry script; run headless with `blender --background --python src/assemble.py -- --out-dir out --views all --res 1920x1080 --samples 192`)
- **Stills:** Full 5-view 1080p renders, Round 10 side-by-side contact sheet, silhouette/edge overlay, 4-view orthographic blueprint, hero reference, and Round 1 comparison progression in `stills/`.
