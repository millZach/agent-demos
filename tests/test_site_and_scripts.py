#!/usr/bin/env python3
"""Unit and integration tests for scripts/ and .github/pages/build_site.py."""

from __future__ import annotations

import base64
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
BUILD_SITE_PATH = REPO_ROOT / ".github" / "pages" / "build_site.py"

# Valid 1x1 PNG bytes for thumbnail/still fixtures (no Pillow dependency required to create)
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a8XQAAAAASUVORK5CYII="
)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build_site_mod = load_module("build_site", BUILD_SITE_PATH)
sys.path.insert(0, str(SCRIPTS_DIR))
import new_generation  # noqa: E402
import new_prompt  # noqa: E402
import validate  # noqa: E402


def make_minimal_repo(tmp: Path) -> Path:
    """Create an empty synthetic repository with templates, prompts/, skills/, and root README."""
    (tmp / "prompts").mkdir(parents=True)
    (tmp / "prompts" / "README.md").write_text("# Prompts\n", encoding="utf-8")
    shutil.copytree(REPO_ROOT / "templates", tmp / "templates")
    (tmp / "README.md").write_text(
        "# Test Agent Demos\n\n"
        "<!-- CATALOG:START -->\n"
        "| Prompt | What it tests / builds | Generations | Live Demo |\n"
        "|---|---|---:|---|\n"
        "| _No prompts published yet_ | _None_ | 0 | [Showcase](https://millzach.github.io/agent-demos/) |\n"
        "<!-- CATALOG:END -->\n",
        encoding="utf-8",
    )
    # Add one synthetic skill
    skill_dir = tmp / "skills" / "sample-skill"
    skill_dir.mkdir(parents=True)
    (tmp / "skills" / "README.md").write_text(
        "# Skills\n\n- [`sample-skill`](sample-skill/SKILL.md)\n", encoding="utf-8"
    )
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: sample-skill\n"
        "description: A sample skill for testing validation and site rendering.\n"
        "---\n\n"
        "# Sample Skill\n\n"
        "Follow these steps to run the sample workflow.\n",
        encoding="utf-8",
    )
    return tmp


