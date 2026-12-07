# {{TITLE}}

## Goal
Produce a procedural 3D animation or film rendered with Blender (`blender -b`) from Python scripts.

## Deliverables
- Source Python build & render scripts (`src/`).
- Rendered showcase video (kept in repo or linked externally in `generation.json` under `media`).
- Preview `thumbnail.png`, `contact_sheet.jpg`, and key frames under `stills/` for the GitHub Pages showcase.
- `NOTES.md` documenting scene setup, render settings, frame count, and timing.

## Requirements & Constraints
- Build geometry, materials, lighting, animation, and camera work reproducibly via code.
- Render with Cycles GPU denoising (or documented engine) and encode to H.264 MP4 (`yuv420p`) for universal playback.
- Keep thumbnail and stills reasonably sized for fast web loading.

## Verification
- Review preview stills across key beats for clipping, lighting, framing, and motion continuity before final render.
