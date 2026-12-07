#!/usr/bin/env python3
"""Static GitHub Pages site builder for millZach/agent-demos.

Reads prompts/ and skills/ from the repository and emits a sleek, responsive
static showcase site:
  - Interactive HTML/JS/CSS/SVG/WebGL demos are published directly under _site/
    with their local static assets (excluding large videos/3D archives).
  - Thumbnails and preview stills are resized/copied cleanly.
  - Exact prompt texts, generation metadata, build notes, source links, and
    external/repo media links are rendered into index.html and detail pages.
  - Works seamlessly both when prompts/ has 0 prompts (polished ready-to-populate
    landing page + Skills showcase) and when populated with many prompts/runs.

Usage:
    python .github/pages/build_site.py --out _site
    python .github/pages/build_site.py _site
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_REPO = "millZach/agent-demos"
DEFAULT_BRANCH = "main"
DEFAULT_SITE_URL = "https://millzach.github.io/agent-demos/"
DEFAULT_MAX_ASSET_MB = 15.0
MAX_TOTAL_SITE_MB = 900.0
THUMB_MAX_WIDTH = 720

NON_PAGE_DIRS = {
    "src",
    "source",
    "build",
    "dist-src",
    "tools",
    "node_modules",
    "tests",
    "checks",
    "work",
    "__pycache__",
}

# Large video / raw 3D source formats kept in repo or linked externally rather than copied to Pages.
SKIP_COPY_EXT = {
    ".mp4",
    ".mov",
    ".webm",
    ".mkv",
    ".avi",
    ".m4v",
    ".blend",
    ".blend1",
    ".fbx",
    ".usd",
    ".usda",
    ".usdc",
    ".usdz",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".rar",
    ".psd",
    ".exr",
}

ASSET_EXT = (
    "js|mjs|cjs|css|json|wav|mp3|m4a|ogg|flac|png|jpg|jpeg|webp|gif|svg|ico|"
    "glb|gltf|bin|hdr|ktx2|basis|woff2?|ttf|otf|wasm|txt|csv|html|glsl|vert|frag|wgsl"
)
QUOTED_PATH_RE = re.compile(
    r"""["'`]([^"'`\s<>()]+?\.(?:%s))(?:\?[^"'`\s]*)?(?:#[^"'`\s]*)?["'`]""" % ASSET_EXT,
    re.I,
)
SCANNABLE_EXT = {".html", ".htm", ".js", ".mjs", ".cjs", ".css", ".json"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

BARE_IMPORT_RE = re.compile(
    r"""(?:^|[;\n}])\s*import\s+(?:[\w$*{}\s,]+?\s+from\s+)?["'](?![./]|https?:|data:|//)[^"']+["']"""
    r"""|\bimport\(\s*["'](?![./]|https?:|data:|//)[^"']+["']\s*\)"""
)

CATEGORY_LABELS = {
    "interactive-web": "Interactive Web",
    "3d-webgl": "3D / WebGL",
    "video-blender": "Video / Blender",
    "coding-reasoning": "Coding / Reasoning",
}


# --------------------------------------------------------------------------- helpers


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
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


def title_from_slug(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-") if part)


def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def github_blob_url(repo: str, branch: str, rel_posix: str) -> str:
    return f"https://github.com/{repo}/blob/{branch}/{rel_posix.lstrip('/')}"


def github_tree_url(repo: str, branch: str, rel_posix: str) -> str:
    return f"https://github.com/{repo}/tree/{branch}/{rel_posix.lstrip('/')}"


def safe_rel_path(base_dir: Path, ref: str, *, boundary_dir: Path | None = None) -> Path | None:
    if not ref or re.match(r"^[a-z][a-z0-9+.-]*:|^//|^/|^#", ref, re.I):
        return None
    clean_ref = ref.split("#", 1)[0].split("?", 1)[0].strip()
    if not clean_ref:
        return None
    try:
        resolved_boundary = (boundary_dir or base_dir).resolve()
        candidate = (base_dir.resolve() / clean_ref).resolve()
        candidate.relative_to(resolved_boundary)
    except (ValueError, OSError):
        return None
    return candidate


def render_markdown_basic(md: str) -> str:
    """Lightweight dependency-free Markdown-to-HTML renderer for NOTES.md and SKILL.md."""
    lines = md.splitlines()
    out: list[str] = []
    in_code = False
    code_buf: list[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def inline_fmt(text: str) -> str:
        s = esc(text)
        # inline code
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        # links [label](url)
        def _link(m: re.Match[str]) -> str:
            label, url = m.group(1), m.group(2)
            if re.match(r"^(https?:|/|#|[a-zA-Z0-9._/-]+)", url):
                target = ' target="_blank" rel="noopener"' if url.startswith(("http://", "https://")) else ""
                return f'<a href="{url}"{target}>{label}</a>'
            return label

        s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
        return s

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            close_list()
            if not in_code:
                in_code = True
                code_buf = []
            else:
                out.append(f"<pre><code>{esc(chr(10).join(code_buf))}</code></pre>")
                in_code = False
                code_buf = []
            continue
        if in_code:
            code_buf.append(line)
            continue
        if not stripped:
            close_list()
            continue
        if stripped.startswith(("# ", "## ", "### ", "#### ")):
            close_list()
            level = len(stripped) - len(stripped.lstrip("#"))
            level = min(max(level, 1), 4)
            out.append(f"<h{level}>{inline_fmt(stripped[level:].strip())}</h{level}>")
            continue
        if re.match(r"^[-*+]\s+", stripped):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_fmt(re.sub(r'^[-*+]\\s+', '', stripped))}</li>")
            continue
        close_list()
        out.append(f"<p>{inline_fmt(stripped)}</p>")

    close_list()
    if in_code and code_buf:
        out.append(f"<pre><code>{esc(chr(10).join(code_buf))}</code></pre>")
    return "\n".join(out)


# --------------------------------------------------------------------------- static demo discovery


def check_static_playability(page_path: Path, gen_dir: Path) -> str | None:
    """Return a short reason if an HTML/SVG page cannot run statically, else None."""
    if page_path.suffix.lower() == ".svg":
        return None
    text = page_path.read_text(encoding="utf-8", errors="replace")
    for src in re.findall(r"""<script\b[^>]*\bsrc=["']([^"']+)["']""", text, re.I):
        if src.startswith("/") and not src.startswith("//"):
            return "loads scripts from site root and requires a build step"
        if re.search(r"\.(?:ts|tsx|jsx)(?:\?|$)", src, re.I):
            return "references TypeScript/JSX source and requires a build step"

    importmaps = re.findall(
        r"""<script\b[^>]*type=["']importmap["'][^>]*>(.*?)</script>""", text, re.I | re.S
    )
    for block in importmaps:
        try:
            imports = json.loads(block).get("imports", {})
        except (json.JSONDecodeError, AttributeError):
            continue
        if not isinstance(imports, dict):
            continue
        for target in imports.values():
            if not isinstance(target, str):
                continue
            if re.match(r"^(?:https?:|data:|//)", target, re.I):
                continue
            if target.startswith("/"):
                return "maps packages to root/node_modules and needs a build step"
            resolved = safe_rel_path(page_path.parent, target)
            if not target.endswith("/") and (resolved is None or not resolved.exists()):
                return "maps packages to local files not present in the generation folder"

    if not importmaps:
        for mod in re.findall(
            r"""<script\b[^>]*type=["']module["'][^>]*>(.*?)</script>""", text, re.I | re.S
        ):
            if BARE_IMPORT_RE.search(mod):
                return "uses bare ES module imports without an import map"

    return None


def collect_page_assets(
    page_path: Path,
    gen_dir: Path,
    max_asset_bytes: int,
) -> tuple[set[Path], list[tuple[Path, str]]]:
    """Walk quoted relative paths from an HTML page and its local JS/CSS files."""
    to_copy: set[Path] = set()
    skipped: list[tuple[Path, str]] = []
    seen: set[Path] = {page_path.resolve()}
    queue: list[Path] = [page_path.resolve()]

    while queue:
        current = queue.pop(0)
        if current.suffix.lower() not in SCANNABLE_EXT:
            continue
        try:
            text = current.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for match in QUOTED_PATH_RE.finditer(text):
            ref = match.group(1)
            candidate = safe_rel_path(current.parent, ref, boundary_dir=gen_dir)
            if candidate is None or not candidate.is_file():
                continue
            # Ensure asset stays within gen_dir
            try:
                candidate.relative_to(gen_dir.resolve())
            except ValueError:
                continue
            if candidate in seen:
                continue
            seen.add(candidate)

            ext = candidate.suffix.lower()
            if ext in SKIP_COPY_EXT:
                skipped.append((candidate, f"excluded media format ({ext})"))
                continue
            size = candidate.stat().st_size
            if size > max_asset_bytes:
                skipped.append(
                    (candidate, f"exceeds {max_asset_bytes / 1048576:.1f} MB Pages asset cap")
                )
                continue

            to_copy.add(candidate)
            if ext in SCANNABLE_EXT:
                queue.append(candidate)

    return to_copy, skipped


def discover_html_pages(gen_dir: Path, entry_html: str) -> tuple[list[Path], list[tuple[Path, str]]]:
    """Return (playable_pages, blocked_pages) inside a generation directory."""
    candidates: list[Path] = []
    if entry_html:
        explicit = safe_rel_path(gen_dir, entry_html)
        if explicit and explicit.is_file():
            candidates.append(explicit)

    for p in sorted(gen_dir.rglob("*.html")):
        rel_parts = set(p.relative_to(gen_dir).parts[:-1])
        if rel_parts & NON_PAGE_DIRS:
            continue
        resolved = p.resolve()
        if resolved not in [c.resolve() for c in candidates]:
            candidates.append(resolved)

    if not candidates:
        for p in sorted(gen_dir.glob("*.svg")):
            candidates.append(p.resolve())

    playable: list[Path] = []
    blocked: list[tuple[Path, str]] = []
    for page in candidates:
        reason = check_static_playability(page, gen_dir)
        if reason:
            blocked.append((page, reason))
        else:
            playable.append(page)
    return playable, blocked


def find_thumbnail(gen_dir: Path, meta: dict[str, Any]) -> Path | None:
    explicit = str(meta.get("thumbnail") or "").strip()
    if explicit:
        p = safe_rel_path(gen_dir, explicit)
        if p and p.is_file():
            return p
    for name in ("thumbnail.png", "thumbnail.jpg", "thumbnail.jpeg", "thumbnail.webp", "contact_sheet.jpg", "contact_sheet.png"):
        p = gen_dir / name
        if p.is_file():
            return p
    for still in meta.get("stills") or []:
        if isinstance(still, str):
            p = safe_rel_path(gen_dir, still)
            if p and p.is_file():
                return p
    stills_dir = gen_dir / "stills"
    if stills_dir.is_dir():
        for p in sorted(stills_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in IMAGE_EXT:
                return p
    return None


def make_thumbnail(src: Path, dest: Path) -> str | None:
    """Create a web-sized thumbnail at dest (using Pillow if available, else copying)."""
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
            if img.width > THUMB_MAX_WIDTH:
                new_h = max(1, round(img.height * THUMB_MAX_WIDTH / img.width))
                img = img.resize((THUMB_MAX_WIDTH, new_h), Image.Resampling.LANCZOS)
            out_path = dest.with_suffix(".jpg")
            img.save(out_path, format="JPEG", quality=84, optimize=True)
            return out_path.name
    except Exception:
        # Graceful fallback when Pillow is not installed or image is SVG/unusual
        fallback = dest.with_suffix(src.suffix.lower() or ".png")
        shutil.copy2(src, fallback)
        return fallback.name


# --------------------------------------------------------------------------- data loading


def load_prompts(
    root: Path,
    repo: str,
    branch: str,
    max_asset_bytes: int,
) -> list[dict[str, Any]]:
    prompts_root = root / "prompts"
    if not prompts_root.is_dir():
        return []

    prompts: list[dict[str, Any]] = []
    for pdir in sorted(p for p in prompts_root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        slug = pdir.name
        title = title_from_slug(slug)
        category = "interactive-web"
        summary = ""

        readme = pdir / "README.md"
        if readme.is_file():
            rtext = readme.read_text(encoding="utf-8", errors="replace")
            m_title = re.search(r"^#\s+(.+)$", rtext, re.M)
            if m_title:
                title = m_title.group(1).strip()
            m_cat = re.search(r"\*\*Category:\*\*\s*`?([a-z0-9-]+)`?", rtext, re.I)
            if m_cat and m_cat.group(1).lower() in CATEGORY_LABELS:
                category = m_cat.group(1).lower()
            m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", rtext, re.M)
            if m_sum:
                summary = m_sum.group(1).strip()

        prompt_md = pdir / "prompt.md"
        prompt_text = (
            prompt_md.read_text(encoding="utf-8", errors="replace").strip()
            if prompt_md.is_file()
            else ""
        )
        if not summary and prompt_text:
            for line in prompt_text.splitlines():
                s = line.strip()
                if s and not s.startswith("#"):
                    summary = s[:180]
                    break

        gens_dir = pdir / "generations"
        generations: list[dict[str, Any]] = []
        if gens_dir.is_dir():
            for gdir in sorted(
                g for g in gens_dir.iterdir() if g.is_dir() and not g.name.startswith(".")
            ):
                meta_path = gdir / "generation.json"
                meta: dict[str, Any] = {}
                if meta_path.is_file():
                    try:
                        meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    except json.JSONDecodeError:
                        meta = {}

                entry_html = str(meta.get("entry_html") or "").strip()
                playable, blocked = discover_html_pages(gdir, entry_html)

                assets_to_copy: set[Path] = set()
                skipped_assets: list[tuple[Path, str]] = []
                for page in playable:
                    assets_to_copy.add(page)
                    page_assets, page_skipped = collect_page_assets(page, gdir, max_asset_bytes)
                    assets_to_copy |= page_assets
                    skipped_assets.extend(page_skipped)

                # Also detect any large local media files directly in generation folder
                discovered_media: list[dict[str, str]] = []
                seen_media_keys: set[str] = set()
                for entry in meta.get("media") or []:
                    if not isinstance(entry, dict):
                        continue
                    label = str(entry.get("label") or "Media").strip()
                    m_url = str(entry.get("url") or "").strip()
                    m_path = str(entry.get("path") or "").strip()
                    if m_url:
                        discovered_media.append({"label": label, "url": m_url, "kind": "external"})
                        seen_media_keys.add(m_url)
                    elif m_path:
                        rel_repo = (gdir / m_path).relative_to(root).as_posix()
                        url = github_blob_url(repo, branch, rel_repo)
                        discovered_media.append({"label": label, "url": url, "kind": "repo"})
                        seen_media_keys.add(rel_repo)

                for f in sorted(gdir.iterdir()):
                    if f.is_file() and f.suffix.lower() in SKIP_COPY_EXT:
                        rel_repo = f.relative_to(root).as_posix()
                        if rel_repo not in seen_media_keys:
                            size_mb = f.stat().st_size / 1048576
                            discovered_media.append(
                                {
                                    "label": f"{f.name} ({size_mb:.1f} MB)",
                                    "url": github_blob_url(repo, branch, rel_repo),
                                    "kind": "repo",
                                }
                            )
                            seen_media_keys.add(rel_repo)

                # Stills (small images under max_asset_bytes)
                still_paths: list[Path] = []
                for s in meta.get("stills") or []:
                    if isinstance(s, str):
                        sp = safe_rel_path(gdir, s)
                        if sp and sp.is_file() and sp.stat().st_size <= max_asset_bytes:
                            still_paths.append(sp)
                if not still_paths and (gdir / "stills").is_dir():
                    for sp in sorted((gdir / "stills").iterdir()):
                        if (
                            sp.is_file()
                            and sp.suffix.lower() in IMAGE_EXT
                            and sp.stat().st_size <= max_asset_bytes
                        ):
                            still_paths.append(sp)

                # Source links
                source_links: list[dict[str, str]] = []
                for item in meta.get("source_links") or []:
                    if not isinstance(item, dict):
                        continue
                    s_label = str(item.get("label") or "").strip()
                    s_url = str(item.get("url") or "").strip()
                    if not s_label or not s_url:
                        continue
                    if not re.match(r"^https?://", s_url, re.I):
                        local = safe_rel_path(gdir, s_url)
                        if local and local.exists():
                            rel_repo = local.relative_to(root).as_posix()
                            s_url = (
                                github_tree_url(repo, branch, rel_repo)
                                if local.is_dir()
                                else github_blob_url(repo, branch, rel_repo)
                            )
                    source_links.append({"label": s_label, "url": s_url})

                notes_md = gdir / "NOTES.md"
                notes_text = (
                    notes_md.read_text(encoding="utf-8", errors="replace").strip()
                    if notes_md.is_file()
                    else ""
                )

                rel_gdir = gdir.relative_to(root).as_posix()
                generations.append(
                    {
                        "name": gdir.name,
                        "dir": gdir,
                        "rel_dir": rel_gdir,
                        "github_url": github_tree_url(repo, branch, rel_gdir),
                        "label": str(meta.get("label") or gdir.name),
                        "model": str(meta.get("model") or ""),
                        "harness": str(meta.get("harness") or ""),
                        "reasoning_effort": str(meta.get("reasoning_effort") or "default"),
                        "date": str(meta.get("date") or ""),
                        "category": str(meta.get("category") or category),
                        "build_time_minutes": meta.get("build_time_minutes"),
                        "hardware": str(meta.get("hardware") or ""),
                        "notes": str(meta.get("notes") or ""),
                        "notes_md": notes_text,
                        "playable_pages": [p.relative_to(root).as_posix() for p in playable],
                        "blocked_pages": [
                            (p.relative_to(root).as_posix(), why) for p, why in blocked
                        ],
                        "copy_files": sorted(assets_to_copy),
                        "skipped_assets": [
                            (p.relative_to(root).as_posix(), why) for p, why in skipped_assets
                        ],
                        "thumb_src": find_thumbnail(gdir, meta),
                        "thumb_rel": "",
                        "still_srcs": still_paths,
                        "still_rels": [],
                        "media": discovered_media,
                        "source_links": source_links,
                    }
                )

        rel_pdir = pdir.relative_to(root).as_posix()
        prompts.append(
            {
                "slug": slug,
                "title": title,
                "category": category,
                "category_label": CATEGORY_LABELS.get(category, category),
                "summary": summary,
                "prompt_text": prompt_text,
                "github_url": github_tree_url(repo, branch, rel_pdir),
                "prompt_github_url": github_blob_url(repo, branch, f"{rel_pdir}/prompt.md"),
                "generations": generations,
            }
        )

    return prompts


def load_skills(root: Path, repo: str, branch: str) -> list[dict[str, Any]]:
    skills_root = root / "skills"
    if not skills_root.is_dir():
        return []

    skills: list[dict[str, Any]] = []
    for sdir in sorted(p for p in skills_root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            continue
        raw = skill_md.read_text(encoding="utf-8", errors="replace")
        fm, body = parse_frontmatter(raw)
        name = fm.get("name", sdir.name).strip() or sdir.name
        desc = fm.get("description", "").strip()
        arg_hint = fm.get("argument-hint", "").strip()

        docs = sorted(
            f.name for f in sdir.iterdir() if f.is_file() and f.suffix.lower() == ".md" and f.name != "SKILL.md"
        )
        script_files = []
        for sub in ("scripts", "tools"):
            subdir = sdir / sub
            if subdir.is_dir():
                for f in sorted(subdir.iterdir()):
                    if f.is_file() and not f.name.startswith("."):
                        script_files.append(f"{sub}/{f.name}")

        # Optional preview image inside skill (e.g. examples/ or refs/sheet-*.jpg)
        preview_src: Path | None = None
        for candidate in [
            sdir / "examples" / "gt3rs" / "front-three-quarter.jpg",
            sdir / "refs" / "sheet-hands.jpg",
            sdir / "refs" / "sheet-self-portraits.jpg",
        ]:
            if candidate.is_file():
                preview_src = candidate
                break

        rel_sdir = sdir.relative_to(root).as_posix()
        skills.append(
            {
                "name": name,
                "slug": sdir.name,
                "description": desc,
                "argument_hint": arg_hint,
                "body": body,
                "docs": docs,
                "scripts": script_files,
                "preview_src": preview_src,
                "preview_rel": "",
                "github_url": github_tree_url(repo, branch, rel_sdir),
                "skill_md_url": github_blob_url(repo, branch, f"{rel_sdir}/SKILL.md"),
            }
        )
    return skills


# --------------------------------------------------------------------------- HTML rendering

BASE_CSS = """
:root {
  --bg: #0b0e14;
  --bg-elev: #121722;
  --surface: #171d2b;
  --surface-hover: #1d2536;
  --border: #263044;
  --text: #eef2f9;
  --muted: #98a4bc;
  --accent: #6aa9ff;
  --accent-strong: #468eff;
  --accent-ink: #071224;
  --chip: #1e273a;
  --good: #34d399;
  --warn: #fbbf24;
  --shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
  --radius: 14px;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --sans: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
[data-theme="light"] {
  --bg: #f6f8fc;
  --bg-elev: #ffffff;
  --surface: #ffffff;
  --surface-hover: #f0f4fb;
  --border: #dce3f0;
  --text: #111827;
  --muted: #52607a;
  --accent: #2563eb;
  --accent-strong: #1d4ed8;
  --accent-ink: #ffffff;
  --chip: #edf2fb;
  --good: #059669;
  --warn: #d97706;
  --shadow: 0 10px 26px rgba(15, 23, 42, 0.08);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: var(--sans);
  background: var(--bg);
  color: var(--text);
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 24px; }
header.hero {
  background: radial-gradient(1200px 420px at 15% -20%, rgba(106,169,255,0.18), transparent 60%),
              linear-gradient(180deg, var(--bg-elev), var(--bg));
  border-bottom: 1px solid var(--border);
  padding: 36px 0 32px;
}
.topbar {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  margin-bottom: 22px; flex-wrap: wrap;
}
.brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 15px; color: var(--text); }
.brand-dot {
  width: 10px; height: 10px; border-radius: 99px; background: var(--accent);
  box-shadow: 0 0 12px var(--accent);
}
.top-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.hero h1 { margin: 0 0 10px; font-size: clamp(28px, 4vw, 42px); letter-spacing: -0.025em; line-height: 1.12; }
.hero p.lead { margin: 0; max-width: 720px; color: var(--muted); font-size: 16px; }
.stats {
  display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px;
}
.stat {
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
  padding: 8px 14px; font-size: 13px; color: var(--muted);
}
.stat strong { color: var(--text); font-size: 15px; margin-right: 5px; }
.toolbar {
  position: sticky; top: 0; z-index: 20;
  background: color-mix(in srgb, var(--bg) 88%, transparent);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border);
  padding: 14px 0;
}
.toolbar-inner { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.search {
  flex: 1 1 260px; min-width: 200px;
  background: var(--surface); color: var(--text);
  border: 1px solid var(--border); border-radius: 10px;
  padding: 9px 14px; font-size: 14px; outline: none;
}
.search:focus { border-color: var(--accent); }
.pills { display: flex; gap: 8px; flex-wrap: wrap; }
.pill {
  background: var(--chip); color: var(--muted); border: 1px solid var(--border);
  border-radius: 999px; padding: 6px 13px; font-size: 13px; cursor: pointer;
  font-family: inherit; transition: all .15s;
}
.pill:hover { color: var(--text); border-color: var(--accent); }
.pill.active { background: var(--accent); color: var(--accent-ink); border-color: transparent; font-weight: 600; }
.btn {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 500; padding: 7px 13px; border-radius: 9px;
  background: var(--chip); color: var(--text); border: 1px solid var(--border);
  cursor: pointer; text-decoration: none; font-family: inherit; transition: border-color .15s, transform .12s;
}
.btn:hover { border-color: var(--accent); text-decoration: none; }
.btn.primary { background: var(--accent); color: var(--accent-ink); border-color: transparent; font-weight: 600; }
.btn.primary:hover { background: var(--accent-strong); }
section.block { padding: 36px 0 8px; }
.section-head {
  display: flex; align-items: baseline; justify-content: space-between; gap: 16px;
  flex-wrap: wrap; margin-bottom: 16px;
}
.section-head h2 { margin: 0; font-size: 24px; letter-spacing: -0.015em; }
.badge {
  display: inline-flex; align-items: center; font-size: 12px; font-weight: 600;
  padding: 3px 10px; border-radius: 999px; background: var(--chip);
  border: 1px solid var(--border); color: var(--accent);
}
.badge.muted { color: var(--muted); font-weight: 500; }
.prompt-box {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 18px 20px; margin-bottom: 24px;
}
.prompt-box details { margin-top: 12px; }
.prompt-box summary { cursor: pointer; color: var(--accent); font-size: 14px; font-weight: 600; }
pre.prompt-pre, .prose pre {
  background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
  padding: 14px 16px; overflow-x: auto; font-family: var(--mono); font-size: 13px;
  white-space: pre-wrap; word-break: break-word; color: var(--text);
}
.grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
  gap: 18px;
}
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
  overflow: hidden; display: flex; flex-direction: column; box-shadow: var(--shadow);
  transition: transform .15s, border-color .15s;
}
.card:hover { transform: translateY(-2px); border-color: color-mix(in srgb, var(--accent) 55%, var(--border)); }
.media {
  position: relative; display: block; aspect-ratio: 16 / 9; background: var(--chip);
  overflow: hidden; border-bottom: 1px solid var(--border);
}
.media img { width: 100%; height: 100%; object-fit: cover; display: block; }
.media-placeholder {
  width: 100%; height: 100%; display: grid; place-items: center;
  background: radial-gradient(circle at 25% 25%, rgba(106,169,255,0.22), transparent 60%), var(--chip);
  color: var(--muted); font-size: 13px; font-family: var(--mono); padding: 16px; text-align: center;
}
.media-tag {
  position: absolute; top: 10px; left: 10px; font-size: 11px; font-weight: 600;
  padding: 3px 9px; border-radius: 999px; background: rgba(7, 12, 22, 0.78); color: #fff;
}
.card-body { padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 10px; flex: 1; }
.card-body h3 { margin: 0; font-size: 17px; }
.meta-row { display: flex; flex-wrap: wrap; gap: 6px; }
.meta-chip {
  font-size: 12px; font-family: var(--mono); padding: 2px 8px; border-radius: 6px;
  background: var(--chip); color: var(--muted); border: 1px solid var(--border);
}
.notes-text { margin: 0; font-size: 14px; color: var(--muted); }
.card-actions { margin-top: auto; padding-top: 8px; display: flex; flex-wrap: wrap; gap: 8px; }
.empty-panel {
  background: var(--surface); border: 1px dashed var(--border); border-radius: var(--radius);
  padding: 28px; display: grid; gap: 14px;
}
.empty-panel h2 { margin: 0; font-size: 22px; }
.empty-panel p { margin: 0; color: var(--muted); max-width: 720px; }
.cmd-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }
.cmd-card {
  background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px;
}
.cmd-card h3 { margin: 0 0 8px; font-size: 14px; color: var(--accent); }
.cmd-card code { font-family: var(--mono); font-size: 12.5px; color: var(--text); white-space: pre-wrap; word-break: break-word; }
.stills-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; margin-top: 12px;
}
.stills-grid img {
  width: 100%; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 8px; border: 1px solid var(--border);
}
.prose { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 24px 28px; }
.prose h1, .prose h2, .prose h3 { margin-top: 1.4em; }
.prose h1:first-child, .prose h2:first-child { margin-top: 0; }
.prose code { font-family: var(--mono); font-size: 0.9em; background: var(--chip); padding: 2px 5px; border-radius: 5px; }
.prose pre code { background: none; padding: 0; }
footer {
  margin-top: 56px; padding: 28px 0 44px; border-top: 1px solid var(--border);
  color: var(--muted); font-size: 13px;
}
@media (max-width: 600px) {
  .wrap { padding: 0 16px; }
  .prose { padding: 18px; }
}
"""

THEME_SCRIPT = """
<script>
(function() {
  const saved = localStorage.getItem('agent-demos-theme');
  const preferred = window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  const theme = saved || preferred;
  document.documentElement.setAttribute('data-theme', theme);
  window.toggleTheme = function() {
    const next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('agent-demos-theme', next);
  };
  window.copyText = function(id, btn) {
    const el = document.getElementById(id);
    if (!el || !navigator.clipboard) return;
    navigator.clipboard.writeText(el.textContent || '').then(() => {
      const orig = btn.textContent;
      btn.textContent = 'Copied!';
      setTimeout(() => btn.textContent = orig, 1400);
    });
  };
})();
</script>
"""


def page_shell(title: str, body: str, repo: str, branch: str, root_rel: str = "./") -> str:
    gh_url = f"https://github.com/{repo}"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <style>{BASE_CSS}</style>
</head>
<body>
{body}
<footer>
  <div class="wrap">
    Built automatically from <a href="{esc(gh_url)}" target="_blank" rel="noopener">{esc(repo)}</a> ({esc(branch)}).
    Interactive web demos run directly in your browser; large videos and raw source scenes live in the repository.
  </div>
</footer>
{THEME_SCRIPT}
</body>
</html>
"""


def render_generation_card(
    prompt: dict[str, Any],
    gen: dict[str, Any],
    prefix: str = "",
) -> str:
    primary_demo = gen["playable_pages"][0] if gen["playable_pages"] else ""
    demo_href = f"{prefix}{primary_demo}" if primary_demo else ""
    notes_href = f"{prefix}prompts/{prompt['slug']}/generations/{gen['name']}/notes.html"

    # Media header
    if gen["thumb_rel"]:
        media_inner = f'<img src="{esc(prefix + gen["thumb_rel"])}" alt="{esc(gen["label"])}" loading="lazy">'
    else:
        placeholder_label = (
            "Interactive Demo"
            if primary_demo
            else (CATEGORY_LABELS.get(gen["category"], gen["category"]))
        )
        media_inner = f'<div class="media-placeholder">{esc(placeholder_label)}<br>{esc(gen["model"] or gen["name"])}</div>'

    tag_text = "Live Demo" if primary_demo else ("Media / Video" if gen["media"] else "Source / Notes")
    if demo_href:
        media_html = (
            f'<a class="media" href="{esc(demo_href)}" target="_blank" rel="noopener">'
            f'{media_inner}<span class="media-tag">{esc(tag_text)}</span></a>'
        )
    else:
        media_html = (
            f'<a class="media" href="{esc(notes_href)}">'
            f'{media_inner}<span class="media-tag">{esc(tag_text)}</span></a>'
        )

    chips = []
    if gen["model"]:
        chips.append(f'<span class="meta-chip">{esc(gen["model"])}</span>')
    if gen["harness"]:
        chips.append(f'<span class="meta-chip">{esc(gen["harness"])}</span>')
    if gen["reasoning_effort"]:
        chips.append(f'<span class="meta-chip">effort: {esc(gen["reasoning_effort"])}</span>')
    if gen["date"]:
        chips.append(f'<span class="meta-chip">{esc(gen["date"])}</span>')
    if gen["build_time_minutes"] is not None:
        chips.append(f'<span class="meta-chip">{esc(gen["build_time_minutes"])} min</span>')
    if gen["hardware"]:
        chips.append(f'<span class="meta-chip">{esc(gen["hardware"])}</span>')

    actions = []
    if demo_href:
        actions.append(
            f'<a class="btn primary" href="{esc(demo_href)}" target="_blank" rel="noopener">Launch Demo ↗</a>'
        )
    for idx, extra_page in enumerate(gen["playable_pages"][1:], 2):
        page_name = PurePosixPath(extra_page).name
        actions.append(
            f'<a class="btn" href="{esc(prefix + extra_page)}" target="_blank" rel="noopener">{esc(page_name)} ↗</a>'
        )
    for m in gen["media"]:
        actions.append(
            f'<a class="btn" href="{esc(m["url"])}" target="_blank" rel="noopener">Media: {esc(m["label"])} ↗</a>'
        )
    for s in gen["source_links"]:
        actions.append(
            f'<a class="btn" href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["label"])} ↗</a>'
        )
    actions.append(f'<a class="btn" href="{esc(notes_href)}">Notes</a>')
    actions.append(
        f'<a class="btn" href="{esc(gen["github_url"])}" target="_blank" rel="noopener">GitHub ↗</a>'
    )

    notes_html = f'<p class="notes-text">{esc(gen["notes"])}</p>' if gen["notes"] else ""
    blocked_html = ""
    if gen["blocked_pages"] and not gen["playable_pages"]:
        blocked_html = (
            f'<p class="notes-text"><em>Static preview unavailable: {esc(gen["blocked_pages"][0][1])}.</em></p>'
        )

    return f"""<article class="card">
  {media_html}
  <div class="card-body">
    <h3>{esc(gen["label"])}</h3>
    <div class="meta-row">{"".join(chips)}</div>
    {notes_html}
    {blocked_html}
    <div class="card-actions">{"".join(actions)}</div>
  </div>
</article>"""


def render_skill_card(skill: dict[str, Any]) -> str:
    detail_href = f"skills/{skill['slug']}/index.html"
    if skill["preview_rel"]:
        media_html = (
            f'<a class="media" href="{esc(detail_href)}">'
            f'<img src="{esc(skill["preview_rel"])}" alt="{esc(skill["name"])}" loading="lazy">'
            f'<span class="media-tag">Skill</span></a>'
        )
    else:
        media_html = (
            f'<a class="media" href="{esc(detail_href)}">'
            f'<div class="media-placeholder">SKILL.md<br>/{esc(skill["name"])}</div>'
            f'<span class="media-tag">Skill</span></a>'
        )

    chips = [f'<span class="meta-chip">/{esc(skill["name"])}</span>']
    if skill["docs"]:
        chips.append(f'<span class="meta-chip">{len(skill["docs"]) + 1} docs</span>')
    if skill["scripts"]:
        chips.append(f'<span class="meta-chip">{len(skill["scripts"])} scripts/tools</span>')

    return f"""<article class="card skill-card" data-search="{esc((skill['name'] + ' ' + skill['description']).lower())}">
  {media_html}
  <div class="card-body">
    <h3>{esc(skill["name"])}</h3>
    <div class="meta-row">{"".join(chips)}</div>
    <p class="notes-text">{esc(skill["description"])}</p>
    <div class="card-actions">
      <a class="btn primary" href="{esc(detail_href)}">Read Skill</a>
      <a class="btn" href="{esc(skill["github_url"])}" target="_blank" rel="noopener">GitHub Folder ↗</a>
    </div>
  </div>
</article>"""


def render_index(
    prompts: list[dict[str, Any]],
    skills: list[dict[str, Any]],
    repo: str,
    branch: str,
) -> str:
    gh_url = f"https://github.com/{repo}"
    total_gens = sum(len(p["generations"]) for p in prompts)
    total_live = sum(len(g["playable_pages"]) for p in prompts for g in p["generations"])

    prompt_sections: list[str] = []
    if not prompts:
        prompt_sections.append(
            """<section class="block" id="prompts">
  <div class="empty-panel">
    <span class="badge">Ready for Benchmarks</span>
    <h2>Showcase Ready — Add Your First Prompt</h2>
    <p>This site automatically discovers every prompt under <code>prompts/&lt;slug&gt;/</code>, publishes playable HTML/JS/WebGL/SVG demos directly to GitHub Pages, and links large videos and raw renders cleanly to GitHub.</p>
    <div class="cmd-grid">
      <div class="cmd-card">
        <h3>1. Scaffold a new prompt</h3>
        <code>python scripts/new_prompt.py orbital-sandbox --title "Orbital Sandbox" --summary "Interactive 3D N-body gravity toy" --category 3d-webgl</code>
      </div>
      <div class="cmd-card">
        <h3>2. Record a model generation</h3>
        <code>python scripts/new_generation.py orbital-sandbox --model claude-sonnet-4 --harness claude-code --reasoning-effort high --entry-html index.html</code>
      </div>
    </div>
  </div>
</section>"""
        )
    else:
        for p in prompts:
            search_blob = " ".join(
                [
                    p["slug"],
                    p["title"],
                    p["category"],
                    p["summary"],
                    *[
                        f"{g['label']} {g['model']} {g['harness']} {g['reasoning_effort']} {g['notes']}"
                        for g in p["generations"]
                    ],
                ]
            ).lower()
            cards = "".join(render_generation_card(p, g, prefix="") for g in p["generations"])
            if not cards:
                cards = (
                    '<div class="empty-panel"><p>No model generations recorded yet for this prompt. '
                    f'Run <code>python scripts/new_generation.py {esc(p["slug"])} --model &lt;model&gt; --harness &lt;harness&gt;</code>.</p></div>'
                )
            pid = f"prompt-code-{p['slug']}"
            prompt_sections.append(
                f"""<section class="block prompt-section" data-category="{esc(p['category'])}" data-search="{esc(search_blob)}">
  <div class="prompt-box">
    <div class="section-head">
      <div>
        <h2><a href="prompts/{esc(p['slug'])}/index.html">{esc(p['title'])}</a></h2>
        <p class="notes-text">{esc(p['summary'])}</p>
      </div>
      <div class="top-actions">
        <span class="badge">{esc(p['category_label'])}</span>
        <span class="badge muted">{len(p['generations'])} run(s)</span>
        <a class="btn" href="prompts/{esc(p['slug'])}/index.html">Prompt Page</a>
        <a class="btn" href="{esc(p['github_url'])}" target="_blank" rel="noopener">GitHub ↗</a>
      </div>
    </div>
    <details>
      <summary>View exact prompt text</summary>
      <div style="margin-top:10px; display:flex; justify-content:flex-end;">
        <button class="btn" type="button" onclick="copyText('{esc(pid)}', this)">Copy Prompt</button>
      </div>
      <pre class="prompt-pre" id="{esc(pid)}">{esc(p['prompt_text'])}</pre>
    </details>
  </div>
  <div class="grid">{cards}</div>
</section>"""
            )

    skills_html = ""
    if skills:
        skill_cards = "".join(render_skill_card(s) for s in skills)
        skills_html = f"""<section class="block" id="skills">
  <div class="section-head">
    <div>
      <h2>Agent Skills</h2>
      <p class="notes-text">Reusable workflows authored by Zach for Blender vehicle modeling, 3D video production, and procedural canvas drawing.</p>
    </div>
    <a class="btn" href="{esc(github_tree_url(repo, branch, 'skills'))}" target="_blank" rel="noopener">Browse skills/ on GitHub ↗</a>
  </div>
  <div class="grid">{skill_cards}</div>
</section>"""

    filter_bar = ""
    if prompts:
        present_cats = sorted({p["category"] for p in prompts})
        cat_buttons = ['<button class="pill active" data-cat="all" type="button">All</button>']
        for c in present_cats:
            cat_buttons.append(
                f'<button class="pill" data-cat="{esc(c)}" type="button">{esc(CATEGORY_LABELS.get(c, c))}</button>'
            )
        filter_bar = f"""<div class="toolbar">
  <div class="wrap toolbar-inner">
    <input id="q" class="search" type="search" placeholder="Filter by prompt, model, harness, or skill…" aria-label="Filter demos">
    <div class="pills">{"".join(cat_buttons)}</div>
    <span id="filter-count" class="notes-text"></span>
  </div>
</div>"""

    filter_script = """<script>
(function() {
  const q = document.getElementById('q');
  const count = document.getElementById('filter-count');
  const sections = [...document.querySelectorAll('.prompt-section')];
  const pills = [...document.querySelectorAll('.pill')];
  let activeCat = 'all';
  function apply() {
    const words = (q ? q.value : '').toLowerCase().trim().split(/\\s+/).filter(Boolean);
    let visible = 0;
    for (const s of sections) {
      const catOk = activeCat === 'all' || s.dataset.category === activeCat;
      const textOk = words.every(w => (s.dataset.search || '').includes(w));
      const show = catOk && textOk;
      s.hidden = !show;
      if (show) visible++;
    }
    if (count) {
      count.textContent = (words.length || activeCat !== 'all')
        ? visible + ' of ' + sections.length + ' prompts'
        : '';
    }
  }
  if (q) q.addEventListener('input', apply);
  for (const p of pills) {
    p.addEventListener('click', () => {
      activeCat = p.dataset.cat;
      pills.forEach(x => x.classList.toggle('active', x === p));
      apply();
    });
  }
})();
</script>"""

    body = f"""<header class="hero">
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="./"><span class="brand-dot"></span><span>millZach / agent-demos</span></a>
      <div class="top-actions">
        <a class="btn" href="#skills">Skills ({len(skills)})</a>
        <a class="btn" href="{esc(gh_url)}" target="_blank" rel="noopener">GitHub Repo ↗</a>
        <button class="btn" type="button" onclick="toggleTheme()">Theme</button>
      </div>
    </div>
    <h1>Agent Demos &amp; Skills</h1>
    <p class="lead">Fixed prompts for evaluating AI coding and creative agents, side-by-side model outputs, and reusable agent skills. Every model receives the exact prompt verbatim so you can launch demos and compare results directly.</p>
    <div class="stats">
      <div class="stat"><strong>{len(prompts)}</strong>Prompts</div>
      <div class="stat"><strong>{total_gens}</strong>Generations</div>
      <div class="stat"><strong>{total_live}</strong>Playable Web Demos</div>
      <div class="stat"><strong>{len(skills)}</strong>Agent Skills</div>
    </div>
  </div>
</header>
{filter_bar}
<main class="wrap">
  {"".join(prompt_sections)}
  {skills_html}
</main>
{filter_script if prompts else ""}
"""
    return page_shell("Agent Demos — millZach", body, repo, branch)


def render_prompt_detail(prompt: dict[str, Any], repo: str, branch: str) -> str:
    prefix = "../../"
    cards = "".join(render_generation_card(prompt, g, prefix=prefix) for g in prompt["generations"])
    if not cards:
        cards = '<div class="empty-panel"><p>No model generations recorded yet for this prompt.</p></div>'

    stills_sections: list[str] = []
    for g in prompt["generations"]:
        if g["still_rels"]:
            imgs = "".join(
                f'<a href="{esc(prefix + sr)}" target="_blank" rel="noopener">'
                f'<img src="{esc(prefix + sr)}" alt="{esc(g["label"])} still" loading="lazy"></a>'
                for sr in g["still_rels"]
            )
            stills_sections.append(
                f'<div class="prompt-box"><h3>{esc(g["label"])} — Stills</h3><div class="stills-grid">{imgs}</div></div>'
            )

    body = f"""<header class="hero">
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="../../index.html">← Back to Showcase</a>
      <div class="top-actions">
        <span class="badge">{esc(prompt["category_label"])}</span>
        <a class="btn" href="{esc(prompt["github_url"])}" target="_blank" rel="noopener">GitHub Folder ↗</a>
        <button class="btn" type="button" onclick="toggleTheme()">Theme</button>
      </div>
    </div>
    <h1>{esc(prompt["title"])}</h1>
    <p class="lead">{esc(prompt["summary"])}</p>
  </div>
</header>
<main class="wrap">
  <section class="block">
    <div class="prompt-box">
      <div class="section-head">
        <h2>Exact Prompt</h2>
        <div class="top-actions">
          <button class="btn primary" type="button" onclick="copyText('full-prompt', this)">Copy Prompt</button>
          <a class="btn" href="{esc(prompt["prompt_github_url"])}" target="_blank" rel="noopener">prompt.md ↗</a>
        </div>
      </div>
      <pre class="prompt-pre" id="full-prompt">{esc(prompt["prompt_text"])}</pre>
    </div>
  </section>
  <section class="block">
    <div class="section-head"><h2>Model Generations ({len(prompt["generations"])})</h2></div>
    <div class="grid">{cards}</div>
  </section>
  {"".join(stills_sections)}
</main>"""
    return page_shell(f"{prompt['title']} — Agent Demos", body, repo, branch, root_rel=prefix)


def render_generation_notes(
    prompt: dict[str, Any],
    gen: dict[str, Any],
    repo: str,
    branch: str,
) -> str:
    prefix = "../../../../"
    demo_btn = ""
    if gen["playable_pages"]:
        demo_btn = (
            f'<a class="btn primary" href="{esc(prefix + gen["playable_pages"][0])}" '
            f'target="_blank" rel="noopener">Launch Live Demo ↗</a>'
        )
    notes_html = (
        render_markdown_basic(gen["notes_md"])
        if gen["notes_md"]
        else "<p>No detailed build notes recorded yet.</p>"
    )
    meta_chips = [
        f'<span class="meta-chip">model: {esc(gen["model"])}</span>',
        f'<span class="meta-chip">harness: {esc(gen["harness"])}</span>',
        f'<span class="meta-chip">effort: {esc(gen["reasoning_effort"])}</span>',
        f'<span class="meta-chip">date: {esc(gen["date"])}</span>',
    ]
    if gen["build_time_minutes"] is not None:
        meta_chips.append(f'<span class="meta-chip">time: {esc(gen["build_time_minutes"])} min</span>')
    if gen["hardware"]:
        meta_chips.append(f'<span class="meta-chip">hardware: {esc(gen["hardware"])}</span>')

    stills_html = ""
    if gen["still_rels"]:
        imgs = "".join(
            f'<a href="{esc(prefix + sr)}" target="_blank" rel="noopener">'
            f'<img src="{esc(prefix + sr)}" alt="still" loading="lazy"></a>'
            for sr in gen["still_rels"]
        )
        stills_html = f'<section class="block"><h2>Preview Stills</h2><div class="stills-grid">{imgs}</div></section>'

    body = f"""<header class="hero">
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="../../index.html">← {esc(prompt["title"])}</a>
      <div class="top-actions">
        {demo_btn}
        <a class="btn" href="{esc(gen["github_url"])}" target="_blank" rel="noopener">GitHub Folder ↗</a>
        <button class="btn" type="button" onclick="toggleTheme()">Theme</button>
      </div>
    </div>
    <h1>{esc(gen["label"])}</h1>
    <div class="meta-row" style="margin-top:12px;">{"".join(meta_chips)}</div>
  </div>
</header>
<main class="wrap">
  <section class="block">
    <div class="prose">{notes_html}</div>
  </section>
  {stills_html}
</main>"""
    return page_shell(f"{gen['label']} — {prompt['title']}", body, repo, branch, root_rel=prefix)


def render_skill_detail(skill: dict[str, Any], repo: str, branch: str) -> str:
    docs_links = "".join(
        f'<a class="btn" href="{esc(github_blob_url(repo, branch, f"skills/{skill["slug"]}/{d}"))}" '
        f'target="_blank" rel="noopener">{esc(d)} ↗</a>'
        for d in skill["docs"]
    )
    body_html = render_markdown_basic(skill["body"])
    install_cmd = (
        f"git clone https://github.com/{repo}.git\n"
        f"cp -r agent-demos/skills/{skill['slug']} ~/.agents/skills/"
    )

    body = f"""<header class="hero">
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="../../index.html#skills">← Back to Showcase</a>
      <div class="top-actions">
        <a class="btn primary" href="{esc(skill["skill_md_url"])}" target="_blank" rel="noopener">Raw SKILL.md ↗</a>
        <a class="btn" href="{esc(skill["github_url"])}" target="_blank" rel="noopener">GitHub Folder ↗</a>
        <button class="btn" type="button" onclick="toggleTheme()">Theme</button>
      </div>
    </div>
    <h1>/{esc(skill["name"])}</h1>
    <p class="lead">{esc(skill["description"])}</p>
  </div>
</header>
<main class="wrap">
  <section class="block">
    <div class="prompt-box">
      <div class="section-head">
        <h2>Install Locally</h2>
        <button class="btn" type="button" onclick="copyText('install-skill', this)">Copy</button>
      </div>
      <pre class="prompt-pre" id="install-skill">{esc(install_cmd)}</pre>
      {f'<div class="card-actions" style="margin-top:12px;">{docs_links}</div>' if docs_links else ''}
    </div>
  </section>
  <section class="block">
    <div class="prose">{body_html}</div>
  </section>
</main>"""
    return page_shell(f"Skill: {skill['name']} — Agent Demos", body, repo, branch, root_rel="../../")


# --------------------------------------------------------------------------- build entrypoint


def build_site(
    root: Path,
    out: Path,
    *,
    repo: str = DEFAULT_REPO,
    branch: str = DEFAULT_BRANCH,
    max_asset_mb: float = DEFAULT_MAX_ASSET_MB,
) -> dict[str, Any]:
    max_asset_bytes = int(max_asset_mb * 1048576)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / ".nojekyll").write_text("", encoding="utf-8")

    prompts = load_prompts(root, repo, branch, max_asset_bytes)
    skills = load_skills(root, repo, branch)

    copied_files = 0
    skipped_log: list[dict[str, str]] = []

    for p in prompts:
        for g in p["generations"]:
            # Copy playable HTML pages and their supporting static assets
            for src_file in g["copy_files"]:
                rel = src_file.relative_to(root)
                dest = out / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest)
                copied_files += 1

            for skipped_rel, why in g["skipped_assets"]:
                skipped_log.append({"path": skipped_rel, "reason": why})

            # Thumbnails
            if g["thumb_src"]:
                thumb_dest = out / "thumbs" / p["slug"] / f"{g['name']}.jpg"
                fname = make_thumbnail(g["thumb_src"], thumb_dest)
                if fname:
                    g["thumb_rel"] = f"thumbs/{p['slug']}/{fname}"

            # Preview stills
            for still_src in g["still_srcs"]:
                still_rel = f"stills/{p['slug']}/{g['name']}/{still_src.name}"
                still_dest = out / still_rel
                still_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(still_src, still_dest)
                g["still_rels"].append(still_rel)

            # Render generation notes page
            notes_out = out / "prompts" / p["slug"] / "generations" / g["name"] / "notes.html"
            notes_out.parent.mkdir(parents=True, exist_ok=True)
            notes_out.write_text(render_generation_notes(p, g, repo, branch), encoding="utf-8")

        # Render prompt detail page
        prompt_out = out / "prompts" / p["slug"] / "index.html"
        prompt_out.parent.mkdir(parents=True, exist_ok=True)
        prompt_out.write_text(render_prompt_detail(p, repo, branch), encoding="utf-8")

    # Skills pages & optional preview thumbnails
    for s in skills:
        if s["preview_src"]:
            thumb_dest = out / "thumbs" / "skills" / f"{s['slug']}.jpg"
            fname = make_thumbnail(s["preview_src"], thumb_dest)
            if fname:
                s["preview_rel"] = f"thumbs/skills/{fname}"
        skill_out = out / "skills" / s["slug"] / "index.html"
        skill_out.parent.mkdir(parents=True, exist_ok=True)
        skill_out.write_text(render_skill_detail(s, repo, branch), encoding="utf-8")

    # Main landing page
    (out / "index.html").write_text(render_index(prompts, skills, repo, branch), encoding="utf-8")

    total_bytes = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    manifest = {
        "repo": repo,
        "branch": branch,
        "prompt_count": len(prompts),
        "generation_count": sum(len(p["generations"]) for p in prompts),
        "playable_pages": [
            page for p in prompts for g in p["generations"] for page in g["playable_pages"]
        ],
        "skill_count": len(skills),
        "skills": [s["slug"] for s in skills],
        "copied_demo_files": copied_files,
        "skipped_assets": skipped_log,
        "total_bytes": total_bytes,
    }
    (out / "site-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if total_bytes > MAX_TOTAL_SITE_MB * 1048576:
        raise RuntimeError(
            f"Built site is {total_bytes / 1048576:.1f} MB, exceeding the {MAX_TOTAL_SITE_MB:.0f} MB safety limit."
        )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the static GitHub Pages showcase site.")
    parser.add_argument("positional_out", nargs="?", help="Optional positional output directory")
    parser.add_argument("--out", help="Output directory (default: _site)")
    parser.add_argument("--root", help="Override repository root directory (mainly for tests)")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub repo slug (default: {DEFAULT_REPO})")
    parser.add_argument("--branch", default=DEFAULT_BRANCH, help=f"Git branch (default: {DEFAULT_BRANCH})")
    parser.add_argument(
        "--max-asset-mb",
        type=float,
        default=DEFAULT_MAX_ASSET_MB,
        help=f"Per-asset size cap in MB for copying into Pages (default: {DEFAULT_MAX_ASSET_MB})",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    out_raw = args.out or args.positional_out or "_site"
    out = Path(out_raw)
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()

    manifest = build_site(
        root,
        out,
        repo=args.repo,
        branch=args.branch,
        max_asset_mb=args.max_asset_mb,
    )
    print(
        f"Built site -> {out}\n"
        f"  Prompts: {manifest['prompt_count']} | Generations: {manifest['generation_count']} | "
        f"Playable demos: {len(manifest['playable_pages'])} | Skills: {manifest['skill_count']} | "
        f"Size: {manifest['total_bytes'] / 1048576:.2f} MB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
