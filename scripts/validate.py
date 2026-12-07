#!/usr/bin/env python3
"""Validate prompts/, generations/, skills/, metadata schemas, links, and public-repo safety.

Usage:
    python scripts/validate.py [--root PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    DATE_RE,
    GEN_NAME_RE,
    SLUG_RE,
    VALID_CATEGORIES,
    find_markdown_links,
    list_generation_dirs,
    list_prompt_dirs,
    parse_frontmatter,
    repo_root,
)

# Public-repo safety patterns: secrets, private IPs, and hardcoded personal user paths
SECRET_PATTERNS = [
    (
        "potential secret/API key",
        re.compile(
            r"(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|"
            r"AIza[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
        ),
    ),
    (
        "private LAN/Tailscale IP or hostname",
        re.compile(
            r"(?:\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b|"
            r"\b192\.168\.\d{1,3}\.\d{1,3}\b|\.ts\.net\b)",
            re.I,
        ),
    ),
    (
        "hardcoded local user path",
        re.compile(
            r"(?:[A-Za-z]:\\Users\\(?!<|your|user\b|username\b)[A-Za-z0-9._-]+\\|"
            r"/Users/(?!<|your|user\b|username\b)[A-Za-z0-9._-]+/|"
            r"/home/(?!<|your|user\b|username\b)[A-Za-z0-9._-]+/)"
        ),
    ),
]

SCANNABLE_TEXT_EXT = {
    ".md",
    ".txt",
    ".py",
    ".sh",
    ".ps1",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
    ".html",
    ".css",
    ".ini",
}


def is_external_url(target: str) -> bool:
    return bool(re.match(r"^(?:https?:|mailto:|tel:|data:|//)", target, re.I))


def safe_relative_file(base_dir: Path, rel_path: str) -> Path | None:
    """Resolve a relative path within base_dir, returning None if it escapes base_dir."""
    if not rel_path or rel_path.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", rel_path):
        return None
    resolved_base = base_dir.resolve()
    candidate = (resolved_base / rel_path).resolve()
    try:
        candidate.relative_to(resolved_base)
    except ValueError:
        return None
    return candidate


def check_markdown_links(md_path: Path, root: Path, errors: list[str]) -> None:
    text = md_path.read_text(encoding="utf-8", errors="replace")
    rel_md = md_path.relative_to(root).as_posix()
    for lineno, target in find_markdown_links(text):
        if target.startswith("#") or is_external_url(target):
            continue
        path_part = unquote(target.split("#", 1)[0].split("?", 1)[0]).strip()
        if not path_part:
            continue
        if path_part.startswith("/"):
            resolved = (root / path_part.lstrip("/")).resolve()
        else:
            resolved = (md_path.parent / path_part).resolve()
        try:
            resolved.relative_to(root.resolve())
        except ValueError:
            errors.append(f"{rel_md}:{lineno}: link escapes repository root: {target}")
            continue
        if not resolved.exists():
            errors.append(f"{rel_md}:{lineno}: broken relative link: {target}")


def check_text_safety(directory: Path, root: Path, errors: list[str]) -> None:
    if not directory.is_dir():
        return
    for path in sorted(directory.rglob("*")):
        if not path.is_file():
            continue
        if any(part in {".git", "__pycache__", "node_modules", ".venv"} for part in path.parts):
            continue
        if path.suffix.lower() not in SCANNABLE_TEXT_EXT:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root).as_posix()
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, pat in SECRET_PATTERNS:
                if pat.search(line):
                    errors.append(f"{rel}:{lineno}: {label} detected")


def git_tracked_files(root: Path) -> set[str]:
    """Return tracked POSIX paths in a git repo (used to tolerate sparse-checkout exclusions)."""
    try:
        proc = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return set(proc.stdout.split("\0")) - {""}
    except (OSError, subprocess.SubprocessError):
        return set()


def validate_generation(
    gen_dir: Path,
    root: Path,
    errors: list[str],
    tracked: set[str] | None = None,
) -> None:
    rel_dir = gen_dir.relative_to(root).as_posix()
    if not GEN_NAME_RE.match(gen_dir.name):
        errors.append(
            f"{rel_dir}: invalid generation folder name {gen_dir.name!r} "
            f"(use lowercase letters, digits, '.', '_', '-')"
        )

    meta_path = gen_dir / "generation.json"
    notes_path = gen_dir / "NOTES.md"

    if not meta_path.is_file():
        errors.append(f"{rel_dir}: missing required generation.json")
        return
    if not notes_path.is_file():
        errors.append(f"{rel_dir}: missing required NOTES.md")
    else:
        if not notes_path.read_text(encoding="utf-8", errors="replace").strip():
            errors.append(f"{rel_dir}/NOTES.md: file is empty")
        check_markdown_links(notes_path, root, errors)

    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{rel_dir}/generation.json: invalid JSON ({exc})")
        return

    if not isinstance(data, dict):
        errors.append(f"{rel_dir}/generation.json: root must be a JSON object")
        return

    for req in ("label", "model", "harness", "date"):
        val = data.get(req)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{rel_dir}/generation.json: missing or empty required field {req!r}")

    date_val = data.get("date")
    if isinstance(date_val, str) and date_val.strip() and not DATE_RE.match(date_val.strip()):
        errors.append(
            f"{rel_dir}/generation.json: 'date' must match YYYY-MM-DD (got {date_val!r})"
        )

    cat = data.get("category")
    if cat is not None and cat != "" and cat not in VALID_CATEGORIES:
        errors.append(
            f"{rel_dir}/generation.json: invalid 'category' {cat!r} "
            f"(expected one of {', '.join(VALID_CATEGORIES)})"
        )

    btm = data.get("build_time_minutes")
    if btm is not None and (isinstance(btm, bool) or not isinstance(btm, (int, float)) or btm < 0):
        errors.append(
            f"{rel_dir}/generation.json: 'build_time_minutes' must be a non-negative number or null"
        )

    for str_field in ("reasoning_effort", "hardware", "notes"):
        val = data.get(str_field)
        if val is not None and not isinstance(val, str):
            errors.append(f"{rel_dir}/generation.json: {str_field!r} must be a string")

    for file_field in ("entry_html", "thumbnail"):
        val = data.get(file_field)
        if val is None or val == "":
            continue
        if not isinstance(val, str):
            errors.append(f"{rel_dir}/generation.json: {file_field!r} must be a string")
            continue
        target = safe_relative_file(gen_dir, val)
        if target is None or not target.is_file():
            errors.append(
                f"{rel_dir}/generation.json: {file_field!r} points to missing or invalid file {val!r}"
            )

    stills = data.get("stills")
    if stills is not None:
        if not isinstance(stills, list):
            errors.append(f"{rel_dir}/generation.json: 'stills' must be a list")
        else:
            for item in stills:
                if not isinstance(item, str) or not item.strip():
                    errors.append(f"{rel_dir}/generation.json: 'stills' entries must be strings")
                    continue
                target = safe_relative_file(gen_dir, item)
                if target is None or not target.is_file():
                    errors.append(
                        f"{rel_dir}/generation.json: still file not found: {item!r}"
                    )

    media = data.get("media")
    if media is not None:
        if not isinstance(media, list):
            errors.append(f"{rel_dir}/generation.json: 'media' must be a list")
        else:
            for idx, entry in enumerate(media):
                if not isinstance(entry, dict):
                    errors.append(f"{rel_dir}/generation.json: media[{idx}] must be an object")
                    continue
                if not isinstance(entry.get("label"), str) or not entry["label"].strip():
                    errors.append(f"{rel_dir}/generation.json: media[{idx}].label is required")
                m_path = entry.get("path", "")
                m_url = entry.get("url", "")
                if not m_path and not m_url:
                    errors.append(
                        f"{rel_dir}/generation.json: media[{idx}] must set 'path' or 'url'"
                    )
                if m_path:
                    target = safe_relative_file(gen_dir, str(m_path))
                    rel_posix = (
                        target.relative_to(root.resolve()).as_posix()
                        if target is not None
                        else ""
                    )
                    in_tracked = bool(tracked and rel_posix in tracked)
                    if target is None or (not target.is_file() and not in_tracked):
                        errors.append(
                            f"{rel_dir}/generation.json: media[{idx}].path not found: {m_path!r}"
                        )
                if m_url and not is_external_url(str(m_url)):
                    errors.append(
                        f"{rel_dir}/generation.json: media[{idx}].url must be an http(s) URL: {m_url!r}"
                    )

    source_links = data.get("source_links")
    if source_links is not None:
        if not isinstance(source_links, list):
            errors.append(f"{rel_dir}/generation.json: 'source_links' must be a list")
        else:
            for idx, entry in enumerate(source_links):
                if not isinstance(entry, dict):
                    errors.append(
                        f"{rel_dir}/generation.json: source_links[{idx}] must be an object"
                    )
                    continue
                if not isinstance(entry.get("label"), str) or not entry["label"].strip():
                    errors.append(
                        f"{rel_dir}/generation.json: source_links[{idx}].label is required"
                    )
                url = entry.get("url")
                if not isinstance(url, str) or not url.strip():
                    errors.append(
                        f"{rel_dir}/generation.json: source_links[{idx}].url is required"
                    )
                elif not is_external_url(url):
                    target = safe_relative_file(gen_dir, url)
                    if target is None or not target.exists():
                        errors.append(
                            f"{rel_dir}/generation.json: source_links[{idx}].url not found: {url!r}"
                        )


def validate_skills(root: Path, errors: list[str]) -> int:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return 0

    skills_readme = skills_dir / "README.md"
    if skills_readme.is_file():
        check_markdown_links(skills_readme, root, errors)

    skill_dirs = sorted(
        p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")
    )
    for sdir in skill_dirs:
        rel = sdir.relative_to(root).as_posix()
        if not SLUG_RE.match(sdir.name):
            errors.append(f"{rel}: invalid skill folder name {sdir.name!r} (expected kebab-case)")
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{rel}: missing required SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        fm, body = parse_frontmatter(text)
        if not fm:
            errors.append(f"{rel}/SKILL.md: missing YAML frontmatter (--- ... ---)")
        else:
            if not fm.get("name", "").strip():
                errors.append(f"{rel}/SKILL.md: frontmatter missing required 'name'")
            elif fm["name"].strip() != sdir.name:
                errors.append(
                    f"{rel}/SKILL.md: frontmatter name {fm['name']!r} != folder {sdir.name!r}"
                )
            if not fm.get("description", "").strip():
                errors.append(f"{rel}/SKILL.md: frontmatter missing required 'description'")
        if not body.strip():
            errors.append(f"{rel}/SKILL.md: body content is empty")
        check_markdown_links(skill_md, root, errors)

    check_text_safety(skills_dir, root, errors)
    return len(skill_dirs)


def validate_repo(root: Path) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    stats = {"prompts": 0, "generations": 0, "skills": 0}

    root_readme = root / "README.md"
    if not root_readme.is_file():
        errors.append("README.md: missing repository root README.md")
    else:
        check_markdown_links(root_readme, root, errors)

    tracked = git_tracked_files(root)
    prompts_dir = root / "prompts"
    if not prompts_dir.is_dir():
        errors.append("prompts/: missing prompts directory")
    else:
        prompt_dirs = list_prompt_dirs(root)
        stats["prompts"] = len(prompt_dirs)
        for pdir in prompt_dirs:
            rel_p = pdir.relative_to(root).as_posix()
            if not SLUG_RE.match(pdir.name):
                errors.append(
                    f"{rel_p}: invalid prompt slug {pdir.name!r} (expected lowercase kebab-case)"
                )
            prompt_md = pdir / "prompt.md"
            readme_md = pdir / "README.md"
            gens_dir = pdir / "generations"

            if not prompt_md.is_file():
                errors.append(f"{rel_p}: missing required prompt.md")
            else:
                if not prompt_md.read_text(encoding="utf-8", errors="replace").strip():
                    errors.append(f"{rel_p}/prompt.md: file is empty")
                check_markdown_links(prompt_md, root, errors)

            if not readme_md.is_file():
                errors.append(f"{rel_p}: missing required README.md")
            else:
                if not readme_md.read_text(encoding="utf-8", errors="replace").strip():
                    errors.append(f"{rel_p}/README.md: file is empty")
                check_markdown_links(readme_md, root, errors)

            if not gens_dir.is_dir():
                errors.append(f"{rel_p}: missing required generations/ directory")
            else:
                gen_dirs = list_generation_dirs(pdir)
                stats["generations"] += len(gen_dirs)
                for gdir in gen_dirs:
                    validate_generation(gdir, root, errors, tracked)

        check_text_safety(prompts_dir, root, errors)

    stats["skills"] = validate_skills(root, errors)
    return errors, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate prompts, generations, skills, and links.")
    parser.add_argument("--root", help="Override repository root directory (mainly for tests)")
    args = parser.parse_args(argv)

    root = repo_root(args.root)
    errors, stats = validate_repo(root)
    if errors:
        print(f"Validation FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"Validation OK: {stats['prompts']} prompt(s), "
        f"{stats['generations']} generation(s), {stats['skills']} skill(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
