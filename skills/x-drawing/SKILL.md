---
name: x-drawing
description: Make a hand-drawn-looking JavaScript canvas drawing for X, or compare AI models making the same one. You write the drawing prompt with Zach, then a builder on the thread's own model draws it on a remote build host.
disable-model-invocation: true
argument-hint: "[subject] [with <model> | <model> vs <model>]"
---

# X drawing

The drawing sibling of x-video. Zach names a subject ("a samurai about to commit seppuku surrounded by cherry blossoms in bloom"). You write a full drawing prompt in the shape a good drawing creator uses, he approves it, and a builder on `<build-host>` draws one 16:9 masterpiece in JavaScript on a canvas. Every drawing's home is `<LOCAL_PROJECTS_DIR>\drawings\<folder>`. Everything Zach reads is plain language, one or two lines at a time.

Read on demand:

- [PROMPT.md](PROMPT.md): how to write the drawing prompt: the creator's pattern, its parts, and the emotional stories. Read it at Step 3.
- [BRIEF.md](BRIEF.md): the builder's brief: header, the approved prompt, the quality bar, and the drawing rules. Read it before Step 4.
- [BUILD-HOST.md](BUILD-HOST.md): setup results and every command for `<build-host>`: starting, waiting, copying home, locking. Read it at Step 1.
- `refs/`: the reference sheets the builder studies. `hands/` and `self-portraits/` hold 10 each in varied dry media, made with Codex image generation on 2026-11-13; `sheet-*.jpg` shows each set on one page.
- `scripts/render.mjs` turns the canvas into a PNG and close-up crops without a browser, and `scripts/stack-drawings.sh` joins a comparison. Both print their usage when run without arguments. The builder scripts are x-video's (`start-builder.sh`, `wait-builder.sh`, `log-paths.sh`, `tally.py`, `audit_paths.py`), used as they stand.

## How you work: be the manager

You write the prompt and the builder draws. Hand the whole drawing to one builder with one brief, check its work, and send it back with notes for every mistake you can see, e.g. "the petals read as flat vector circles" or "the left third is empty paper". Only for normal drawings. In a comparison, no notes at all (Step 6). Pass Zach one-line updates from the builder's PROGRESS.md.

## Choosing the model

- **A normal drawing:** the builder runs on this thread's model at this thread's effort. Your model ID is in your system prompt (in Codex, the session's model). When your effort isn't stated in your context, the card in Step 3 shows "high" for him to change. When he names a model this thread isn't running on, the manager moves to a thread on that model before anything else: in Sotto, start one with the delegate tool (work "building", that model's provider and ID from `read_delegation`, brief `/x-drawing <his request, word for word>`) and tell him the drawing continues there. Sotto starts it on the named model only when his own newest message names it; when its result says it started on another model, or there is no delegate tool, ask him to start a thread on that model and run `/x-drawing` there.
- **Gemini:** no thread runs on Gemini, so a Gemini builder runs through Cursor and the manager stays on this thread's model. Tell him so in one line.
- **A comparison** ("Opus 5.5 vs GPT-6 Astra"): one builder per entry, each on its own model, both at the same effort. When the two families share no effort level, ask him which to use. The first-named entry draws first and sits on top of the joined image.

x-video's [MODELS.md](../x-video/MODELS.md) is the model reference for both skills: names to IDs, the tiny check call before each build, what to do when a model isn't available, launching each family, and prices. Check each model with its tiny call before the build.

## Step 1: Set up on `<build-host>`

Confirm `<build-host>` can draw (BUILD-HOST.md has the checks and example results), then make the drawing's folder, `~/x-drawing/<folder>` on `<build-host>`, with `render.mjs` and `refs/` copied into it. A folder name is short, lowercase and hyphenated, and says what the drawing is: `samurai-blossoms`. A comparison gets one subfolder per entry, named after its model ID.

## Step 2: The subject and the look

