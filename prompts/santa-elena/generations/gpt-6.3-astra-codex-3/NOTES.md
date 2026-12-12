# Santa Elena | Third cut

[Watch the film](https://millzach.github.io/agent-demos/prompts/santa-elena/generations/gpt-6.3-astra-codex-3/film/). Select **Sound on** for the storm and original score. The film includes brief lightning flashes. Space pauses, the arrow keys seek three seconds, M toggles sound, R restarts and F toggles fullscreen.

GPT-6.3 Astra ran in Codex at max effort on 2026-12-11. This third cut follows the [original prompt and follow-ups](../../prompt.md). The private reference movie supplied the timing and sequence of shots. Every frame of the new 45-second film runs in Three.js.

## On screen

- A [Blender model generator](build_ship.py) builds timber strakes, stern galleries, lanterns, a split hull and articulated yards. It exports 210 mesh groups and 1,233,666 triangles before instancing. Seven open sails have separate shapes for wind load, gusts and collapse.
- The [crew](film/hands.js) lean into a moving line. Arm and leg joints are solved around the rope, wheel and deck. The two closest sailors have individual head sculpts, facial expressions and wet hair. The fingers bend around the line and compress it as the sailors lean back. The [mesh loader](film/atelier.js) reconstructs the Blender geometry and applies timber, linen and skin shading.
- The [storm](film/storm.js) uses a 3D cloud density field, forked lightning and an ocean built from intersecting swells. Six Blender cross sections shape the [overturning crest](film/breaker.js). The impact follows the [falling spars](film/ship.js) as [spray](film/particles.js) gives way to bubbles and silt. Water and rigging motion are choreographed procedural effects.
- [Light shafts and depth attenuation](film/lens.js) follow the ship to the [seabed](film/deep.js). The original [stereo score](score.py) follows the cut underwater.

## Visual reviews

Independent GPT-6.3 Astra reviewers compared browser frames with stills from the supplied movie. These are subjective scores out of ten for this real-time short. The baseline is the published second cut. Sotto allows four briefs per reviewer thread, so the reviews continued in new threads on the same model. The reviewers assessed individual frames. Playback checks are separate.

| Round | Water | Sky | Ship | People |
| --- | ---: | ---: | ---: | ---: |

| Baseline | 7.6 | 6.8 | 8.0 | 6.2 |
| 1 | 7.5 | 8.3 | 8.2 | 6.9 |
| 2 | 8.1 | 8.4 | 8.3 | 7.2 |
| 3 | 8.0 | 8.6 | 8.3 | 7.5 |
| 4 | 8.3 | 8.5 | 8.5 | 7.9 |
| 5 | 8.1 | 8.2 | 8.6 | 8.1 |
| 6 | 8.4 | 8.8 | 8.8 | 8.2 |
| 7 | 8.5 | 9.0 | 8.8 | 8.3 |
| 8 | 8.4 | 9.1 | 8.8 | 8.2 |
| 9 | 8.6 | 9.1 | 8.9 | 8.3 |
| 10 | 8.6 | 9.1 | 9.0 | 8.3 |
| 11 | 8.5 | 9.1 | 9.0 | 8.4 |
| 12 | 8.6 | 9.1 | 9.0 | 8.5 |
| 13 | 8.8 | 9.1 | 9.0 | 8.5 |
| 14 | 8.9 | 9.1 | 9.0 | 8.6 |
| 15 | 9.0 | 9.1 | 9.0 | 8.7 |
| 16 | 8.8 | 9.1 | 9.0 | 8.5 |
| 17 | 8.9 | 9.1 | 9.0 | 8.6 |
| 18 | 9.0 | 9.1 | 9.0 | 8.7 |
| 19 | 9.0 | 9.1 | 9.0 | 8.7 |
| 20 | 9.0 | 9.1 | 9.2 | 8.8 |
| 21 | 9.0 | 9.1 | 9.2 | 8.9 |
| 22 | 9.0 | 9.1 | 9.2 | 9.0 |
| 23 | 9.0 | 9.1 | 9.2 | 9.0 |

Round 22 was the first review in which all four categories scored at least 9 together. Round 23 confirmed all four scores after changes to playback performance. The reviewer compared 13 of the [WebGL stills](stills/) with six reference frames. Three additional frames show the bow, stern and final resting place. The score for people rose from 6.2 on the previous cut to 9.0. The biggest changes were the braced feet and shoulders, the way each hand compresses the rope, and the two expressions for bracing and calling out. Watch [the crew at 9.47 seconds](stills/06-holding.jpg), then [the wave at 16.83](stills/08-breaker.jpg).

The reviewer still saw some stretched foam at impact, uniform streaks in the rain and some stylization in the supporting sailors. Motion was outside the still-frame assessment.

## Playback checks

The standalone HTML completed a continuous 45-second playback in Chromium with sound enabled. I inspected browser snapshots across all nine shots. Targeted checks exercised initial playback, pause, seeking, mute, audio position, fullscreen, restart, the end state and replay. I also checked a 390 by 844 CSS pixel viewport in desktop Chromium. No physical phone was tested.

The arm solver kept both segment lengths within 1 mm of their design lengths for all 2,064 sampled measurements. The final Blender export and both facial maps matched the browser assets byte for byte. The archive uses the same 13 stills that Astra reviewed in round 23.

In a separate local Chromium playback at 928 by 522 pixels on the RTX 5070 Laptop GPU, the deck shot improved from about 20 to 33 frames per second. The film now computes a single load per finger, reuses the undamaged rigging until the impact sequence, and prepares the underwater shaders before playback. In the final timing run the nine shots averaged between 32 and 59 frames per second individually. Results depend on the GPU, browser and viewport size.

## Running and rebuilding

Serve the `film` folder over HTTP in a browser that supports WebGL 2, floating-point render targets and gzip decompression streams. For a portable HTML copy with graphics and audio embedded, run `node offline.cjs` from this directory with esbuild available to Node.

To regenerate the geometry, use a dedicated Blender 5.2 project folder. Copy the [sampled pose](deck_pose.json) there. Extract [Human Base Meshes 1.4.1](https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip) into `assets/` so its blend file matches `assets/*/*.blend`. Put the [4K overcast panorama](https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/quarry_cloudy_4k.hdr) in the project folder as `quarry.hdr`. From the [MakeHuman natural male skin pack](https://static.makehumancommunity.org/assets/assetpacks/skins02.html), put `old_eurasian_male_diffuse.png` in the project folder as `pores.png` and the middle-aged male diffuse map by jartur69 ending in `lsdif_lighter.png` as `stubble.png`. Copy `LeePerrySmith.glb` and `Map-COL.jpg` from [Three.js](https://github.com/mrdoob/three.js/tree/dev/examples/models/gltf/LeePerrySmith) into the same Blender project folder. In a fresh Blender session set `ROOT` to that folder and execute the generator. It replaces objects in a scene called Santa Elena III and saves an editable `Santa-Elena.blend`. Copy the generated `vessel.bin`, `swell.js`, `strain.png`, `weathered.png` and `squall.jpg` into `film/`. The scene contains the model posed for editing at 8.3 seconds. The two closest sailors have separate facial shape keys for bracing and calling out. Animation, shading and camera direction run in the browser.

The [procedural textures](materials.py), [cloud field](cloud.py) and [ripples](ripples.py) use Python, NumPy, SciPy and Pillow. The music generator requires FFmpeg with libmp3lame. The shipped files are ready for playback.

## Credits

Blender Studio and community contributors provided the CC0 human base meshes. The vendored Three.js modules include their [license](film/vendor/LICENSE-three.txt). The Blender generator adapts the surface shape and color of [Infinite, 3D Head Scan](https://github.com/mrdoob/three.js/tree/dev/examples/models/gltf/LeePerrySmith) by Lee Perry-Smith, via Three.js, under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). [Original license notice](LeePerrySmith_License.txt). The deck crew also use two [CC0 MakeHuman skin maps](https://static.makehumancommunity.org/assets/assetpacks/skins02.html) by OnlyTheGhosts and jartur69. The Blender script aligns the face regions to the sculpt and bakes a separate normal map for the exertion pose. Poly Haven provides the following assets [under CC0](https://polyhaven.com/license).

- [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) by Dimitrios Savva and Rico Cilliers supply the main deck textures.
- [Old Planks 02](https://polyhaven.com/a/old_planks_02) by Rob Tuytel supplies the spar textures.
- [Rough Linen](https://polyhaven.com/a/rough_linen) by colormass and Rico Cilliers adds fabric detail.
- [Quarry Cloudy](https://polyhaven.com/a/quarry_cloudy) by Dimitrios Savva and Jarod Guest supplies the overcast sky behind the simulated clouds.
