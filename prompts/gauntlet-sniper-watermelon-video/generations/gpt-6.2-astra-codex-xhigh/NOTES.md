# GPT-6.2 Astra (xhigh) — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

# Watermelon impact

A striped melon and its dry stem fill the opening move. A tighter angle holds through the depression, the first wet tear and the expanding rind. The landing angle keeps the same post and afternoon shadow in view. The last shot moves close enough to see the soaked end grain, lodged seeds and two remaining drips.

## Production decisions

- I used a single procedural desert set for all four camera moves. Layers of sandstone, sand ripples, limestone scree, silver sage and bleached wood carry the scale. A low, warm sun and open sky stay fixed throughout.
- The unbroken fruit and the 26 shell pieces use the same ellipsoid and skin coordinates. A localized shape key draws the skin inward. A small fissure opens from the depression. The first cracks expose a pale rind gradient and torn, wet flesh.
- Shared irregular cell boundaries keep neighboring shell outlines together at the break. Fifty-five additional lumps and 23 loose seeds fill the interior. Several seeds stay embedded in the shell. Six changing liquid membranes, 490 droplets and fine spray describe the outward movement. The wet wood darkens where juice reaches it.
- The slow-motion section uses a continuous mapping from screen frames to simulation time. An off-center push and uneven fragment rotation open the right side first. The landing returns to real time.
- The motion solver advances in 0.01-second intervals. Rotated fragment vertices find the post top and ground. The post sides deflect pieces and an impulse between neighboring fragments separates colliding bodies. Friction damps sliding and rotation. Full mesh vertices establish the final resting clearances. Impact-timed dust drifts downwind.
- Every sound starts as seeded noise or an oscillator. Stereo desert air and brief insect chirrs set the scale. A dry skin click, low fruit thump and filtered distant report mark contact. Stretched crackles and liquid tones carry the close shot. The first ground contact of each large piece supplies its Foley time. Two drips punctuate the hold.
- Source geometry, surface patterns, light, particles and sound were generated locally from code. The render uses no external visual or sound assets.

## Still and timing checks

1. The first impact target crowded the frame. The cuts in the rind looked uniform and the red inner faces had sharp triangular facets.
2. I varied the cell sizes, smoothed the inner faces and changed the camera retreat. The second still set exposed pointed, opaque-looking spray sheets and a hard edge around the wet post.
3. I perforated and shortened the membranes, added the small skin fissure, scar and embedded seeds, and moved the wetness into the timber shader. I also reduced the scale of the hills to retain the desert horizon.
4. I inspected the next stills at the first frame, contact, breakup, descent, touchdown and final hold. I added a reflection to separate the wet tissue from the backdrop and softened the wood stain.
5. I rendered 120 frames across all 20 seconds for a 6-sample-per-second timing preview. The landing needed a trace of lingering dust. I added it at simulated contact points and corrected the orientation of seeds on the post. A full-resolution crop revealed inconsistent normals at a cut face. I repaired them and checked the remnant again.
6. I inspected the revised timing sequence before starting the 600-frame production render. The thumbnail, compression, first separation, extended spray, landing and end-grain hold all have distinct frames.

## Build and inspection files

Run commands from this project folder. The Python sources are the editable production scene. Blender builds the set and evaluates each frame directly.

1. Run `C:/Python314/python.exe geometry.py` to generate the common rind boundaries.
2. Run `.\render.ps1 preview` for the timing stills or `.\render.ps1 final` for all 600 full-size frames. The launcher starts one hidden, below-normal-priority background Blender process and prints its log filename. The render also writes the ground-contact times used by Foley. Final mode resumes at missing frames. A fresh rebuild needs an empty final frame directory.
3. After the render process exits, run `C:/Python314/python.exe sound.py` and `C:/Python314/python.exe media.py master`.
4. Run `C:/Python314/python.exe media.py final` to encode and `C:/Python314/python.exe media.py review` to measure the movie and extract its 12-frame contact sheet. Run `C:/Python314/python.exe film_qa.py` for the frame-to-frame luminance check.

The renderer uses Blender 5.2.1 Cycles, the NVIDIA GeForce RTX 5070 Laptop GPU via OptiX and OpenImageDenoise. Production frames have a maximum of 28 samples with adaptive sampling. Representative full-resolution checks took 1.03–1.62 seconds per warm frame. Cold first frames took 2.00–2.57 seconds. The pre-encode 48 kHz stereo master measured −16.05 LUFS and −1.19 dBTP. The inspected spectrogram shows the short contact transient at 4.7 seconds, a low-frequency tear after 5 seconds and the clustered landing sounds around 14–15 seconds.

## Finished movie checks

The primary production pass rendered 600 frames in 717.96 seconds, averaging 1.194 seconds per frame. I inspected frames 155, 159 and 160 side by side and found the indentation vanished at the moment the continuous skin gave way. A second pass carried the deformation and small fissure into the moving shell. Its 50 replacement frames took 64.73 seconds. Combined GPU render time was 13 minutes 2.69 seconds.

I decoded the finished H.264 file and counted 600 frames at 1080 × 1350, exactly 30 fps and 20.000 seconds. The stream is limited-range BT.709 yuv420p. The MP4 index precedes the media payload for fast start. The 48 kHz stereo AAC track measured −16.12 LUFS, −0.95 dBTP and 8.1 LU of loudness range. I inspected the encoded audio spectrogram.

The contact sheet uses 12 decoded movie frames, from frame 1 to frame 600. I inspected it and a separate sheet of the largest adjacent-frame changes. All three editorial cuts registered as the strongest changes. The others cluster at the real-time landing. Across all 600 decoded thumbnails, global mean luma stayed between 127.7 and 154.5 on the 8-bit scale. I saw the entry mark, separation, translucent spray, descent, grounded debris and wet-post hold. At final rest, the 104 moving solid bodies use a full-vertex support check against the modeled post or terrain.

Earlier stills, timing boards and intermediate logs are in the development folder. The final encode measurements, frame-difference results and render timing are also retained as JSON in the project root.

## Limits

The fruit breakup uses a prescribed fracture pattern. The liquid membranes and dust are procedural effects. Fragment-to-fragment contact uses rounded proxies, so some passing edges can overlap during dense spray. The final contact heights use the full meshes. Fine terrain and wood detail come largely from shaders, and the close shot retains a simplified cut shape.
