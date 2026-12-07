# Corvette showroom
You are the one GPT-6.2 Astra xhigh cinematography/Blender builder on the build host for Zach. Own the entire video inside this folder. The source/lineup.blend is a copy of Zach's finished standalone procedural lineup, with five detailed original Corvette collections and their placement empties. Use those exact five models and paint colors, including their latest refinements, no proxies in the review video. No outside models, stock footage, generated images or textures. Build the showroom, platform, light rig and camera in Blender code, all inside this folder. Always use nice -n 10 blender -b with bounded threads. Only one project render at a time. the build host has 15 GB total shared RAM and an RTX 4060. A separate project was using Blender; do non-render preparation while occupied and wait for other heavy Blender jobs to clear before rendering, never kill anyone else's job. Report if shared resources impede progress. Don't read other work.
## Approved shot
- One continuous 25.000 second level-horizon, steady museum dolly, 1080 x 1350 portrait (4:5), 30fps, 750 final frames. Park the cars side by side chronologically, 1969 C3 Monza Red, 1990 C4 Arctic White, 1999 C5 Torch Red, 2008 C6 Velocity Yellow, 2020 C8 Rapid Blue. No spinning platform or cars. Silent AAC sound track. No watermark, typography or overlays.
- A spacious architectural showroom with tall windows, soft daylight, long soft paint reflections, large light sources, low stone display platform, properly grounded tires, floor visible around the platform. Build appealing airy architectural details with a sense of scale. Make the architecture secondary to the models. Keep primary cars large and pleasingly lit, with clear 3/4 views. Keep rails and columns out of the sightline, no handheld bounce, abrupt stops, zooms or whip turns.
- 0–3 seconds open at the red C3's front corner, the other four receding down the row. 3–19 seconds glide along the front of the lineup at headlamp height, giving each car a distinct strong front three-quarter moment. 19–25 seconds arc smoothly around the blue C8, ease out to a view of all five from the opposite end. Allow natural perspective and a modest rise to show all five in the last composition. No cuts. Position cars and design path for smooth true lateral travel, not a pivot on the spot. Compose for actual portrait frame.
- Do your test rounds (at least 3 with true rendered images). Make preview.mp4 of the ENTIRE approved movement with the REAL five cars and materials and real stage in colour, cycles/OptiX preview ideally 432x540 or better, at least 15 rendered poses per second (24/30 if practical), 25 seconds on a phone, H.264/yuv420p faststart. A clean lit preview with accurate framing and timing is important. You can use smaller low-sample denoised frames, persistent scene and lightweight reflection geometry. Do not extrapolate from a few stills. Show us representative images across timeline, including all five hero moments. Anticipate hands-on manager visual review.
- Stop before final rendering. Zach must see the private preview on his phone and explicitly approve first. No final-quality frames, not even final render benchmarks, before his approval. Prepare portable packed final.blend, render_final.py (command blender -b final.blend --python render_final.py -- --start A --end B --out frames, renders frame_0001.png etc, prints actual GPU, 'RENDER FINISHED' on success, resumes valid frames, fails clean if no GPU). Probe portability with preview settings. Provide approximate final timings based on low-cost tests, labelled as estimates, until approved. On later 'go' we split the 750 final frames across the matched Blender installs on the build host and Windows laptop. Wait for a separate 'encode' once all frames are present.
- Keep one-line timestamped milestones in PROGRESS.md. Put review image names, light/motion iterations, preview, path milestones and benchmarks in REVIEW.md. A completed preview handoff is not final delivery. Do not post anywhere. No command/wait >4 minutes; launch long work in background into project logs and keep following it. Stop only at completed review handoff or ask the lead with details about a concrete blocker. 

## Quality bar
Aim at the look of a high-end product commercial. Zach's example videos set the bar:
- Look: photoreal, in the setting the plan describes. When the plan names none: a seamless
  warm cream or beige studio backdrop. In any setting: big soft light sources, soft contact
  shadows, gentle reflections. Materials read as real at close range: bevelled edges that
  catch highlights, brushed or anodised metal, matte plastic, printed labels, legends and
  small text, tiny surface parts. A restrained palette with one accent colour.
- Framing: the subject fills most of the frame. Where the plan's camera leaves it open:
  macro close-ups with shallow depth of field (soft foreground and background), camera low,
  about 20 to 35 degrees above the surface, diagonal compositions. Even the final wide
  reveal keeps the subject large.
- Motion: slow, smooth camera moves with ease in and out (push-ins, slides, orbits).
  Satisfying sequences, where parts arrive one after another, drop in, settle with a small
  bounce, and fill the shape row by row. Something new happens every one to three seconds.
- Finish: no visible noise, flicker or popping, no clipping, nothing floating, and the
  thumbnail frame already looks good.

⚙️From Step 1: Set up
Check whether I have a graphics card you can render on. If I do, turn it on in the render script (in background mode Blender uses the CPU unless you switch it) and turn on GPU denoising too. Make sure it's really rendering on the GPU, e.g. print the device in the script. It's many times faster.

🖥️Step 2: Always run Blender in the background
Only run Blender in background mode (blender -b) with your own Python scripts, at low priority so my PC stays usable. Never open the Blender window on my screen. Build the whole scene in code: models, materials, lights, camera, animation and physics. You can also use free CC0 textures and models from Poly Haven, e.g. bark, wood or a sky, unless I say not to. Never in comparisons (see Step 8).

🔍Step 5: Test, look, improve
This is the most important rule. Don't go straight to the final render. Work in rounds:
Make a target picture first: once a rough scene is built, render one image of the best moment, make it look as good as possible, and aim everything at it.
Render a few test images from the key moments of the video, e.g. the start, the big moment and the end.
Look at them and be honest about anything that doesn't match the plan or looks wrong, e.g. flat materials, harsh light, objects floating or clipping through each other, the camera too far away.
Fix it, render the test images again and compare with the target picture and the last round.
Repeat at least three rounds. Then render a quick low-quality version of the whole video to check the movement and timing before the final render.
Don't show me anything until it matches the plan and you can't spot any mistakes.

🎬Step 6: Final render
Render with Cycles with the denoiser on, then turn the frames into an MP4 with ffmpeg (H.264, yuv420p, AAC sound) so it plays on phones and X. Then make me a contact sheet: one image with 12 frames from across the video, so I can check the whole thing at a glance.

📱Step 7: Make it ready for X
Keep it 4:5. Vertical 9:16 videos can get cut off at the sides in X fullscreen on a lot of phones.
Never start on a black frame. The first frame is the thumbnail.
If I give you a watermark, put it in empty space near the subject, never in a corner and never on the subject. Corners are the first thing people crop.
If I want sound, only use real recordings from free, properly licensed libraries, e.g. Pixabay, and tell me the credit line if the licence needs one. Skip clips labelled AI-generated. You can't listen, so check every clip for talking with an ffmpeg spectrogram. Mix the sound to about -16 LUFS so it isn't too quiet.
