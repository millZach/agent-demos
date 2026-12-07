# Agent Skills

Reusable agent skills authored and curated by Zach for building 3D vehicles, Blender videos, and hand-drawn JavaScript canvas illustrations—including blind head-to-head model comparison workflows.

## Available Skills

| Skill | Description | Entrypoint |
|---|---|---|
| [`replica-garage`](replica-garage/) | Build an exact real vehicle in Blender from photos, blueprints and the maker's dimensions, as a manager directing builder and judge sub-agents. | [`replica-garage/SKILL.md`](replica-garage/SKILL.md) |
| [`x-video`](x-video/) | Make a 3D Blender video for X, or compare AI models making the same one, using a background Blender builder and optional two-machine rendering. | [`x-video/SKILL.md`](x-video/SKILL.md) |
| [`x-drawing`](x-drawing/) | Make a hand-drawn-looking JavaScript canvas drawing for X, or compare AI models making the same one, with offline Skia rendering and reference sheets. | [`x-drawing/SKILL.md`](x-drawing/SKILL.md) |

## Installing a Skill

Copy any skill directory into your coding agent's skills folder:

### Linux / macOS
```bash
# Generic agent skills folder
mkdir -p ~/.agents/skills
cp -r skills/replica-garage ~/.agents/skills/

# Claude Code skills folder
mkdir -p ~/.claude/skills
cp -r skills/replica-garage ~/.claude/skills/
```

### Windows (PowerShell)
```powershell
# Generic agent skills folder
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force ".\skills\replica-garage" "$HOME\.agents\skills\replica-garage"

# Claude Code skills folder
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force ".\skills\replica-garage" "$HOME\.claude\skills\replica-garage"
```

## Notes on Portability

- `replica-garage` is self-contained with its own Python/Blender verification toolset (`tools/`) and test suite.
- `x-video` and `x-drawing` use portable placeholders (`<build-host>`, `<LOCAL_PROJECTS_DIR>`, `<SKILLS_DIR>`) in their command references (`BUILD-HOST.md`, `RENDER.md`). Replace them with your SSH host alias and local directories when adapting them to your own machines.
