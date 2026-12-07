# Prompts Directory

Each subfolder under `prompts/` represents a single benchmark prompt and all model generations produced from it.

## Folder Convention

```text
prompts/
  <slug>/
    prompt.md                 # The exact prompt given to every model
    README.md                 # Summary, evaluation notes, and results table
    generations/
      <model>-<harness>/
        generation.json       # Structured metadata (see templates/generation.schema.json)
        NOTES.md              # Agent or evaluator notes on implementation & observations
        index.html            # Optional interactive demo published to GitHub Pages
        thumbnail.png         # Optional preview thumbnail for cards
        stills/               # Optional preview frames / screenshots
```

## Quick Commands

Create a new prompt:
```bash
python scripts/new_prompt.py <slug> --title "Prompt Title" --summary "What it builds" --category interactive-web
```

Create a new generation under an existing prompt:
```bash
python scripts/new_generation.py <slug> --model <model-id> --harness <harness> --reasoning-effort high
```

Validate all prompts, generations, skills, and links:
```bash
python scripts/validate.py
```
