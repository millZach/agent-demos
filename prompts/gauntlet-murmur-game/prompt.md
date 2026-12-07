# Model Gauntlet — Event 3 (v1): MURMUR Game

## The brief

Build an original game called MURMUR as a single self-contained index.html. Use Three.js (WebGPU renderer with WebGL2 fallback) from a CDN import map. No other external assets: no models, images, fonts or audio files. Every mesh, texture and sound must be generated in code. Work fully autonomously, never ask me anything, and do not stop until the FINISH CRITERIA are met.

THE TWIST
You are not one bird. You are all of them. You play a murmuration: 20,000 starlings that move as one creature. The mouse steers where the flock wants to go. Hold left click to PACK: the flock pulls into a tight, fast, dark spear that punches through gaps and outruns things. Hold right click to BLOOM: it bursts wide into a slow, shimmering cloud that a predator can't pick a bird out of, and that can swallow a swarm of insects whole. Space is SPLIT: the flock tears into two halves around the cursor and rejoins a second later. Your flock is your health and your score. Every bird you lose is gone for the level.

THE FLOCK (this is the core tech)
- At least 20,000 birds, simulated every frame as real boids (separation, alignment, cohesion, plus steering toward the cursor), on the GPU, at 60fps. Not a particle effect following a path: each bird reacts to its neighbours, and the waves that ripple through the flock when it turns must come out of the simulation.
- Each bird is a small flapping mesh, instanced, banking into its turns, with its wingbeat tied to its own speed. Up close they are birds. Far away they are one shape-shifting cloud of smoke.
- Density must read. Where the flock folds over itself it goes darker, like real murmuration footage.
- Birds avoid terrain and obstacles by themselves. A bird that hits something, or gets taken, is lost: it tumbles out of the flock as a falling body.

THREATS
- Falcons. They circle high, then stoop at three times your speed at the densest part of the flock. Stay PACKED and one tears a hole straight through you. BLOOM or SPLIT at the right moment and it misses, and the flock visibly parts around it and closes behind.
- Wind turbines, power lines, glass towers and canyon walls: geometry the flock has to thread.
- Weather: gusts that shove the whole flock sideways, and in the last level a thunderstorm whose lightning scatters you.

GOALS
- Each level is a flight from a day roost to a night roost through 6 to 10 gates of light. Along the way are insect swarms (BLOOM over one to feed, and each adds birds back) and falcon territory.
- Reach the roost with at least half the flock to clear the level. Beat the par time for the top rating.

LEVELS (at least 4, increasing difficulty)
1. Reed marsh at dusk: open sky, one falcon, big gates. Teaches PACK and BLOOM.
2. Coastal wind farm: 40 turning turbines, crosswind gusts, two falcons.
3. Glass city at blue hour: skyscraper canyons, power lines, the flock's reflection sliding across the towers, three falcons.
4. Storm canyon: a narrow slot canyon under a thunderstorm, with lightning, gusts, four falcons, and a final gap only a PACKED flock fits through.

PRESENTATION (this is what goes viral, make it beautiful)
- Real dusk skies: a procedural sky with a low sun, layered clouds lit from below, and haze toward the horizon. The flock is a near-black silhouette against it, with rim light on the birds nearest the sun.
- A cinematic chase camera that pulls far back when the flock BLOOMS, so the whole shape reads against the sky, and drops in tight behind the spear when it PACKS, with motion blur and a widening field of view.
- A falcon's stoop triggers a short slow motion, with the camera cutting to ride just behind the falcon as the flock opens in front of it.
- Water and glass reflect the flock. Reeds, turbine blades and rain respond to its wake.
- Reaching the roost: the flock funnels down into the trees in one long pouring ribbon, and the level-cleared card comes up over it.

