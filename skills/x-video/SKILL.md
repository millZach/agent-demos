---
name: x-video
description: Make a 3D Blender video for X, or compare AI models making the same one. A builder on the thread's own model renders it in Blender's background mode on a remote build host. For hands-on Blender work in a live window, an interactive Blender workflow applies instead.
disable-model-invocation: true
argument-hint: "[idea] [with <model> | <model> vs <model>]"
---

# X video

This is Zach's workflow in his own words. Each **Here** note fits it to his machines: `<build-host>` builds and renders, every video's home is `<LOCAL_PROJECTS_DIR>\<folder>`, and the builder runs on the model he picked. Everything Zach reads is plain language, one or two lines at a time.

Read on demand:

- [BRIEF.md](BRIEF.md): the builder's brief, the quality bar from his example videos, and the parts copied word for word. Read it before writing a brief.
- [MODELS.md](MODELS.md): model names, checks, launching each family, logs and cost. Read it when choosing models.
- [BUILD-HOST.md](BUILD-HOST.md): setup results and every command for `<build-host>`: starting, stopping, waiting, copying home, locking. Read it at Step 1.
- [RENDER.md](RENDER.md): the final render split between `<build-host>` and the laptop. Read it when the plan says to render on both.
- `scripts/`: `start-builder.sh`, `stop-builder.sh`, `wait-builder.sh`, `log-paths.sh`, `tally.py`, `audit_paths.py`, `stack-compare.sh`, `split-frames.py`, `render-chunks.ps1`. Each prints its usage when run without arguments, or carries it in its first lines.



## 🧠How you work: be the manager

Don't build the video yourself. Use a sub agent. You're the manager: you write the plan, hand the build to one sub agent that makes the whole video, and check its work.
Give it one clear brief with the whole plan from Step 4, e.g. "build a realistic oak tree on a cream backdrop, shake it hard at 3 s so the leaves fall and pile up, 1080x1350, 60 fps".
The sub agent can't see these instructions, so copy Steps 2, 5, 6 and 7 and the graphics card part of Step 1 into its brief word for word.
Check its test images before the final render. If something doesn't match the plan or has a mistake you can see, send it back with notes, e.g. "the leaves look like flat paper", "the cube goes through the floor at 8 s" or "the camera is too far away at the end". Only for my normal videos. When I'm comparing AI models, no notes at all (see Step 8).
Keep me updated in a line or two, e.g. "the model is done, now testing the lighting".

**Here:** the sub agent is a headless session on `<build-host>` started by `start-builder.sh`, and BRIEF.md holds the word-for-word parts. "Send it back with notes" means writing the notes to a file and running `start-builder.sh` again with it, which resumes the same session. When a note from Zach arrives while the builder is working, stop it with `stop-builder.sh` and resume it with the note; it keeps what it has built. Updates for Zach come from the builder's PROGRESS.md.

## Choosing the model

- **A normal video:** the builder runs on the same model and effort as this thread, unless specified otherwise. Your model ID is in your system prompt (in Codex, the session's model); when you can't tell, ask him. When he names a model this thread isn't running on, the manager moves to a thread on that model before anything else. In Sotto, start one with the delegate tool (work "building", that model's provider and ID from `read_delegation`, brief `/x-video <his request, word for word>`) and tell him the build continues there. Sotto starts it on the named model only when his own newest message names that model; when its result says it started on another model, or there is no delegate tool, ask him to start a thread on that model and run `/x-video` there.
- **Gemini:** no thread can run on Gemini, so a Gemini builder runs through Cursor and the manager stays on this thread's model. Tell him so in one line.
- **A comparison** ("Opus 5.5 vs GPT-6 Astra"): one builder per entry, each on its own model, both at the same effort. When the two families share no effort level, ask him which to use. The first-named entry builds first and sits on top of the joined video.

Check each model with MODELS.md's tiny call before its build. When one isn't available, MODELS.md says what to do. Say the plan in one line before the build, e.g. "Builder: Opus 5.5 at high effort on `<build-host>`."

## ⚙️Step 1: Set up

Check whether Blender is installed on this computer. If it isn't, download and install it yourself (it's free from blender.org).
Find where Blender is installed and remember the path.
Check for ffmpeg, which turns frames into a video. If it's missing, install it too.
If an install needs my password or a Yes click, stop and tell me exactly what to do.
Check whether I have a graphics card you can render on. If I do, turn it on in the render script (in background mode Blender uses the CPU unless you switch it) and turn on GPU denoising too. Make sure it's really rendering on the GPU, e.g. print the device in the script. It's many times faster.
Make one folder per video, e.g. "oak tree", and keep everything for that video inside it.

**Here:** "this computer" is `<build-host>`. BUILD-HOST.md has the setup checks and example results; confirm they still hold with `pgrep -a blender` and `free -g` on `<build-host>`, and handle other Blender jobs on `<build-host>` as BUILD-HOST.md says. On `<build-host>`, install missing packages using your system package manager. The folder is `~/x-video/<folder>` on `<build-host>` and comes home to `<LOCAL_PROJECTS_DIR>\<folder>`, named as BUILD-HOST.md says.

