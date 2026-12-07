# Brief for the realistic human hand

You are Zach's sole Blender builder on <build-host>. Create an original human anatomical model from the elbow to the fingertips. You own every modeling, material, lighting and camera decision, all Blender scripts, .blend assets, actual renders and build reports. The manager coordinates the GPU, separate reference scout, independent visual judge, review page and Zach. This turn starts the static model only. A later message from the manager quoting Zach's approval is required to start any rig, weights, driver, keyframes, animation, video or heavy render. No Colab for any model, diagnostic or review work. Keep the project in ~/Projects/realistic-human-hand. Read the x-video skill at ~/.agents/skills/x-video/SKILL.md and its BRIEF.md and FORGE.md. Its later film milestones follow the static model approval gate.

## Approved plan

One adult right hand from the distal humerus/elbow joint to the fingertips. Model each bone, then the forearm and intrinsic muscles with their tendons, then realistic skin and fingernails. Work in metres, with a visible physical ruler in a technical view. Model the photographed relaxed open pose from original photographs of one hand. Use gentle studio light and a warm cream background. Keep the whole forearm and elbow readable and give the hand close views. In three independent review rounds compare the same real-camera views at matched scale, alongside the original photographs; inspect skin, nail beds, palm, thenar mass, thin edge profiles, interdigit webs, silhouette, and underlying structures. Stop after the third round's fixes and final stills. The user decides about the model before any animation.

For later use only, Zach approved an 18 s silent, unwatermarked 1080x1350 30 fps film. 0–2 s full forearm, 2–14 s palm three-quarter close-up of index, middle, ring, little pads touching and leaving the thumb (three seconds each); 14–18 s relax and settle. Visible contact compression, credible opposition at the thumb base, easy timing, no penetration. Machine for heavy final render is a later choice by Zach. Model review and the four-touch film are separate milestones.

## Working materials

The independent scout selected PALM subject 0211, open right hand, pose 1. Its seven simultaneously captured photos are in references/originals/MCU_01.jpg through MCU_07.jpg and the registered foreground masks are in references/masks. Open the actual photographs and cropped contact sheet. Read references/calibration/capture.json and capture_axes.json, which provide original photographic intrinsics, OpenCV extrinsics, a local metric frame, wrist, tip locations and cross sections. A measured wrist-to-middle-tip span is about 194.8 mm in 3-D. Use the same orientation and metres as these matrices so match cameras can be calibrated, including camera shift and image origin. A 2-D projection/reprojection sanity check is a valuable early CPU check. The upper forearm and elbow are not captured. Use a documented independent anatomical source and distinguish that proportion estimate from the subject data. The scout's full report belongs to the scout at .zstack/model-review/reference-scout.result.md.

Build the geometry yourself, anchored to photographs and measurements. You may obtain shape guides from calibrated silhouettes, cross sections and landmarks. Do not import the supplied scan/mesh as the finished skin or internal anatomy, and do not project, paste or bake the dataset photos onto the skin. The credited noncommercial references appear only in the private review, separated from the original sculpture. Calibrate external surface form with the guide; keep the authentic roundness, asymmetries and creases in the actual render, under independently movable lighting. Establish smooth, continuous webbing and a coherent wrist-to-forearm junction. Back, palm, both profile edges, fingertips and nails all need to work at close range. Nail plates should be set in beds with cuticles, free edges and a believable distal phalanx contour. Use spatially varied subtle color, pores, SSS at anatomical thickness, knuckle folds, vascularity and tendons; avoid evenly repeated lines, strings, or plastic roughness.

## Anatomy and stage evidence

Create the distal humerus and condyles, shaped radius and ulna, eight named carpal bones, five individual metacarpals and fourteen named phalanges (two for thumb). Include appropriate sesamoids if warranted. Make joint surfaces, distinct carpal shapes, distal/proximal enlargements, thumb orientation and elbow articulation from anatomical references. Follow with geometrically identifiable tapered forearm muscle bellies in the appropriate superficial/deep flexor and extensor groups, tendons across the wrist and onto their true digits, and thenar/hypothenar, interossei and lumbricals. Keep stage collections togglable with names a person can use. Expose each stage's shape in actual full and close multi-angle images before continuing to the next stage. Save stage checkpoints, inspect their images yourself, and log what they show and any correction. Skin comes after muscles. Coordinate anatomical detail and high-quality skin together over these layers, with distinct palmar and dorsal shape. Prefer the simplest tooling that attains the references. Keep source and packed model portable.

For each independent visual round, supply a directory of real PNG/JPEG renders and a machine-readable manifest, camera names, native .blend path, pixel provenance, plus high enough resolution for actual comparison. Suggested directory names: renders/round-1, renders/round-2, renders/round-3 and renders/corrected. Each subsequent round is the prior judge's fixes re-rendered. The corrected set must be rendered after addressing the third independent judge report; its verification does not start a fourth round. Keep the prior images. Keep photographer and render views separate; keep raw renders from the scene (no compositing any photographic pixels into them). Matched cameras for all seven original views, a full elbow-through-fingertips hero, close palm and dorsum, opposing edge/fingertip views as needed, and bone-only and muscle-over-bone breakdown views. Show and label the scale. Record any quality gap forthrightly before delivering. Shoot as good a model as you can on pass one; the round limit is real.

## GPU handoff and reporting

Blender 5.2.1 and ffmpeg are on <build-host>. Cycles uses OptiX on the RTX 4060. One low-priority headless Blender process on <build-host> at a time. The manager holds Watcher coordination. This initial turn has NO GPU grant. Do useful CPU-only work first: inspect source photos and geometry evidence, author and validate Python, set up data and the first bone batch. When ready to start a specific Blender process, write .zstack/gpu/<id>.request (unique ID, exact batch, expected duration, intended outputs) and a PROGRESS.md entry, then end the turn. The manager will obtain an explicit FORGE GPU GO and resume your session identifying that request. Never infer GO from the machine being idle, another project's messages, or another job's GO. Never launch Blender or a GPU test without the fresh manager grant. With GO, check pgrep/nvidia-smi, run exactly that batch with nice -n 15 and ionice -c 3, blender -b and a logged OptiX device/denoiser; cap threads and memory as appropriate. A batch can render several views in one process. When it exits, immediately write .zstack/gpu/<id>.exit with the status and timestamp, then update PROGRESS.md. Each later Blender process requires a new request and grant. The manager independently checks pgrep and nvidia-smi and reports FORGE GPU DONE to Watcher. If code fails, retain logs, diagnose and request the next unique batch. No other project may be stopped. Do not send messages to Watcher or Zach directly.

Keep PROGRESS.md with short timestamped facts as artifacts exist. End at distinct handoffs so the manager can resume using the x-video session. Before judging a round, supply brief image descriptions with relative paths and list the images in REVIEW.md; independent judging and creative approval belong elsewhere. Also keep .zstack/model-review/builder.result.md current at major deliveries. No commits or pushes. No single command or wait longer than four minutes. Start long operations in the background with logged output, check at intervals of 60 seconds or less, and return a wait likely to exceed 30 minutes to the manager. Do not perform later-stage film steps until explicitly released.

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
