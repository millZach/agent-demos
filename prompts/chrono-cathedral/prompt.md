# Chrono-Cathedral (A Space City Built Out of Frozen Light)

## Goal
Build a 45-second, 16:9 interactive Three.js / GLSL web film made entirely in code gliding through a silent pocket dimension between jump-points where **time has been frozen for a billion years**, turning every passing photon, starship wake, laser volley, and distant supernova shockwave into **towering translucent crystalline architecture** — a vast gothic space cathedral built entirely out of solid, refracting light. Periodic golden **chrono-pulses** ripple through the nave, momentarily waking crystal shards back into roaring kinetic motion before refreezing them. Zero external models or textures.

## Opening-Frame Hook (Critical — `t = 0.00 s` to `2.0 s`)
- **Never start on a black screen, fog, or dim silhouette.**
- **Frame 0 (`t = 0.00 s`) must be breathtaking immediately:** a soaring low-angle vista down the central nave of a **colossal crystalline space cathedral** suspended in deep velvet starlight — towering ribbed gothic arches sculpted out of frozen prismatic laser wakes and curved starship plasma trails, glowing with razor-sharp rainbow spectral dispersion and diamond caustics, while a sweeping **golden spherical time-pulse wave** is already surging down the center aisle, momentarily igniting frozen crystal starfighters into brief blazing trails of live fire!
- Within the first **1.5 seconds**, the golden pulse sweeps right past the camera lens, flashing prismatic rainbow caustics across the crystal ribs as a frozen squadron momentarily roars alive beside us and re-crystallizes in mid-turn.

## Story & Shot List (45 seconds)

| Time (s) | Shot | Beat & Camera Choreography |
|---|---|---|
| `0.0–7.0` | **The Nave of Solid Light** | Majestic forward glide down the towering crystal nave as the opening golden chrono-pulse surges past the lens; frozen emerald-and-cyan plasma arcs refract like stained glass while awakened micro-debris sparks alive and re-freezes in midair. |
| `7.0–15.0` | **The Frozen Dogfight Gallery** | Camera banks gracefully through a soaring crystal arcade where an entire ancient starfighter ambush is entombed in glass-clear photon ribbons — looping thruster wakes form flying buttresses, and frozen laser bolts form razor-sharp crystalline lancet windows. |
| `15.0–23.0` | **The Rose Window Supernova** | Rounding a monumental obsidian-and-diamond spire, the vista opens onto the cathedral's colossal **Rose Window**: a frozen ancient supernova shockwave solidified into intricate concentric mandalas of refractive amber, sapphire, and ultraviolet crystal petals. |
| `23.0–32.0` | **The Great Harmonic Pulse** | A deep golden resonance ring erupts from the heart of the Rose Window and expands across the entire cathedral — everything inside the expanding gold shell wakes violently into **100% live motion for 4 seconds** (fighters banking, supernovae churning, molten glass shattering into real plasma) while everything outside remains frozen diamond! |
| `32.0–40.0` | **Re-Crystallization** | As the golden wave passes, motion gracefully decelerates back to zero; liquid fire cools and facets back into razor-sharp prismatic crystal needles, locking the new trajectories permanently into the cathedral's ever-growing architecture. |
| `40.0–45.0` | **Silent Eternity** | Sweeping high pullback revealing the entire luminous Chrono-Cathedral — an impossible gothic jewel of frozen starlight floating alone in serene obsidian space, catching one final slow prismatic glint across the Rose Window. |

## Core Technical & Visual Mechanics
- **Prismatic Crystal & Dispersion Shaders:**
  - Build custom glass/crystal shaders with **chromatic RGB dispersion** (separate refraction indices for R/G/B along grazing Fresnel edges), internal caustic shimmer, sharp anisotropic specular glints, and dark-velvet background contrast so crystal facets read as jewel-like diamond rather than washed-out milky white.
- **Dual-State Chrono-Pulse Wave (`uPulseRadius`, `uPulseThickness`):**
  - Every dynamic element (frozen starfighter trails, explosion petals, laser ribs, drifting sparks) evaluates its distance from the expanding golden chrono-pulse shell. Outside the shell: faceted, high-IOR refractive crystal locked at frozen time `t_frozen`. Inside the golden shell: smooth transition into incandescent volumetric plasma and live kinetic motion before refreezing into newly angled crystal facets!
- **Architectural Discipline:** Combine recognizable soaring cathedral proportions (ribbed vaults, flying buttresses, lancet arches, central Rose Window) constructed *organically* out of space phenomena (curved ship wakes, beam intersections, supernova rings) — awe-inspiring sacred sci-fi aesthetic.

## Deterministic Web Film Architecture & Deliverables
Build this so it runs **both** live on GitHub Pages (zero build step) and deterministically for headless 1080p MP4 rendering:
1. **`film/index.html`** (plus modular `film/src/*.js` / GLSL shaders and CDN import map or vendored Three.js):
   - Auto-plays cleanly on load with **Play / Pause (`Space`)**, timeline scrubber (`0–45 s`), **6 shot jump buttons**, and an interactive **"Trigger Chrono-Pulse"** button / **Free Orbit** mode so viewers can wake sections of the cathedral themselves!
   - Pure function of film time `t`: expose `window.__film = { setTime(t), duration: 45 }` with deterministic seeded PRNG.
2. **Preview Assets & Notes:**
   - `thumbnail.jpg` (16:9 hero still down the luminous crystal nave or facing the Rose Window supernova) and beat stills under `stills/`.
   - `NOTES.md` detailing the dispersion/refraction shaders, chrono-pulse state machine, architectural procedural builders, performance, and verification checks (no black frames, zero console errors, deterministic output).
