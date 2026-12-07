# Clawd Across Dimensions

## The plan (Zach approved it)

The idea: Clawd, the little pixel mascot from the Claude Code terminal, climbs from one dimension to
the next. In each part he bumps the edge of his world, looks a new way, and pops through. It should
feel like a short film: charming, then awe-inspiring.

**1. Subject**
- Clawd, built cell for cell from his real terminal drawing (see References): a squat orange body,
  two tall black slit eyes, a stubby arm each side, four thin legs. Body colour #D97757.
- In 3D each cell becomes a small solid block with bevelled edges and a satin toy finish. He is a
  desk toy about 9 cm wide, with eyes on the front only.
- He is a character, not a logo: curious, a little nervous, delighted by each new direction. Give
  him blinks, small hops, a walk with alternating legs, squash and stretch that stays blocky.
- Around him: a film-real desk with a monitor showing a terminal, a keyboard, a mug and a lamp.

**2. Look**
- A desk at night, lit by the monitor's glow and one warm lamp, with shallow focus and a film feel.
- Clawd's orange is the only accent colour.
- From 4D on, the room opens into dark space with warm glowing light.
- Terminal text is ours: a prompt line and the dimension label ("1D", "2D" and so on) in a terminal
  font. Do not copy the Claude Code banner text or any logo. Clawd is the only borrowed design.

**3. Story, 45 s, one unbroken shot (no hard cuts), 60 fps, frames 1 to 2700**
- **0-7 s, 1D (frames 1-420):** macro on the glowing screen, close enough to see the screen's own
  pixel structure. Clawd is one row of orange cells with two eye gaps (row r1 of the grid). He
  slides left and right along his line and bumps its ends.
- **7-14 s, 2D (421-840):** the row stacks up, row by row, into the full flat sprite. He walks, hits
  the screen edge, and the camera swings to the side to show he is paper-thin.
- **14-22 s, 3D (841-1320):** he presses on the glass, pops out, thickens block by block and drops
  onto the desk with a small bounce. He notices his own shadow.
- **22-32 s, 4D (1321-1920):** he looks in a direction we cannot. The room unfolds into copies of
  itself like a tesseract, and Clawd turns inside out.
- **32-41 s, 5D to 11D (1921-2460):** an accelerating run. Timelines branch into a tree of Clawds,
  curled-up string-theory shapes bloom, a kaleidoscope of him folds faster and faster, while a
  counter ticks from 5D up to 11D.
- **41-45 s (2461-2700):** it all collapses into one orange pixel, the blinking cursor on the dark
  terminal. In the last half second the cursor widens back into Clawd's row, so frame 2700 flows
  into frame 1 and the video loops.
- Frame 1 is the thumbnail: the lit screen with Clawd's row and "1D". Never black.

**4. Physics**
- Real physics for the drop onto the desk and the blocks settling. Nothing passes through the desk
  or any other object.
- The glass ripples like water where he comes out of the monitor. That is the one planned exception.
- The higher dimensions are real maths, not hand-made morphs:
  - 4D: every block of Clawd is a 4D hyper-block (its corners are points with x, y, z and w). Rotate
    them in planes that include w and project into our space with perspective, so he really turns
    inside out. The room unfolds the way a tesseract unfolds into its net of eight cubes.
  - 5D to 11D: shadows of real higher shapes (n-cubes rotated in n dimensions and projected down,
    a cross-section of a Calabi-Yau surface from its real formula), dressed with light.

**5. Camera**
- Macro on the pixels, a side swing for 2D, low desk-level tracking in 3D, a slow orbit for 4D, a
  fast push-in for the finale.
- Clawd stays large in the frame throughout. Every move eases in and out.

**6. Format**
- 1080x1350 (4:5), 60 fps, 45 s, 2700 frames.
- Watermark `@zrymiller` in empty space near Clawd, never in a corner and never on him. It may move
  between stretches of the video and hide during frame-filling close-ups.
- Sound: yes, but the manager makes it (see "How this video is made").

**Also approved**
- Starting point: everything built from scratch in code.
- Outside material allowed: a free terminal font (JetBrains Mono and Noto Sans Mono are installed
  here), and free CC0 Poly Haven textures or skies for the desk and room. Clawd, the monitor, the
  maths shapes and all animation are made in code. List every outside file you use, with its web
  address and licence, in ASSETS.md.

