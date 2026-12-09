# Space Battle

> **Adapted, not verbatim.** The brief this game was first built from asked for a game set in an
> existing toy and film franchise, and named that franchise's sides, fighters, capital ships and
> station. Those names are replaced below with the game's own (the Aurora Fleet and the Obsidian
> Armada, their ten fighters, the Carriers, Frigates and Dreadnoughts, and the Citadel), and
> machine paths, host names and thread ids are removed. The structure and the requirements are
> otherwise the original's. The first build followed the original brief; the ships and the station
> were later rebuilt as original designs (see the generation's notes).

/swarm The user explicitly asked you to **use the `swarm` skill** to build a playable **Three.js brick-built Space Battle** game, drawing on the brick assets, brick spec, and ElevenLabs audio from our finished brick-built space film project!

## 0. Swarm Coordinator Setup (Read First!)
1. Read the `native_swarm` skill (and `swarm_pane` if available in your skill list) and act as the **swarm coordinator** using the `swarm` tool (`title`, `add`, `status`, `post_message`, `read_board`, `swarm_wait`).
2. Design a **lean, non-colliding swarm** in the project folder (`workspace: "inherit"` with strict per-worker file/folder ownership so two workers never edit the same file):
   - **`architecture` / `engine`**: Vite + TypeScript + Three.js scaffolding, core game loop, flight physics, camera rig, lighting/starfield/post-processing bloom, collision/damage, and Citadel / capital ship battle director.
   - **`brick-ships`**: Shared brick/stud geometry & ABS PBR material system (matching the film's spec), plus all **10+ playable ships** (5 Aurora Fleet + 5 Obsidian Armada), **destroyer-class capital ships for both sides**, and the colossal **brick-built Citadel** (converting/referencing existing `.blend` assets where helpful, or crafting matching high-craft instanced brick meshes tuned for 60 fps WebGL).
   - **`battle-ai-fx`**: Swarm AI dogfighting squadrons (dozens of fighters per side), capital ship cannon broadsides, laser bolts, lock-on torpedoes/missiles, Citadel siege beam / seam run / reactor core chain-reaction, and brick-shatter explosion particles (tumbling bricks + glowing translucent fire studs).
   - **`ui-audio`**: 3D Hangar Ship Selector (choose **Aurora Fleet** or **Obsidian Armada**, spin/inspect all 5 ships per side with stats & weapons), crisp arcade-sim HUD (target lead reticle, radar/minimap, shields/hull, throttle/boost, objective tracker for Citadel integrity & wave/seam progress, victory/defeat screens), and Web Audio engine converting/using the film's ElevenLabs orchestral score & SFX stems.
   - **`verifier`**: Build/typecheck/Playwright headless Chromium visual & playtest QA — launches the app, inspects screenshots of the fleet/ship selector (all 10 ships), Aurora Fleet Citadel assault, Obsidian Armada defense, capital ships, HUD, and brick-shatter explosions, verifies zero console/WebGL errors, and publishes a live playable URL on the private network.
   - Show the user the `open_board` line returned by `swarm` when you create the swarm.

## 1. Existing Brick Film Reference Assets (READ-ONLY — Do Not Modify!)
Study and reuse the brick aesthetic, proportions, shader palette, and audio from our finished film project on the build host (built by an earlier swarm thread and finished by two later threads):
- **Brick Spec & Brick Library:** the film's brick spec, brick geometry library, shader library and effects library (exact ABS colors, raised studs, beveled silhouettes, glossy tiles, glowing trans-blue/red/green/orange elements).
- **Existing Hero Models:** three `.blend` ship models from the film, each with its build script. *(If you invoke Blender on the build host to inspect or export lightweight decimated GLBs, serialize Blender calls with a file lock and keep ≥3 GiB RAM free; never open Google Colab.)*
- **Existing ElevenLabs v2 Audio Stems:** the film's two stem folders (symphonic space-opera score, blasters, fighter fly-by Doppler scream, freighter engine roar, brick shatter, explosions, warp snap — transcode lightweight MP3/OGG copies into this game's `public/audio/` rather than referencing raw huge WAVs).

## 2. Core Game Requirements (Every Item Must Be Playable & Polished)
1. **Engine:** **Three.js** (Vite + TypeScript), running smoothly at 60 fps in a desktop browser with crisp ABS plastic shading, stud highlights, starfield skybox, dynamic lighting, and selective bloom for lasers/engines/explosions.
2. **Choose Your Side (Fleet Selection):**
   - **Aurora Fleet — Objective: Destroy the Citadel:**
     - Fight through Obsidian fighter squadrons and Dreadnoughts, knock out the Citadel's defense towers / shield nodes (or run the glowing seam), and fire torpedoes/blasters into the exposed reactor core to trigger a massive brick-built Citadel destruction sequence!
   - **Obsidian Armada — Objective: Defend the Citadel:**
     - Scramble from the Citadel / Dreadnought screen to intercept Aurora strike squadrons, torpedo bombers, and advancing Aurora carriers before they destroy the Citadel's reactor core! Win by repelling the Aurora assault waves (and/or crippling the Aurora command carrier) while keeping the Citadel intact.
3. **Massive Space Battle Scale:**
   - **Destroyer-class capital vessels on BOTH sides** actively firing glowing cannon broadsides with destructible turrets/subsystems:
     - **Obsidian Armada:** Multiple colossal brick-built **Dreadnoughts** flanking the huge **brick-built Citadel** (siege-beam emitter, a seam to fly down, greebled brick panels, surface cannon towers, exposed reactor core).
     - **Aurora Fleet:** Massive brick-built **Carriers** + **escort Frigates** advancing into battle.
   - **Lots of smaller fighter craft** (dozens of AI Aurora & Obsidian fighters) actively dogfighting across 3D space around the capital ships and the Citadel, shattering into tumbling bricks & glowing fire studs when destroyed.
4. **Playable Ship Roster — At Least 5 Fighters Per Side (10 Playable Ships Total):**
   - **Aurora Fleet (5 playable ships):**
     1. **Marlin** — Heavy gunship (broad hull, heavy cannons, heavy shields, lock-on missiles).
     2. **Kestrel** — Balanced starfighter (linked wing cannons, torpedoes).
     3. **Dart** — High-speed interceptor (blistering speed & agility, rapid twin lasers, missiles).
     4. **Anvil** — Heavy assault bomber (armored hull, twin forward lasers, heavy bomb bay).
     5. **Halberd** — Heavy strike fighter (tall stacked-wing silhouette, heavy cannons, torpedo payload).
   - **Obsidian Armada (5 playable ships):**
     1. **Shrike** — Nimble swarm fighter (twin lasers, built by the thousand).
     2. **Talon** — Razor-fast ace (wingtip lasers, high turn rate).
     3. **Revenant** — Shielded command fighter (shields, heavy twin lasers + lock-on torpedoes).
     4. **Breaker** — Twin-pod assault bomber (heavy hull, bombs for capital ships).
     5. **Stinger** — Gunboat (heavy cannon, area-denial charges, strong shields).
   - Each ship must have a distinct, unmistakably **brick-built 3D model**, unique flight stats (speed, maneuverability, hull/shields, primary & secondary weapons), and an interactive 3D preview turntable on the Fleet & Ship Selection screen.
5. **Controls, Feel & Audio:**
   - Intuitive arcade-sim controls (Mouse aim + WASD / Arrow keys for throttle, pitch/roll/yaw, Shift boost, Left-click primary blasters, Right-click / Space secondary torpedoes/missiles with lock-on indicator, `C` camera toggle between third-person chase & cockpit view, `Tab`/button target lock, `Esc` pause / switch ship or side).
   - Full Web Audio soundscape (looping orchestral battle score, ship-specific engine hum / fly-by scream, per-fleet blaster SFX, lock-on tone, torpedo launch, brick-clatter explosions, Citadel siege beam / detonation, volume & mute controls).

## 3. Verification & Delivery
- Verify clean `npm run build` / TypeScript typecheck with zero errors.
- Visually verify with headless browser screenshots (fleet/ship selector showing brick-built ships on both sides, active Aurora Fleet Citadel assault, active Obsidian Armada defense, capital ship broadsides, brick-shatter explosion, HUD readability) and confirm zero console/WebGL errors.
- Start a clean dev/preview server reachable over the private network so the user can open it immediately and play.
- Commit cleanly in the project folder. Do NOT embed images or videos in your final reply; link any markdown summary/verification docs by their full absolute path.
