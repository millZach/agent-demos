# Model Gauntlet — Event 3: Top-Down Zombie Shooter

## The brief

Zach's prompt, word for word:

---

I want you to make a top down zombie shooter game. It is up to you what it looks like.

---

Make it an original game: no existing game's name, characters, art, music, levels or look.

## What to deliver

FINISH CRITERIA
1. index.html: the whole game in one self-contained file that opens locally in a browser with no console errors and is playable. Canvas or WebGL is your choice, and Three.js from a CDN import map is fine if you want it.
2. zombie-demo.mp4: about 30 seconds (20 to 45) of the game being played, captured from a real GPU-accelerated browser on this machine (not software rendering), 1920x1080 at 60 fps, with the game's sound and no browser UI in frame.
3. NOTES.md: what you built, the controls, what was hardest, known issues.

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
