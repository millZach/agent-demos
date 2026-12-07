# Build host: setup results and commands

Example setup using a remote Linux GPU workstation (`<build-host>`) as the primary build host. The final render runs on `<build-host>`, or on `<build-host>` and the laptop together when the plan says so (RENDER.md). The manager stays in his thread on the laptop and reaches `<build-host>` with `ssh <build-host>`. Every video's home is `<LOCAL_PROJECTS_DIR>\<folder>` on the laptop; `<build-host>`'s `~/x-video/<folder>` is the workshop, copied home when the video is done.

## Step 1 results, checked 2026-11-13

| | `<build-host>` (builds, renders) | laptop (manager, second render machine) |
|---|---|---|
| Blender | 5.2.1 LTS, `/usr/bin/blender` | 5.2.1 LTS portable, `<PATH_TO_PORTABLE_BLENDER>\blender.exe` (match the exact Blender version on `<build-host>`). |
| ffmpeg | n9.0.1, `/usr/bin/ffmpeg` | 9.0.1 (winget Gyan.FFmpeg) |
| Graphics card | RTX 4060, 8 GB | RTX 5070 Laptop GPU |
| Cycles in `blender -b` | printed `RENDER DEVICE: GPU BACKEND: OPTIX USING: ['NVIDIA GeForce RTX 4060'] DENOISER: OPTIX` | printed the same with the RTX 5070 |
| Memory, cores | 15 GB, 16 cores; 2 GB available while the live Blender ran | about 32 GB, often under 6 GB free |
| Agent tools | claude 2.1.323, codex 0.169.0, cursor-agent (logged out) | not used for builds |
| Other | python3 3.14, zip (no 7z), Liberation Sans font | |

Gotchas found in the checks:

- A plain `ssh <build-host> '<command>'` doesn't see `claude`, `codex` or `cursor-agent`. The scripts add `~/.local/share/mise/shims` and `~/.local/bin` to PATH themselves; for any other command use `ssh <build-host> 'bash -lc "..."'`.
- Both machines print `HIPEW initialization failed`; that is Blender looking for AMD cards, and harmless.
- `nvidia-smi` fails on the laptop with an NVML error, yet Blender renders on its GPU.

Re-run the checks when something changed or a render fails: `pgrep -a blender` and `free -g` on `<build-host>`, and a 64-sample render of the default scene that prints its device (the GPU part of Step 1, done by hand).

## Other Blender jobs on the build host

Every Blender process on `<build-host>` shares the 8 GB card and the 15 GB of memory. Two kinds were running during the checks: a live interactive Blender session for hands-on modelling (started with `--python-expr` and the blender_mcp addon), and another project's background render (`blender -b ... <script>.py`). When `pgrep -a blender` shows either before a build, name what it is and ask Zach on a question card: stop the live one (stopping the live Blender process on `<build-host>`), wait for the other job, or build alongside it at the risk of running out of memory.

## Folders

A folder name is short, lowercase, words joined by hyphens, and says what the video is: `oak-tree-shake`, `watch-assembly`. Comparisons get one folder per video with one subfolder per entry, named after the model: `~/x-video/pirate-ship/claude-opus-5-5/`, `~/x-video/pirate-ship/gpt-6-astra/`, and the joined video in `~/x-video/pirate-ship/`.

## Commands, run from the laptop

Scripts live in `~/.claude/skills/x-video/scripts/` on `<build-host>` (synced or copied there). Run them as `bash <script>.sh` and `python3 <script>.py`: they arrive without the executable bit. Fill in `<folder>` and the rest of each `<...>`; leave `~` as it is; `<build-host>` expands it.

- **Start or resume a builder:** write the brief (or notes) into `<LOCAL_PROJECTS_DIR>\<folder>\` on the laptop, then send it from that folder with `ssh <build-host> "mkdir -p ~/x-video/<folder> && cat > ~/x-video/<folder>/brief.md" < brief.md` (notes go to `notes-<n>.md`), then
  `ssh <build-host> "CLAUDE_CODE_SESSION_ID='$CLAUDE_CODE_SESSION_ID' CODEX_THREAD_ID='$CODEX_THREAD_ID' bash ~/.claude/skills/x-video/scripts/start-builder.sh <family> <model> <effort> ~/x-video/<folder> ~/x-video/<folder>/brief.md"`.
  The same command with a notes file resumes the session it started. Keep the two variables at its front, exactly as written: your shell fills them in before ssh sends the command (Claude Code sets the first, Codex the second, and the one you lack goes empty), and the builder on `<build-host>` inherits them. That is how Sotto ties the builder to your thread: it shows under your last reply and in Tools › Agents as "Codex run on `<build-host>`" (or Claude Code), keeps your thread Working while it builds, and its **Stop** ends it on `<build-host>` (Sotto #2749). ssh carries nothing of your environment over, so without them Sotto shows the builder nowhere.
  The builder stays a session `start-builder.sh` starts, not a thread Sotto's `delegate` tool starts: the tally, the wait, Stop mid-turn and the lock all read that session's own logs on `<build-host>`.
- **Stop it mid-turn** (a note from Zach that can't wait for the pass to end): `ssh <build-host> "bash ~/.claude/skills/x-video/scripts/stop-builder.sh ~/x-video/<folder>"`. It prints STOPPED, the timeline records `exit <n> 143`, and any Blender the builder left running in the folder is stopped too. Then resume with the notes file.
- **Wait for it:** run `ssh <build-host> "bash ~/.claude/skills/x-video/scripts/wait-builder.sh ~/x-video/<folder>"` with the Bash tool in the background (timeout 7200000), one wait at a time. It returns DONE when the builder ends its turn, or STILL RUNNING after 110 minutes; then run it again. Read PROGRESS.md for the one-line updates to Zach.
- **Look at the builder's images:** copy the folder home without the frames, then open the images with the Read tool:
  `ssh <build-host> "tar -C ~/x-video --exclude='*/frames' --exclude='*.blend1' -cf - <folder>" | tar -C "<LOCAL_PROJECTS_DIR>" -xf -`
- **Bring the finished video home:** the same command without `--exclude='*/frames'`, so everything for the video ends up in `<LOCAL_PROJECTS_DIR>\<folder>`.

## Locking an entry away (Step 8)

Zach types the password himself, so it never shows up in a log. Before the second entry starts, give him this line to paste into a terminal on the laptop, with every path filled in (the entry's folder, and each session log that `log-paths.sh` prints, relative to the home folder):

```
ssh -t <build-host> 'cd ~ && zip -erm locked-<video>-<entry>.zip x-video/<video>/<entry> <session log paths>'
```

`zip -e` asks for the password twice and `-m` removes the originals once they are inside the zip. Then confirm with `ls` that the folder and logs are gone. Nothing of a comparison is copied to the laptop until both entries are done and their logs are checked, because a builder on `<build-host>` can reach the laptop too (`ssh <local-host>` works from `<build-host>`). To unlock afterwards, he pastes `ssh -t <build-host> 'cd ~ && unzip locked-<video>-<entry>.zip'`.