class TestAgentDemosScaffoldAndSite(unittest.TestCase):
    def test_empty_repo_validates_and_builds_landing_page(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_minimal_repo(Path(td) / "repo")
            out = Path(td) / "_site"

            errors, stats = validate.validate_repo(root)
            self.assertEqual(errors, [])
            self.assertEqual(stats["prompts"], 0)
            self.assertEqual(stats["generations"], 0)
            self.assertEqual(stats["skills"], 1)

            manifest = build_site_mod.build_site(root, out)
            self.assertEqual(manifest["prompt_count"], 0)
            self.assertEqual(manifest["skill_count"], 1)
            self.assertTrue((out / ".nojekyll").is_file())
            self.assertTrue((out / "index.html").is_file())
            self.assertTrue((out / "skills" / "sample-skill" / "index.html").is_file())

            index_html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("Add Your First Prompt", index_html)
            self.assertIn("sample-skill", index_html)

    def test_populated_multi_generation_html_and_media_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_minimal_repo(Path(td) / "repo")
            out = Path(td) / "_site"

            # 1. Scaffold prompt via CLI entrypoint
            rc = new_prompt.main(
                [
                    "orbital-sandbox",
                    "--title",
                    "Orbital Sandbox",
                    "--summary",
                    "Interactive N-body gravity sandbox and orbital render.",
                    "--category",
                    "3d-webgl",
                    "--root",
                    str(root),
                ]
            )
            self.assertEqual(rc, 0)
            prompt_dir = root / "prompts" / "orbital-sandbox"
            (prompt_dir / "prompt.md").write_text(
                "# Orbital Sandbox\n\nBuild an interactive N-body gravity simulation in one HTML page.\n",
                encoding="utf-8",
            )

            # Duplicate prompt should fail cleanly
            self.assertEqual(
                new_prompt.main(["orbital-sandbox", "--root", str(root)]),
                1,
            )

            # 2. Scaffold Generation A: interactive HTML + local JS/CSS + thumbnail
            rc = new_generation.main(
                [
                    "orbital-sandbox",
                    "--model",
                    "claude-sonnet-4",
                    "--harness",
                    "claude-code",
                    "--reasoning-effort",
                    "high",
                    "--date",
                    "2026-12-07",
                    "--entry-html",
                    "index.html",
                    "--thumbnail",
                    "thumbnail.png",
                    "--notes",
                    "Smooth WebGL orbits with interactive camera controls.",
                    "--root",
                    str(root),
                ]
            )
            self.assertEqual(rc, 0)
            gen_a = prompt_dir / "generations" / "claude-sonnet-4-claude-code"
            (gen_a / "index.html").write_text(
                '<!doctype html><html><head><link rel="stylesheet" href="style.css"></head>'
                '<body><canvas id="c"></canvas><script src="app.js"></script></body></html>',
                encoding="utf-8",
            )
            (gen_a / "app.js").write_text("console.log('orbits ready');\n", encoding="utf-8")
            (gen_a / "style.css").write_text("body { margin: 0; }\n", encoding="utf-8")
            (gen_a / "thumbnail.png").write_bytes(TINY_PNG)
            # Add source_links to generation.json
            meta_a = json.loads((gen_a / "generation.json").read_text(encoding="utf-8"))
            meta_a["source_links"] = [
                {"label": "App Script", "url": "app.js"},
                {"label": "Docs", "url": "https://example.com/orbital"},
            ]
            (gen_a / "generation.json").write_text(json.dumps(meta_a, indent=2), encoding="utf-8")

            # 3. Scaffold Generation B: video/Blender demo with large mp4 + stills
            rc = new_generation.main(
                [
                    "orbital-sandbox",
                    "--model",
                    "gpt-5",
                    "--harness",
                    "codex",
                    "--reasoning-effort",
                    "xhigh",
                    "--date",
                    "2026-12-07",
                    "--category",
                    "video-blender",
                    "--notes",
                    "Cycles 60fps render with external MP4 kept in repo.",
                    "--root",
                    str(root),
                ]
            )
            self.assertEqual(rc, 0)
            gen_b = prompt_dir / "generations" / "gpt-5-codex"
            (gen_b / "stills").mkdir()
            (gen_b / "stills" / "frame01.png").write_bytes(TINY_PNG)
            (gen_b / "render.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0" * 2048)
            meta_b = json.loads((gen_b / "generation.json").read_text(encoding="utf-8"))
            meta_b["stills"] = ["stills/frame01.png"]
            meta_b["media"] = [{"label": "Final 1080p MP4", "path": "render.mp4"}]
            (gen_b / "generation.json").write_text(json.dumps(meta_b, indent=2), encoding="utf-8")

            # Test --auto-suffix for second run of same model/harness
            rc = new_generation.main(
                [
                    "orbital-sandbox",
                    "--model",
                    "gpt-5",
                    "--harness",
                    "codex",
                    "--auto-suffix",
                    "--root",
                    str(root),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((prompt_dir / "generations" / "gpt-5-codex-2").is_dir())

            # 4. Validate populated synthetic repo
            errors, stats = validate.validate_repo(root)
            self.assertEqual(errors, [], f"Unexpected validation errors: {errors}")
            self.assertEqual(stats["prompts"], 1)
            self.assertEqual(stats["generations"], 3)

            # Check root README catalog was updated
            root_readme = (root / "README.md").read_text(encoding="utf-8")
            self.assertIn("Orbital Sandbox", root_readme)
            self.assertIn("| 3 |", root_readme)

            # 5. Build static site and verify outputs
            manifest = build_site_mod.build_site(root, out)
            self.assertEqual(manifest["prompt_count"], 1)
            self.assertEqual(manifest["generation_count"], 3)
            self.assertEqual(
                manifest["playable_pages"],
                ["prompts/orbital-sandbox/generations/claude-sonnet-4-claude-code/index.html"],
            )

            # Playable HTML & local assets copied to Pages output
            site_gen_a = out / "prompts" / "orbital-sandbox" / "generations" / "claude-sonnet-4-claude-code"
            self.assertTrue((site_gen_a / "index.html").is_file())
            self.assertTrue((site_gen_a / "app.js").is_file())
            self.assertTrue((site_gen_a / "style.css").is_file())
            self.assertTrue((site_gen_a / "notes.html").is_file())

            # Large media (.mp4) is NOT copied into _site, while stills ARE copied
            site_gen_b = out / "prompts" / "orbital-sandbox" / "generations" / "gpt-5-codex"
            self.assertFalse((site_gen_b / "render.mp4").exists())
            self.assertTrue((out / "stills" / "orbital-sandbox" / "gpt-5-codex" / "frame01.png").is_file())

            # Prompt page & index contain exact prompt text, metadata, live link, and media link
            index_html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("Build an interactive N-body gravity simulation in one HTML page.", index_html)
            self.assertIn("claude-sonnet-4", index_html)
            self.assertIn("effort: high", index_html)
            self.assertIn("Final 1080p MP4", index_html)
            self.assertIn("Launch Demo", index_html)
            self.assertIn("App Script", index_html)

            prompt_page = (out / "prompts" / "orbital-sandbox" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Copy Prompt", prompt_page)
            self.assertIn("frame01.png", prompt_page)

    def test_validator_catches_schema_link_and_safety_violations(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_minimal_repo(Path(td) / "repo")
            new_prompt.create_prompt(root, "bad-demo", title="Bad Demo")
            gen_dir = new_generation.create_generation(
                root,
                "bad-demo",
                model="test-model",
                harness="test-harness",
            )
            # Break generation.json date and entry_html
            meta = json.loads((gen_dir / "generation.json").read_text(encoding="utf-8"))
            meta["date"] = "12/07/2026"
            meta["entry_html"] = "missing.html"
            (gen_dir / "generation.json").write_text(json.dumps(meta), encoding="utf-8")

            # Add broken link in NOTES.md
            (gen_dir / "NOTES.md").write_text("See [broken](does-not-exist.md).\n", encoding="utf-8")

            # Add bad skill with leaked local user path and missing description
            bad_skill = root / "skills" / "leaky-skill"
            bad_skill.mkdir(parents=True)
            (bad_skill / "SKILL.md").write_text(
                "---\nname: wrong-name\n---\n\nRun C:\\Users\\alice\\secret.ps1 with sk-abcdefghijklmnopqrstuv.\n",
                encoding="utf-8",
            )

            errors, _ = validate.validate_repo(root)
            joined = "\n".join(errors)
            self.assertIn("YYYY-MM-DD", joined)
            self.assertIn("missing.html", joined)
            self.assertIn("broken relative link", joined)
            self.assertIn("frontmatter name", joined)
            self.assertIn("missing required 'description'", joined)
            self.assertIn("hardcoded local user path", joined)
            self.assertIn("potential secret/API key", joined)

    def test_real_repository_passes_validation_cli(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "validate.py")],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
        self.assertIn("Validation OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
