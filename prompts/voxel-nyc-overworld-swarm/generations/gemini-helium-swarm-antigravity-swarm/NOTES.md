# Gemini Helium Mega Swarm (26 workers, high/xhigh) — Build Notes

- **Prompt:** [`../../prompt.md`](../../prompt.md)
- **Model:** `gemini-helium-swarm` (coordinated by Gemini 4 Neon XHigh; 26 Gemini Helium High/XHigh swarm workers)
- **Harness:** `antigravity-swarm`
- **Reasoning Effort:** `high`
- **Date:** `2026-12-18`
- **Deliverable:** Self-contained zero-dependency WebGL2 application in [`app/index.html`](app/index.html) (no external libraries, CDNs, or network requests).
- **Showcase Video:** [`final.mp4`](https://github.com/millZach/agent-demos/blob/main/prompts/voxel-nyc-overworld-swarm/generations/gemini-helium-swarm-antigravity-swarm/final.mp4) (`1280×720`, `30.0 s`, `30 fps`, H.264 `yuv420p` `bt709` `+faststart`, AAC `48 kHz` stereo, `27.61 MB`).

## World Scale & Architecture

Built across 24 ES modules in `app/src/` with strict shared contracts (`src/core/contracts.js`, `src/core/voxelStore.js`):

- **Expanded Overworld Grid:** `768 × 144 × 896` voxels (`x ∈ [-160, 608)`, `z ∈ [-160, 736)`, `48 × 56 = 2,688` chunks of `16³`), `77` procedural block types (`BLOCK_COUNT = 77`), `16×16×231` PBR texture arrays (`albedo`, `normal`, `ORM`/emissive), greedy-meshed `Uint32Array` chunks with 3D BFS sky & block light propagation and `Uint8Array` light volumes.
- **Custom GLSL 300 es Shaders (`src/shaders/`):**
  - `worldShaders.js` — Voxel terrain/architecture lighting, AO, emissive blocks, dynamic point lights, fog, and shadows.
  - `skyShaders.js` — Atmospheric golden sunrise / Manhattanhenge / electric night sky dome and clouds.
  - `waterShaders.js` — Animated water shader with shore depth foam, reflections, and expanded infinite-ocean fade across `[-160..608, -160..736]`.
  - `postShaders.js` — Volumetric sunrise god rays, HDR bloom, and ACES tone mapping.
- **Living Minecraft Overworld (`src/world/minecraftOverworld.js`, `src/entities/minecraftMobs.js`):**
  - **West Bank Plains & Village:** 10 plains cottages (blacksmith w/ forge & furnace, church mini-tower, library, birch/oak huts), Hilltop Survival Cabin with panoramic lookout deck (`CRAFTING_TABLE`, `FURNACE`, torch posts, campfire), 3 irrigated wheat farms, hay bales, cobblestone well, oak-fence animal pens, Hudson dock, and a 3-tier waterfall cliff with a torch-lit coal/iron/gold/cyan-diamond ore cave.
  - **North Extreme Hills:** 5 jagged snow-capped peaks rising to `y=108` (`SNOW_BLOCK` above `y=64`), spruce taiga, carved open-sky natural stone arch with perched pines, and twin fjord waterfalls plunging into the Hudson and East River.
  - **East of Brooklyn:** Oak/birch/cherry/pine hills, Giant Red Mushroom Grove (12 domed red mushrooms), wooden watchtower beacon, and a height-capped sunrise valley (`y <= 30`) keeping Brooklyn Bridge sunrise god rays unobstructed.
  - **South NY Harbor:** 8 sandy/wooded/sea-stack islands and a striped cobblestone/red-brick lighthouse.
  - **96 Animated Minecraft Mobs:** 30 sheep (including 3 rare pink sheep), 20 cows, 18 pigs, 16 chickens (clustered around village wheat farms), and 12 villagers, plus 28 detected village torches and 2 campfires emitting live embers and smoke puffs. Ground snapping bans roofs, logs, mushrooms, and overhangs (`onCabinRoof: 0`, `hollowBelow: 0`).
- **New York City (`src/world/`):**
  - `terrainRoads.js`, `downtown.js`, `midtown.js`, `uptown.js`, `centralPark.js`, and `brooklyn.js` — Manhattan grid with One WTC, Empire State Building, Chrysler spire, Times Square graphic LED billboards and red TKTS steps, Statue of Liberty on Liberty Island, expansive Central Park (Bethesda terrace/angel, The Lake with boats, Belvedere Castle), Broadway subway tunnel & entrances, Brooklyn Bridge over the East River, and DUMBO alleyways.
- **Live Entities, Audio & UI (`src/entities/`, `src/game/`, `src/ui/`):**
  - `traffic.js` (231 vehicles/trains/boats), `crowds.js` (264 NYC pedestrians + 6 Brooklyn alley mugging vignettes with hold-up animation, flying cash, bodega neon, and flashing NYPD cruiser), `particles.js` (steam vents, mist, embers, smoke).
  - `audio.js`, `controls.js` (13 curated camera presets including `minecraft-village` and `minecraft-reveal`, plus free-fly controls), `hud.js` & `styles.css` (single-row frosted-obsidian 13-pill HUD at `1280×720` with toggleable world-space pins).

## 30-Second Showcase Video (`final.mp4`)

Captured deterministically from the live WebGL2 canvas (`stepFrames(2)` = `1/30 s` per frame, `1280×720`, ANGLE/D3D11, HUD & pins hidden, zero WebGL errors) across 8 spline-verified chapters (`963` raw frames blended with `7 × 0.30 s` cross-dissolves + `0.45 s` fade-in / `0.65 s` fade-out) and muxed with a synthesized warm ambient sunrise pad + celesta chime score (`48 kHz` stereo AAC):

1. `0.0–5.0 s` — Minecraft Village & Sunrise Reveal over Manhattan
2. `4.7–9.6 s` — Brooklyn Bridge Golden Sunrise
3. `9.3–13.5 s` — Central Park + Snow-Capped Extreme Hills & Arch
4. `13.2–17.2 s` — Brooklyn DUMBO Alley Mugging
5. `16.9–20.5 s` — Manhattanhenge 42nd St Canyon
6. `20.2–23.9 s` — Statue of Liberty & One WTC Golden Harbor
7. `23.6–26.8 s` — Times Square Neon Corridor
8. `26.5–30.0 s` — Electric Night Manhattan Skyline Finale

## Verification & Observations

- **Static & Contract Audit:** 24/24 JS modules pass `node --check`; all 10 GLSL 300 es shader programs pass syntax, varying, MRT, and attribute checks; `744/744` NYC core samples untouched by `buildMinecraftOverworld`; all 13 camera presets start in `AIR` with unobstructed sightlines.
- **Live WebGL2 Verification (RTX 5070 Laptop GPU, ANGLE/D3D11):** `0` console messages/errors, `0` WebGL errors, `0` page errors, `0` failed requests. Runs at **59–60 FPS** across `2,688` chunks (`1.34M–3.44M` triangles, `~9.0k–9.7k` live animated entity boxes), loading in `7.5–8.1 s`.
- **Swarm Fix Caught in Visual QA:** Initial visual review caught villagers walking onto the pitched Survival Cabin roof and campfire smoke crossing the `minecraft-reveal` lens; both were fixed (`avoidStandOn` + hollow-below roof check in `minecraftMobs.js`, and nudging `minecraft-reveal` to `[-58, 38, 314]` in `contracts.js`) and re-verified clean before video capture.
- **Stills:** Hero thumbnail (`thumbnail.jpg` from `09_minecraft_village.png`) plus 9 stills under `stills/` (`01-sunrise-bridge-hud.jpg` through `09-minecraft-mountains.jpg`).
