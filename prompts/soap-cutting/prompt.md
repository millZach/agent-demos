# Soap Cutting ASMR

## The plan (Zach approved it)

**The subject.** A realistic bar of soft pink soap standing on a pale stone slab. Its front is scored into a grid of about 1,500 small cubes in several layers, with slightly rounded edges, a waxy translucent look and fine crumbs.

**The look.** Soft cream studio backdrop, big gentle lights, soft shadows. Pink soap is the one accent colour; the blade is brushed steel.

**The story, 20 seconds.**
- 0–2 s: still. The scored bar sits on the slab.
- 2–6 s: a steel blade slides down the front and the first layer of cubes peels off in a cascade.
- 6–14 s: three more passes, each a little quicker, the cubes tumbling onto a growing pile.
- 14–17 s: a last pass along the top edge drops the final cubes onto the pile.
- 17–20 s: the blade lifts away, the pile settles, and the smooth cut face catches the light.

**The physics.** Every cube is a real rigid body, set free only as the blade reaches it. Cubes hit the slab, the bar, the blade and each other; nothing passes through anything.

**The camera.** Macro and low, about 25° above the slab, with a soft blurred background. A slow push-in during the cuts, then a gentle slide to the pile at the end.

**The format.** 1080x1350 (4:5), 20 seconds, 60 fps. Sound on: real soap-cutting recordings from Pixabay, mixed to about -16 LUFS. No watermark.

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
