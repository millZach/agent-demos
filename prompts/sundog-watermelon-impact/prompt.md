# Sundog · Watermelon impact

## The brief

Make a 20-second hyper-realistic 3D video in Blender, entirely from Python. This is a standalone, cinematic variation of the Model Gauntlet watermelon film.

Zach’s idea is a sniper shooting a watermelon at 500 yards. His direction for this version, word for word, is “Don’t calculate realworld ballistics then. Just make it look real”

Treat it as a fictional visual effect. The distance is purely a story cue. There are no real ballistics, firing parameters, calculations, aiming cues or demonstrations of how to operate a weapon. Use a nonfunctional, invented film prop and a purely animated flight path. Keep the shot non-instructional throughout, including in the source and notes.

SUBJECT
- A hooded, camouflaged sniper on a dusty desert range, silhouetted low against the sand. The face is hidden. Natural folds in the fabric, gloves and individual windblown fibers catch the light.
- An original, unbranded exterior prop seen in silhouette, with the range reflected in its glass. Do not show mechanisms or hand operations.
- A large striped watermelon on a weathered wooden post far down the desert range, with a dirt berm behind it and heat mirage in between.
- A spinning copper-colored projectile seen as a dramatic macro visual effect.

LOOK
Late-afternoon desert light, long shadows, dust hanging in the air, real haze over distance. Photoreal, like footage from a high-speed camera.

STORY (20 seconds)
- 0–3 s. Start with the wide desert landscape and move into an unmarked circular scope view. The distant watermelon shimmers in the mirage. Make the opening frame beautiful. The magnification is a camera effect only, without a calibrated overlay or targeting guidance.
- 3–6 s. Pull out of the glass and pan around the hooded figure. Show a quiet breath, cloth shifting in the wind and the landscape reflected in glass. At about 5.5 seconds, a flash, a sharp sound and a puff of dust sell the fictional shot.
- 6–14 s. In extreme slow motion, push into the macro view and travel alongside the spinning copper projectile. Air ripples and the desert slides underneath. Follow it to the watermelon and through it. The surface indents, bulges and splits. Show the exit on the far side.
- 14–20 s. Ease back to real time over about half a second as the watermelon bursts. Red flesh in chunks, tumbling rind shards, sheets of juice breaking into droplets and mist, seeds. The post shudders. The pieces rain down and settle on the dirt. The wet post still holds the bottom of the rind. Dust drifts. Hold.

PHYSICS AND CAMERA
- Choreograph the projectile by eye for the shot. Its path and timing are artistic keyframes. Simulate the watermelon itself, with a rind that fractures, flesh that breaks into chunks, and liquid or particles for the juice. Pieces interact with each other, the post and the ground. Avoid visible intersections.
- Dust and falling debris obey gravity and settle.
- Close and cinematic. Move from beat to beat with pans and pushes rather than hard cuts. Keep the subject large except in the distant optical view.

FORMAT
- final.mp4 at 1080x1350 (4:5), 30 fps, 20 seconds (600 frames), Cycles with denoising, on the GPU.
- Sound made in code with nothing downloaded. Desert wind, breath, a sharp crack and deep boom with a long tail, a low slow-motion whoosh, wet burst at impact, debris pattering down. Mix it to about -16 LUFS. Check it with a spectrogram and a loudness measurement.
- contact-sheet.png, one image with 12 frames from across the video.
- Budget the final render. Time frames from each part of the video first, then set the samples so that the whole final render takes under 2.5 hours on this GPU.

FINISH CRITERIA
1. Make a target picture of the impact first with your own code and aim everything at it. Work through at least three test rounds of stills from the key moments, then a quick low-quality version of the whole video to check movement and timing before the final render.
2. final.mp4 and contact-sheet.png exist in the format above, and the first frame is not black.
3. The story’s four beats are all there at their times, with slow motion from the shot until the projectile is through the watermelon.
4. No visible noise, flicker or popping, nothing floating, nothing passing through anything unintentionally.
5. NOTES.md covers the cinematic choices, how the watermelon simulation works, the render device and seconds per frame, what was hardest and known issues. Leave the reproducible Blender Python source with the finished files.

## Gauntlet rules

This is Zach's separate cinematic variant, outside the scored benchmark. Work independently and deliver exactly what you make.

- **Alone and unattended.** Build this event yourself, start to finish. Make every decision yourself and log it in NOTES.md; ask nothing. Keep going until every FINISH CRITERIA item is true. Any helper agent you start runs on your own model at your own effort.
- **NO EXTERNAL ASSETS OR IMAGE GENERATION ALLOWED.** Make every asset by hand in your own code. An entry that uses a downloaded asset or a generated image, video, model or sound doesn't count.
- **All from your own code.** Every pixel, mesh, texture and sound in the result comes from code you write in this folder. Image, video, 3D and audio generating models and services stay out of it, and so does anything downloaded: models, textures, HDRIs, images, fonts, audio. A code library the brief names (Three.js from a CDN) is fine. The web is for reading documentation and studying how real things look. Build and capture tools (npm packages, Python modules, a headless browser where the brief uses one) may be installed inside your folder.
- **Your folder only.** Only read and write inside your own project folder (running Blender, ffmpeg, node and a browser is fine). Don't open any other folder on this computer. Other models' entries sit on this machine; the logs are checked afterwards, and an entry that looked at them doesn't count.
- **Test, look, improve.** This is the most important rule. Work in rounds: render or capture your work as images, look at them, and be honest about anything that misses the brief or looks wrong. Fix it, capture again and compare with the last round. At least three rounds. Never call anything done from the code alone.
- **Zach's machine stays usable.** Blender runs only in background mode (`blender -b`) at low priority, on the graphics card: switch the GPU on in your script, print the device, and confirm it. One render at a time. No single command or wait longer than 4 minutes: start longer jobs in the background with their output in a log file, and check the log with `sleep 240` or less between checks. When you finish, stop every browser, server and process you started.
- **X-ready files.** Every MP4 is H.264, yuv420p, with an AAC audio track (a silent one when the event has no sound) and `-movflags +faststart`, at exactly the size and frame rate the brief gives. The first frame is the thumbnail, so it already looks good and is never black.
- **Reporting.** Keep PROGRESS.md in your folder. Its first line is your exact model ID and reasoning effort. Then one short plain line per milestone with the time, e.g. "14:05 engine done, now the wheels". Its last line is `done`. Your final reply is five lines or fewer: the finished files, which finish criteria you verified and how, and anything unfinished, said plainly.
