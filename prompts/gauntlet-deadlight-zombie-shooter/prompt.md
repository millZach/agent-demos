# Model Gauntlet — Event 3 (v3): DEADLIGHT Zombie Shooter

## The brief

Build an original top-down zombie shooter called DEADLIGHT as a single self-contained index.html. Use Three.js (WebGPU renderer with WebGL2 fallback) from a CDN import map. Work fully autonomously, never ask me anything, and do not stop until the FINISH CRITERIA are met.

NO EXTERNAL ASSETS OR IMAGE GENERATION ALLOWED. No models, images, textures, fonts, audio files or motion capture, nothing downloaded, and no image, 3D, voice or audio generating tools or services. Every survivor, zombie, prop, building, texture, animation and sound is made by hand in your own code.

THE PREMISE
One night in a small town overrun by the dead. You hold out from dusk to dawn: waves of zombies come down the streets and out of the buildings, and you survive with a flashlight, a few guns, whatever you scavenge and whatever you can barricade. The world stays damaged: blood, bodies, shell casings, scorch marks, broken glass and smashed barricades remain for the rest of the match.

TOP DOWN
Full 3D characters in full 3D levels, seen from above: a steep, slightly tilted camera that follows the player, zooms out when the horde is large and pushes in during close fights, and swings in for cinematic moments (a boss intro, a last-kill slow motion, the dawn). The player moves in any direction and aims freely, twin-stick style.

THE PLAYER
Move, sprint (stamina), dodge roll, melee shove, reload, switch weapons, throw. The flashlight is a real cone of light that you aim: the dark outside it hides zombies until they are close, and light draws them.

THE ARSENAL (5 weapons, each with its own feel, sound, spread, recoil, ammo and reload)
1. Pistol: accurate, never runs out of reserve ammo, weak.
2. Shotgun: a wide cone, knocks zombies back, can dismember at close range, slow pump reload.
3. SMG: fast and spraying, climbing recoil, eats ammo.
4. Hunting rifle: slow, pierces a line of zombies, one shot to the head.
5. Molotov: thrown, bursts into spreading fire that burns zombies, lights the street and fades.
Pickups drop from the dead and from crates: ammo, medkits, a weapon upgrade.

THE DEAD (5 types plus a boss, each with its own silhouette, speed and behavior)
1. Shambler: slow, common, comes in packs.
2. Runner: fast and fragile, sprints once it sees you.
3. Brute: huge and armored, charges, smashes barricades and cars, shrugs off pistol fire.
4. Spitter: stays back and lobs acid that leaves a damaging pool.
5. Bloater: swollen, bursts into a cloud and a splash of acid when killed, and chain-bursts other bloaters.
6. The boss, arriving on the last wave: your own design, with a clear pattern a player can learn.
Every zombie is built from Three.js geometry in your code, with a skeleton you rig and animations you drive in code: shamble, run, lunge and attack, hit reactions, stagger, crawl (when legs are shot off), climb a barricade, death and a ragdoll-like fall.

THE FIGHT (this is the core tech)
- A fixed 60 Hz simulation, separate from rendering, and deterministic: the same seed and the same inputs always give the same night.
- Zombie AI that navigates around buildings, cars and walls (a flow field or navmesh), keeps its distance from other zombies instead of stacking, is drawn by sight, sound and light, loses you and searches, and swarms through gaps. A horde of at least 150 zombies on screen at 60 fps.
- Bullets, pellets and fire are real simulated objects with hit detection against body parts: a headshot kills, a leg shot makes a crawler, an arm shot disarms the lunge.
- Dismemberment: heads, arms and legs come off and stay as separate bodies.
- Barricades: board up doors and windows (hold a key near them), zombies tear them down plank by plank.
- Waves: 10 waves from dusk to dawn, a short calm between waves to loot, reload and board up, a score with a kill-streak multiplier, and a stats screen at the end.

MODES
- Survival: pick a map, a difficulty (three levels) and play the 10 waves to dawn.
- Endless: the waves never stop and the dead get harder.
- Co-op: two players on one keyboard and mouse plus a gamepad, or two gamepads (Gamepad API).
- Sandbox: spawn any zombie, give yourself any weapon, toggle god mode, a hitbox and pathing display, and a slow-motion control.

MAPS (at least 2)
1. Main Street at night: rain, a gas station, wrecked and burning cars, shop fronts with lit windows, flickering street lamps, an alley, a bus, and a church with a bell. Wet asphalt that reflects the lights.
2. The County Hospital: tight indoor corridors, wards, a reception hall and a car park, with failing fluorescent tubes, red emergency lights and almost no light except your own.

PRESENTATION (this is what goes viral, make it beautiful)
- Real-time lighting and shadows: the flashlight cone, muzzle flashes that light the street, fire, street lamps, windows, car headlights, a lightning flash. Fog, rain, drifting embers, smoke and breath.
- Materials that look real from above: wet asphalt and puddles, brick, corrugated metal, tile, car paint, grass and rubble, built from textures you generate in code.
- Gore and damage that stays: blood splatters and drag marks decal the ground, bodies pile up (capped sensibly), shell casings pile up, scorch marks and bullet holes stay on the walls, glass breaks, cars crumple.
- Hit stop and a little camera shake on shotgun blasts and brute hits, screen-edge damage and low-health effects, a slow-motion finishing hit on the last zombie of a wave and on the boss, a dawn sequence at the end (sun over the rooftops, the horde burning away).
- Post-processing written by you: bloom, vignette, film grain, a light chromatic aberration.
- A title screen, a map select with loadout, wave intro cards, a pause menu, a game-over screen and a dawn victory screen.

