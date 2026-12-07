# Desktop Breach

## The plan (Zach approved it)

Builder: you. Folder: <PROJECT_DIR>/desktop-breach. Starting point: built from scratch in code; free CC0
textures and a sky from Poly Haven are allowed. The wallpaper (green hills under a blue sky with soft
clouds), the Windows flag logo and every UI element are recreated in code to match the real 2000s
Windows look closely; download no Microsoft files. Names and wording are the real ones (My Documents,
My Computer, Recycle Bin, Start, and the real ":(" blue-screen text). Final render: <build-host> and Zach's
laptop together (the manager splits the frames; see Reporting).

### Subject
A 2000s Windows desktop blown up to room size and played as a first-person shooter. It holds:
- **Folder crates:** thick yellow folders with bevelled edges and printed names ("My Documents", "New Folder (3)", "homework"). They're used as cover.
- **Popup ad enemies:** thin acrylic window panels with the real 2000s window style: a glossy blue title bar, a red X, grey buttons, and printed ad text ("CONGRATULATIONS! You are the 1,000,000th visitor!", "Download more RAM?", "Your computer is at risk!").
- **The Recycle Bin boss:** the see-through mesh bin with a lid, three times the camera's height.
- **The blue screen wall:** the real modern ":(" blue screen. It reads ":( Your PC ran into a problem and needs to restart. We're just collecting some error info, and then we'll restart for you.", then "% complete", a QR code and a stop code.
- **The gun:** the white arrow cursor turned into a gun. A white arrow-shaped barrel with a black outline sits on a glossy grey body, in the lower right like a shooter's view of a gun.

### Look
- **As real as possible:** the real names, the blue taskbar with the green Start button and the Windows flag logo, the green-hills-and-blue-sky wallpaper, and the real blue-screen wording.
- **In 3D:** the wallpaper becomes a glossy floor, with a faint pixel grid up close. A soft daylight sky continues the wallpaper overhead. The panels look like real glossy plastic and glass, and the light is bright and soft.
- **Accent:** blue, which pays off at the blue screen.

### Story, second by second (20 s at 60 fps = 1200 frames)
- **0–2.5 s, the desktop.** We see it straight on, flat and filling the frame like a real screen. Frame 1 is the thumbnail: icons, the taskbar, three popup ads already open, and the arrow cursor mid-screen. At 1.0 s, one more popup bursts open.
- **2.5–4.5 s, the drop.** The camera tips forward and falls into the screen:
  - The wallpaper becomes the floor.
  - The folders swing up into crates.
  - The bin rises at the far end.
  - The popups peel off and hover.
  - The cursor swings down to the lower right and turns into the gun.
- **4.5–10 s, the popup wave.**
  - Popups fly at the camera and shoot little error-icon bolts.
  - The camera slides behind a folder crate, and papers burst out where the crate is hit.
  - Each popup that's shot cracks and breaks into its parts (title bar, buttons, panel), which fall and pile up.
  - Something new happens every 1 to 2 seconds.
- **10–15.5 s, the bin fight (the payoff).**
  - The bin flips its lid and throws crumpled paper balls and deleted-file icons in arcs. They bounce and roll.
  - The camera dodges between crates and fires. Each hit dents the bin and throws sparks.
  - At about 15 s it topples and spills everything across the floor.
- **15.5–20 s, the breach.**
  - Behind where the bin stood is the blue screen wall.
  - The music cuts dead at about 16.3 s.
  - Shot one makes a crack star, shot two spreads the cracks, and at about 17.6 s the wall shatters like glass.
  - Real shards fall and pile up.
  - The camera pushes through the hole into bright light that settles on a clean green-hills desktop, held to 20 s.

### Physics
Everything that falls, bounces, shatters or spills uses real rigid-body physics: popup pieces, papers, paper balls, the bin toppling and its contents, and the glass shards. Everything lands and settles on the floor or on crates, and nothing passes through anything.

### Camera
- First person, with the eye just above the crate tops so ducking behind cover reads clearly.
- Smooth eased moves: slides, ducks and a push-in. There's no constant shaky-cam, only a small kick on each shot and a short shake when the bin lands.
- The enemies and the bin stay large in the frame, with no far shots.

### Format
- 1080x1350 (4:5) for X, 20 s, rendered with Cycles on <build-host>'s RTX 4060 with the denoiser.
- **60 fps:** fast first-person moves judder at 30. The scene is mostly flat panels, so frames should render fast (target under about 8 s a frame, about 3 hours for 1200 frames). If test frames come in much slower, say so in REVIEW.md with the timings; never drop to 30 fps without Zach's yes.
- **Sound:**
  - Real recordings, one per visible action, each starting on the frame the action is first seen: shots, popups opening, cracks, glass shatter, paper, and metal hits on the bin.
  - A quiet driving music bed (a real track from Pixabay Music) that cuts dead before the blue-screen shots.
  - Mixed to about -16 LUFS.
- **Watermark:** none.


### Sound details (Zach's standing preferences)
- Real recordings only (Pixabay sound effects and Pixabay Music, Pixabay Content License). Download
  without an account and with a generic browser user agent. Keep a
  sound/SOURCES.md with each clip's page and licence. No clips labelled AI-generated.
- One sound per VISIBLE action, its attack on the frame the action is first seen on screen (measure
  it from the rendered motion, not the keyframe start; eased moves lag about 0.1 s). Don't layer every
  tiny event ("too busy"), and leave no long dead gaps except the deliberate beat after the music cut.
- The music bed sits quietly under 0 to about 16.3 s and cuts dead before the first blue-screen shot.
  The glass shatter is the loudest moment.
- Mix to about -16 LUFS integrated, true peak below -1 dB.

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 model done, now testing the lighting".
- First stop, style frames: once the desktop, one folder crate, one popup, the bin, the gun and the
  blue-screen wall are built, render at 1080x1350: style-desktop.png (frame 1, the flat desktop),
  style-room.png (first person inside the room with crates, popups, the bin and the gun) and
  style-bsod.png (the blue-screen wall with the gun). Write REVIEW.md listing them and end your turn.
  The manager answers "go" or sends notes.
- Second stop: after your test rounds and the quick low-quality version, stop before the
  final render. Write REVIEW.md: the target picture, your last round's test images, the
  low-quality video, and one line per round on what you changed. Then end your turn. The
  manager answers "go" or sends notes; fix the notes and stop at the same point again.
- Before you stop at REVIEW.md, make the final render portable: final.blend
  with every texture packed, and render_final.py, so that
  `blender -b final.blend --python render_final.py -- --start A --end B --out frames`
  renders those frames at final quality from any folder on any machine. The script sets
  every final setting itself, prints the device it renders on, stops when it finds no
  graphics card, writes frames/frame_0001.png onward and skips frames that exist. Test it
  from an empty folder. Bake every physics simulation into the .blend so both machines get
  identical frames. In REVIEW.md give seconds per frame for each part of the video and
  the last frame before each camera cut.
- "go" comes with a frame range: render it, then stop. On "encode", make
  final.mp4 and the contact sheet from every frame in frames/.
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