## 🖥️Step 2: Always run Blender in the background

Only run Blender in background mode (blender -b) with your own Python scripts, at low priority so my PC stays usable. Never open the Blender window on my screen. Build the whole scene in code: models, materials, lights, camera, animation and physics. You can also use free CC0 textures and models from Poly Haven, e.g. bark, wood or a sky, unless I say not to. Never in comparisons (see Step 8). After each build stage, render low-resolution preview stills from several angles and look at them before continuing. Never call a model done from the code alone.

**Here:** the builder follows this; you hold it to it when you check. a live interactive Blender session is for other work, never for these videos.

## 💡Step 3: Ask me what to make

Ask me what I want in the video. If I don't know, suggest three ideas, each one object with satisfying motion or physics, e.g. a tree shaken until its leaves fall, a Rubik's cube that solves itself then shatters, or a pumpkin that carves itself.

**Here:** an idea given with `/x-video` answers this step.

## 📝Step 4: Write the plan with me

Before you build anything, turn my idea into a short plan with these six parts and show it to me:
The subject. Very detailed and realistic, never a basic shape, e.g. "a realistic oak tree with thousands of individual leaves", not "a tree".
The look. By default, a soft cream studio backdrop with gentle, even lighting. It's clean and keeps all the attention on the subject.
The story, second by second. Write it as a timeline, e.g. "0-3 s: still. 3-12 s: shaken hard, leaves fall and pile up."
The physics. Real physics for anything that falls, bounces, shatters or piles up. Nothing passes through the floor or through other objects.
The camera. Close and cinematic, e.g. a slow push-in or orbit. No far shots where the subject is tiny in the frame.
The format. 1080x1350 (4:5), 60 fps if my PC can render it in a sensible time, otherwise 30 fps, 15 to 30 seconds, and whether I want sound and a watermark.
Wait for me to say yes before you build.

**Here:** also show who builds (model, effort, `<build-host>`) and the folder name. "My PC" is `<build-host>`'s GPU (e.g., RTX 4060): pick 60 or 30 fps from the plan's detail and say which and why. In a comparison, the format reads "each entry 1080x676, stacked into one 1080x1350 video" and adds which entry's sound the joined video uses (top, bottom or none). Ask for his yes on a question card.

The six parts bend to the idea. Add these lines to the plan when the idea brings them, and ask the last one every time:

- **Look:** the cream studio is for a plan that names no look. A look he describes replaces it, and the builder's quality bar follows the plan.
- **References:** pictures he gives of the subject or the look go into the folder as `ref-1.png` onward. Where they disagree with each other, which one wins is his call.
- **Length from sound:** a song or clip he gives sets the video's length, and its beats set the story's times.
- **Scenes:** more than one setting, with the time of each cut.
- **Starting point:** built from scratch in code; a ready-made model he has picked, under a licence that allows posting; or a rough shape made from his reference pictures. From scratch when he says nothing. Buying a model, or sending his pictures to an outside service, needs his yes.
- **Render on:** `<build-host>` alone, or `<build-host>` and the laptop together, which about halves a long render and keeps the laptop busy meanwhile ([RENDER.md](RENDER.md)).

A comparison is always built from scratch and rendered on `<build-host>` alone.

## Steps 5, 6 and 7: the build

The builder works through Steps 5, 6 and 7 from its brief (BRIEF.md). Note the time when the brief is handed over (`logs/timeline.txt` records it). While it works, pass PROGRESS.md lines to Zach as one-line updates, and remind him once that a detailed video can take hours, so the laptop and this thread stay open; `<build-host>` keeps rendering either way.

**Your check, normal videos only:** when the builder stops at REVIEW.md, copy the folder home without frames (BUILD-HOST.md) and look at every image it lists and the low-quality video's frames. Hold them against the plan's six parts, Step 5's list of faults and the quality bar. Send notes for every mismatch or mistake you can see, or "go" when there are none. After the final render, check final.mp4 and the contact sheet the same way before Zach sees anything: 4:5, the first frame isn't black, the watermark sits in empty space near the subject, and, when the plan has sound, it is about -16 LUFS (`ffmpeg -i final.mp4 -af ebur128 -f null -`). A plan without sound gets a silent AAC track, so the MP4 still matches Step 6.

**Faults and look calls:** sort everything you see into one or the other. A fault is a mismatch with the plan, a reference or physics; it goes in your notes. A look call is a choice between things that could each be right: lighting, framing, colour, a proportion where the references disagree, the builder's effort. It goes to Zach on a question card with choices, your suggestion marked and the pictures' paths, and the builder keeps working while the card waits. "Go" is yours until he has sent notes of his own on the build; from then on ask him for it.

