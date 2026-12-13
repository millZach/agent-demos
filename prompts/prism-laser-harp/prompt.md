# The Prism Laser Harp (Refractive Diamond Synthesizer)

## Goal
Build a 25-second, hyper-realistic 3D Blender Cycles film entirely in Python code (`blender -b`) showcasing **The Prism Laser Harp**: an architectural sculptural instrument inside a dark concrete-and-obsidian acoustic gallery, centered around a massive precision brass gimbal ring holding 16 hand-cut optical crystal prisms. Razor-sharp beams of pure white light strike the central faceted diamond splitter and fan out into **16 taut, glowing spectral light strings**; sleek articulated brass-and-ceramic actuators and rotating crystal shutters physically pluck, bend, and cross-modulate the beams into shimmering prismatic chords.

## Opening-Frame Hook (Critical — `t = 0.00 s` to `2.0 s`)
- **Never start on a black frame or dim empty room.**
- **Frame 0 (`t = 0.00 s`) is the hero thumbnail:** an unforgettable high-contrast macro of a **blinding white optical beam piercing a rotating, precision-cut crystal prism dead-center**, fracturing instantly into a vivid fan of **16 razor-thin rainbow spectral laser strings** slicing through faint floating gallery dust, while two articulated brushed-brass optical fingers hover mid-pluck with prismatic diamond caustics blazing across matte black obsidian below.
- Within the first **1.5 seconds**, the brass actuators snap briskly across three spectral beams in rhythm — each intercepted beam physically bends, flashes intense white-gold at the contact prism, and splashes rainbow caustics across the concrete vault!

## Format & Render Spec
- **Engine:** Blender Cycles on GPU (OptiX + GPU denoiser; print active GPU device).
- **Resolution & Frame Rate:** `1080x1350` (4:5 vertical cinema for X) or `1920x1080` (16:9), 30 or 60 fps, 25 seconds.
- **Delivery:** H.264 MP4 (`yuv420p`, AAC audio mixed to ~`-16 LUFS`), `contact-sheet.png`, `target.png`, `NOTES.md`, and portable `final.blend` + `render_final.py`.

## Look, Materials & Lighting
- **Setting:** Quiet, monumental brutalist-concrete and matte-obsidian architectural chamber with very light controlled atmospheric volume scatter (just enough to make every laser string read as a crisp razor-sharp physical beam without muddying dark blacks!).
- **Materials (all procedural):**
  - Precision-faceted optical crystal prisms (`IOR 1.76`, razor-sharp chamfered facets, spectral RGB dispersion shader with internal facet reflections).
  - Machined brushed brass & matte black ceramic optical gimbals, micro-stepper gears, vernier angle scales, and anodized aluminum collimators.
  - Honed dark obsidian optical bench reflecting the spectral harp beams cleanly like dark water.

## Story & Camera Timeline (25 seconds)

| Time (s) | Shot & Acoustic-Visual Choreography |
|---|---|
| `0.0–5.0` | **Spectral Ignition:** Tight macro on the central cut-diamond splitter bursting into 16 taut rainbow laser strings as twin brass optical fingers pluck an opening arpeggio — visible beam flare and rainbow caustic flashes on each touch. |
| `5.0–11.0` | **Optical Actuator Dance:** Low sweeping tracking shot along the semicircular brass gimbal rail watching small faceted crystal shutters tilt and intercept beams at rapid rhythmic precision, splitting single beams into shimmering secondary harmonic triangles. |
| `11.0–17.5` | **Inside the Light Strings:** Camera glides smoothly *through* the vertical fan of luminous spectral strings; glowing suspended dust motes drift through crimson, gold, cyan, and violet beams while each struck string visibly vibrates with a crisp luminous standing-wave shimmer. |
| `17.5–22.0` | **Full Chord Alignment:** The outer brass ring rotates 45° smoothly, aligning all 16 secondary prisms into a breathtaking interlocking geometric cathedral of intersecting rainbow light rays flooding the dark gallery with crisp faceted caustics. |
| `22.0–25.0` | **Resonant Hold:** Majestic symmetrical pull-back framing the complete gleaming Prism Laser Harp mirrored cleanly in the obsidian floor as the final luminous chord holds and shimmers. |

## Sound Direction
- Ethereal glass-synth / crystalline FM harp + warm analog pad chords + crisp optical-relay mechanical clicks synced frame-accurately to every beam interception and prism tilt; mixed to ~`-16 LUFS`.

## Build Discipline
- Run Blender strictly in background mode (`blender -b`); model every laser beam cleanly with tapered volumetric/emissive geometry + real prism refraction reflections so beams render razor-sharp and noise-free in Cycles without noisy volume fireflies.
- Complete at least **3 visual critique rounds** verifying dark-black contrast, prism facet sparkle, and clean volumetric beam sharpness before final Cycles render.
