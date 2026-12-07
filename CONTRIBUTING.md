# Contributing to `millZach/agent-demos`

This guide is for Zach and any coding agent adding prompts, model generations, or skills to the repository.

## Principles

1. **Identical prompts per benchmark.** Every generation under `prompts/<slug>/generations/` should be produced from `prompts/<slug>/prompt.md` verbatim.
2. **Transparent metadata.** Record the exact `model`, `harness`, `reasoning_effort`, `date`, hardware/runtime details, and candid observations in `generation.json` and `NOTES.md`.
3. **Pages-friendly deliverables.** Self-contained interactive HTML/JS/CSS/SVG/WebGL pages are published straight to GitHub Pages. Large videos (`.mp4`, `.mov`, `.webm`, `.mkv`) and raw 3D source archives (`.blend`, `.fbx`) are **not** copied into the Pages artifact; keep thumbnails/stills lightweight and link large media via the repo or external URLs in `generation.json`.
4. **Public-repo hygiene.** Never commit secrets, API keys, private IPs, or personal local machine paths (e.g. `C:\Users\...`, `/home/<user>/...`).

---

## Adding a Prompt

Use the scaffolding helper:

```bash
python scripts/new_prompt.py <slug> \
  --title "Human-Readable Title" \
  --summary "Concise one-line description of what this prompt tests or builds" \
  --category interactive-web
```

Supported categories:
- `interactive-web` — single-page HTML/JS/CSS/SVG apps and games
- `3d-webgl` — Three.js, WebGL, WebGPU, or custom shader scenes
- `video-blender` — procedural Blender animations, physics sims, or rendered films
- `coding-reasoning` — algorithms, architecture, compilers, debugging, or reasoning tasks

After scaffolding:
1. Write the full prompt in `prompts/<slug>/prompt.md`.
2. Flesh out evaluation criteria or notes in `prompts/<slug>/README.md`.
3. Verify the root `README.md` catalog row (added automatically by `new_prompt.py`).

---

## Adding a Model Generation

Use the scaffolding helper:

```bash
python scripts/new_generation.py <slug> \
  --model <model-id> \
  --harness <harness-name> \
  --reasoning-effort high \
  --entry-html index.html \
  --notes "Concise one-line summary of what worked and what didn't"
```

This creates `prompts/<slug>/generations/<model>-<harness>/` with:
- `generation.json` (conforming to [`templates/generation.schema.json`](templates/generation.schema.json))
- `NOTES.md`

Then:
1. Copy the model's deliverables into that folder.
2. Add a preview image (`thumbnail.png` or `stills/...`) and reference it in `generation.json`.
3. If there are videos, `.blend` files, or external links, list them in `media` or `source_links` inside `generation.json`.
4. Note any build caveats, timing, or manual fixes in `NOTES.md`.

If `<model>-<harness>` already exists for a second attempt, pass `--suffix 2` (or `--auto-suffix`).

---

## Adding or Updating Skills

Skills live in `skills/<skill-name>/` and must contain a `SKILL.md` with YAML frontmatter (`name` and `description`). Before committing a skill:
- Strip any `__pycache__/`, `.venv/`, or scratch files.
- Replace personal paths or private hostnames with portable placeholders.
- Update `skills/README.md` and the Skills table in `README.md`.

---

## Validation & Local Preview

Before opening a PR or pushing to `main`, run:

```bash
python scripts/validate.py
python .github/pages/build_site.py --out _site
python -m unittest discover -s tests -v
```

Then preview `_site/` locally with:

```bash
python -m http.server -d _site 8000
```
