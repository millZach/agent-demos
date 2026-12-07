# Aventador in a black studio

You are the sole film builder, making a 25.000-second 3D Blender film for Zach. Your production folder is <PROJECT_DIR>/aventador-black-studio. The manager reviews, renders the laptop share, and handles delivery. Your own background Blender scripts, final scene, animation, source sound, frames, reviews and logs belong in this folder. Work at low priority. the build host uses Blender 5.2.1 LTS at /usr/bin/blender, ffmpeg at /usr/bin/ffmpeg, an NVIDIA RTX 4060 with 8 GB, and 15 GB system memory. Run one render at a time.

## Approved film

Use the existing 2011 Lamborghini Aventador LP 700-4. Zach chose Trial B Arancio Argos, black wheels and calipers, graphite @zrymiller plate, factory red running lights, the black and orange seats, and the slimmer perforated wheel with visible stitching. He wants a cinematic black studio. Light the orange paint with controlled long soft strips and give the tyres a convincing contact shadow and the dark floor a restrained reflection. The car stays parked, tyres grounded and stationary, in neutral at zero road speed. It is a collectible, detailed car with a driver’s-eye instrument area, two separated headrests and real leather stitching. The existing plate supplies the branding. Engine and studio ambience only. The cut, gauge, lighting, exhaust and engine timing carry the story.

0–8 seconds. Start at once on the real car filling the frame in a low front three-quarter view. Make a genuinely moving exterior orbit along the driver's side to the back, picking up the glass engine cover and rear running lights. Reveal the nose, front wheel, side intake and rear in one legible camera move. Use the portrait frame deliberately and keep the silhouette readable.
8–14 seconds. Cut into the black-and-orange cabin. Glide across the upholstery and the headrest gap, the steering wheel’s stitched and perforated leather, and the instruments. Compose close, lit footage that actually shows these details. Match the installed source camera frames as a guide to access. A cut between compatible moves can keep both cabin and gauge legible. The genuine dash should look unpowered before ignition or visibly wake when cranking.
14–17 seconds. Establish the original red starter cover in close-up, then the cluster waking as the V12 cranks, catches and briefly settles at idle. A cut can imply the off-screen driver. Do not let a cover float inexplicably or fabricate a person. Maintain the original digital cluster layout and badging.
17–25 seconds. Zach specifically requested: “focus on tach for first redline then back of car with slight fire coming out of exhaust, then pan to front of car for ending.” Show the actual seated driver’s tachometer through the first complete rise into the redline with the recorded V12's pitch and the fall between the two revs. On the second distinct rev cut to a close, recognisable rear three-quarter view where the common exhaust is visible. Show a brief, restrained, readable warm lick of flame emerging at the exhaust opening as the throttle lifts, with natural motion and falloff. From that rear shot, pan/orbit continuously around the stationary car to the nose in the same studio. A progressive pullback makes the transition from tailpipe detail to a full front hero possible. End in an intentional, steady front view, with both actual headlights visibly on and faint illumination reaching the floor. The last shot must be the front, not the exhaust. Allow the camera time to settle and hold the headlights for roughly the last second. Continue the second rev’s natural decaying tail under the move. No third rev. Let the timing of the recorded engine guide the keyframes. Suggested edit: first crest near 18.4 s, second around 20.7 s, flame on release, start wrap by ~21.2 s and settle by 24.1 s. Keep the move flowing (cinematic arc rather than whipping or a hidden cut).
25.000 seconds, 1080 × 1350, 4:5 at 30 fps, 750 progressive frames. Background Cycles, OptiX GPU rendering and denoising; H.264, yuv420p and stereo AAC. The final render is split between the build host and Zach’s Windows laptop. Keep exposure and transforms stable across motion. The thumb frame and last frame should each work as an automotive photograph. Protect detail on the real headlamp optics and beneath the dashboard as well as showing a lit source/reflection. Final frame should hold the illuminated front, without a fade to black.

## Starting point and sources

