# Gemini Helium (xhigh) — Voxel Manhattan V2 Notes

- **Prompt:** [`../../prompt.md`](../../prompt.md)
- **Deliverable:** Self-contained Three.js r187 WebGL2 application in [`app/index.html`](app/index.html) (no external CDN requests).
- **V2 Revision (Realism, Scale & Pacing):**
  - Expanded world grid to **`416 × 176 × 512`** (**~2.3× Manhattan island area**, **2,123 active 16³ chunks**, **4,160,850 non-air voxels**, **1,484,733 culled faces / 2,969,466 triangles**). Hollow-shell skyscrapers keep load fast (**~6.0 s** boot in headless Chrome).
  - **Zero-clipping subway bores:** Station shells and platforms are now built first, followed by continuous unbroken track bores carved cleanly through every station end-wall with safe turnaround yard pockets and median-only pillars. Automated 3D voxel sweep confirms **`0` train collisions** across all 5 track envelopes (`Green N/S`, `Blue N/S`, `S-Shuttle`).
  - **Zero-teleport closed-loop traffic & vessels:** Replaced segment wrap-arounds with **7 continuous closed-loop road circuits** (inner/outer Manhattan perimeter Ring Highway along FDR Drive & West Side Highway plus 5 avenue/crosstown rectangle loops) and a continuous Hudson–Battery–East River harbor loop clear of all piers and seawalls. Automated audit confirms **`0` car collisions, `0` off-road samples, `0` boat collisions**.
  - **Tightened 58-second walkthrough** (strictly under 60 s): opens directly over pure sweeping **Minecraft wilderness** (terraced hills, oak/birch/spruce forest, cliff, waterfall grotto, wildflowers — no house focus), rises over the Hudson to unveil expanded Manhattan, sweeps Midtown/Central Park/Downtown/3 bridges, flies through Grand Central's Beaux-Arts portal, visits Grand Central–42 St open-bore platform, and pulls up into the translucent X-Ray subway cutaway & midnight finale.
  - All skyscraper towers now use windowed glass/masonry/Art Deco textures (no blank beige blocks).

## Architecture Highlights

- **Procedural PBR Voxel Atlas (`src/atlas.js`):** 16×8 atlas at 64×64 px per tile (`1024×512`) synthesizing albedo (sRGB), Sobel beveled normal map, packed roughness/metalness/cavity-AO (`ORM`), and emissive maps with half-texel UV clamping.
- **Custom GLSL WebGL2 Shaders (`src/shaders.js`):** Cook-Torrance GGX PBR, sky/horizon reflections, wet asphalt/marble puddles, wind-swaying foliage with backlit SSS, `2048×2048` 12-tap Vogel-disk PCF shadows, 3D BFS sky/block lighting (`src/lighting.js`), 6 dynamic real-time point lights (4 moving subway train headlights, Grand Central core, waterfall cave), animated river water with outer harbor skirt, Rayleigh/Mie sky dome, volumetric sunbeams, and HalfFloat HDR bloom + ACES tone mapping.
- **Landmarks & Infrastructure (`src/world.js`, `src/landmarks.js`, `src/entities.js`):** Central Park (Reservoir, The Lake, Bow Bridge, Bethesda Terrace), Times Square neon canyon, Rockefeller Center, Empire State Building, Chrysler sunburst crown, Flatiron wedge, Washington Square Arch, One World Trade Center, 9/11 Reflecting Pools, Oculus wings, NYSE, **Brooklyn Bridge, Manhattan Bridge, and Williamsburg Bridge**, Statue of Liberty, **Grand Central Terminal** (celestial teal zodiac vault, opal clock, chandeliers, marble staircases, departure boards, direct subway descent stairwell), **10 tiled subway stations & 7 stainless trains**, and **54 closed-loop taxis/buses/cars + ferry & sailboat**.

## Video & Music

- **Walkthrough MP4 (`final.mp4`):** `1280×720`, `30 fps`, `58.0 s`, H.264 (`bt709`, `yuv420p`, `+faststart`) + AAC `48 kHz` stereo (`34.42 MB`), captured deterministically from the WebGL2 canvas (`frameAt(t)`).
- **Non-AI background music (`app/music.mp3` & muxed in `final.mp4`):** *"Clean Soul"* by **Kevin MacLeod** (`incompetech.com`), licensed under **Creative Commons: By Attribution 3.0 (`CC BY 3.0`)**, sourced from Wikimedia Commons / Free Music Archive. Trimmed `28.0–86.0 s` and normalized to `-16 LUFS` with a `1.2 s` fade-in and `3.5 s` fade-out. Wired to the **Music** toggle in the interactive app and synced with walkthrough play/pause/restart/scrub.

## Known Rough Edges

- Three benign ANGLE HLSL `X3595` shader compiler warnings (`gradient instruction used in a loop with varying iteration`) appear in the console from `sampleShadowVogel` on D3D11; rendering and shadows are unaffected.
- `app/vendor/` reuses the repository's vendored Three.js r187 files from the Vespera demo for offline Pages hosting.
- Dynamic entities (subway trains, vehicles, wildlife, commuters) use standard Three.js lighting without a dedicated environment map, so stainless subway cars use a subtle emissive lift inside tunnels.
