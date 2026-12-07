# Gemini 4 Neon (xhigh) — Build Notes

- **Prompt:** [`gauntlet-lighthouse-cat-drawing`](../../prompt.md)
- **Model:** `gemini-4-neon`
- **Harness:** `cursor`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-19`

## Original Build / Review Notes

# Design & Engineering Decisions (NOTES.md)

## Medium & Palette Choice
- **Paper**: Dark blue-grey pastel paper with strong felt/laid tooth (base RGB ~31, 39, 53 with organic mottling, laid fibers, and micro-embossed grain).
- **5 Dry Art Tools**:
  1. **Soft Pastel** — broad chiseled sweeps, powdery tooth-catching coverage, finger-smudgeable glows for the raging storm sky, luminous cloud rims, volumetric lighthouse beam, oil lamp halation, emerald-black sea, and atmospheric shadows.
  2. **Colored Pencil** — fine directional layered strokes for the fat orange tabby cat's fur & stripes, tucked paw, folded woven wool blanket, peeling wood paint curls, tarnished brass lamp details, and chipped enamel mug.
  3. **Vine Charcoal** — smoky broad side-strokes + crisp crumbly tip accents for deep architectural shadows, dark wave troughs, jagged basalt rocks, wood crevices, blanket creases, and expressive hand-drawn contours.
  4. **White & Warm-Cream Chalk** — crisp powdery high-value hits on paper peaks for the forked lightning bolt, exploding white sea spray, rain streaks & glass beads, lamp flame core, mug speculars, lighthouse beam core, and golden-white cat fur rim light.
  5. **Sanguine / Terracotta Conté Pencil** — faint ghost construction arcs, warm underdrawing gestures peeking near outer edges, and warm undertones in peeling wood, cat fur, and stone.
- **90s Anime OVA Color & Emotional Philosophy**:
  - Luminous, cel-film-era color harmony: Prussian/indigo/slate-violet night storm sky, electric cyan-lavender lightning highlights, deep black-viridian-emerald churning sea with translucent teal crests and chalk-white explosive spray.
  - Incandescent honey-gold -> apricot -> vermilion -> dusty rose-magenta lamp halation contrasting deeply against the cold raging storm just across thin rain-streaked glass.
  - Emotional core ("completely safe while everything outside goes crazy, because somebody is keeping watch"): conveyed through the massive sweeping lighthouse beam arching protectively overhead across the storm, the freshly warm chipped enamel mug with soft curling steam (quiet proof someone is right there tending the tower), the heavy blissful weight of the curled tabby cat pressed deep into the warm terracotta/ochre/walnut wool blanket, and the cozy steady oil lamp throwing sanctuary light across the stone sill.

## Technical Architecture
- Pure vanilla JavaScript on a single 3840x2160 canvas, assembled from modular `src/*.js` files into a single self-contained `drawing.html` via `build.mjs`.
- Seeded deterministic PRNG (`mulberry32` with per-module derived sub-seeds) so every run produces byte-identical output.
- Direct `Uint8ClampedArray` pixel-level paper-tooth & dry-media rasterizer: every stroke physically tests each pixel against the multi-scale non-repeating paper tooth heightfield, with real directional finger-smudging and kneaded-eraser lifts — avoiding digital anti-aliased vector fills, uniform gradients, or overlay-only fake noise.

## Key Engineering Refinements Across Rounds
- Replaced initial sine-rib paper overlay with 4 coprime periodic bilinear organic noise tiles (`509`, `383`, `251`, `613`) plus 1,800 random short cotton fibers so the cold-press pastel tooth has zero geometric weave or tiling across 3840x2160.
- Fixed dry-media stroke contact footprint orientation (`ry = width/2` perpendicular to stroke, `rx = ry * aspect` along stroke) and added 2-pass cross-angled `fillPastelPoly` for lush opaque dry-media massing that still lets micro-tooth peaks breathe.
- Built `drawing-tour.mp4` via `make-tour.mjs` -> `ffmpeg` using 2x Lanczos supersampling (`7680x4320`) into `zoompan` with piecewise cosine ease-in-out (`0.5*(1-cos(PI*u))`) interpolated in inverse-zoom space (`1/z`) across 4 holds (Cat, Oil Lamp, Storm/Lightning/Waves, Chipped Mug & Steam) plus whole-drawing opening and closing holds, silent 48kHz stereo AAC, H.264 `yuv420p`, and `+faststart`.
