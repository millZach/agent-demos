#!/usr/bin/env python3
"""Scaffold a new benchmark prompt under prompts/<slug>/.

Usage:
    python scripts/new_prompt.py <slug> [--title "Title"] [--summary "..."] [--category interactive-web]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    SLUG_RE,
    VALID_CATEGORIES,
    refresh_root_catalog,
    repo_root,
    slugify,
    title_from_slug,
)


def create_prompt(
    root: Path,
    raw_slug: str,
    *,
    title: str | None = None,
    summary: str | None = None,
    category: str = "interactive-web",
    update_readme: bool = True,
) -> Path:
    slug = slugify(raw_slug)
    if not slug or not SLUG_RE.match(slug):
        raise ValueError(f"Invalid prompt slug {raw_slug!r}; expected lowercase kebab-case.")
    if category not in VALID_CATEGORIES:
        raise ValueError(
            f"Invalid category {category!r}; choose from {', '.join(VALID_CATEGORIES)}."
        )

    prompt_dir = root / "prompts" / slug
    if prompt_dir.exists():
        raise FileExistsError(f"Prompt directory already exists: {prompt_dir}")

    resolved_title = (title or title_from_slug(slug)).strip()
    resolved_summary = (
        summary.strip()
        if summary and summary.strip()
        else f"Benchmark prompt for {resolved_title}."
    )

    templates_dir = root / "templates"
    preset_path = templates_dir / "presets" / f"{category}.md"
    prompt_tpl_path = preset_path if preset_path.exists() else templates_dir / "prompt.md"
    readme_tpl_path = templates_dir / "README.md"

    if prompt_tpl_path.exists():
        prompt_tpl = prompt_tpl_path.read_text(encoding="utf-8")
    else:
        prompt_tpl = "# {{TITLE}}\n\n## Goal\n{{SUMMARY}}\n"

    if readme_tpl_path.exists():
        readme_tpl = readme_tpl_path.read_text(encoding="utf-8")
    else:
        readme_tpl = (
            "# {{TITLE}}\n\n**Category:** `{{CATEGORY}}`  \n"
            "**Summary:** {{SUMMARY}}\n\n"
            "## Prompt\n\nRead [`prompt.md`](prompt.md).\n\n"
            "## Generations\n\n<!-- GENERATIONS:START -->\n<!-- GENERATIONS:END -->\n"
        )

    subs = {
        "{{TITLE}}": resolved_title,
        "{{SLUG}}": slug,
        "{{SUMMARY}}": resolved_summary,
        "{{CATEGORY}}": category,
    }
    for k, v in subs.items():
        prompt_tpl = prompt_tpl.replace(k, v)
        readme_tpl = readme_tpl.replace(k, v)

    (prompt_dir / "generations").mkdir(parents=True, exist_ok=True)
    (prompt_dir / "prompt.md").write_text(prompt_tpl, encoding="utf-8")
    (prompt_dir / "README.md").write_text(readme_tpl, encoding="utf-8")
    (prompt_dir / "generations" / ".gitkeep").write_text("", encoding="utf-8")

    if update_readme:
        refresh_root_catalog(root)

    return prompt_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a new benchmark prompt under prompts/<slug>/."
    )
    parser.add_argument("slug", help="Prompt folder slug (e.g. orbital-sandbox)")
    parser.add_argument("--title", help="Human-readable prompt title")
    parser.add_argument("--summary", help="One-line summary of what the prompt tests or builds")
    parser.add_argument(
        "--category",
        choices=VALID_CATEGORIES,
        default="interactive-web",
        help="Prompt category template preset (default: interactive-web)",
    )
    parser.add_argument(
        "--no-readme",
        action="store_true",
        help="Skip updating the catalog table in root README.md",
    )
    parser.add_argument("--root", help="Override repository root directory (mainly for tests)")
    args = parser.parse_args(argv)

    root = repo_root(args.root)
    try:
        prompt_dir = create_prompt(
            root,
            args.slug,
            title=args.title,
            summary=args.summary,
            category=args.category,
            update_readme=not args.no_readme,
        )
    except (ValueError, FileExistsError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    rel = prompt_dir.relative_to(root)
    print(f"Created prompt scaffold: {rel}")
    print(f"  1. Edit {rel / 'prompt.md'} with the exact prompt text.")
    print(
        f"  2. Add a generation: python scripts/new_generation.py {prompt_dir.name} "
        f"--model <model> --harness <harness>"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
