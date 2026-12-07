#!/usr/bin/env python3
"""Import an existing run folder (from Algo Attack, Model Gauntlet, or any scratch dir)
into prompts/<slug>/generations/<model>-<harness>/ cleanly and safely.

Automatically:
  - Creates the prompt scaffold if prompts/<slug>/ does not exist yet
  - Strips personal user paths and private hostnames from imported prompt/notes text
  - Copies playable HTML/SVG entry points, resized JPEG thumbnails/stills, and optional MP4
  - Writes generation.json and NOTES.md and refreshes README catalog tables

Usage:
    python scripts/import_run.py <source_dir> \
      --prompt <slug> --model <model-id> --harness <harness> \
      [--title "Title"] [--summary "..."] [--category interactive-web] \
      [--reasoning-effort high] [--date YYYY-MM-DD] [--include-video]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    VALID_CATEGORIES,
    refresh_prompt_readme,
    refresh_root_catalog,
    repo_root,
)
import new_generation  # noqa: E402
import new_prompt  # noqa: E402

SANITIZE_SUBS = [
    (r"[A-Za-z]:\\Users\\[^\\\s\"'`<>)]+", "<USER_HOME>"),
    (r"/home/[^/\s\"'`<>)]+", "~"),
    (r"/Users/[^/\s\"'`<>)]+", "~"),
    (r"D:\\Algo Attack\\", "<LOCAL_PROJECTS_DIR>/"),
    (r"D:\\Algo Attack", "<LOCAL_PROJECTS_DIR>"),
    (r"D:\\Model Gauntlet\\", "<GAUNTLET_DIR>/"),
    (r"D:\\Model Gauntlet", "<GAUNTLET_DIR>"),
    (r"D:\\Applications\\[^\s\"'`<>)]+", "<BLENDER_PATH>"),
    (r"https?://[^\s\"'`)]*\.ts\.net[^\s\"'`)]*", "<PRIVATE_PREVIEW_URL>"),
    (r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})\b", "<PRIVATE_IP>"),
    (r"\bssh\s+forge\b", "ssh <build-host>"),
    (r"\bon\s+forge\b", "on <build-host>"),
]


def sanitize_text(text: str) -> str:
    out = text
    for pat, repl in SANITIZE_SUBS:
        out = re.sub(pat, repl, out)
    return out.strip() + "\n"


def save_jpeg(src: Path, dest: Path, max_w: int = 1600, quality: int = 86) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image  # type: ignore

        with Image.open(src) as img:
            if img.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", img.size, (18, 20, 26))
                rgba = img.convert("RGBA")
                bg.paste(rgba, mask=rgba.split()[-1])
                img = bg
            else:
                img = img.convert("RGB")
            if img.width > max_w:
                new_h = max(1, round(img.height * max_w / img.width))
                img = img.resize((max_w, new_h), Image.Resampling.LANCZOS)
            img.save(dest, format="JPEG", quality=quality, optimize=True)
        return True
    except Exception:
        shutil.copy2(src, dest.with_suffix(src.suffix.lower() or ".png"))
        return False


def detect_entry(src_dir: Path) -> Path | None:
    for name in ("index.html", "drawing.html"):
        p = src_dir / name
        if p.is_file():
            return p
    for p in sorted(src_dir.glob("*.svg")):
        return p
    for p in sorted(src_dir.glob("*.html")):
        return p
    return None


def detect_thumb(src_dir: Path) -> Path | None:
    for name in (
        "thumbnail.png",
        "thumbnail.jpg",
        "hero.png",
        "target-impact.png",
        "target.png",
        "drawing-x.jpg",
        "drawing.png",
        "octopus.png",
        "contact-sheet.png",
        "contact_sheet.jpg",
    ):
        p = src_dir / name
        if p.is_file():
            return p
    return None


def detect_video(src_dir: Path, max_video_mb: float = 50.0) -> Path | None:
    for name in ("final.mp4", "turntable.mp4"):
        p = src_dir / name
        if p.is_file() and p.stat().st_size <= max_video_mb * 1048576:
            return p
    return None


def import_run(
    root: Path,
    src_dir: Path,
    *,
    prompt_slug: str,
    model: str,
    harness: str,
    title: str | None = None,
    summary: str | None = None,
    category: str = "interactive-web",
    label: str | None = None,
    reasoning_effort: str = "default",
    date: str | None = None,
    notes_summary: str = "",
    include_video: bool = False,
    suffix: str | None = None,
    auto_suffix: bool = False,
) -> Path:
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Source directory not found: {src_dir}")

    prompt_dir = root / "prompts" / prompt_slug
    if not prompt_dir.exists():
        private_prompt = root.parent / "agent-demos-private" / "prompts" / prompt_slug / "prompt.md"
        new_prompt.create_prompt(
            root,
            prompt_slug,
            title=title,
            summary=summary,
            category=category,
            update_readme=False,
        )
        for cand in (private_prompt, src_dir / "prompt.md", src_dir / "brief.md"):
            if cand.is_file():
                raw = cand.read_text(encoding="utf-8", errors="replace")
                idx = raw.find("## The brief")
                if idx < 0:
                    idx = raw.find("## The plan")
                body = raw[idx:] if idx >= 0 else raw
                heading = f"# {title or prompt_slug}\n\n" if not body.lstrip().startswith("#") else ""
                (prompt_dir / "prompt.md").write_text(
                    sanitize_text(heading + body), encoding="utf-8"
                )
                break

    gen_dir = new_generation.create_generation(
        root,
        prompt_slug,
        model=model,
        harness=harness,
        label=label,
        reasoning_effort=reasoning_effort,
        date=date or dt.date.today().isoformat(),
        category=category,
        notes=notes_summary,
        suffix=suffix,
        auto_suffix=auto_suffix,
        update_readmes=False,
    )

    meta = json.loads((gen_dir / "generation.json").read_text(encoding="utf-8"))

    entry = detect_entry(src_dir)
    if entry:
        shutil.copy2(entry, gen_dir / entry.name)
        meta["entry_html"] = entry.name

    thumb = detect_thumb(src_dir)
    if thumb:
        is_jpg = save_jpeg(thumb, gen_dir / "thumbnail.jpg", max_w=1400, quality=86)
        meta["thumbnail"] = "thumbnail.jpg" if is_jpg else f"thumbnail{thumb.suffix.lower()}"

    if include_video:
        vid = detect_video(src_dir)
        if vid:
            shutil.copy2(vid, gen_dir / vid.name)
            meta["media"] = [{"label": f"{vid.name}", "path": vid.name}]

    (gen_dir / "generation.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    notes_src = src_dir / "NOTES.md"
    if not notes_src.is_file():
        notes_src = src_dir / "REVIEW.md"
    if notes_src.is_file():
        existing = (gen_dir / "NOTES.md").read_text(encoding="utf-8")
        cleaned = sanitize_text(notes_src.read_text(encoding="utf-8", errors="replace"))
        # Defang workspace-local markdown links that weren't copied
        cleaned = re.sub(
            r"(!?)\[([^\]]+)\]\((?!https?:|mailto:|#|\.\./\.\./prompt\.md)([^)]+)\)",
            lambda m: f"`{m.group(3)}`" if m.group(1) == "!" else f"{m.group(2)} (`{m.group(3)}`)",
            cleaned,
        )
        (gen_dir / "NOTES.md").write_text(
            existing.rstrip() + "\n\n## Imported Run Notes\n\n" + cleaned,
            encoding="utf-8",
        )

    refresh_prompt_readme(prompt_dir)
    refresh_root_catalog(root)
    return gen_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Import an existing run directory into prompts/<slug>/generations/<model>-<harness>/."
    )
    parser.add_argument("source_dir", help="Path to existing run output directory")
    parser.add_argument("--prompt", required=True, help="Target prompt slug")
    parser.add_argument("--model", required=True, help="Model ID")
    parser.add_argument("--harness", required=True, help="Agent harness")
    parser.add_argument("--title", help="Prompt title (if creating a new prompt)")
    parser.add_argument("--summary", help="Prompt summary (if creating a new prompt)")
    parser.add_argument(
        "--category", choices=VALID_CATEGORIES, default="interactive-web", help="Benchmark category"
    )
    parser.add_argument("--label", help="Human-readable generation label")
    parser.add_argument("--reasoning-effort", default="default", help="Reasoning effort level")
    parser.add_argument("--date", help="ISO date YYYY-MM-DD")
    parser.add_argument("--notes", default="", help="Short card summary")
    parser.add_argument("--include-video", action="store_true", help="Copy final.mp4/turntable.mp4 if <= 50 MB")
    parser.add_argument("--suffix", help="Optional run suffix")
    parser.add_argument("--auto-suffix", action="store_true", help="Auto-increment suffix on collision")
    parser.add_argument("--root", help="Override repository root (for tests)")
    args = parser.parse_args(argv)

    root = repo_root(args.root)
    try:
        gen_dir = import_run(
            root,
            Path(args.source_dir),
            prompt_slug=args.prompt,
            model=args.model,
            harness=args.harness,
            title=args.title,
            summary=args.summary,
            category=args.category,
            label=args.label,
            reasoning_effort=args.reasoning_effort,
            date=args.date,
            notes_summary=args.notes,
            include_video=args.include_video,
            suffix=args.suffix,
            auto_suffix=args.auto_suffix,
        )
    except (FileNotFoundError, FileExistsError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Imported run -> {gen_dir.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