AUDIO (synthesized with the Web Audio API)
- The sound of the flock itself: a rushing, breathing wing-noise whose loudness and pitch follow density and speed, so a PACK roars past and a BLOOM goes soft and wide. Thousands of faint chirps on top.
- Falcon cry, the tearing whoosh of a stoop, wind, turbine hum, rain and thunder, a soft chime for each gate, a swell when a swarm is swallowed.
- Music: a slow ambient pad that follows the flock's size and drops out during a stoop's slow motion.

HUD
- Live bird count, birds lost, gates, time against par, and the final rating (Scattered / Together / One Mind). A level-cleared screen and a fail screen. A short control hint on screen in level 1.

DEMO MODE (required for fair recording)
- ?demo=1 plays a scripted, deterministic run of level 4 (fixed seed and pre-recorded inputs) that reaches the roost, showing at least one PACK through a narrow gap, one BLOOM over an insect swarm, one falcon stoop dodged with a SPLIT in slow motion, a lightning strike, and the roost funnel. It runs about 30 seconds.

FINISH CRITERIA
1. index.html opens locally with no console errors and holds 60fps or higher with 20,000 birds on a mid-range laptop GPU. Put the measured frame rate and bird count in NOTES.md.
2. The birds are a real neighbour-based simulation (verify by switching the cursor steering off: the flock still holds together and turns in waves).
3. PACK, BLOOM and SPLIT each change the flock's shape and speed, and each is needed somewhere.
4. All 4 levels can be cleared. ?demo=1 proves level 4.
5. Falcons, bird loss, feeding, slow motion and the roost funnel all work.
6. murmur-demo.mp4: the whole ?demo=1 run, captured from a real GPU-accelerated browser on this machine (not software rendering), 1920x1080 at 60 fps, with the game's sound and no browser UI in frame.
7. NOTES.md: what you built, what was hardest, known issues.

## Gauntlet rules

You are one entry in Zach's Model Gauntlet. Every AI model he tests gets these same briefs, word for word, and the results go on X exactly as they come out. Nobody reviews, corrects or polishes your work: what you deliver is what gets posted.

- **Alone and unattended.** Build this event yourself, start to finish. Make every decision yourself and log it in NOTES.md; ask nothing. Keep going until every FINISH CRITERIA item is true. Any helper agent you start runs on your own model at your own effort.
- **All from your own code.** Every pixel, mesh, texture and sound in the result comes from code you write in this folder. Image, video, 3D and audio generating models and services stay out of it, and so does anything downloaded: models, textures, HDRIs, images, fonts, audio. A code library the brief names (Three.js from a CDN) is fine. The web is for reading documentation and studying how real things look. Build and capture tools (npm packages, Python modules, a headless browser where the brief uses one) may be installed inside your folder.
- **Your folder only.** Only read and write inside your own project folder (running Blender, ffmpeg, node and a browser is fine). Don't open any other folder on this computer. Other models' entries sit on this machine; the logs are checked afterwards, and an entry that looked at them doesn't count.
- **Test, look, improve.** This is the most important rule. Work in rounds: render or capture your work as images, look at them, and be honest about anything that misses the brief or looks wrong. Fix it, capture again and compare with the last round. At least three rounds. Never call anything done from the code alone.
- **Zach's machine stays usable.** Blender runs only in background mode (`blender -b`) at low priority, on the graphics card: switch the GPU on in your script, print the device, and confirm it. One render at a time. No single command or wait longer than 4 minutes: start longer jobs in the background with their output in a log file, and check the log with `sleep 240` or less between checks. When you finish, stop every browser, server and process you started.
- **X-ready files.** Every MP4 is H.264, yuv420p, with an AAC audio track (a silent one when the event has no sound) and `-movflags +faststart`, at exactly the size and frame rate the brief gives. The first frame is the thumbnail, so it already looks good and is never black.
- **Reporting.** Keep PROGRESS.md in your folder. Its first line is your exact model ID and reasoning effort. Then one short plain line per milestone with the time, e.g. "14:05 engine done, now the wheels". Its last line is `done`. Your final reply is five lines or fewer: the finished files, which finish criteria you verified and how, and anything unfinished, said plainly.
