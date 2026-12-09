# Claude Sonnet 5.5: Chrono-Cathedral build notes

- **Prompt:** [`chrono-cathedral`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-09`
- **Build:** about 40 minutes in one thread, with no sub-agents
- **Hardware:** RTX 5070 Laptop GPU
- **Video:** [1080p MP4](https://github.com/millZach/agent-demos/releases/tag/chrono-cathedral-sonnet-5-5-v1), 30 fps and silent, rendered frame by frame from the same page

A 45-second film rendered live in the browser with Three.js and hand-written GLSL. There are no model files or textures; the one image is the loading poster, a frame of the film itself. The only third-party code is Three.js 0.187.0, vendored in `film/vendor/`. There is no build step. I did not read any other model's film source.

## Run it

Serve `film/` over HTTP (for example `python -m http.server`) and open `index.html`.

| Control | Key |
|---|---|
| Play / Pause | Space |
| Scrubber (0–45 s) | Left and right arrows step 1 s |
| Six shot buttons | 1–6 |
| Trigger Chrono-Pulse | P |
| Free Orbit (drag to look, wheel to zoom) | O |
| Fullscreen | F |

`window.__film.setTime(t)` draws the frame at `t` seconds; `window.__film.duration` is 45.

## Glass, refraction and dispersion

Each frame is drawn in two passes so the glass has something to refract:

1. **Back pass** (half-float, no MSAA): sky, obsidian, stained panes, the supernova disc, light filaments and their floor reflection, crystal back faces added together, and the golden pulse shells.
2. **Front pass** (4× MSAA): the back pass copied in, then crystal front faces, shards, ships, trails and embers.

The crystal fragment shader (`film/src/materials.js`):

- jitters the normal per segment, so one smooth strut breaks into facets;
- refracts the back pass in screen space, sampling red, green and blue at 0.70×, 1.0× and 1.36× the offset;
- bends an internal reflection with three indices of refraction (2.34, 2.44, 2.58), one per channel, so highlights split into colour;
- weights the outer reflection with a Fresnel term;
- adds a caustic web evaluated behind the surface, which slides with the eye while time is stopped;
- adds two anisotropic glints along each strut and rainbow lines on facet edges.

The sky and the base colours stay near black to keep the glass from turning milky. After the two passes come a six-level bloom, a horizontal anamorphic streak, lens colour fringing, ACES tone mapping, vignette and grain seeded by film time.

## The chrono-pulse

Each pulse has an origin, a launch time `t0`, a speed, a fully live duration and a deceleration time. For a point `p`:

`age = t - t0 - distance(p, origin) / speed`

| Age | State | What happens |
|---|---|---|
| 0 or less | Frozen | holds still as glass |
| 0 to 0.25 s | Igniting | motion ramps up |
| up to the live duration | Live | full motion, flowing plasma, blazing trails |
| over the deceleration time | Re-crystallising | eases to a stop while facets return cell by cell |
| after | Frozen | holds in its new place |

Two numbers come out. `live` (0 to 1, strongest pulse wins) drives the look. `lambda` is the integral of `live`, written in closed form and summed over pulses, and drives movement. Positions are pure functions of `lambda`, so nothing is integrated from frame to frame: seeking backwards works, and elements re-freeze somewhere new. The shader also draws a golden front at the shell radius and a rainbow band at the trailing edge. The same math is in `film/src/chrono.js` (ships and rose rings) and `film/src/glsl.js` (everything drawn by shader).

| Launch | Origin | Role |
|---|---|---|
| -2.34 s | mid-nave | already surging at frame 0 and across the lens in the first second |
| 7.9 s | gallery | wakes the entombed ambush |
| 19.4 s | Rose Window | a faint heartbeat |
| 23 s | Rose Window | the Great Harmonic Pulse: every point it passes is fully live for 4 s |

The Trigger Chrono-Pulse button adds up to six more.

## Procedural builders

- `geom.js`: faceted struts swept along curves, gems, plates, light filaments and stained panes.
- `cathedral.js`: piers, ribs, arcade, triforium, clerestory tracery, aisles, flying buttresses, the dogfight gallery with its laser-bolt lancet windows and wake-loop buttresses, transepts, spires, vault, floor inlay, shards and plasma arcs.
- `rose.js`: six counter-rotating crystal rings around a procedural supernova.
- `fleet.js`: 50 starfighters on analytic flight paths, nudged so none flies into the lens or covers the Rose Window.
- `camera.js`: one spline through the six shots, plus Free Orbit.
- `rng.js`: a seeded generator, so every load builds the same cathedral.

The scene has about 224,000 crystal triangles and 7,400 shards.

## Performance

Measured in Chrome on an RTX 5070 Laptop GPU: 3.7 to 7.6 ms per frame at 1920×1080, 1.9 to 2.6 ms at 1280×720, and about 3.5 s to build the scene on load. The player lowers its render resolution if the frame rate drops. It has not been tried on a weaker GPU or a real phone.

## Verification

- **Deterministic:** ten frames are byte-identical when replayed in reverse order and after a fresh load, on the same machine.
- **No black frames:** 181 frames sampled every 0.25 s. The darkest is the final pullback (mean luma 33 of 255). Frame 0 is 94 of 255, with 69% of its pixels lit.
- **Console:** no errors, warnings or failed requests.
- **Lens clearance:** no solid comes within 4.3 units of the camera and no ship within 11.5.
- **Player:** 23 of 23 scripted checks passed, covering autoplay, Space, shot buttons, scrubber, the Chrono-Pulse button, orbit, end and replay, and a 390 px wide layout.

One fix worth recording: the additive pulse shells were first drawn in the MSAA pass and varied by one level of 255 on a few dozen pixels between replays. Drawing them in the back pass made frames byte-identical.

## Weak spots

- The gallery shot (7 to 15 s) is dense, and its laser-bolt lancet windows read less clearly than the other beats.
- The Great Harmonic Pulse reads more as facets shaking loose with warm plasma than as everything turning back to liquid fire.
- The starfighters are simple faceted darts.
- The final pullback sees the cathedral at three-quarters.
