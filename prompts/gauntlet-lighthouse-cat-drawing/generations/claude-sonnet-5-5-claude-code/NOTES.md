# Claude Sonnet 5.5 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-lighthouse-cat-drawing`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# Decision log: "Somebody Is Keeping Watch"

Everything here was decided alone, as the brief asks.

## Medium
- Four dry tools: soft pastel, colored pencil, vine charcoal, white chalk. Plus a finger (smudge, one or two thumbprints) and a kneaded eraser. Paper: dark blue-grey, strong tooth.
- No Canvas 2D drawing calls and no ctx.filter. I wrote a small software rasterizer: every stroke has its own pressure, taper, wobble and streaks, and lays pigment only where the paper tooth is high enough for that pressure. The canvas is only used to put the finished pixels down.
- One seeded random generator, reseeded per layer, so changing one object does not reshuffle the others.

## Picture
- The arched window fills the middle. The cat sits low in it, warm orange against black-green water, lit by the lamp at its right.
- The 90s OAV feel comes from color and light, not from cel outlines: violet storm, teal-black sea with claw-shaped foam, amber lamp, a cold rim on the cat's back, four-point glints.
- "Somebody is keeping watch" is told by things, never a person: a wet oilskin and sou'wester on the left wall, a ship's clock at about twenty to three, a spyglass, a still-steaming mug, an open log with the pencil laid down mid-entry, a small doodle of the sleeping cat in the log, and the beam going round above.
- Nothing from the two memory stories is in the drawing: no phone, afghan or orange-and-brown squares, television, crackers or drink with a straw, truck, keys, radio, headlights, porch light or hands. The blanket is teal with cream and madder bands on purpose.
- No fonts and no lettering. The log's "handwriting" is humps, loops and tails that never spell anything. The signature is a paw print.
- Unfinished on purpose: bare paper at the ragged margins, a kettle begun and left, test dabs of the sticks, construction lines under the arch and cat.

## Changes of mind worth knowing
- The coat first sat directly under the hat and read as a figure standing in the corner, which spoiled the safe feeling. The hat now hangs on its own nail and the coat from one hook.
- Heavy thumbing made the sky look airbrushed. I rubbed less and redrew the cloud edges.

## Tour video
- Made with ffmpeg from drawing.png. The camera is the perspective filter fed per-frame corner expressions (work/tour.py writes the graph), which samples between pixels, so slow moves do not step.
- Three stops: the sleeping cat, the lightning and great wave, then lamp, mug and log. Whole picture at both ends. Every move uses a smootherstep ease.
- The audio track is silent AAC.

## Not done
- drawing.html was never opened in a real browser: the brief bars headless browsers, so every picture came from render.mjs. In a browser it should take some tens of seconds to draw.

## Outside the folder
- Ran ffmpeg, ffprobe, node and python. render.mjs loads its own canvas library. The one other read outside this folder was the harness's output file for my own background ffmpeg job, to see that it had finished.
