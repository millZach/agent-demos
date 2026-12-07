# Model Gauntlet — Event 2: Lighthouse Cat Drawing

## The brief

Make one drawing. Zach's prompt, word for word:

---

Study refs/ in your folder for hands and self-portraits. Look hard at how the pressure changes inside one line, how the hatching stacks up, how the pigment only catches the top of the paper grain, where they smudged it with a finger and where they just stopped.

I want you to choose 3 to 5 dry art tools, the best combination. I'm thinking soft pastel for the storm and the glow, colored pencil for the fur and the fine detail, a stick of vine charcoal for the darks, and white chalk for the lightning and the lamp's highlights, all on dark blue-grey pastel paper with a strong tooth. Or a better combination, or make up your own tools and colors.

It must feel very HUMAN-DRAWN. Not digital at all. Not like an SVG.

I want you to create one masterpiece artwork, drawn with JavaScript only. 16:9, 3840x2160. Very detailed. Use every pixel of the canvas. Put your heart and soul and energy into it.

Here's what I want you to draw: the inside of an old lighthouse keeper's room at the top of the tower, at night, in a huge storm. A fat orange tabby cat is curled up asleep on a deep stone windowsill, one paw over its nose, tail wrapped around itself, on a folded wool blanket. Right behind the glass, the sea is going crazy: black-green waves exploding white against the rocks far below, rain streaking sideways across the window, a fork of lightning lighting up the clouds. Inside it's warm: an oil lamp on the sill throws gold light over the cat's fur, there's a chipped enamel mug, and the window frame is old painted wood with the paint peeling. The great beam of the lighthouse sweeps out over the water above it all. The cat doesn't care about any of it. It's completely, perfectly asleep.

The feeling is being completely safe while everything out there goes crazy, because somebody is keeping watch. It needs to make you FEEL these things, but DO NOT put anything from these stories in the drawing:

===

ur 7 and u woke up with a fever so ur staying home from school. mom calls her work from the kitchen phone with the long curly cord and says she wont be in today. she makes u saltines and flat ginger ale in the cup with the bendy straw, and rubs vicks on ur chest so it feels cold and then warm. u lie on the couch under grandmas afghan, the scratchy one with the orange and brown squares, and the price is right is on. someone wins a jet ski and u both cheer even though ur voice is all croaky. she keeps putting the back of her hand on ur forehead. she sits at the end of the couch with ur feet in her lap folding laundry, and the dryer is still going in the other room, and it smells like bounce sheets. u try to stay awake for the showcase showdown but u cant. the last thing u feel is her hand on ur ankle, just resting there

===

ok wait, in addition to the emotions above, I want you to capture these too (do NOT put any of this in the drawing):

===

ur 16 and its pouring rain and ur dad tosses u the keys to the old silverado and says "you drive." ur hands are sweating on the wheel. the wipers are on high and they still cant keep up and the headlights just disappear into the rain. tom petty is on the radio and without saying anything ur dad reaches over and turns it way down so u can focus. he doesnt grab the dash once. he doesnt say slow down. he just sits there real calm with his coffee from the gas station, looking out his window. u take the exit, u make the left onto ur street, and the porch light is on. mom left it on. u pull into the driveway and put it in park and ur heart is still pounding. he squeezes ur shoulder once and says "you did good, kid." and then he just gets out and goes inside like it was nothing

===

Please do your best to capture the emotions of all this. It should be absolutely beautiful. Aim for a 90s anime OAV look, but not really 90s anime: something original that just captures its look and feel, super creative, like mind-blowing creative. I love the colors of 90s anime though.

alright, I hope that all made sense. good luck

---

## Quality bar
- Up close it reads as dry media on paper: lines that wobble and taper, pressure that swells
  and fades, hatching laid in layers at changing angles, pigment catching only the peaks of
  the paper's tooth, smudges, ghost construction lines, a few erasures, edges left unfinished.
- From across the room it reads as one strong picture: a clear focal point, deliberate
  values from deep darks to paper-white lights, and a composition that works every part of
  the canvas.
- Every mark has the variety of a hand: perfect circles, ruler lines, even gradients, flat
  fills, clean vector edges and copy-pasted repeats are the digital tells to hunt down.
- The thumbnail already looks good: X shows it small first.

## The drawing rules
- JavaScript only, on one canvas. drawing.html is a single self-contained file holding
  `<canvas id="art" width="3840" height="2160">` and one `<script id="draw">` with all the
  drawing code, which draws on that canvas when the page loads. No images, no fonts, no
  libraries, nothing fetched: every mark comes from your code. The refs are for study only.
- Seed your own random number generator and use it for every random choice, so the browser
  and render.mjs draw the identical picture every run.
- Turn the canvas into pixels with render.mjs, which runs your script under Node with no
  browser: `node render.mjs drawing.html` writes drawing.png, and each
  `--crop x,y,w,h` writes a 1:1 close-up beside it. Use no headless browser of any kind.
- Speed: ctx.filter costs about 80 ms per stroke at this size. Draw strokes plainly on a
  layer (an extra canvas), then apply a filter once when you composite the layer. A full
  drawing should render in under 4 minutes.

## Test, look, improve
This is the most important rule. Work in rounds:
- Study the refs first, and write down in PROGRESS.md what makes their marks look human.
- Once the composition is blocked in, render and look at drawing.png whole, then at three or
  more 1:1 crops from the places that matter most (the focal point, a texture, an edge).
- Put each crop beside the refs and be honest about anything digital, empty, muddy or wrong
  for the prompt. Fix it, render again, and compare with the last round.
- Repeat for at least three rounds, until you can't spot a digital tell or a dead area.

## What to deliver

Your folder already holds `refs/` (the reference drawings the prompt names, for study only) and `render.mjs` (turns your canvas into a PNG; run `node render.mjs` for its usage).

FINISH CRITERIA
1. drawing.html and drawing.png (3840x2160), made as the drawing rules say.
2. `node render.mjs drawing.html --out again.png` gives a PNG identical to drawing.png, which proves the drawing is seeded.
3. drawing-x.jpg: the same picture at 3840x2160 as a JPEG under 5 MB, for posting.
4. drawing-tour.mp4, made from drawing.png with ffmpeg: 15 seconds, 1920x1080, 60 fps. It opens on the whole drawing, pushes in on a place that carries the feeling and holds there, glides to the next place and holds, three or four stops in all, then pulls back out to the whole drawing. Push in, hold, glide, hold: never one constant drift. Every move eases in and out.
5. REVIEW.md lists drawing.png, the crops from your last round, and one line per round on what you changed.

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
