# Gemini Helium (xhigh) — Voxel Manhattan Notes

- **Prompt:** [`../../prompt.md`](../../prompt.md)
- **Deliverable:** Self-contained Three.js r187 WebGL2 application in [`app/index.html`](app/index.html) (no external CDN requests).
- **Boot & mesh metrics (measured in headless Chrome, 1280×720, ANGLE D3D11):**
  - Boot time: **2.65 s**
  - Active 16×16×16 chunks: **912**
  - Non-air voxels in world grid (`288 × 160 × 352`): **1,941,723**
  - Face-culled quads rendered: **550,801** (**1,101,602** triangles)

## Architecture Highlights

- **Procedural PBR Voxel Texture Atlas (`src/atlas.js`):** 16×8 atlas at 64×64 px per tile (`1024×512`) synthesizing synchronized albedo (sRGB), Sobel beveled normal map, packed roughness/metalness/cavity-AO (`ORM`), and emissive maps with half-texel UV clamping to prevent mip bleeding.
- **Custom GLSL WebGL2 Shaders (`src/shaders.js`):**
  - Cook-Torrance GGX microfacet PBR, horizon/sky reflections, wet-puddle specular shimmer on asphalt/marble, wind-swaying foliage with backlit subsurface scattering, and 12-tap rotated Vogel-disk soft shadows rendered via a dedicated `2048×2048` `DepthTexture` pass.
  - 3D BFS flood-filled Minecraft sky-light & warm block-light (`src/lighting.js`) plus 6 dynamic real-time point lights (4 moving subway train headlights, Grand Central core chandelier, and the starter cottage lantern).
  - Animated harbor/river/lake water shader with multi-octave FBM wave normals, Beer-Lambert depth absorption, shoreline foam, broken skyline night reflections, and outer harbor ocean skirt.
  - Rayleigh/Mie atmospheric scattering sky dome with sun disc, moon, stars, Milky Way band, volumetric Grand Central sunbeams, and a HalfFloat multi-pass HDR bloom + ACES filmic tone-mapping post-processing pipeline.
- **Playable World & Landmarks (`src/world.js`, `src/landmarks.js`):**
  - Classic Minecraft starter valley (west bank peninsula) with rolling hills, oak/birch/spruce trees, wildflowers, ore-veined waterfall cave, wheat farm, dock, campfire, grazing mobs, and oak-and-cobblestone cottage with chimney smoke.
  - Manhattan Island with Central Park (Great Lawn, Reservoir, The Lake, Bow Bridge, Bethesda Terrace, autumn maples & cherry blossoms), Times Square neon canyon, Rockefeller Center, Empire State Building, Chrysler sunburst crown, Flatiron wedge, Washington Square Arch, One World Trade Center, 9/11 Reflecting Pools, Oculus wings, NYSE, Brooklyn Bridge (continuous catenary cables + Gothic arches + necklace lights), Manhattan Bridge, and Statue of Liberty.
  - **Grand Central Terminal** with Beaux-Arts Indiana limestone exterior, triple arched windows with volumetric sunbeams, Botticino marble floor, sweeping balconies & staircases, departure boards, celestial teal zodiac barrel vault, four-faced opal clock, brass chandeliers, strolling commuters, and a direct open descent stairwell into Grand Central–42 St subway station.
- **Working Underground Subway System (`src/landmarks.js`, `src/entities.js`):**
  - Excavated twin-track Green Line (`4/5/6`), twin-track Blue Line (`A/C/E`), and `42nd St S-Shuttle` crosstown link connecting 8 tiled stations with yellow tactile platform edges, steel beams, fluorescent strips, maps, turnstiles, benches, and street entrance kiosks.
  - 5 animated multi-car stainless-steel trains with realistic braking/dwell stops at platforms, glowing interior windows, taillights, and moving dynamic headlight cones/point lights illuminating the underground tunnels.
- **Guided 7-Chapter Walkthrough & Interactive Modes (`src/walkthrough.js`, `src/controls.js`):**
  - Catmull-Rom guided tour (114 s): *Classic Minecraft → Rise Over the Hudson → Midtown & Central Park → Times Sq, FiDi & Bridge → Grand Central Terminal → Working Subway System → How It Works*.
  - Chapter 7 cycles live 16³ chunk wireframes, translucent cyan **X-Ray Subway Cutaway**, all 4 shader inspection passes (Raw Albedo, Baked AO + Lightmap, Normals, ORM), and a golden-to-midnight lighting sweep.
  - Interactive modes: **Minecraft Walk** (collision, step-up, jump, left-click break / right-click place with local lighting & region re-mesh + debris), **Free Fly**, and **Ride Subway**.

## Known Rough Edges

- Three benign ANGLE HLSL `X3595` shader compiler warnings (`gradient instruction used in a loop with varying iteration`) appear in the console from `sampleShadowVogel` on D3D11; rendering and shadows are unaffected.
- `app/vendor/` copies Three.js r187 (`three.core.js`, `three.module.js`, `LICENSE-three.txt`) from the repository's existing Vespera demo for offline Pages hosting.
- Dynamic entities (subway trains, vehicles, mobs, commuters) use standard Three.js lighting without a dedicated environment map, so stainless subway cars use a subtle emissive lift inside dark tunnels.
