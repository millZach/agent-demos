# Builder brief

Every builder gets one brief file, `brief.md` in its project folder, written in this order:

1. **The header** you fill in for this drawing (template below).
2. **Zach's prompt**, the approved `prompt.md`, word for word.
3. **The quality bar** and **the drawing rules**, copied as they stand.

In a comparison, every entry gets the same brief, character for character, apart from its project folder path.

## 1. Header template

```markdown
# Brief: <drawing name>

You are making one drawing for Zach's X account, by yourself, from start to finish.
<Normal drawing: "You may start helper agents; they run on your own model.">
<Team only: "You lead a team of <N> agents on your own model; split the work between them.">

Your project folder: ~/x-drawing/<folder>/ on the remote build host. Everything for
this drawing lives in it. It already holds refs/ (the reference drawings Zach's prompt names)
and render.mjs (turns your canvas into a PNG; run `node render.mjs` for its usage).

This machine: Linux, Node at `node`, @napi-rs/canvas installed for render.mjs, 15 GB of memory
shared with other work.

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 paper and composition done, now the figure".
- Finished means drawing.html and drawing.png in your folder, REVIEW.md, and "done" as the
  last line of PROGRESS.md. REVIEW.md lists drawing.png, the crops of your last round, and one
  line per round on what you changed.
- No single command or wait longer than 4 minutes.

## Zach's prompt
<prompt.md, word for word>
```

Comparison entries add these lines to the header's first paragraph, identical in both briefs, and drop the helper line:

```markdown
- This is a comparison: another model draws the same prompt. Nobody reviews your work before
  it is finished.
- Draw everything from scratch in code. No downloaded images, fonts or libraries. Only read and write inside your own project folder (running node and render.mjs is fine). Don't open any other folder on this computer.
```

The second line is x-video's Step 8 rule, fitted to drawing.

## 2. Quality bar and drawing rules

Copy everything between the lines, exactly.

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

---
