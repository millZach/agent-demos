# {{TITLE}}

## Goal
Build a real-time interactive 3D / shader scene (Three.js, WebGL2, WebGPU, or custom GLSL) in a self-contained web page.

## Deliverables
- `index.html` with interactive camera controls (orbit/pan/zoom or guided camera modes) and HUD toggles.
- `thumbnail.png` and optional key stills under `stills/`.
- `NOTES.md` documenting geometry, shaders, lighting, and performance.

## Requirements & Constraints
- Runs directly as a static GitHub Pages file (inline code or CDN ES modules via import map / HTTPS URLs; no local `node_modules`).
- Maintain smooth frame rates at 1080p, rich lighting/materials, and clean disposal/resize handling.
- Include a reset-view control and graceful WebGL fallback message if unsupported.

## Verification
- Verify camera navigation, shader compilation (zero WebGL warnings/errors), lighting contrast, and composition from multiple angles.