**Each pass:** copy the low-quality video and the pass's key pictures to `<LOCAL_PROJECTS_DIR>\<folder>\latest-look` (`preview-pass<n>.mp4`, `pass<n>\`) and tell him in a line that they are there.

**Checkpoint:** after three passes without "go", stop and ask him on a card: carry on, change the effort or model, or change the starting point.

**"Go":** for a single-host plan, send the whole frame range and "encode" in one message. For a two-machine plan, follow RENDER.md.

## ⚖️Step 8: Comparing two AI models

If I ask another AI model for the same video so I can compare you side by side, protect the comparison:
You stay the manager, not a contestant. Start one single agent for Claude's entry and let it build the whole video by itself, with no sub agents of its own, just like the other model. The only exception is when I ask for a team, e.g. "10 Opus 5.5 agents vs 1 GPT".
Don't review its work or give it notes during the build. It gets the prompt and nothing else, same as the other model.
Give both models the exact same prompt at the same effort level, including Steps 2, 5, 6 and 7 and the graphics card part of Step 1, so both do their own test rounds. Delete the Poly Haven line from Step 2 in these prompts, because in a comparison nothing gets downloaded except sound effects.
Before the second model starts, lock the first model's project, its videos and its logs away, e.g. copy it onto a USB stick and unplug it, or zip it with a password I type in myself so it never shows up in your logs. Unlock it only after the second model is done and you've checked the logs. An AI can read almost anywhere on the PC, so just moving the folder isn't enough.
Put this rule in both prompts: "Build everything from scratch in code. No downloaded models or textures. Only read and write inside your own project folder (running Blender and ffmpeg is fine). Don't open any other folder on this computer." If the video has sound, both can download their own sound effects from the same library, e.g. Pixabay.
Afterwards, check both models' logs for any file they opened outside their own folder (ask me where a log is if you can't find it). If either looked at the other's work, the comparison doesn't count.
Why this matters: when @MrTacticalX compared GPT-6.1 Sol with Claude Opus 5.5 on a Rubik's cube, Sol found Opus's finished project on his PC and copied 7 of its code files and its sound effects. The result looked almost identical. He caught it in the logs before anything was posted.

**Here:**

1. Each entry gets its own folder and the identical brief (BRIEF.md says what changes for a comparison). Start the first entry and wait for it to finish; its PROGRESS.md lines are the only thing you pass on.
2. Lock it away with the zip line in BUILD-HOST.md, filled in with the entry's folder and every log `log-paths.sh` prints. Wait for Zach to run it, then confirm with `ls` that they are gone.
3. Start the second entry with the same brief and wait for it to finish.
4. Zach unlocks the first entry. Run `audit_paths.py` on each entry's logs and read every OUTSIDE line. Any reach into the other entry, the zip or another project means the comparison doesn't count: tell him what and where.
5. Join them: `stack-compare.sh` with the first-named entry on top, each labelled with its model's full name (e.g. "Claude Opus 5.5", "GPT-6 Astra"), his watermark and the sound he picked in the plan. Look at frames from the start, middle and end of the joined video, then copy the whole video folder home.



## 🔧Step 9: Changes

I'll just tell you what's wrong, e.g. "the camera is too far" or "the leaves look like paper". Have the sub agent fix exactly that, keep everything I liked, and render again. Add the time and cost of the fix to the total. Not in comparisons. There, both entries stay exactly as the models made them.

**Here:** write his words into a notes file and resume the builder with it (BUILD-HOST.md). The fix's logs land beside the build's, so the totals below pick them up.

## ✅When it's done

Only count the agents that built the video (all of them if it's a team), not your own planning and checking. Note the time when the build starts. When it's done, add up their tokens from their log files (Claude Code saves each sub agent's log as a .jsonl file under ~/.claude/projects, and every reply in it lists its tokens). In a comparison, do the same for the other model from its own log (ask me where it is if you can't find it). Then tell me:
Time taken for the build, from when the brief was handed over to the final video, e.g. "2 hr 42 min".
Tokens used and what they'd cost at API prices, e.g. "$41.52". Count input, cache write, cache read and output tokens separately at the model's real prices, and count each message only once.
Put the final video in a folder called "Finished videos" on my Desktop (make it if it doesn't exist), then open the video on my PC so I can watch it straight away.
Then ask if I want to post it. If I do, write me a short post to go with the video, with the time and cost on their own lines, e.g. "⏱2 hr 42 min" and "💰$41.52". 🚀
One last thing: a detailed video can take hours, so remind me to keep the PC on and Claude Code open until it's done.

**Here:** the builders' logs are on `<build-host>`: `log-paths.sh` finds them and `tally.py` adds them up with the day's prices (MODELS.md); show the arithmetic. The time runs from the first `start` line in `logs/timeline.txt` to the `exit` line of the turn that delivered final.mp4, plus any Step 9 fixes. The Desktop is `%USERPROFILE%\Desktop`; copy `final.mp4` there as `<folder>.mp4` (the joined video for a comparison) and open it with PowerShell `Start-Process`. Ask about posting on a question card.