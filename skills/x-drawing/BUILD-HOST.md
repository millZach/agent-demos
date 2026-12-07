# Build host: setup results and commands

Example setup using a remote Linux workstation (`<build-host>`) as the primary drawing host. The manager stays in his thread on the laptop and reaches `<build-host>` with `ssh <build-host>`. Every drawing's home is `<LOCAL_PROJECTS_DIR>\drawings\<folder>` on the laptop; `<build-host>`'s `~/x-drawing/<folder>` is the workshop, copied home when the drawing is done.

## Setup results, checked 2026-11-13

| | `<build-host>` (draws) | laptop (manager only) |
|---|---|---|
| Node | v26.12.0 | v24.14.1 |
| Canvas without a browser | @napi-rs/canvas in `~/.cache/x-drawing` | the same |
| 4K test | 200,000 strokes drawn and saved in 1.7 s | a 432,000-stroke test page in 3 s |
| Codex image generation | `image_generation` stable in codex-cli 0.169.0 | the same; made `refs/` |
| Memory | 15 GB, about 5 GB available | about 32 GB, often under 6 GB free |

The same drawing.html rendered byte-identical PNGs on both machines. render.mjs uses Skia, the engine Chrome draws with, and no browser, which keeps the creator's ban on headless Chrome: a browser per render costs hundreds of MB, and Node and the canvas library cost tens.

Re-check before each drawing:

```bash
ssh <build-host> 'bash -lc "node --version && ls ~/.cache/x-drawing/node_modules/@napi-rs/canvas/package.json && ls ~/.claude/skills/x-drawing/refs && free -g"'
```

A missing canvas library is installed with `ssh <build-host> 'bash -lc "mkdir -p ~/.cache/x-drawing && cd ~/.cache/x-drawing && (test -f package.json || npm init -y) && npm i @napi-rs/canvas"'`. A missing `x-drawing` skill on `<build-host>` means the skill files need to be copied or synced to `~/.claude/skills/x-drawing`.

## Commands, run from the laptop

Scripts live in `~/.claude/skills/x-drawing/scripts/` and `~/.claude/skills/x-video/scripts/` on `<build-host>` (synced or copied there). Run them as `bash <script>.sh`; they arrive without the executable bit. Fill in each `<...>` and leave `~` as it is; `<build-host>` expands it. `<dir>` is `~/x-drawing/<folder>`, or `~/x-drawing/<folder>/<model-id>` for a comparison entry.

- **Make the folder:** `ssh <build-host> "mkdir -p <dir> && cp ~/.claude/skills/x-drawing/scripts/render.mjs <dir>/ && cp -r ~/.claude/skills/x-drawing/refs <dir>/refs"`
- **Start or resume a builder:** write the brief (or notes) into `<LOCAL_PROJECTS_DIR>\drawings\<folder>\` on the laptop, send it from that folder with `ssh <build-host> "cat > <dir>/brief.md" < brief.md` (notes go to `notes-<n>.md`), then
  `ssh <build-host> "bash ~/.claude/skills/x-video/scripts/start-builder.sh <family> <model> <effort> <dir> <dir>/brief.md > <dir>/start-<n>.txt 2>&1 < /dev/null; cat <dir>/start-<n>.txt"`.
  The redirect lets ssh return at once; without it, ssh holds open until the builder ends. The same command with a notes file resumes the session it started.
- **Wait for it:** run `ssh <build-host> "bash ~/.claude/skills/x-video/scripts/wait-builder.sh <dir>"` with the Bash tool in the background (timeout 7200000). It returns DONE with REVIEW.md when the builder ends its turn, or STILL RUNNING after 110 minutes; then run it again.
- **Copy it home:** `mkdir -p "<LOCAL_PROJECTS_DIR>/drawings" && ssh <build-host> "tar -C ~/x-video/drawings --exclude='*/refs' -cf - <folder>" | tar -C "<LOCAL_PROJECTS_DIR>/drawings" -xf -`, then open the images with the Read tool.
- **Join a comparison:** `ssh <build-host> "bash ~/.claude/skills/x-drawing/scripts/stack-drawings.sh <top dir>/drawing.png '<top model name>' <bottom dir>/drawing.png '<bottom model name>' ~/x-drawing/<folder>/joined.png"`.
- **Logs and cost:** `ssh <build-host> "bash ~/.claude/skills/x-video/scripts/log-paths.sh <family> <dir>"`, then pass every path to `python3 ~/.claude/skills/x-video/scripts/tally.py <family> <paths> --prices <...>` and `audit_paths.py <family> <dir> <paths>` on `<build-host>`.

## Locking an entry away (Step 6)

Zach types the password himself, so it never shows up in a log. Before the second entry starts, give him this line to paste into a terminal on the laptop, with every path filled in (the entry's folder, and each session log that `log-paths.sh` prints, relative to the home folder):

```
ssh -t <build-host> 'cd ~ && zip -erm locked-<drawing>-<entry>.zip x-drawing/<drawing>/<entry> <session log paths>'
```

`zip -e` asks for the password twice and `-m` removes the originals once they are inside the zip. Nothing of a comparison is copied to the laptop until both entries are done and their logs are checked, because a builder on `<build-host>` can reach the laptop too. To unlock afterwards, he pastes `ssh -t <build-host> 'cd ~ && unzip locked-<drawing>-<entry>.zip'`.
