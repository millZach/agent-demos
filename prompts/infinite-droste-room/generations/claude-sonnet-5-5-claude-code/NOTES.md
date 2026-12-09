# Claude Sonnet 5.5: Build Notes

- **Prompt:** [`infinite-droste-room`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Date:** 2026-12-09
- **Finished film (1080p60, silent):** https://github.com/millZach/agent-demos/releases/tag/infinite-droste-room-sonnet-5-5-v1
- **How it ran:** one thread, no sub-agents, no external models, textures or images.

## What is in the folder

| Path | Contents |
|---|---|
| `film/index.html` | The film. Static files, vendored Three.js r187, no build step. |
| `film/src/` | Timeline, render pipeline, portal, shared layout and one module per reality. |
| `stills/` | One frame of each of the five realities. |
| `thumbnail.jpg` | Frame 0. |
| `tools/film.py` | Headless frame grabber and 1080p MP4 renderer (Playwright and ffmpeg), for Windows Chrome or Linux Chromium. |
| `tools/verify.py`, `tools/ui_check.py` | The measured checks below. |

Controls: Space play/pause, scrubber, five jump buttons (keys 1 to 5), Reverse zoom (R), arrow keys step, H hides the controls.

## How the recursion works

**One self-similar camera.** Each reality sits inside the previous monitor as a copy scaled by `S = 0.2` about a fixed point `F` just behind the glass. The camera is `F + S^tau * D(tau)`, where `tau` counts realities and `D` is a smooth keyframed path with a period of five. Position, direction and field of view therefore carry across every pass with no jump, and `tau = 5` is `tau = 0`.

**The monitor is a window.** Before the room around it is drawn, the next room is rendered from the matched camera (the same orientation and FOV, position mapped back through the scale). The glass then reads that image back pixel for pixel by screen position, so the perspective matches exactly and the glass can be curved.

**The handover.** For each pass, the first instant at which all four corners of the frame hit the glass is solved numerically at load. From that instant the inner room is drawn directly. Everything drawn on the glass (reflection, edge glow, vignette) has faded to zero by then.

**Depth of field and nesting.** A reality stays sharp while it is still inside a monitor and its blur fades in after the camera enters, so the two sides of a pass agree. Rooms are nested until the next window is only 7 px wide (at 1080p), judged from the glass itself, so the deepest screen does not change at a pass.

**Determinism.** `window.__film.setTime(t)` draws a frame that depends only on `t` modulo 45. All motion uses whole cycles per 45 s, random placement is seeded, and shadow maps are drawn once.

## The five realities

All five are built on one shared layout (`layout.js`): desk, curved monitor, lamp, mug, keyboard and props.

1. **Walnut studio:** procedural grain with clearcoat, brass lamp, lit key legends, steam, night window.
2. **Blueprint:** screen-space anti-aliased lines with a pulse running outward, gold dimensions, Bézier handles, lifted turning keycaps.
3. **Marble and gold:** procedural veined marble, gilded monitor, fluted colonnade and arch, the lamp as an obelisk.
4. **Greenhouse:** cracked mossy wood, woven vines, orchids, crystal flowers, a lantern blossom, fern fronds, fireflies.
5. **Prism void:** a crystal desk in a nebula, with turning frames of walnut, blueprint ink, marble and vine.

A short ripple after each pass traces the new room's edges in the previous room's colour. It starts at zero strength, so it does not affect the handover.

## Where it differs from the prompt

- **Nesting is 1:5, not 10x.** At 10x the nested room is too small to read inside the glass at frame 0.
- **Passes happen at 1.7, 10.3, 19.4, 29.0 and 38.3 s.** The hook asks for the first pass inside 2 s, so each reality is entered about 1.8 s after its row in the shot table starts. The jump buttons go to 0, 8.5, 17.5, 27 and 36.5 s, the desk view of each reality.
- **Transitions are a true pass through the glass** plus the ripple above. The lines do not physically extrude into marble, and the stone does not physically crack open.
- **The MP4 is on a release, not in the repository.** It was too large to commit.

## Checks

Measured at 1280x720 in headless Chrome on an RTX 5070 Laptop GPU.

| Check | Result |
|---|---|
| Same instant at each pass, through the glass vs drawn directly | mean difference 0.02 to 0.08 of 255 |
| Frame-to-frame change over the seven frames around each pass | no spike at any of the five |
| Frame at `t = 0` vs `t = 45` | identical |
| Change from the last frame to the first, vs first to second (60 fps) | 11.148 vs 11.162 |
| 180 frames, one every 0.25 s | no black frames; darkest mean luma 30 of 255 |
| Return to the same `t` after seeking elsewhere | identical (an earlier run differed by 1 of 255 in one pixel) |
| Player controls, desktop and two phone viewports | 36 of 36 pass |
| Console errors and warnings | none |

### The MP4

Rendered frame by frame on a second machine (RTX 4060, Linux, headless Chromium) with `python tools/film.py video --crf 16`, which took under 4 minutes. The published file is a 19 Mbps copy of that render (SSIM 0.976 against it).

| Check on the render | Result |
|---|---|
| Frames and length | 2700 frames, 45.000 s, 60 fps, BT.709 |
| Hard cuts (ffmpeg scene score above 0.12) | none |
| Black or frozen stretches | none |
| Change from the last frame to the first, vs ordinary steps | 10.88 vs 10.75 to 10.78 |

Linux has none of the Windows fonts, so key legends and blueprint labels use fallback faces in the MP4.

Live playback held about 60 fps on that GPU. Slower machines lower the render resolution automatically. Not tried: a real phone, or Safari.
