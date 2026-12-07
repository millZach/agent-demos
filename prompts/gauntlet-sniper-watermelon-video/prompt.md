# Model Gauntlet — Event 5: Sniper & Watermelon Video

## The brief

Make a 20-second hyper-realistic 3D video in Blender, entirely from Python. Zach's idea, in his words: "hyper realistic sniper shooting a watermelon at 500 yards".

SUBJECT
- The shooter: prone on a shooting mat on a dusty desert firing line, in a ghillie suit and gloves, cheek on the stock, face hidden by the hood and the scope. Beside the mat, a spotting scope on a small tripod and a few spent brass cases.
- The rifle: a bolt-action precision rifle of your own design, with no real maker's marks. Heavy fluted barrel, muzzle brake, bipod, adjustable stock, and a big scope with turrets and coated lenses.
- The target: a large striped watermelon on a weathered wooden post, 500 yards (457 m) down a desert range, with a dirt berm behind it and heat mirage in between.
- The bullet: a copper-jacketed match bullet with rifling marks, spinning.

LOOK
Late-afternoon desert light, long shadows, dust hanging in the air, real haze over distance. Photoreal: it should pass for footage from a high-speed camera.

STORY (20 seconds)
- 0-3 s: scoping in. Open through the scope: the view tightens from the wide range down to the magnified scope picture, the watermelon small and shimmering in the mirage, and the reticle held above it for the drop. The scope-in is a camera move only: you do not need to describe or show how to actually scope in the rifle (zeroing, turret adjustments, the shooter's hands on the scope).
- 3-6 s: pan out to the shooter. The camera pulls back out of the scope picture and pans around to the shooter: gloved finger on the trigger, the back rising and falling with one slow breath, the scope's front lens reflecting the range. The shot at about 5.5 s: muzzle flash, the brake's side jets kick dust off the ground, the rifle recoils into the shoulder.
- 6-14 s: pan in and follow the bullet, in extreme slow motion. The camera pushes in on the bullet as it leaves the muzzle and travels alongside it: the spin is visible, the air ripples around it, and the range slides underneath as it arcs down toward the target. It follows the bullet into the watermelon and through it: the bullet enters, the rind bulges and splits, and the bullet comes out the far side.
- 14-20 s: back to normal speed. Once the bullet is through the watermelon, the speed eases back to real time over about half a second as the melon bursts: red flesh in chunks, rind shards tumbling, sheets of juice breaking into droplets and mist, seeds. The post shudders. The pieces rain down and settle on the dirt, the wet post still holds the bottom of the rind, dust drifts. Hold.

PHYSICS
- Work out the real ballistics for the cartridge you choose and write the numbers in NOTES.md: muzzle velocity, time of flight to 457 m, drop, and the scope's hold. The arc and the through-scope shot must match them.
- The watermelon is a real simulation: a rind that fractures, flesh that breaks into chunks, and liquid or particles for the juice. Pieces collide with each other, the post and the ground. Nothing passes through anything.
- Dust, recoil and falling debris obey gravity and settle.

CAMERA
Close and cinematic, moving from beat to beat with pans and pushes rather than cuts: the scope view, the pull-out and pan to the shooter, the push-in onto the bullet and the tracking shot alongside it through the watermelon. The subject is large in every shot except the through-scope view.

FORMAT
- final.mp4: 1080x1350 (4:5), 30 fps, 20 seconds (600 frames), Cycles with denoising, on the GPU.
- Sound, made in code with nothing downloaded: desert wind, the breath, the trigger break, the shot's crack and boom with a long tail, a low slow-motion whoosh with the bullet, a wet burst at impact, debris pattering down. Mix it to about -16 LUFS. You can't listen, so check it with a spectrogram and a loudness measurement.
- contact-sheet.png: one image with 12 frames from across the video.
- Budget the final render. Time frames from each part of the video first, then set the samples so that the whole final render takes under 2.5 hours on this GPU.

FINISH CRITERIA
1. You made a target picture of the impact first and aimed everything at it, then worked through at least three test rounds of stills from the key moments, then a quick low-quality version of the whole video to check movement and timing before the final render.
2. final.mp4 and contact-sheet.png exist in the format above, and the first frame is not black.
3. The story's four beats are all there at their times, with the slow motion running from the shot until the bullet is through the watermelon.
4. No visible noise, flicker or popping, nothing floating, nothing passing through anything.
5. NOTES.md: the ballistics numbers, how the watermelon simulation works, the render device and seconds per frame, what was hardest, known issues.

## Gauntlet rules

You are one entry in Zach's Model Gauntlet. Every AI model he tests gets these same briefs, word for word, and the results go on X exactly as they come out. Nobody reviews, corrects or polishes your work: what you deliver is what gets posted.

- **Alone and unattended.** Build this event yourself, start to finish. Make every decision yourself and log it in NOTES.md; ask nothing. Keep going until every FINISH CRITERIA item is true. Any helper agent you start runs on your own model at your own effort.
- **NO EXTERNAL ASSETS OR IMAGE GENERATION ALLOWED.** Make every asset by hand in your own code. An entry that uses a downloaded asset or a generated image, video, model or sound doesn't count.
- **All from your own code.** Every pixel, mesh, texture and sound in the result comes from code you write in this folder. Image, video, 3D and audio generating models and services stay out of it, and so does anything downloaded: models, textures, HDRIs, images, fonts, audio. A code library the brief names (Three.js from a CDN) is fine. The web is for reading documentation and studying how real things look. Build and capture tools (npm packages, Python modules, a headless browser where the brief uses one) may be installed inside your folder.
- **Your folder only.** Only read and write inside your own project folder (running Blender, ffmpeg, node and a browser is fine). Don't open any other folder on this computer. Other models' entries sit on this machine; the logs are checked afterwards, and an entry that looked at them doesn't count.
- **Test, look, improve.** This is the most important rule. Work in rounds: render or capture your work as images, look at them, and be honest about anything that misses the brief or looks wrong. Fix it, capture again and compare with the last round. At least three rounds. Never call anything done from the code alone.
- **Zach's machine stays usable.** Blender runs only in background mode (`blender -b`) at low priority, on the graphics card: switch the GPU on in your script, print the device, and confirm it. One render at a time. No single command or wait longer than 4 minutes: start longer jobs in the background with their output in a log file, and check the log with `sleep 240` or less between checks. When you finish, stop every browser, server and process you started.
- **X-ready files.** Every MP4 is H.264, yuv420p, with an AAC audio track (a silent one when the event has no sound) and `-movflags +faststart`, at exactly the size and frame rate the brief gives. The first frame is the thumbnail, so it already looks good and is never black.
- **Reporting.** Keep PROGRESS.md in your folder. Its first line is your exact model ID and reasoning effort. Then one short plain line per milestone with the time, e.g. "14:05 engine done, now the wheels". Its last line is `done`. Your final reply is five lines or fewer: the finished files, which finish criteria you verified and how, and anything unfinished, said plainly.
