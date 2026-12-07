# Model Gauntlet — Event 4: Cafe Racer 3D Model

## The brief

Build one 3D model in Blender, entirely from Python, and show it off: a 1960s-style café racer motorcycle.

SUBJECT
An original design in the spirit of a 1960s British café racer. Invent the maker's badge; no real names or logos. I want to believe I could walk up and kick-start it.
- Engine: an air-cooled parallel twin with cooling fins on the cylinders and head, two carburettors with bell-mouths, a primary-drive cover, a kick-start lever, spark plug leads, and exhaust headers sweeping back into two reverse-cone megaphone silencers.
- Chassis: a tubular steel frame whose tubes really meet at the joints, a swingarm, twin rear shocks with exposed springs, telescopic forks with rubber gaiters.
- Wheels: wire-spoked, every spoke modelled and laced properly from hub flange to rim. Aluminium rims, tyres with a real tread pattern and invented sidewall lettering, drum brakes with cooling scoops.
- Drive and controls: a final-drive chain with individual links on real sprockets. Brake and clutch cables that run from the levers to the parts they work.
- Bodywork: a long aluminium fuel tank with knee cut-outs, a filler cap and a leather strap. A humped single seat in stitched leather. Clip-on handlebars, levers and a twist grip. A headlamp with a patterned lens and a reflector and bulb behind it. A speedometer and a rev counter with readable faces. Rear light, number plate bracket, footpegs, side stand.
- Materials: polished and brushed aluminium, chrome, gloss enamel paint with a pinstripe, black rubber, worn leather, glass. A little honest wear: heat blueing on the headers near the ports, light dust on the tyres. Not dirty, and not factory plastic.

THE MODEL
- Everything is geometry your scripts build. `blender -b --python build.py` makes the whole bike from an empty scene and saves bike.blend. Textures are procedural shader nodes or painted by your code. Only the add-ons that ship with Blender.
- Real-world scale in metres, with a wheelbase of about 1.4 m. Parts are separate, named objects in sensible collections. Nothing floats, and nothing passes through anything it shouldn't.
- Export bike.glb as well.

SHOW IT OFF
- Studio: a seamless warm cream backdrop, big soft lights, soft contact shadows, gentle reflections. The look of a high-end product commercial.
- turntable.mp4: 12 seconds, one full smooth turn of the bike, camera a little above axle height, the bike filling the frame. 1080x1350 (4:5), 30 fps, Cycles with denoising, on the GPU. Silent.
- hero.png: one 2160x2700 three-quarter front still.
- closeup-1.png, closeup-2.png, closeup-3.png, each 2160x2700 with shallow depth of field: the engine, the front wheel and brake, and the cockpit (clocks, bars and headlamp seen from the rider's side).
- Budget the final renders. Time one frame first, then set the samples so that all the final rendering together takes under 90 minutes on this GPU.

FINISH CRITERIA
1. build.py rebuilds the bike from an empty scene with no errors, and bike.blend and bike.glb exist.
2. You worked in at least three test rounds, each with low-resolution previews from several angles, compared against how real café racers are built. Proportions are where this goes wrong: wheel size, fork rake, how big the engine sits in the frame.
3. turntable.mp4, hero.png and the three close-ups exist at the sizes above.
4. The turntable has no visible noise, flicker, clipping or floating parts.
5. NOTES.md: object count, triangle count, the render device and seconds per frame, what was hardest, known issues.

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
