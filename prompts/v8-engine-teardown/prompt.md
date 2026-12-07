# Pushrod V8 Engine Teardown (Sol)

## The plan (Zach approved it)

- Subject and look: An original pushrod V8 modeled from scratch in Blender, with a graphite cast-iron block, machined aluminum heads, and polished steel on a warm cream studio set.
- 0–3 seconds: A slow orbit around the fully assembled engine.
- 3–20 seconds: Fasteners back out and parts lift away one by one. The camera moves in close as the valve covers reveal the rocker arms, then follows the pistons and crankshaft out of the block.
- 20–25 seconds: Hold on the full exploded view, then snap the parts back into place in a fast cascade along paths that clear neighboring parts.
- 25–30 seconds: The starter cranks, the V8 catches and idles, then gives one short rev. The belt and pulleys turn, and the engine rocks on its mounts. Real ratchet clicks, metal clicks, and a recorded V8 supply the sound.
- Format: 1080 × 1350 (4:5), 30 fps, 900 frames, 30 seconds. Put @zrymiller in empty space near the engine. Sound from properly licensed real recordings, synchronized to visible events and mixed to about -16 LUFS. There is no music in the approved plan.
- Build and previews on the build host. Final Cycles render on the Windows laptop. Deliver an editable .blend, final MP4 and 12-frame contact sheet.

In the teardown, show meaningful fastener releases and individual components leaving the assembled engine rather than only exploding whole groups. Use convincing cast and milled surfaces, actual openings, gaskets and mounting detail, and recognizable, coherent geometry where the macro shots can see it. Verify that the engine looks fully dressed in the opening and end, and that internal groups fit the actual block and heads. Make a clear path for the piston and rod assemblies and crankshaft, taking caps and obstructions out of their way first. Keep the startup beat close enough to see motion. One coherent engine design throughout.

## Reporting

- Keep PROGRESS.md in your folder: one short plain line per milestone with the time, e.g. "14:05 model done, now testing the lighting".
- After your test rounds and quick low-quality version with sound, stop before the final render. Write REVIEW.md: the target picture, your last round's test images, the low-quality video, and one line per round on what you changed. Include relative paths, visible events and timecodes, sound sources with exact URLs and license terms, and anything you still see as a gap. Then end your turn. The manager answers "go" or sends notes; fix the notes and stop at the same point again.
- Before stopping at REVIEW.md, make the final render portable: final.blend with every texture packed and render_final.py, so that running blender -b final.blend --python render_final.py -- --start A --end B --out frames renders those frames at final quality from any folder on either machine. The script sets every final setting itself, prints RENDER DEVICE with the GPU and denoiser, stops when it finds no graphics card, writes frames/frame_0001.png onward, and skips complete frames that exist. Make it print RENDER FINISHED on success for the laptop chunk runner. Test it from an empty folder. In REVIEW.md give seconds per frame for each part of the video and the last frame before each camera cut.
- Supply a ready-to-use Windows-compatible command or Python script to encode the frames and the approved sound mix locally with FFmpeg, including the watermark if it is added in post and the 12-frame contact sheet. Document the exact command. Use relative or resolved portable paths with spaces supported. The manager will run the 900-frame final and encode on the laptop. Keep the review assets compact enough to inspect during review.
- No single command or wait longer than 4 minutes. Start renders in the background with output in a log file and check the log with sleep 240 or less between checks.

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
