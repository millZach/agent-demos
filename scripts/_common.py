#!/usr/bin/env python3
"""Shared helpers for millZach/agent-demos scaffolding and validation scripts."""

from __future__ import annotations

import json
import re
from pathlib import Path

VALID_CATEGORIES = (
    "interactive-web",
    "3d-webgl",
    "video-blender",
    "coding-reasoning",
)

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
GEN_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CATALOG_START = "<!-- CATALOG:START -->"
CATALOG_END = "<!-- CATALOG:END -->"
GENERATIONS_START = "<!-- GENERATIONS:START -->"
GENERATIONS_END = "<!-- GENERATIONS:END -->"

SITE_BASE_URL = "https://millzach.github.io/agent-demos/"


def repo_root(override: str | Path | None = None) -> Path:
    if override is not None:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[1]


def slugify(text: str, *, allow_dots: bool = False) -> str:
    text = text.strip().lower()
    if allow_dots:
        text = re.sub(r"[^a-z0-9._-]+", "-", text)
        text = re.sub(r"-{2,}", "-", text).strip("-.")
    else:
        text = re.sub(r"[^a-z0-9]+", "-", text)
        text = re.sub(r"-{2,}", "-", text).strip("-")
    return text


def title_from_slug(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-") if part)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse minimal YAML frontmatter (key: value pairs) at the top of a Markdown file."""
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text

    meta: dict[str, str] = {}
    current_key: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z0-9_-]+\s*:", raw):
            key, val = raw.split(":", 1)
            key = key.strip()
            val = val.strip()
            if (val.startswith('"') and val.endswith('"')) or (
                val.startswith("'") and val.endswith("'")
            ):
                val = val[1:-1]
            meta[key] = val
            current_key = key
        elif current_key and raw.startswith((" ", "\t")):
            meta[current_key] = (meta[current_key] + " " + raw.strip()).strip()
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\r\n")
    return meta, body


def extract_prompt_meta(prompt_dir: Path) -> dict[str, str]:
    """Read title, category, and summary from prompts/<slug>/README.md or prompt.md."""
    slug = prompt_dir.name
    title = title_from_slug(slug)
    summary = ""
    category = "interactive-web"

    readme = prompt_dir / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8", errors="replace")
        m_title = re.search(r"^#\s+(.+)$", text, re.M)
        if m_title:
            title = m_title.group(1).strip()
        m_cat = re.search(r"\*\*Category:\*\*\s*`?([a-z0-9-]+)`?", text, re.I)
        if m_cat and m_cat.group(1).lower() in VALID_CATEGORIES:
            category = m_cat.group(1).lower()
        m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", text, re.M)
        if m_sum:
            summary = m_sum.group(1).strip()

    if not summary:
        prompt_md = prompt_dir / "prompt.md"
        if prompt_md.exists():
            for line in prompt_md.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip()
                if stripped and not stripped.startswith("#"):
                    summary = stripped[:160]
                    break
    return {"slug": slug, "title": title, "category": category, "summary": summary}


def list_prompt_dirs(root: Path) -> list[Path]:
    prompts_dir = root / "prompts"
    if not prompts_dir.is_dir():
        return []
    return sorted(
        p for p in prompts_dir.iterdir() if p.is_dir() and not p.name.startswith(".")
    )


def list_generation_dirs(prompt_dir: Path) -> list[Path]:
    gens_dir = prompt_dir / "generations"
    if not gens_dir.is_dir():
        return []
    return sorted(
        p for p in gens_dir.iterdir() if p.is_dir() and not p.name.startswith(".")
    )


def strip_fenced_code(markdown: str) -> str:
    """Remove fenced code blocks (``` or ~~~) and inline code spans before scanning links."""
    out: list[str] = []
    in_fence = False
    fence_char = ""
    for line in markdown.splitlines():
        stripped = line.lstrip()
        if not in_fence and (stripped.startswith("```") or stripped.startswith("~~~")):
            in_fence = True
            fence_char = stripped[:3]
            out.append("")
            continue
        if in_fence:
            if stripped.startswith(fence_char):
                in_fence = False
            out.append("")
            continue
        # Strip inline backtick code spans on this line
        cleaned = re.sub(r"`[^`]*`", "", line)
        out.append(cleaned)
    return "\n".join(out)


