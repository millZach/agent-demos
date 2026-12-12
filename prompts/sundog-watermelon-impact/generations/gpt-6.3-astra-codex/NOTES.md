# Sundog · Production notes

[Prompt](../../prompt.md) · [Watch the film](https://github.com/millZach/agent-demos/blob/main/prompts/sundog-watermelon-impact/generations/gpt-6.3-astra-codex/final.mp4) · [Twelve frames](contact-sheet.png) · [Rebuild script](https://github.com/millZach/agent-demos/blob/main/prompts/sundog-watermelon-impact/generations/gpt-6.3-astra-codex/rebuild.ps1)

GPT-6.3 Astra (`gpt-6.3-astra`) · Codex · max reasoning · 12 December 2026

Windows 11, Intel Core Ultra 9 275HX, RTX 5070 Laptop GPU, Blender 5.2.1 LTS, NVIDIA OptiX · 81.57 minutes to build, render and verify

The flight is animated by eye. This version follows the revised cinematic brief and is outside the scored Model Gauntlet results.

# Sundog

A 20-second, unscored cinematic variant for Model Gauntlet. Built independently in Python with Blender 5.2.1 LTS. The only inputs were the brief, code libraries and a random seed for each procedural system. I used no downloaded assets, footage, models, textures, fonts, music or samples.

## Direction

The first artifact was `impact-study.png`, drawn with `study.py`. That study established the warm horizon, dark end grain, pale pith, green arcs and a fan of red against cooler sky. I used the finished film’s vertical frame to leave room above the post for airborne fragments and below for their shadows.

The approximate distance is a narrative impression. The exterior silhouette is a sealed, nonfunctional design. All screen movement of the copper cameo comes from a short list of hand-placed poses. The camera pulls the viewer forward across the desert, into an unmarked circular image, then through a matched dissolve to the convex glass reflecting the Blender set. The camera continues around the hood, follows the copper in close-up and arcs to the far side of the fruit. A 15-frame time ramp brings the burst back to real time. The last camera move follows the debris and eases in towards juice running down the wood.

I built the dunes and berm from layered height functions, the sandstone from scalloped rings, and the grasses and angular stones as seeded clusters. The costume uses a shaped cowl, individually swept sleeves, camouflage noise, a lined edge, woven strips and loose curves. Shallow depth of field, a low warm sun, cooler sky fill and distance-dependent aerial perspective establish separation. The finishing script adds refracted heat, a circular unmarked vignette, flash, drifting dust, a faint wave in the air, halation and a color curve. The dust fields repeat continuously at their edges.

## Fruit and contact model

The shell begins as a smooth ellipsoid. A localized dent precedes the tear. The fractured version uses 71 spherical Voronoi regions with uneven shared edges and layers of outer skin, pale pith and attached flesh. A second three-dimensional Voronoi partition forms 169 irregular pulp cells. A rest-position attribute keeps the procedural stripes on the moving pieces. The shader blends from the intact surface normals to separate facet normals over the break.

`cook.py` builds a deterministic cache of 4,392 bodies including the rind, flesh, seeds and spray. It releases partitions in a wave, applies gravity and drag, resolves damped contacts between the larger fragments and tests contact with the ground, the sides and top of the timber and the broken bowl. The final pass checks actual vertices near the timber and a height field rasterized from the fixed fruit remnant. Fragments lose energy and sleep. A few retain their place in the wet bowl. Nineteen thinning, perforated liquid sheets share the initial motion of fans of individual droplets. The post shudders, the wood darkens and syrup runs down the grain.

The hardest transition was maintaining the continuity of the striped skin and the silhouette of the airborne fruit. The first round revealed an escarpment covering the camera and blocking direct light. I moved it and adjusted the late light. The second round revealed a sudden change of normals when the fruit split. I adjusted the release and blended the normals. The third round checked the frame boundary, reflection, copper tracking, exit, width of the burst and the final wet timber. I refined the sheet edges, checked the complete low-resolution sequence and revised the contact treatment after finding one piece overlapping the post.

## Reproduction

On Windows, put Blender 5.2.1, Python, FFmpeg and FFprobe on the path. Python uses NumPy, SciPy, Pillow and OpenCV. Blender needs an OptiX-capable device. Run `./rebuild.ps1` from this directory. Use `-Blender` and `-Python` for explicit executable paths, `-Preview` for the reduced-resolution motion pass or `-Resume` to keep existing production plates. The preview is upscaled to the delivery dimensions when encoded. The source scripts build everything from scratch in this folder. The frame player in `perform.py` drives animation procedurally, including the cached mesh and camera. A static Blender scene by itself would omit that driver.

The render script accepts individual frame numbers, inclusive ranges or a comma-separated list. The key source files are `cinema.py`, `land.py`, `figure.py`, `fruit.py`, `rivulets.py`, `flight.py`, `perform.py` and the offline `cook.py`. `finish.py` makes the optical effects. `foley.py` builds and masters stereo sound from filtered noise, envelopes, chirps, contacts and a synthesized impulse response. `deliver.py` encodes the film, decodes it for checks and extracts the twelve contact frames. `timings.py` reads the per-frame render metadata.

## Limits

The look is a procedural CG interpretation. Small plants and some distant mesas are stylized in silhouette. The juice is a particle and animated membrane approximation. Only the larger fragments use pairwise contact impulses. The tiniest drops can merge visually into dust and wet sand, and the broken edges have a faceted appearance in close-up. The glass transition is a matched dissolve between two camera views. These are cinematic effects, and the timing is authored for the film.


## Production and checks

I used Cycles on the NVIDIA GeForce RTX 5070 Laptop GPU with OptiX rendering and denoising. Blender ran in background mode at below-normal priority. The three art-direction passes were 20 stills at 400 pixels wide, 27 at 448 and 34 at 504. The complete proxy was 600 Cycles frames at 184 × 230, upscaled to 1080 × 1350 for playback. I reviewed sequential strips through the move, the flash, the approach, fracture, debris and hold. I checked the preview encode and inspected its motion statistics. A final refinement smoothed the liquid membranes, added small edge beads, tuned the glove and strengthened contact with the remaining rind.

Fourteen full-size test frames at 32 samples projected 37.84 minutes. A second set of ten frames at 48 samples projected 47.60 minutes. I chose 48 samples. The final batch took 2,992 seconds, or 49 minutes 52 seconds, including per-frame writes. The mean measured frame was 4.99 seconds and the slowest was 8.53 seconds. I finished the lens effects alongside the render. Average seconds per frame by section were as follows.

| Frames | Section | Seconds |
| --- | --- | --- |
| 1–90 | Opening | 4.19 |
| 91–180 | Glass and portrait | 5.04 |
| 181–340 | Tracking | 4.48 |
| 341–420 | Fracture | 5.15 |
| 421–470 | Scatter | 5.24 |
| 471–600 | Hold | 5.92 |

I decoded all 600 frames and checked the file with FFprobe. The film is 20.000 seconds, 1080 × 1350 at 30 fps, H.264 yuv420p with a front-loaded moov atom, stereo AAC at 48 kHz and a 31,817,272-byte file size. The first frame is a lit landscape. The lowest frame mean was 54.33 on a 0–255 scale. I checked the highest frame differences, which coincided with the flash and burst, and inspected the 12-frame contact sheet extracted from the encoded movie. I listened through the mix, inspected the logarithmic-frequency spectrogram and measured the encoded AAC at −16.14 LUFS integrated with a true peak of −1.13 dBTP. Frame and audio checks are recorded in final-verify.json, final-motion.csv, plates-timings.json and spectrogram.png.