Start from input/vehicle.blend, Zach's commissioned replica, SHA-256 10c623b62ae1bd4aca65b0649a3c8c7b6618a47c8e3f6f5f0f7ea84e0fb2e8de, 384 registered parts. Work on a film copy. Build the studio, cameras, optics animation and effects around the actual asset. Published car geometry and the car project must stay safe. Supplied files are in input/ including the current look, shot proofs, real cabin camera transforms with visibility settings, original cabin source construction and stage helper scripts for reference. The source uses X rear and Y toward the car's right; front is at negative X, driver's side at negative Y. The source instrument architecture includes the pointer and multiple labels in the same object cabin_tachometer_digits_and_needle. Isolate only the actual pointer mesh island about its real centre if needed. The stationary N and 0 km/h, scale numerals, hood, dash legends and other optics should not rotate. The project headlight assets already include the guide and projector parts. Animate actual front optics and localized headlight spill, independently of the taillights or studio lights.
ref-1.png is the current model from the front, ref-2.png from the rear, ref-3.png the fitted cabin, ref-4.png the driver’s instruments. Use the source body/interior as built. Original seat and cockpit references in input/ show the sewn wheel and headrest gap. Match the actual asset's form, identity and detail in test angles. Keep preview/ref side-by-side checks separate from the movie. For the glazing and cabin, use the fitted door and windshield camera information rather than moving the seats, frame, glass or wheel to make a shot work.

Use freely licensed real recordings. The source credited to Super Cars for you at https://commons.wikimedia.org/wiki/File:Lamborghini_Aventador_-_engine_and_exhaust_sound_(YouTube_oMKxhIcSmZs).opus is described as actual Aventador starting, revving and accelerating, CC BY 3.0. Test different recorded segments for isolated crank/catch, idle and stationary rev tails with no audible speech/music or pass-by Doppler. A previous direct Wikimedia probe received 429. The manager is investigating alternate authorized sources in parallel; you can begin visual work and continue source selection. Real recorded sound may be edited and timed, including gentle perspective movement from the cabin to the exhaust, without synthesizing another motor. A recorded Aventador base model takes priority. If only a different production variant can be documented, identify it and contact the manager for a decision. Do not substitute an accelerating fly-by for the starter or silently switch to a Murciélago. In your report give original source URL, uploader/recordist, license URL, changes and time regions for each clip. Mix near -16 LUFS, true peak at most -1 dBTP, with two recognizably separate crests. Inspect the clip spectrograms and any voice/music. Source redline 8500 rpm from Car and Driver's instrumented LP700-4 specification sheet; do not confuse the 8250-rpm horsepower rating with its redline. Keep 0 km/h through both revs.

## Reporting and filenames

Record dated progress as short lines in PROGRESS.md and start with your source check. Build and inspect three preview passes at appropriate working resolution with a best-moment target before the full low-res 25-second MP4. In REVIEW.md, list the target, each round’s key pictures, full timed preview with its actual audio, the adjustments, native shot cuts, frames of ignition/both RPM crests/second lift/flame/end, the audio data, and measured final seconds per frame by shot. Include a preview of the camera pan at sufficient temporal sampling to see that it is continuous. Use portable final.blend with all assets packed and render_final.py that supports exactly: blender -b final.blend --python render_final.py -- --start A --end B --out frames, works from a clean directory on either machine with no project-relative dependencies, writes validated frame_0001.png onward and skips finished frames. Print RENDER DEVICE with the actual GPU and backend and RENDER FINISHED on success for the Windows chunk coordinator. Save ready-to-test RGB PNG(s) and frame number(s) at final quality, such as a representative dark, detailed frame, plus per-section suggested probe frames for cross-GPU matching. Work and retry missing frames safely. Avoid any command/wait longer than four minutes. Use background jobs with progress logs for longer renders.
Stop at REVIEW.md for manager inspection. When resumed with “go” render only the specified the build host frame range, then stop for the laptop frames. On “encode”, use all 750 sequential original frames to make final.mp4 and a 12-frame contact-sheet.png. Write done as last PROGRESS.md line when final. All work and footage stay private.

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
