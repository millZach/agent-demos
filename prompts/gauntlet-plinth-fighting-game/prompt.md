# Model Gauntlet — Event 3 (v2): PLINTH Fighting Game

## The brief

Build an original 2.5D fighting game called PLINTH as a single self-contained index.html. Use Three.js (WebGPU renderer with WebGL2 fallback) from a CDN import map. Work fully autonomously, never ask me anything, and do not stop until the FINISH CRITERIA are met.

NO EXTERNAL ASSETS OR IMAGE GENERATION ALLOWED. No models, images, textures, fonts, audio files or motion capture, nothing downloaded, and no image, 3D, voice or audio generating tools or services. Every fighter, arena, texture, animation and sound is made by hand in your own code.

THE TWIST
After closing time, the statues in a sculpture museum step down off their plinths and fight. Each fighter is made of its material and fights like it. Damage shows on their bodies: hits chip, crack, dent and splinter them, and the damage stays for the rest of the match.

2.5D
Full 3D fighters in full 3D arenas, played on a 2D plane: side-on, two fighters facing each other, moving left, right, up and down only. The camera tracks both fighters, pulls back as they separate and pushes in as they close, and swings off the plane for intros, supers and KOs.

THE ROSTER (4 fighters, each with its own moveset, silhouette and feel)
1. ORLA, bronze discus thrower. Heavy and slow, with big damage and armour that lets her absorb one hit during her heavy attacks. Hits on her ring and throw sparks, and she dents.
2. KESH, marble dancer. Fast rushdown with long sweeping kicks and quick dashes. Hits chip her and leave marble dust and spreading cracks.
3. VIRE, blown-glass figure. A fragile zoner: low health, refracted light beams and thrown glass shards to keep you out. Hits shatter pieces off her, and they slowly re-form.
4. JOINT, wooden artist's mannequin. A grappler and trickster: long reach, limbs that bend in impossible ways, command grabs. Hits splinter him and knock his joints loose.

Every fighter is built from Three.js geometry in your code, with a skeleton you rig and animations you keyframe or drive in code: idle, walk, dash, jump, crouch, block, hit reactions, knockdown, getting up, every attack, an intro and a win pose.

FIGHTING (this is the core tech)
- A fixed 60 Hz simulation, separate from rendering, and deterministic: the same inputs always give the same fight.
- Per-move frame data (startup, active and recovery frames) with hitboxes and hurtboxes that move with the animation.
- Walk, dash, back-dash, jump, crouch. Light, medium and heavy attacks. Standing, crouching and jumping versions. High, low and overhead hits, blocked by holding back or down-back. Throws and throw escapes.
- Hitstun and blockstun, hit stop on every connect, pushback, juggles with a limit, knockdowns, and wake-up.
- Combos: chains and cancels into specials, with a combo counter.
- Three special moves per fighter with motion inputs (quarter-circle, charge and the like), and one super per fighter that spends a super meter filled by attacking and taking hits.
- Rounds: best of three, a 99-second timer, health bars, and a KO or time-out decides each round.

MODES
- Arcade: pick a fighter and fight the other three, then a mirror match, against the CPU.
- Versus: two players on one keyboard, or with gamepads (Gamepad API).
- Training: a dummy, a hitbox display toggle, and frame data on screen.
- The CPU at three difficulty levels. It blocks, punishes, anti-airs, uses its specials and super, and plays to its fighter's style. It never reads your inputs and never just mashes.

ARENAS (at least 2)
1. The Great Hall at night: moonlight through a glass roof, polished stone floor reflecting the fighters, other statues watching from their plinths in the background.
2. The Foundry: the museum's casting workshop, with molten bronze pouring in the background, sparks, heat haze and a hot orange glow from below.

PRESENTATION (this is what goes viral, make it beautiful)
- Each fighter's material looks real: bronze with polished highlights and green patina in the crevices, veined marble with soft translucency, glass that refracts and catches light, wood with grain and visible joints.
- The damage system: cracks, chips, dents and splinters appear where each hit lands, and fragments, dust, sparks and shards fly off and settle on the floor.
- Hit stop and a little camera shake on heavy hits. A super cuts to a short cinematic camera move. The final KO hit plays in slow motion with the camera swinging around the impact.
- A character select screen with the four fighters standing on their plinths, round intro cards, and a victory screen.

AUDIO (synthesized with the Web Audio API)
- Hits that sound like their material: a bronze clang, a marble crack, a glass chime and shatter, a wooden knock. Whooshes for swings, footsteps, blocks, throws, a body hitting the floor.
- Round start and KO stings, a crowd-less museum hush between rounds, the foundry's roar in its arena.
- Music for each arena.

HUD
- Health bars, super meters, round wins, the timer, fighter names, the combo counter. A short control hint on the select screen.

DEMO MODE (required for fair recording)
- ?demo=1 plays a scripted, deterministic CPU-versus-CPU round in the Foundry (fixed seed and pre-recorded inputs) that shows the round intro, a combo cancelled into a special, a high-low mix-up that gets blocked and one that lands, a throw, a super with its camera cut, a knockdown, and the final KO in slow motion with the winner's pose. It runs about 30 seconds.

FINISH CRITERIA
1. index.html opens locally with no console errors and holds 60fps at 1920x1080 on a mid-range laptop GPU. Put the measured frame rate in NOTES.md.
2. All four fighters are playable, each with a full moveset, three specials and a super, and each plays differently.
3. The fighting works: frame data, hitboxes, blocking high and low, throws, combos, hitstun, knockdowns and rounds. Verify it in training mode with the hitbox display on.
4. Arcade, Versus (keyboard and gamepad) and Training all work, and the CPU at each difficulty plays a real game.
5. Damage shows on the fighters and persists through the match.
6. plinth-demo.mp4: the whole ?demo=1 run, captured from a real GPU-accelerated browser on this machine (not software rendering), 1920x1080 at 60 fps, with the game's sound and no browser UI in frame.
7. NOTES.md: what you built, what was hardest, known issues.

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
