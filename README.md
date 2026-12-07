# Agent Demos

A public prompt library, agent-skill collection, and side-by-side model showcase by **Zach (`millZach`)**. Every model receives the exact same prompt under documented harness and reasoning settings so interactive web demos, 3D scenes, renders, and coding solutions can be inspected and compared directly.

**Live Showcase:** [millzach.github.io/agent-demos](https://millzach.github.io/agent-demos/)  
Built and deployed automatically via GitHub Actions on every push to `main`. Interactive HTML/JS/WebGL/SVG demos are published directly to GitHub Pages; large videos and raw render files stay in the repository (or external links) with thumbnails and stills shown on the site.

---

## Prompt Catalog

<!-- CATALOG:START -->
| Prompt | What it tests / builds | Generations | Live Demo |
|---|---|---:|---|
| _No prompts published yet_ | _Run `python scripts/new_prompt.py <slug>` to add the first benchmark prompt._ | 0 | [Showcase](https://millzach.github.io/agent-demos/) |
<!-- CATALOG:END -->

---

## Skills

Reusable agent skills for Blender modeling, video production, and procedural drawing (see [`skills/README.md`](skills/README.md) for install instructions):

| Skill | Description | Link |
|---|---|---|
| [`replica-garage`](skills/replica-garage/) | Build an exact real vehicle in Blender from photos, blueprints and the maker's dimensions, as a manager directing builder and judge sub-agents. | [`SKILL.md`](skills/replica-garage/SKILL.md) |
| [`x-video`](skills/x-video/) | Make a 3D Blender video for X, or compare AI models making the same one. A builder on the thread's own model renders it in Blender's background mode on a remote build host. | [`SKILL.md`](skills/x-video/SKILL.md) |
| [`x-drawing`](skills/x-drawing/) | Make a hand-drawn-looking JavaScript canvas drawing for X, or compare AI models making the same one. You write the drawing prompt with Zach, then a builder on the thread's own model draws it on a remote build host. | [`SKILL.md`](skills/x-drawing/SKILL.md) |

---

## Repository Layout

```text
prompts/
  <slug>/
    prompt.md                 Exact prompt given to every model
    README.md                 Overview and side-by-side results table
    generations/
      <model>-<harness>/
        generation.json       Structured metadata (model, harness, effort, date, notes, links)
        NOTES.md              Build notes, architecture, and verification observations
        index.html            Optional playable web/WebGL/SVG deliverable
        thumbnail.png         Optional preview thumbnail / stills/
skills/
  <skill-name>/
    SKILL.md                  Agent skill definition and supporting scripts/docs
templates/                    Reusable starter templates and JSON schema
scripts/                      CLI helpers for scaffolding and validation
.github/pages/build_site.py   Static GitHub Pages showcase generator
```

---

## Quickstart

### 1. Add a new prompt
```bash
python scripts/new_prompt.py my-demo-slug \
  --title "My Demo Title" \
  --summary "One-line summary of what the prompt tests or builds" \
  --category interactive-web
```
Categories: `interactive-web`, `3d-webgl`, `video-blender`, `coding-reasoning`.

Then edit `prompts/my-demo-slug/prompt.md` with the exact prompt text.

### 2. Record a model generation
```bash
python scripts/new_generation.py my-demo-slug \
  --model claude-sonnet-4 \
  --harness claude-code \
  --reasoning-effort high \
  --entry-html index.html \
  --notes "Short summary of the run"
```
Copy the model's deliverables (e.g. `index.html`, assets, `thumbnail.png`, `stills/`) into `prompts/my-demo-slug/generations/claude-sonnet-4-claude-code/` and update `NOTES.md` and `generation.json`.

### 3. Validate & preview locally
```bash
python scripts/validate.py
python .github/pages/build_site.py --out _site
```
Serve `_site/` locally (for example, `python -m http.server -d _site 8000`) to inspect the showcase before pushing to `main`.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for full guidelines.
