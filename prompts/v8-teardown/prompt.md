# Classic Pushrod V8 Teardown

## The plan (Zach approved it)

**The subject.** A realistic classic American pushrod V8 on a display stand, built from a few hundred separate parts. Outside: chrome air cleaner, four-barrel carburetor, intake manifold, finned valve covers, exhaust headers, distributor with eight plug wires, water pump, pulleys, belt and fan, oil pan. Inside: heads with valves, springs and rocker arms, pushrods, camshaft, timing chain, eight pistons with rods, and the crankshaft. Very detailed and realistic, never basic shapes: every part is its own object with real proportions, bolts, gaskets, fins, cast and machined surfaces.

**The look.** A high-end car showroom: polished floor with soft reflections, big soft overhead light panels, warm cream walls blurred in the background. Cast-iron block in one accent colour (engine orange), with chrome, machined aluminium and black for the rest.

**The story, second by second (30 seconds).**
- 0-3 s: the finished engine sits still while the camera drifts around it.
- 3-20 s: it comes apart piece by piece, outside in. Bolts spin out, each part lifts away and takes its place in a hovering exploded view: each part slides out along its own axis and hangs in the air around the block, like a technical drawing come to life. A new part moves about every second, ending with the pistons and crankshaft sliding out of the bare block.
- 20-22 s: hold on the fully exploded engine.
- 22-25 s: everything snaps back together in a fast reverse cascade.
- 25-30 s: it fires up. The fan, belt and pulleys spin, the engine rocks on its mounts, the throttle blips once and heat shimmers off the headers.

**The physics.** Parts move on smooth planned paths, so nothing falls freely here. Nothing passes through anything else on the way out or back, and the running engine shakes with a real firing rhythm. Nothing passes through the floor or the stand.

**The camera.** Close and cinematic, low, a slow orbit with the engine filling the frame. It pushes into macro close-ups for the bolts, valvetrain and pistons, pulls back just enough for the full exploded view, then pushes in on the front of the running engine. No far shots where the subject is tiny in the frame.

**The format.** 1080x1350 (4:5), 30 seconds, 30 fps with motion blur. Sound on: real recordings from Pixabay, ratchet clicks and metal sounds for the teardown, then a real V8 starting, idling and revving once, mixed to about -16 LUFS. Watermark: the text "@zrymiller".

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 model done, now testing the lighting".
- After your test rounds and the quick low-quality version, stop before the
  final render. Write REVIEW.md: the target picture, your last round's test images, the
  low-quality video, and one line per round on what you changed. Then end your turn. The
  manager answers "go" or sends notes; fix the notes and stop at the same point again.
- Finished means final.mp4 and contact-sheet.png in your folder and "done" as the last
  line of PROGRESS.md.
- No single command or wait longer than 4 minutes. Start renders in the background with
  their output in a log file, and check the log with `sleep 240` or less between checks.

## Quality bar
Aim at the look of a high-end product commercial. Zach's example videos set the bar:
- Look: photoreal. A seamless warm cream or beige studio backdrop, big soft light sources,
  soft contact shadows, gentle reflections. Materials read as real at close range: bevelled
  edges that catch highlights, brushed or anodised metal, matte plastic, printed labels,
  legends and small text, tiny surface parts. A restrained palette with one accent colour.
  A darker, moody scene is fine for a single hero moment when the plan calls for it.
- Framing: the subject fills most of the frame. Macro close-ups with shallow depth of field
  (soft foreground and background), camera low, about 20 to 35 degrees above the surface,
  diagonal compositions. Even the final wide reveal keeps the subject large.
- Motion: slow, smooth camera moves with ease in and out (push-ins, slides, orbits).
  Satisfying sequences, where parts arrive one after another, drop in, settle with a small
  bounce, and fill the shape row by row. Something new happens every one to three seconds.
- Finish: no visible noise, flicker or popping, no clipping, nothing floating, and the
  thumbnail frame already looks good.

## Zach's rules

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
