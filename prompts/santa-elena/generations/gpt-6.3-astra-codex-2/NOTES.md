# Santa Elena | Blender revision

[Watch the 45-second film](https://millzach.github.io/agent-demos/prompts/santa-elena/generations/gpt-6.3-astra-codex-2/film/) and select **Sound on** for the score and storm. The film contains brief lightning flashes. Space pauses, the arrow keys seek three seconds, M toggles sound, R restarts and F toggles fullscreen.

This is the second run of [the original prompt and follow-ups](../../prompt.md). GPT-6.3 Astra (`gpt-6.3-astra`) ran in Codex at `max` effort on 2026-12-11. The uploaded movie guided the shot sequence, timing and staging. It remains private. The player draws every frame in Three.js.

## What changed

- [Blender source](build_ship.py) builds a split plank hull, stern galleries, yards, standing rigging, seven open sails and two furled topsails, a turned helm, lanterns, six articulated sailors, cargo and marine life. The export contains 115 mesh groups and 474,154 triangles before instancing. The [loader](film/atelier.js) reads indexed positions, UVs, normals, shading and pivots from a compressed mesh file.
- The [ship](film/ship.js) follows the swell, rolls and splits at the crest. The [crew](film/hands.js) bends at the shoulders, elbows and knees while keeping hands and feet anchored. The ship, sail and debris motion is choreographed.
- The [ocean and sky](film/storm.js) combine directional swells, a folding wave front, moving cloud layers, specular highlights and foam. [Rain and spray](film/particles.js) give way to escaping air and silt. The [underwater sequence](film/deep.js) uses depth-dependent attenuation and moving light shafts in [the final pass](film/lens.js).
- The original stereo [score](score.py) and the [wood, linen, foam](materials.py) and [ripple](ripples.py) texture generators carry over from the first version.

## Visual review

A preliminary GPT-6-Astra critique preceded the model clarification. All three scored rounds below used the same independent GPT-6.3-Astra reviewer. The judge inspected browser stills alongside frames from the supplied movie. These are subjective scores out of ten.

| Round | Water | Sky | Ship | Crew | Overall |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 5 | 5 | 7 | 4 | 5.5 |
| 2 | 6.5 | 6.5 | 7.5 | 4.5 | 6.3 |
| 3 | 7.5 | 7 | 8 | 6 | 7.1 |

Round one led to a new breaking crest, shoulder and limb motion, weathered materials and denser storm clouds. Round two led to revised Blender rigging, anatomical forearms, separated grips, darker troughs and irregular framing at the hull fracture. After round three, I retimed the roll and spray to hold the ship silhouette longer, dimmed the cabin windows and refined the crew, sea glints and underwater visibility. The last score predates that final polish.

## Running and rebuilding

Serve the `film` directory with any local HTTP server. A current browser with WebGL 2, floating-point render targets and gzip stream support is required. For a portable copy, run `node offline.cjs` with esbuild available to Node. That produces a self-contained HTML file with the meshes, textures, Three.js, license and audio embedded.

To regenerate the ship, use a dedicated Blender 5.2 project folder with the included [deck pose](deck_pose.json). Extract [Human Base Meshes 1.4.1](https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip) under `assets/`. Put the [4K overcast sky](https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/overcast_soil_puresky_4k.hdr) in the project root as `sky.hdr`. Set `ROOT` to the project directory and execute the Blender script in a fresh Blender session. It rebuilds the scene named Santa Elena and writes `Santa-Elena.blend`, `sky.jpg` and `vessel.bin` in that folder. Copy the last two files into `film/` for playback. The editable Blender file contains a posed model. The animation and lighting run in the browser.

The Blender community and Blender Studio provided the CC0 base meshes used for the head and forearm. The bundle's embedded README identifies the base meshes as CC0. [Overcast Soil (Pure Sky)](https://polyhaven.com/a/overcast_soil_puresky) is by Sergej Majboroda with sky edits by Jarod Guest, provided by Poly Haven [under CC0](https://polyhaven.com/license). The vendored library includes its [Three.js license](film/vendor/LICENSE-three.txt).

## Playback checks

I played the offline copy through all 45 seconds with sound in Chromium on Windows using an NVIDIA GeForce RTX 5070 Laptop GPU. I checked pause, seek, audio synchronization, mute, fullscreen, restart, end, replay and a portrait browser size. The portrait check used a resized browser window. The crew remains stylized in close shots, and the breaking water is a procedural effect. Playback speed and image quality depend on the graphics hardware.
