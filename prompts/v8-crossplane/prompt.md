# Brief: Crossplane V8
You are building a 3D video in Blender for Zach's X account, by yourself, from start to finish. You own this whole film. No subagents. the build host alone builds and renders. Use <PROJECT_DIR>/v8-crossplane as your project folder. Store scripts, .blend files, sound, logs, and frames here. Start the model, animation, camera and sound design from scratch; use no assets or scripts from the previous V8 project. From Zack's request: a hyperrealistic V8 assembled, taken apart piece by piece with the camera panning to interesting parts, snapped back together and then starting up and running for several seconds. The editable Blender scene is a deliverable.
Machine: Linux, Blender 5.2.1 /usr/bin/blender, ffmpeg /usr/bin/ffmpeg, RTX 4060 8 GB OptiX. 15 GB of RAM shared with other work. One render at a time, low priority. Disk ~14 GB free as of handoff; keep intermediates compact and use project-local scratch, not /tmp, which recently showed a quota error.
## Approved plan
A modern aluminum-block crossplane pushrod V8 (unbranded LS-style), constructed from scratch. Warm cream studio, cast aluminum, black composite intake with recognizable runners, red plug boots, layers of real mechanical detailing and grounded mounts. Real clearances and assembly paths; no geometry passing through solid parts or stand. Sense of weight and anticipation in the lifts. Single cinematic studio setting.
0–3 s: Start close on the complete V8. A slow orbit catches the grain of the cast aluminum, the black intake runners, and the red plug boots against a warm cream studio backdrop.
3–10 s: Fasteners turn out one by one. The coils, intake, and valve covers lift clear. The camera tracks along one bank just as the cover reveals the rocker arms. Each metal click lands on the movement.
10–18 s: Follow the timing chain off its sprockets, then dip below the block as the rod caps release. The pistons withdraw through their bores and the crankshaft comes free. Hold long enough to read the exploded engine.
18–22 s: The parts snap home in reverse order. They follow their assembly paths, with the last bolt seating in a brief moment of quiet.
22–28 s: A recorded starter turns over, the V8 catches, and the belt and pulleys accelerate with it. Hold close for several seconds of uneven exhaust pulses and a slight tremor through the mounts.
1080x1350 (4:5), 30 fps, 28 seconds, 840 frames. Real mechanical and real recorded V8 sound; no music. @zrymiller watermark in clear space near the engine. Add the recorded starter, V8 idle and tool/metal sounds under licences that allow posting; verify and save exact sources, credits/licensing, and use the sound checks below. Do not invent or synthesize recordings. If one site is blocked try other properly licensed libraries.
Model believable thickness, function and mating features: four distinct cylinders per bank, capped rods on plausible crossplane crank throws, a chain that visibly wraps two sprockets; show the bore the hero piston actually leaves, with head and cap already cleared. Route wires, belt and headers to their real connection points. Keep the rotating damper, belt, and idler coherent at starter speed and at idle. Let a close camera show the one important action before moving to the next. Use physically reasonable scale, differentiated materials, and moderate depth of field that keeps each featured interface legible.
## Reporting
Keep PROGRESS.md with a short time-stamped line per milestone, starting at launch. Perform your visual rounds and review the low-quality video. Stop before final render with REVIEW.md identifying the target picture, every last-round test image, the low-quality version with sound, what each round changed, seconds per frame per part and camera cut boundaries. Make test paths simple to copy and identify. Save sources and any attribution in one local file. Pack all resources into final.blend, plus portable render_final.py. Test from an empty folder: blender -b final.blend --python render_final.py -- --start A --end B --out frames must set all settings, print GPU and denoiser, fail on missing GPU, skip completed frames and produce frames/frame_0001.png onward. Add --python-exit-code as needed for failure handling. Provide the editable scene with the animated camera and all materials, including sounds accessible/packed or delivered alongside if needed. Return REVIEW.md and end this turn before the final render. Manager will send notes or "go" with range; after rendering the range, on "encode", make final.mp4 and contact-sheet.png. Last PROGRESS.md line "done" when deliverables exist.
No single command or wait longer than four minutes; background longer jobs and follow the log. Check RAM/disk before expensive work. No need to send files to any other machine.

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