def find_markdown_links(markdown: str) -> list[tuple[int, str]]:
    """Return (line_number, target) pairs for Markdown links and images outside code blocks."""
    cleaned = strip_fenced_code(markdown)
    results: list[tuple[int, str]] = []
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
    for lineno, line in enumerate(cleaned.splitlines(), 1):
        for match in link_re.finditer(line):
            raw_target = match.group(1).strip()
            # Handle optional title: (path "title")
            if raw_target.startswith("<") and ">" in raw_target:
                target = raw_target[1 : raw_target.index(">")]
            else:
                target = raw_target.split()[0] if raw_target else ""
            if target:
                results.append((lineno, target))
    return results


def replace_marker_block(text: str, start: str, end: str, replacement: str) -> str:
    pattern = re.compile(
        re.escape(start) + r".*?" + re.escape(end),
        flags=re.S,
    )
    block = f"{start}\n{replacement.rstrip()}\n{end}"
    if pattern.search(text):
        return pattern.sub(lambda _: block, text, count=1)
    return text


def refresh_prompt_readme(prompt_dir: Path) -> None:
    """Rebuild the generations table between GENERATIONS markers in prompts/<slug>/README.md."""
    readme = prompt_dir / "README.md"
    if not readme.exists():
        return
    text = readme.read_text(encoding="utf-8")
    if GENERATIONS_START not in text or GENERATIONS_END not in text:
        return

    gen_dirs = list_generation_dirs(prompt_dir)
    header = (
        "| Model / Run | Harness | Reasoning Effort | Date | Live / Artifacts | Notes |\n"
        "|---|---|---|---|---|---|"
    )
    rows: list[str] = [header]
    if not gen_dirs:
        rows.append(
            f"| _No generations yet_ | — | — | — | — | "
            f"Run `python scripts/new_generation.py {prompt_dir.name} --model <model> --harness <harness>` |"
        )
    else:
        for gdir in gen_dirs:
            meta_file = gdir / "generation.json"
            meta: dict = {}
            if meta_file.exists():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    meta = {}
            label = str(meta.get("label") or gdir.name).replace("|", "\\|")
            harness = str(meta.get("harness") or "—").replace("|", "\\|")
            effort = str(meta.get("reasoning_effort") or "default").replace("|", "\\|")
            date = str(meta.get("date") or "—").replace("|", "\\|")
            notes = str(meta.get("notes") or "").replace("|", "\\|").replace("\n", " ")

            links = [f"[Folder](generations/{gdir.name}/)"]
            if (gdir / "NOTES.md").exists():
                links.append(f"[Notes](generations/{gdir.name}/NOTES.md)")
            entry_html = str(meta.get("entry_html") or "").strip()
            if entry_html:
                live_url = (
                    f"{SITE_BASE_URL}prompts/{prompt_dir.name}/generations/"
                    f"{gdir.name}/{entry_html.lstrip('./')}"
                )
                links.insert(0, f"[Live Demo]({live_url})")

            rows.append(
                f"| [{label}](generations/{gdir.name}/) | `{harness}` | `{effort}` | {date} | "
                f"{' · '.join(links)} | {notes} |"
            )

    updated = replace_marker_block(text, GENERATIONS_START, GENERATIONS_END, "\n".join(rows))
    readme.write_text(updated, encoding="utf-8")


def refresh_root_catalog(root: Path, site_url: str = SITE_BASE_URL) -> None:
    """Rebuild the prompt catalog table in root README.md between CATALOG markers."""
    readme = root / "README.md"
    if not readme.exists():
        return
    text = readme.read_text(encoding="utf-8")
    if CATALOG_START not in text or CATALOG_END not in text:
        return

    base = site_url.rstrip("/") + "/"
    prompt_dirs = list_prompt_dirs(root)
    header = (
        "| Prompt | What it tests / builds | Generations | Live Demo |\n"
        "|---|---|---:|---|"
    )
    rows: list[str] = [header]
    if not prompt_dirs:
        rows.append(
            f"| _No prompts published yet_ | _Run `python scripts/new_prompt.py <slug>` "
            f"to add the first benchmark prompt._ | 0 | [Showcase]({base}) |"
        )
    else:
        for pdir in prompt_dirs:
            info = extract_prompt_meta(pdir)
            gens = list_generation_dirs(pdir)
            title = info["title"].replace("|", "\\|")
            summary = (info["summary"] or "—").replace("|", "\\|").replace("\n", " ")
            live = f"[View Demo]({base}prompts/{pdir.name}/)"
            rows.append(
                f"| [{title}](prompts/{pdir.name}/) | {summary} | {len(gens)} | {live} |"
            )

    updated = replace_marker_block(text, CATALOG_START, CATALOG_END, "\n".join(rows))
    readme.write_text(updated, encoding="utf-8")
