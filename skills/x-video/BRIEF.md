# Builder brief

Every builder gets one brief file, `brief.md` in its project folder, written in this order:

1. **The header** you fill in for this video (template below).
2. **The quality bar**, copied as it stands.
3. **Zach's rules**, copied word for word from the block below, with the one comparison change.

In a comparison, every entry gets the same brief, character for character, apart from its project folder path.

## 1. Header template

```markdown
# Brief: <video name>

You are building a 3D video in Blender for Zach's X account, by yourself, from start to finish.
<Team only: "You lead a team of <N> agents on your own model; split the work between them.">

Your project folder: ~/x-video/<folder>/ on the remote build host. Everything for this video
lives in it: scripts, .blend files, renders, frames, sound, logs.

This machine: Linux, Blender 5.2 at /usr/bin/blender, ffmpeg at /usr/bin/ffmpeg, an NVIDIA
RTX 4060 (8 GB) that Cycles reaches through OptiX, 15 GB of memory shared with other work,
so run one render at a time.

## The plan (Zach approved it)
<the six parts from Step 4 and any added lines (look, scenes, length from sound), exactly as approved>

<Reference pictures only>
## References
ref-1.png onward are in your folder: <what each one shows>. Each round, render your subject
from every reference's angle and put the two side by side (a match pair), list the differences
under each pair, and measure the main proportions in both. Where the references disagree
with each other, build one consistent subject and say in REVIEW.md which you followed where.

<Ready-made model or shape guide only>
## Starting point
<Ready-made model: "Start from <file> in your folder (licence: <licence>). Restyle it in code
to the plan, and build everything else in code.">
<Shape guide: "<file> in your folder is a rough 3D shape made from the references. Take
proportions and cross sections from it, and build clean surfaces of your own over it.">

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 model done, now testing the lighting".
- <Normal video> After your test rounds and the quick low-quality version, stop before the
  final render. Write REVIEW.md: the target picture, your last round's test images, the
  low-quality video, and one line per round on what you changed. Then end your turn. The
  manager answers "go" or sends notes; fix the notes and stop at the same point again.
- <Normal video> Before you stop at REVIEW.md, make the final render portable: final.blend
  with every texture packed, and render_final.py, so that
  `blender -b final.blend --python render_final.py -- --start A --end B --out frames`
  renders those frames at final quality from any folder on any machine. The script sets
  every final setting itself, prints the device it renders on, stops when it finds no
  graphics card, writes frames/frame_0001.png onward and skips frames that exist. Test it
  from an empty folder. In REVIEW.md give seconds per frame for each part of the video and
  the last frame before each camera cut.
- <Normal video> "go" comes with a frame range: render it, then stop. On "encode", make
  final.mp4 and the contact sheet from every frame in frames/.
- <Comparison> Run straight through to the finished video. Nobody reviews your work.
- Finished means final.mp4 and contact-sheet.png in your folder and "done" as the last
  line of PROGRESS.md.
- No single command or wait longer than 4 minutes. Start renders in the background with
  their output in a log file, and check the log with `sleep 240` or less between checks.
```

Comparison entries add these lines to the header (identical in both briefs):

```markdown
- This is a comparison: your video becomes one half of a 4:5 video, stacked above or below
  another entry. Render 1080x676 (16:10; H.264 needs an even height). Step 7's 4:5 is the
  stacked video, which the manager makes, and the manager adds the watermark there.
- Build everything from scratch in code. No downloaded models or textures. Only read and write inside your own project folder (running Blender and ffmpeg is fine). Don't open any other folder on this computer.
```

The second line is Zach's Step 8 rule, word for word.

## 2. Quality bar

```markdown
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
```

## 3. Zach's rules, word for word

Copy everything between the lines, exactly. In a comparison, delete exactly this text from the Step 2 paragraph and nothing else: `You can also use free CC0 textures and models from Poly Haven, e.g. bark, wood or a sky, unless I say not to. Never in comparisons (see Step 8).`

---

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

---
