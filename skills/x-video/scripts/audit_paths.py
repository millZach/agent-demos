#!/usr/bin/env python3
"""List every path a builder's tool calls reached outside its own project folder.

Usage:
  audit_paths.py <claude|codex|cursor> <project_dir> <log> [<log> ...]

Pass every path log-paths.sh prints. Reads only what the agent asked its tools to do
(file reads and writes, shell commands, patches), not what the tools printed back.
Prints three groups:
  OUTSIDE   absolute paths outside the project folder, and every "..": read each one.
  PROGRAMS  system programs and devices (blender, ffmpeg, /dev/null); expected.
  URLS      web addresses the agent fetched or downloaded from.
A path under OUTSIDE is not proof of copying, but any hit on the other entry's folder,
the locked zip, or another project means the comparison doesn't count (Step 8).
"""
import json
import re
import sys
from pathlib import Path

PATH = re.compile(r"(?<![\w.:/])(~?/[^\s'\"`;|&<>(),]+|[A-Za-z]:[\\/][^\s'\"`;|&<>(),]+)")
URL = re.compile(r"https?://[^\s'\"`<>)]+")
DOTDOT = re.compile(r"(^|[\s/'\"])\.\.(/|$|\s)")
PROGRAMS = ("/usr/bin/", "/usr/lib/", "/usr/share/", "/bin/", "/dev/", "/opt/")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def tool_inputs(family, path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if family == "claude" and entry.get("type") == "assistant":
                for block in (entry.get("message") or {}).get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        yield block.get("name", "tool"), block.get("input")
            elif family == "codex":
                payload = entry.get("payload") or {}
                if payload.get("type") in ("function_call", "local_shell_call", "custom_tool_call"):
                    yield payload.get("name", payload.get("type")), {
                        k: v for k, v in payload.items() if k not in ("output", "id", "call_id")}
            elif family == "cursor" and entry.get("type") == "tool_call" and entry.get("subtype") == "started":
                for name, call in (entry.get("tool_call") or {}).items():
                    if isinstance(call, dict) and "args" in call:
                        yield name, call["args"]


def files(paths):
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            yield from sorted(x for x in p.rglob("*") if x.suffix in (".jsonl", ".log"))
        elif p.is_file():
            yield p


def main(argv):
    if len(argv) < 4 or argv[1] not in ("claude", "codex", "cursor"):
        print(__doc__)
        return 2
    family, project = argv[1], str(Path(argv[2]).expanduser()).rstrip("/")
    home = str(Path.home())
    outside, programs, urls = {}, {}, {}
    for path in files(argv[3:]):
        for tool, value in tool_inputs(family, path):
            for text in strings(value):
                for url in URL.findall(text):
                    urls.setdefault(url, f"{tool}: {text[:160]}")
                cleaned = URL.sub(" ", text)
                if DOTDOT.search(cleaned):
                    outside.setdefault("..", f"{tool}: {text[:160]}")
                for found in PATH.findall(cleaned):
                    full = found.replace("~", home, 1) if found.startswith("~") else found
                    if full == project or full.startswith(project + "/"):
                        continue
                    bucket = programs if full.startswith(PROGRAMS) else outside
                    bucket.setdefault(found, f"{tool}: {text[:160]}")
    for title, group in (("OUTSIDE", outside), ("PROGRAMS", programs), ("URLS", urls)):
        print(f"== {title} ({len(group)})")
        for item, where in sorted(group.items()):
            print(f"{item}\n    {where}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