AUDIO (synthesized with the Web Audio API)
- A distinct gunshot, reload and empty click for every weapon, shell casings on the ground, fire, rain, thunder, footsteps on different surfaces, doors and planks, glass, acid.
- Zombie groans, snarls and screams made by synthesis, different for each type, positioned in the stereo field and quieter in the distance.
- A heartbeat at low health, a muffled low-pass when hit hard, wave start and wave clear stings, a bell at dawn.
- Music for each map that builds with the number of zombies on screen.

HUD
- Health, stamina, the current weapon with magazine and reserve ammo, the wave and the dawn countdown, zombies left, score and streak, a small radar of nearby threats, interaction prompts, and a short control hint on the title screen.

DEMO MODE (required for fair recording)
- ?demo=1 plays a scripted, deterministic run on Main Street (fixed seed and pre-recorded inputs, no real player needed) that shows the opening card, the flashlight sweeping the street, pistol shots at a shambler pack, a switch to the shotgun with a dismemberment, a runner rush, a molotov on a pack, a brute smashing a car and going down, a spitter and its acid, a bloater chain burst, a barricade being torn down, and the last kill of the wave in slow motion with the camera swinging in. It runs about 30 seconds.

FINISH CRITERIA
1. index.html opens locally with no console errors and holds 60fps at 1920x1080 with 150 zombies on screen. Measure it in a real GPU-accelerated browser on the G4 and put the frame rate and the GPU's name in NOTES.md. Keep the game light enough that a mid-range laptop GPU could hold it too.
2. All five weapons and all five zombie types plus the boss work, each distinct to play against and with.
3. The simulation is deterministic: the same seed and inputs give the same result. Show how you verified it (for example, a state hash after a scripted run, compared across two runs).
4. Survival, Endless, Co-op (keyboard and gamepad) and Sandbox all work, on both maps and at all three difficulties.
5. Gore, bodies, casings, scorch marks and barricade damage show and persist through the match.
6. zombie-demo.mp4: the whole ?demo=1 run, captured from a real GPU-accelerated browser on the Colab G4 (not software rendering; show the WebGL renderer string in NOTES.md), 1920x1080 at 60 fps, with the game's sound and no browser UI in frame.
7. NOTES.md: what you built, what was hardest, known issues.

## Gauntlet rules

You are one entry in Zach's Model Gauntlet. Every AI model he tests gets these same briefs, word for word, and the results go on X exactly as they come out. Nobody reviews, corrects or polishes your work: what you deliver is what gets posted.

- **Alone and unattended.** Build this event yourself, start to finish. Make every decision yourself and log it in NOTES.md; ask nothing. Keep going until every FINISH CRITERIA item is true. Any helper agent you start runs on your own model at your own effort.
- **NO EXTERNAL ASSETS OR IMAGE GENERATION ALLOWED.** Make every asset by hand in your own code. An entry that uses a downloaded asset or a generated image, video, model or sound doesn't count.
- **All from your own code.** Every pixel, mesh, texture and sound in the result comes from code you write in this folder. Image, video, 3D and audio generating models and services stay out of it, and so does anything downloaded: models, textures, HDRIs, images, fonts, audio. A code library the brief names (Three.js from a CDN) is fine. The web is for reading documentation and studying how real things look. Build and capture tools (npm packages, Python modules, a headless browser where the brief uses one) may be installed inside your folder.
- **Your folder only.** Only read and write inside your own project folder (running Blender, ffmpeg, node and a browser is fine). Don't open any other folder on this computer. Other models' entries sit on this machine; the logs are checked afterwards, and an entry that looked at them doesn't count.
- **Test, look, improve.** This is the most important rule. Work in rounds: render or capture your work as images, look at them, and be honest about anything that misses the brief or looks wrong. Fix it, capture again and compare with the last round. At least three rounds. Never call anything done from the code alone.
- **Heavy GPU work runs on the Colab G4, through `gpu.py`.** This machine is shared and stays usable. Your folder holds `gpu.py` (read `python3 gpu.py help`). It runs your command on a rented Colab G4 (RTX PRO 6000, 96 GB) that has Blender 5.2.1, ffmpeg, node, a GPU Chrome with Xvfb and PulseAudio, and a Python with numpy. Everything heavy goes there: final renders, timing frames, full-size stills, any Blender run over 1 minute, and the browser capture of a demo. Switch the GPU on in your Blender script, print the device, and confirm it in the job log. Only the G4 counts as "the GPU" in your brief.
  - `gpu.py start <name> --up <paths> --down <patterns> -- <command>` returns at once and the job runs in the background; `gpu.py status <name>` and `gpu.py log <name>` show progress; the files you asked for with `--down` appear in `gpu-out/<name>/`. One job at a time across the whole machine, so a job may queue behind another; the helper logs the queue time and it is not counted as your build time.
  - On this machine you may run only quick looks, through `python3 gpu.py local -- <command>` (low priority, one at a time): Blender `-b` stills at most 960 px on the long side and 64 samples, browser screenshots, ffmpeg and node. Never run a final render, a timing frame or a demo capture here.
  - No single command or wait longer than 4 minutes: use `gpu.py start` for anything longer and check on it with `sleep 240` or less between checks. When you finish, make sure `gpu.py status` shows nothing of yours running and stop every browser, server and process you started. The lead stops the G4 session.
- **X-ready files.** Every MP4 is H.264, yuv420p, with an AAC audio track (a silent one when the event has no sound) and `-movflags +faststart`, at exactly the size and frame rate the brief gives. The first frame is the thumbnail, so it already looks good and is never black.
- **Reporting.** Keep PROGRESS.md in your folder. Its first line is your exact model ID and reasoning effort. Then one short plain line per milestone with the time, e.g. "14:05 engine done, now the wheels". Its last line is `done`. Your final reply is five lines or fewer: the finished files, which finish criteria you verified and how, and anything unfinished, said plainly.
