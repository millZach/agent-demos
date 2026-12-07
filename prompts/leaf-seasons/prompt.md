# Leaf Through the Seasons Loop

## The plan (Zach approved it)

Zach's request, word for word: "I want it to create a black studio with a leaf floating in mid
air as the focus. The leaf will start Green and then cycles through colors of each season to
brown/death then loops back to green. Video should be 10-12 seconds long"

His notes on the plan, word for word: "I'd prefer less of a background blur so the leaf color
contrasts the black background." "I'd love soft wind and leaves" "No watermark"

- **The subject.** One realistic maple leaf, built from scratch in code, and the only object in
  the video. A fine vein network (the main veins, their side veins and the fine net between
  them), serrated edges, a stem, a slightly uneven cupped shape and small blemishes. It is thin
  enough that light glows through it.
- **The look.** A black studio. A soft light from the front, a rim light from behind so the
  edges and veins glow, and a faint reflection on a dark glossy floor far below. The background
  stays a clean, deep black so the leaf's colour stands out against it: no haze, fog, glow or
  bloom around the leaf.
- **The story, second by second.**
  - 0-1.5 s: fresh spring green.
  - 1.5-3 s: deepens to summer green.
  - 3-7 s: autumn. Yellow spreads in from the edges, then orange, then deep red.
  - 7-10 s: fades to dry brown and the edges curl. The leaf looks dead.
  - 10-12 s: green flows back out from the stem through the veins and the leaf uncurls. The
    last frame runs straight into the first.
- **The physics.** None needed: nothing falls or collides. The leaf hovers in mid air with a
  gentle sway and bob, and the drying curl is animated.
- **The camera.** Close, with the leaf filling most of the frame the whole time. A slow push-in
  that eases back out. Only a little depth-of-field blur: the whole leaf stays sharp from tip
  to stem through its sway, and its outline reads crisp against the black. The leaf never turns
  edge-on to the camera.
- **The format.** 1080x1350 (4:5), 12 seconds, 60 fps, 720 frames. Sound: soft wind and leaves.
  No watermark.
- **The loop.** The video repeats on X, so it loops with no join you can see or hear.
  Everything that moves or changes (the leaf's position, turn, curl and colour, the camera, the
  lights) repeats exactly every 720 frames: a frame 721 would be identical to frame 1, so frame
  720 is one step before frame 1 and not a copy of it. No fade in or out. The sound loops too:
  cross-fade the clip's tail into its head so the 12 s track ends where it begins, with no
  click, jump or dip to silence at the repeat.
- **Starting point.** From scratch in code.
- **Render on.** the build host and the laptop together, after Zach has approved the preview.

Where the quality bar below and this plan differ, the plan wins. Two places: the leaf floats on
purpose, and Zach asked for less blur than the bar's shallow depth of field.

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 model done, now testing the lighting".
- After each build stage, render low-resolution preview stills from several angles and look at
  them before continuing. Never call a model done from the code alone.
- After your test rounds and the quick low-quality version, stop before the final render. Write
  REVIEW.md: the target picture, your last round's test images, the low-quality video, and one
  line per round on what you changed. Then end your turn. The manager answers "go" or sends
  notes; fix the notes and stop at the same point again.
- The low-quality version is preview.mp4, the whole 12 seconds with its sound. Beside it make
  preview-twice.mp4, the same video played twice in a row, and loop-check.png, frames 718, 719,
  720, 1, 2 and 3 side by side in that order, so the join can be checked. Give every file's
  path in REVIEW.md.
- For the sound, give in REVIEW.md the clip's page, its author, its licence and the credit line
  if the licence needs one, the spectrogram picture you checked, and the loudness you measured.
- Before you stop at REVIEW.md, make the final render portable: final.blend with every texture
  packed, and render_final.py, so that
  `blender -b final.blend --python render_final.py -- --start A --end B --out frames`
  renders those frames at final quality from any folder on any machine. The script sets every
  final setting itself, prints the device it renders on, stops when it finds no graphics card,
  writes frames/frame_0001.png onward and skips frames that exist. Test it from an empty
  folder. In REVIEW.md give seconds per frame for each part of the video and the last frame
  before each camera cut (say so when there are no cuts).
- The laptop renders part of the final video with the same two files: Windows, an RTX 5070,
  Blender 5.2.1. So render_final.py uses no path outside final.blend and its --out folder,
  prints one line that starts `RENDER DEVICE:` (device, backend, the card's name, the
  denoiser), and prints `RENDER FINISHED` as its last line once every frame of its range
  exists. The laptop's render runner reads both lines.
- "go" comes with a frame range: render it, then stop. On "encode", make final.mp4 and the
  contact sheet from every frame in frames/.
- Finished means final.mp4 and contact-sheet.png in your folder and "done" as the last line of
  PROGRESS.md.
- No single command or wait longer than 4 minutes. Start renders in the background with
  their output in a log file, and check the log with `sleep 240` or less between checks.
- Nobody can answer a question while you build, so don't ask one. Where the plan leaves
  something open, decide it yourself and say what you chose in REVIEW.md.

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

## Zach's rules, word for word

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
