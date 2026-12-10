# Claude Sonnet 5.5: Build Notes

- **Prompt:** [`infinite-droste-room`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Date:** 2026-12-10
- **Finished film (4K60, with music):** https://github.com/millZach/agent-demos/releases/tag/infinite-droste-room-sonnet-5-5-v2
- **How it ran:** the main thread built the film and rebuilt the walnut room; four `claude-sonnet-5-5` sub-agents (`xhigh`) then rebuilt one room each. No external models, textures or images.

## This is the second version

The first version (2026-12-09) was one pass from the prompt: five rooms and a silent 1080p film. This one replaces it after two follow-up requests, quoted here:

1. "Can you add some music and sound effects? music should fit." The choice made from the options offered was music only.
2. "Okay now we need to iterate on making everything look way better. need more realism brought in. More detail really focus on detail that will look mind blowing."

The first version is still in the git history, and its film is on the [v1 release](https://github.com/millZach/agent-demos/releases/tag/infinite-droste-room-sonnet-5-5-v1).

## What is in the folder

| Path | Contents |
|---|---|
| `film/index.html` | The film. Static files, vendored Three.js r187, no build step. |
| `film/src/` | Timeline, render pipeline, portal and shared layout, with one folder per reality. |
| `film/audio/waltz.m4a` | The music. |
| `stills/` | One frame of each of the five realities. |
| `thumbnail.jpg` | Frame 0. |
| `tools/film.py` | Headless frame grabber and MP4 renderer (Playwright and ffmpeg). |
| `tools/render_g4.py` | The 4K renderer: 5-second segments that several browsers can share, then joined with the music. |
| `tools/score.py` | Writes the music from scratch (NumPy and SciPy, no samples). |
| `tools/verify.py`, `tools/ui_check.py` | The measured checks below. |

Controls: Space play/pause, scrubber, five jump buttons (keys 1 to 5), Reverse zoom (R), arrow keys step, M sound, H hides the controls. The film starts silent; the corner pill turns the music on.

## How the recursion works

**One self-similar camera.** Each reality sits inside the previous monitor as a copy scaled by `S = 0.2` about a fixed point `F` just behind the glass. The camera is `F + S^tau * D(tau)`, where `tau` counts realities and `D` is a smooth keyframed path with a period of five. Position, direction and field of view therefore carry across every pass with no jump, and `tau = 5` is `tau = 0`.

**The monitor is a window.** Before the room around it is drawn, the next room is rendered from the matched camera (the same orientation and FOV, position mapped back through the scale). The glass then reads that image back pixel for pixel by screen position, so the perspective matches exactly and the glass can be curved.

**The handover.** For each pass, the first instant at which all four corners of the frame hit the glass is solved numerically at load. From that instant the inner room is drawn directly. Everything drawn on the glass has faded to zero by then.

**Determinism.** `window.__film.setTime(t)` draws a frame that depends only on `t` modulo 45. All motion uses whole cycles per 45 s, random placement is seeded, and shadow maps are drawn once.

## The five realities

All five share one layout (`layout.js`): desk, curved monitor, lamp, mug, keyboard and props.

1. **Walnut studio:** late-night desk with a brass lamp, lit keyboard, steaming mug, notebook, glasses, string lights, bookshelves and a night window.
2. **Blueprint:** the same room as a glowing drawing, with dimension lines, a parts list, an exploded key switch, watch gears and drafting tools. It stays a drawing on purpose.
3. **Marble and gold:** a columned marble hall with a gilded carved desk and monitor frame, urns, candelabra, an inlaid carpet and an obelisk lamp.
4. **Greenhouse:** a glasshouse at night with tree ferns, orchids, glowing crystal flowers, moss and fireflies.
5. **Prism void:** a crystal desk over water under a nebula, inside turning frames of walnut, blueprint ink, marble and vine.

Still meshes that share a material are merged after each room is built (`merge.js`), which took draw calls from about 1,900 to about 1,100.

## The music

One waltz that each reality plays again on its own instruments, changing at each pass through the glass. It is synthesised by `tools/score.py` and loops with the film.

## Where it differs from the prompt

- **Nesting is 1:5, not 10x.** At 10x the nested room is too small to read inside the glass at frame 0.
- **Passes happen at 1.7, 10.3, 19.4, 29.0 and 38.3 s.** The hook asks for the first pass inside 2 s, so each reality is entered about 1.8 s after its row in the shot table starts. The jump buttons go to 0, 8.5, 17.5, 27 and 36.5 s.
- **Transitions are a true pass through the glass** plus a short ripple. The lines do not physically extrude into marble, and the stone does not physically crack open.
- **Music is added.** The prompt does not ask for sound.
- **The MP4 is on a release, not in the repository.** It is too large to commit.

## Checks

Run on the files in this folder, in headless Chromium on a second machine (RTX 4060, Linux), at 1280x720.

| Check | Result |
|---|---|
| Same instant at each pass, through the glass vs drawn directly | mean difference 0.00 to 0.03 of 255 |
| Frame-to-frame change around each pass | no spike at any of the five |
| Frame at `t = 0` vs `t = 45` | identical |
| Change from the last frame to the first, vs first to second (60 fps) | 14.39 vs 14.48 |
| 180 frames, one every 0.25 s | no black frames; darkest mean luma 38 of 255 |
| Return to the same `t` after seeking elsewhere | identical |
| Player and sound controls, desktop and two phone viewports | 53 of 54 pass |
| Console | one warning on that machine (`KHR_parallel_shader_compile` not supported), which is the one miss above |

On the build laptop (RTX 5070 Laptop GPU, Windows) playback held 58 to 60 fps, the player checks passed 54 of 54 with no console messages, and the page took 10 to 15 s to build every room before the first frame while the machine was busy.

### The 4K film

Rendered frame by frame on a Colab RTX PRO 6000 with four headless browsers sharing nine 5-second segments, in about 3 minutes.

| Check on the render | Result |
|---|---|
| Format | 3840x2160, 60 fps, 2,700 frames, 45.000 s, H.264 and AAC, BT.709 |
| Decode errors | 0 |
| Segment joins (change across a join vs the frames either side) | 1.01 to 1.10 times, no jump |
| Native 4K frames against the same frames at 1080p (mean colour, 6 instants, averaged down in linear light) | within 2 levels of 255 |

The first 4K render did not match. Some effects were sized in pixels, so at 4K the glow covered half the area, grid lines and crystal edges thinned, and a depth offset let the underside of the blueprint lamp turn see-through. Those now scale with the height above 1080p, and 1080p and below draw exactly as before.

The render machine is Linux, so Selawik, Gelasio and Inconsolata stood in for Segoe UI, Georgia and Consolas in the key legends and labels.

## Not tried

A real phone, or Safari.