The subject comes with `/x-drawing`; without one, ask what to draw and suggest three subjects. The look is a style direction for the whole piece ("90s anime OAV, but original", "Rembrandt etching meets risograph"). When he gave none, ask on a question card with three looks that suit this subject, each in one line, and wait for his pick.

## Step 3: Write the drawing prompt and show it to Zach

Write the prompt as PROMPT.md says, save it as `prompt.md` in `<LOCAL_PROJECTS_DIR>\drawings\<folder>\`, and put the whole prompt in your reply with a link to the file. Under it, one line each: who draws (model, effort, `<build-host>`), the folder, and the size (3840x2160). In a comparison the line reads "each entry 3840x2160, joined stacked at 1920x2160".

Then ask on a question card: draw it as written, or edit it. His edits go into `prompt.md` and you show the changed parts again. The drawing starts only on his yes.

## Step 4: The build

Write the brief from BRIEF.md with the approved prompt inside it, word for word, and start the builder (BUILD-HOST.md). The time starts when the brief is handed over (`logs/timeline.txt` records it). While it works, pass PROGRESS.md lines to Zach as one-line updates.

## Step 5: Your check, normal drawings only

When the builder ends its turn, copy the folder home (BUILD-HOST.md) and look at `drawing.png` and every crop REVIEW.md lists. Hold them against the approved prompt and the quality bar in BRIEF.md: the subject is drawn as the prompt describes, the whole canvas is worked, the marks read as human-drawn dry media up close, and the drawing is seeded: run `node render.mjs drawing.html --out again.png` on `<build-host>` and `cmp` it with drawing.png, because an identical PNG means the browser shows the same picture (render.mjs and Chrome both draw with Skia). Send notes for every mismatch, or accept it when there are none.

## Step 6: Comparing AI models

x-video's Step 8 sets the rules, and they hold here as written: you stay the manager, each entry is one agent with no helpers unless Zach asks for a team, no notes, the identical brief at the same effort, the first entry locked away before the second starts, and both logs checked for any reach outside their own folder. Its story is the reason: a model once found the other entry's finished project on his PC and copied it.

1. Each entry gets its own subfolder and the identical brief (BRIEF.md says what changes). Start the first and wait for it to finish; its PROGRESS.md lines are the only thing you pass on.
2. Lock it away with the zip line in BUILD-HOST.md, and confirm with `ls` that it is gone once Zach has run it.
3. Start the second entry with the same brief and wait for it to finish.
4. Zach unlocks the first entry. Run `audit_paths.py` on each entry's logs and read every OUTSIDE line; any reach into the other entry, the zip or another project means the comparison doesn't count: tell him what and where.
5. Join them with `stack-drawings.sh`, the first-named entry on top, each labelled with its model's full name (e.g. "Claude Opus 5.5", "GPT-6 Astra"). Look at the joined image, then copy the whole folder home.

## Step 7: Changes

Zach says what's wrong, e.g. "the blossoms are too pink". Write his words into a notes file and resume the builder with it (BUILD-HOST.md): it fixes exactly that, keeps everything he liked, and renders again. Add the fix's time and cost to the total. Not in comparisons: there, both entries stay as the models made them.

## When it's done

Count only the builders, not your own planning and checking. Tell Zach:

- Time taken, from the first `start` line in `logs/timeline.txt` to the `exit` line of the turn that delivered the drawing, plus any Step 7 fixes, e.g. "38 min".
- Tokens and what they'd cost at API prices: `log-paths.sh` finds the logs, and `tally.py` adds them up with the day's prices (MODELS.md), each message once, input, cache write, cache read and output apart. Show the arithmetic. In a comparison, one total per entry.
- The paths of `drawing.html` and `drawing.png` (the joined image too, in a comparison), then open the PNG in Edge so he sees it straight away: `Start-Process msedge '"<path to drawing.png>"'` in PowerShell (on 2026-11-13 the laptop had no app set to open .png files).

Then ask on a question card whether he wants to post it. If he does, write a short post to go with the image, with the time and cost on their own lines, e.g. "⏱38 min" and "💰$6.12".
