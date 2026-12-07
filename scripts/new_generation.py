#!/usr/bin/env python3
"""Scaffold a new model generation under prompts/<slug>/generations/<model>-<harness>/.

Usage:
    python scripts/new_generation.py <prompt-slug> --model <model> --harness <harness> [options]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    DATE_RE,
    VALID_CATEGORIES,
    extract_prompt_meta,
    refresh_prompt_readme,
    refresh_root_catalog,
    repo_root,
    slugify,
)


def create_generation(
    root: Path,
    prompt_slug: str,
    *,
    model: str,
    harness: str,
    label: str | None = None,
    reasoning_effort: str = "default",
    date: str | None = None,
    category: str | None = None,
    build_time_minutes: float | None = None,
    hardware: str = "",
    entry_html: str = "",
    thumbnail: str = "",
    notes: str = "",
    suffix: str | None = None,
    auto_suffix: bool = False,
    update_readmes: bool = True,
) -> Path:
    prompt_dir = root / "prompts" / prompt_slug
    if not prompt_dir.is_dir():
        raise FileNotFoundError(
            f"Prompt {prompt_slug!r} not found at {prompt_dir}. "
            f"Create it first with: python scripts/new_prompt.py {prompt_slug}"
        )

    model_clean = model.strip()
    harness_clean = harness.strip()
    if not model_clean or not harness_clean:
        raise ValueError("Both --model and --harness must be non-empty.")

    resolved_date = (date or dt.date.today().isoformat()).strip()
    if not DATE_RE.match(resolved_date):
        raise ValueError(f"Invalid --date {resolved_date!r}; expected YYYY-MM-DD.")

    prompt_meta = extract_prompt_meta(prompt_dir)
    resolved_category = category or prompt_meta["category"]
    if resolved_category not in VALID_CATEGORIES:
        raise ValueError(
            f"Invalid category {resolved_category!r}; choose from {', '.join(VALID_CATEGORIES)}."
        )

    base_name = f"{slugify(model_clean, allow_dots=True)}-{slugify(harness_clean)}"
    if suffix:
        run_name = f"{base_name}-{slugify(suffix)}"
    else:
        run_name = base_name

    gens_dir = prompt_dir / "generations"
    gens_dir.mkdir(parents=True, exist_ok=True)
    gen_dir = gens_dir / run_name

    if gen_dir.exists():
        if auto_suffix:
            n = 2
            while (gens_dir / f"{base_name}-{n}").exists():
                n += 1
            run_name = f"{base_name}-{n}"
            gen_dir = gens_dir / run_name
        else:
            raise FileExistsError(
                f"Generation already exists: {gen_dir}. Pass --suffix <tag> or --auto-suffix."
            )

    resolved_label = (label or f"{model_clean} ({harness_clean})").strip()
    gen_data = {
        "label": resolved_label,
        "model": model_clean,
        "harness": harness_clean,
        "reasoning_effort": reasoning_effort.strip() or "default",
        "date": resolved_date,
        "category": resolved_category,
        "build_time_minutes": build_time_minutes,
        "hardware": hardware.strip(),
        "entry_html": entry_html.strip(),
        "thumbnail": thumbnail.strip(),
        "stills": [],
        "media": [],
        "source_links": [],
        "notes": notes.strip(),
    }

    notes_tpl_path = root / "templates" / "NOTES.md"
    if notes_tpl_path.exists():
        notes_tpl = notes_tpl_path.read_text(encoding="utf-8")
    else:
        notes_tpl = (
            "# {{LABEL}} — Build Notes\n\n"
            "- **Prompt:** [`{{SLUG}}`](../../prompt.md)\n"
            "- **Model:** `{{MODEL}}`\n"
            "- **Harness:** `{{HARNESS}}`\n"
            "- **Reasoning Effort:** `{{REASONING_EFFORT}}`\n"
            "- **Date:** `{{DATE}}`\n\n"
            "## Approach & Observations\n"
            "Add notes on architecture, quality, and verification.\n"
        )

    for k, v in {
        "{{LABEL}}": resolved_label,
        "{{SLUG}}": prompt_slug,
        "{{MODEL}}": model_clean,
        "{{HARNESS}}": harness_clean,
        "{{REASONING_EFFORT}}": gen_data["reasoning_effort"],
        "{{DATE}}": resolved_date,
    }.items():
        notes_tpl = notes_tpl.replace(k, v)

    gen_dir.mkdir(parents=True, exist_ok=False)
    (gen_dir / "generation.json").write_text(
        json.dumps(gen_data, indent=2) + "\n", encoding="utf-8"
    )
    (gen_dir / "NOTES.md").write_text(notes_tpl, encoding="utf-8")

    gitkeep = gens_dir / ".gitkeep"
    if gitkeep.exists():
        gitkeep.unlink()

    if update_readmes:
        refresh_prompt_readme(prompt_dir)
        refresh_root_catalog(root)

    return gen_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a new model generation under prompts/<slug>/generations/<model>-<harness>/."
    )
    parser.add_argument("prompt_slug", help="Existing prompt slug under prompts/")
    parser.add_argument("--model", required=True, help="Model ID (e.g. claude-sonnet-4, gpt-5)")
    parser.add_argument(
        "--harness", required=True, help="Agent harness (e.g. claude-code, codex, antigravity)"
    )
    parser.add_argument("--label", help="Human-readable label for cards and tables")
    parser.add_argument(
        "--reasoning-effort",
        default="default",
        help="Reasoning effort level (e.g. low, medium, high, max, default)",
    )
    parser.add_argument("--date", help="ISO date YYYY-MM-DD (defaults to today)")
    parser.add_argument("--category", choices=VALID_CATEGORIES, help="Override prompt category")
    parser.add_argument("--build-time-minutes", type=float, help="Build duration in minutes")
    parser.add_argument("--hardware", default="", help="Optional hardware/GPU info")
    parser.add_argument(
        "--entry-html",
        default="",
        help="Relative path to interactive HTML entry point (e.g. index.html)",
    )
    parser.add_argument("--thumbnail", default="", help="Relative path to preview thumbnail")
    parser.add_argument("--notes", default="", help="Short summary shown on the showcase card")
    parser.add_argument("--suffix", help="Optional run suffix (e.g. 2 or v2)")
    parser.add_argument(
        "--auto-suffix",
        action="store_true",
        help="Automatically append -2, -3, ... if folder already exists",
    )
    parser.add_argument(
        "--no-readme",
        action="store_true",
        help="Skip updating prompt and root README tables",
    )
    parser.add_argument("--root", help="Override repository root directory (mainly for tests)")
    args = parser.parse_args(argv)

    root = repo_root(args.root)
    try:
        gen_dir = create_generation(
            root,
            args.prompt_slug,
            model=args.model,
            harness=args.harness,
            label=args.label,
            reasoning_effort=args.reasoning_effort,
            date=args.date,
            category=args.category,
            build_time_minutes=args.build_time_minutes,
            hardware=args.hardware,
            entry_html=args.entry_html,
            thumbnail=args.thumbnail,
            notes=args.notes,
            suffix=args.suffix,
            auto_suffix=args.auto_suffix,
            update_readmes=not args.no_readme,
        )
    except (ValueError, FileNotFoundError, FileExistsError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    rel = gen_dir.relative_to(root)
    print(f"Created generation scaffold: {rel}")
    print(f"  1. Copy deliverables into {rel}")
    print(f"  2. Update {rel / 'generation.json'} and {rel / 'NOTES.md'}")
    print("  3. Run: python scripts/validate.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