## References
ref-1.png and ref-2.png are in your folder. ref-1.png is Clawd cropped from a real Claude Code
startup screenshot and enlarged. ref-2.png is the same drawing as an exact grid with measurements:
16 columns by 5 rows of cells, each cell 11 wide to 18 tall, so the whole figure is 176 to 90.
- Row r0: columns 1-14 filled (top of the body).
- Row r1: columns 0-15 filled, except columns 4 and 11, which are the black eyes. Columns 0 and 15
  are the arms.
- Rows r2 and r3: columns 1-14 filled.
- Row r4: columns 1, 3, 12 and 14 filled (the four legs).

Each round, render your subject from every reference's angle and put the two side by side (a match
pair), list the differences under each pair, and measure the main proportions in both. Where the
references disagree with each other, build one consistent subject and say in REVIEW.md which you
followed where.

## How this video is made
- **Two stops, not one.** Zach judges the pace before the look is polished.
  - **Stop 1, TIMING.md:** block out all six parts with simple materials and the real camera move,
    then render a rough version of the whole video (540x675, 30 fps, the fastest renderer that shows
    the motion honestly) to `timing/timing.mp4`. In TIMING.md list each part's start and end time
    and what happens in it. Then end your turn. The manager answers "carry on" or sends pacing notes.
  - **Stop 2, REVIEW.md:** after your test rounds, as described under Reporting.
- **The previews and the final render run on a Colab graphics card (an RTX PRO 6000), not here.**
  The manager drives Colab; you never run the `colab` command. Your job is to make the render
  portable (see Reporting) and small. Uploads are slow, so keep final.blend and its textures lean
  and give the bundle's size in REVIEW.md.
  - `render_final.py` also takes `--preview`: 720x900, every second frame (30 fps), fewer samples,
    same look.
  - Every frame must render correctly by itself and in any order, because frames render in chunks
    on another machine. Bake all physics to keyframes. Any code that moves things each frame (the
    4D maths, for example) is set up by render_final.py itself, not by a handler saved in the file.
  - Leave Cycles "persistent data" off when geometry is rebuilt each frame. It has corrupted long
    runs here.
  - The Colab machine has no OptiX denoiser files. Use OpenImageDenoise on the graphics card for
    the preview and the final, so every machine gives the same picture, and print the denoiser used.
- **Sound is the manager's job.** Zach chose generated music that adds a layer with each dimension,
  plus soft effects. You make no sound and download none. Give final.mp4 a silent AAC track, and
  write CUES.md: one line per visible action with the frame where it is first seen to happen on
  screen, measured from rendered frames, e.g. `843 Clawd's arm touches the glass`.
- **Never delete with a wildcard** (`rm folder/*`). It raises a safety question nobody is there to
  answer. Write each round into a new folder (`renders/r1`, `renders/r2`) or delete named files.

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 model done, now testing the lighting".
- After Stop 1's "carry on", do your test rounds, then stop before the final render. Write
  REVIEW.md: the target picture, your last round's test images, the match pairs, and one line per
  round on what you changed. Then end your turn. The manager renders the 720x900 preview on Colab,
  then answers "go" or sends notes; fix the notes and stop at the same point again.
- Before you stop at REVIEW.md, make the final render portable: final.blend
  with every texture packed, and render_final.py, so that
  `blender -b final.blend --python render_final.py -- --start A --end B --out frames`
  renders those frames at final quality from any folder on any machine. The script sets
  every final setting itself, prints the device it renders on, stops when it finds no
  graphics card, writes frames/frame_0001.png onward and skips frames that exist. Test it
  from an empty folder. In REVIEW.md give seconds per frame for each part of the video. There are
  no camera cuts, so say which frames are the heaviest instead.
- After "go" the manager renders all 2700 frames on Colab and puts them in frames/. If Colab is
  down, "go" comes with a frame range instead: render it here, then stop. On "encode", make
  final.mp4 and the contact sheet from every frame in frames/, with the watermark.
- Finished means final.mp4 and contact-sheet.png in your folder and "done" as the last
  line of PROGRESS.md.
- No single command or wait longer than 4 minutes. Start renders in the background with
  their output in a log file, and check the log with `sleep 240` or less between checks.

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

## Zach's rules, in his own words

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
