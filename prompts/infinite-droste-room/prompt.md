# The Infinite Russian-Doll Room (Droste Paradox Camera)

## Goal
Build a 45-second, 16:9 interactive Three.js / GLSL web film made entirely in code executing an **unbroken, zero-cut infinite Droste zoom** through a cozy late-night creator's desk and glowing monitor — except every time the camera glides effortlessly *through* the glass screen without a seam, **the entire room mutates into a wildly different surreal reality at 10× scale**:
1. **Level 1:** Warm, photorealistic walnut-and-brass late-night studio desk (rising coffee steam, glowing desk lamp, mechanical keyboard).
2. **Level 2:** Razor-crisp **luminous cobalt-and-gold architectural wireframe blueprint** where every object's dimensions, Bézier handles, and grid callouts float in dark space.
3. **Level 3:** Monumental **carved Carrara marble & 24k gold baroque temple** where the desk lamp is a towering gilded obelisk and the coffee mug is a steaming alabaster basin.
4. **Level 4:** Living **bioluminescent nocturnal greenhouse** overrun with glowing emerald vines, glass crystal flowers, and drifting golden fireflies sprouting from the keyboard keys.
5. **Level 5:** Seamlessly zooms straight through the vine-draped crystal monitor back into **exact Frame 0 of Level 1** in a flawless, brain-melting infinite loop! Zero external models or textures.

## Opening-Frame Hook (Critical — `t = 0.00 s` to `2.0 s`)
- **Never start on a black screen, static wide shot, or slow zoom.**
- **Frame 0 (`t = 0.00 s`) must immediately hook the viewer:** a moody, cinematic late-night macro push-in across a richly lit **walnut studio desk** — glowing brass desk lamp, crisp mechanical keyboard keys, rising translucent wisps of coffee steam, and dead-center ahead a gleaming curved monitor **already displaying a luminous cobalt wireframe version of this exact desk pulsing inside the glass**!
- Within the first **1.5 seconds**, the camera accelerates smoothly toward the monitor bezel; glass reflections sweep across the lens and we pass effortlessly *through* the screen straight into the glowing wireframe universe with zero cut!

## Story & Shot List (45 seconds, seamless infinite loop)

| Time (s) | Recursion Level | Beat & Seamless Transition |
|---|---|---|
| `0.0–8.5` | **Level 1 → 2 (Walnut Studio → Blueprint)** | Smooth continuous push-in across the warm tactile walnut desk, gliding past rising coffee steam and straight through the glowing monitor frame — cross-fading seamlessly into a razor-sharp dark-sapphire engineering blueprint room with glowing floating dimension lines and rotating wireframe keycaps. |
| `8.5–17.5` | **Level 2 → 3 (Blueprint → Marble & Gold Temple)** | Racing across the luminous wireframe keyboard toward the nested monitor; as we pierce the blueprint glass, wireframe lines extrude and solidify instantaneously into gleaming **veined white Carrara marble, gilded gold reliefs, and soaring sunlit temple columns** — the desk lamp towering overhead like a bronze monument! |
| `17.5–27.0` | **Level 3 → 4 (Marble Temple → Bioluminescent Greenhouse)** | Gliding over the steaming alabaster coffee basin and straight through the gilded marble screen — stone cracks open cleanly into damp dark moss, blooming translucent orchid petals, glowing cyan bioluminescent vines wrapping every keycap, and hundreds of floating golden firefly spores! |
| `27.0–36.5` | **Level 4 → 5 (Greenhouse → Cosmic Glass Void / Horizon)** | Threading beneath overarching glowing fern fronds into a crystalline prism monitor where all four preceding materials (walnut grain, blueprint ink, veined marble, living vines) briefly swirl together in concentric Droste frames receding into infinity! |
| `36.5–45.0` | **Level 5 → 1 (Perfect Loop Closure)** | The nested infinite frames snap smoothly back into warm golden lamp-light as we emerge seamlessly at the exact starting position above the walnut desk — closing a **100% seamless infinite loop** (`t = 0.0 s == t = 45.0 s`). |

## Core Technical & Visual Mechanics
- **True Seamless Portal / Exponential Scale Recursion (Zero Jarring Cuts):**
  - Place each room level inside a clean exponential scale pipeline (or dual-scene offscreen portal render-target handoff where the upcoming room is rendered live *inside* the current room's monitor quad with exact perspective projection matching the main camera!).
  - When the camera crosses the monitor plane (`z = z_screen`), swap the active outer room cleanly to the next level in a single mathematically continuous frame with **zero FOV jump, zero pop, and zero lighting discontinuity**.
- **Shared Geometric DNA:** Every level uses the **exact same desk silhouette, monitor, lamp, coffee mug, and keyboard coordinates**, re-skinned with completely different procedural geometry detail, shaders, particles, and lighting moods so the transformation feels genuinely magical!
- **Filmic Polish:** Rich procedural woodgrain, marble veining, blueprint ink/grid shaders, subsurface botanical leaves, crisp depth of field, and ACES Filmic tone mapping.

## Deterministic Web Film Architecture & Deliverables
Build this so it runs **both** live on GitHub Pages (zero build step) and deterministically for headless 1080p MP4 rendering:
1. **`film/index.html`** (plus modular `film/src/*.js` and CDN import map or vendored Three.js):
   - Auto-plays cleanly on load in a **seamless infinite loop** with **Play / Pause (`Space`)**, timeline scrubber (`0–45 s`), **5 reality jump buttons**, and an optional **Reverse Zoom** toggle!
   - Pure function of film time `t`: expose `window.__film = { setTime(t), duration: 45 }` with deterministic seeded PRNG (exact match at `t = 0.0` and `t = 45.0`).
2. **Preview Assets & Notes:**
   - `thumbnail.jpg` (16:9 hero frame showing the warm walnut desk monitor opening into the nested glowing blueprint room) and stills of all 4 reality themes under `stills/`.
   - `NOTES.md` detailing the perspective-matched monitor portal rendering, loop continuity check, procedural room shaders, and verification checks (no black frames, zero console errors).
