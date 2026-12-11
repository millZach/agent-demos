# Santa Elena

GPT-6.3 Astra (`gpt-6.3-astra`) ran in Codex at `max` reasoning effort on 2026-12-11. The [prompt](../../prompt.md) came with a 45-second reference movie. Its filename and SHA-256 digest are recorded in [generation.json](generation.json). The reference stays with its owner.

## Watch the film

[Open Santa Elena](https://millzach.github.io/agent-demos/prompts/santa-elena/generations/gpt-6.3-astra-codex/film/). The picture starts muted. Choose **Sound on** for the score, thunder and underwater effects. The film contains lightning flashes. Reduced-motion settings pause the opening frame.

For local playback, serve the `film` directory with a static HTTP server. For example, run `python -m http.server 8000 --bind 127.0.0.1 --directory film` here and open [the player](http://127.0.0.1:8000/). The vendored Three.js r187 modules and every runtime asset are included. To make a portable single file, run `node offline.cjs` with esbuild available to Node. The result is `Santa Elena.html`, which can be opened offline.

## Making the film

The camera goes from the waterline to a crew hauling a line and then up to the helm. A breaking wave sweeps over the ship. The two halves reach the seabed at different times, and the last shot follows a shark and a school of fish over the fallen rigging.

- [Ship](film/ship.js) builds the hull, stern gallery, yards, rigging and nine deforming square sails. [Crew](film/sailors.js) poses the six sailors around the line and wheel.
- [Storm](film/storm.js) combines directional waves with a traveling, curling crest. [Particles](film/particles.js) adds spray, rain, bubbles and the sediment kicked up by each impact.
- [Underwater scene](film/deep.js) and [lens](film/lens.js) use depth, light attenuation, animated caustics and shafts of light. The [camera](film/director.js) and ship use the same time in seconds, so seeking works in either direction.
- [Material generator](materials.py) and [normal generator](ripples.py) bake repeatable maps with NumPy, SciPy and Pillow. [Sound generator](score.py) builds the stereo mix in NumPy and SciPy, then encodes it with FFmpeg. These are authoring tools. All animated imagery renders live in Three.js.

## Verification and limits

I played the complete 45-second offline build with sound in Chromium on Windows with an NVIDIA GeForce RTX 5070 Laptop GPU. I inspected frames at the cuts and checked play, pause, sound, seeking, fullscreen, restart, replay and portrait window sizing. The stereo track measured -17.4 LUFS integrated with a -0.9 dBFS true peak.

The ship motion, cloth, fracture and debris paths are choreographed. The crew uses simplified articulated models. The scene requires WebGL 2 and floating-point render targets. Frame rate varies with hardware. The portrait check used a resized browser window, without a physical mobile device.
