# Model Gauntlet — Event 1: Octopus Unicycle SVG

## The brief

Draw one animated SVG, written by hand as markup: an octopus riding a unicycle while playing an accordion.

One file, octopus.svg, with a 1920x1080 viewBox (16:9), under 300 KB. Shapes, paths, gradients, filters, and SMIL or CSS animation only. No raster images, no fonts, no JavaScript, nothing linked or fetched.

WHAT I WANT TO SEE
- A real octopus. Eight arms I can count, and every one has a job: two working the accordion, two on the pedals, the rest balancing, waving, gripping the seat post, whatever sells it. Suckers, a soft mantle, eyes with some life in them. It is having the time of its life.
- A real unicycle. A wheel with spokes, a hub, cranks and pedals that would actually work, a fork, a seat post and a saddle. The geometry makes mechanical sense: the cranks meet at the hub, the pedals stay level as they go round, and the tyre touches the ground.
- A real accordion. Bellows with folds, a keyboard side and a button side, straps.
- A setting, not a white void. Your choice, drawn with care: a boardwalk at sunset, a circus ring, a cobbled street at night.
- A style you chose on purpose: line weight, palette, light and shadow. It should look like an illustrator made it, not like clip art.

ANIMATION (one seamless loop of 6 to 10 seconds)
- The wheel turns, the cranks and pedals go round, and the arms on the pedals follow them. The ground or background scrolls at the matching speed, so the wheel never skates.
- The bellows open and close, and the arms holding them move with them.
- The octopus sways to keep its balance. The free arms move with follow-through, each a little out of step with the others. The eyes blink. A few notes float out of the accordion.
- The last frame flows into the first.

FINISH CRITERIA
1. octopus.svg opens in a browser with no errors, animates, and loops with no visible jump.
2. You looked at your own renders from at least five moments across the loop, over at least three rounds of fixes. You can count eight arms, and nothing is detached, floating or passing through anything else.
3. octopus.png: one 1920x1080 still of the best moment.
4. octopus.mp4: two full loops, 1920x1080, 60 fps. Capture it frame by frame at exact times (set the animation clock for each frame and screenshot it), because a live screen recording stutters.
5. NOTES.md: the style you chose and why, what was hardest, known issues.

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
