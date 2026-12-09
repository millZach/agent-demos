# Gemini 4 Neon + Claude Fable 5.2 (with Opus 5.5 sub-agents): Build Notes

- **Prompt:** [`space-battle`](../../prompt.md), adapted from the original brief (its first lines say how)
- **Models:** `gemini-4-neon`, then `claude-fable-5-2` leading `claude-opus-5-5` sub-agents
- **Harnesses:** `antigravity` (the first build), `claude-code` (the rework)
- **Reasoning Effort:** `xhigh` for both lead threads; the Opus 5.5 sub-agents ran in builder and UI roles that are set to `xhigh`
- **Dates:** first build `2026-12-01` to `2026-12-02`, rework `2026-12-07` to `2026-12-08`
- **Play:** [`index.html`](index.html)
- **Source:** [`source/`](source/)

This entry is the work of three models in two stages, so it is not a like-for-like comparison with single-model entries. The folder is named for the first build (`gemini-4-neon` in `antigravity`), with a suffix for the rework.

## Who built what

- **Gemini 4 Neon** (a swarm of workers in one Antigravity thread, 14 turns) built the game from the original brief: the engine, the flight model, keyboard, mouse and gamepad controls, squadron AI, capital-ship combat, both missions, the hangar, the HUD and the sound engine. That build was set in an existing toy and film franchise.
- **Claude Fable 5.2** (Claude Code) led the move to an original universe. Its brief was to take over the game's highlight video and make it smooth; along the way the owner chose to replace the franchise's ships and station with an original fleet (sleek white, teal and orange Aurora ships against brutal charcoal and crimson Obsidian ships) and a diamond-shaped station. It renamed the game, briefed and reviewed the new fleet and station, built a fixed-clock film mode (`?film=1`) that a recorder steps frame by frame to make a highlight video (opened in a normal browser it stays black), moved the Citadel's shield towers to the face the attacking fleet sees, and rewrote the playtest suite's scripted pilot for the new station.
- **Claude Opus 5.5** sub-agents, briefed by Fable, modelled the ten fighters, the three capital ship classes and the Citadel as original brick-built designs, and adapted collision, shots, AI avoidance, capital-ship aiming and the siege beam to the Citadel's shape.

## The game

Two fleets fight around the Citadel, a double stepped pyramid split by a seam that leads to its reactor core. Each side has five playable fighters with their own stats and weapons, and destroyed ships break into bricks.

- **Aurora Fleet:** destroy the four shield towers on the Citadel's near face, fly down the seam and put torpedoes into the core. You lose if both Aurora carriers are destroyed first; the Citadel's siege beam is hunting them.
- **Obsidian Armada:** destroy both Aurora carriers before their bombers bring down the towers and breach the core.

### How to play

Needs a desktop browser with WebGL2, and a keyboard and mouse or a gamepad. There are no touch controls. Press `H` in the hangar for the full list.

- **Steer:** mouse or arrow keys. Gamepad: stick.
- **Throttle:** `W` / `S`. Gamepad: stick, or D-pad up and down.
- **Roll:** `A` / `D`. Gamepad: stick.
- **Afterburner:** `Shift`. Gamepad: `LT`.
- **Primary weapons:** left mouse button or `J`. Gamepad: `RT`.
- **Torpedoes, missiles, bombs, mines:** right mouse button or `Space`. Gamepad: `RB`.
- **Lock a target:** `Tab`, or `R` for whoever is attacking you. Gamepad: `LB`.
- **Camera, pause, controls:** `C`, `Esc`, `H`. Gamepad: `Y`, Menu, View.

## Deliverables

- **The built game:** `index.html`, four `.js` bundles, one `.css`, the Oxanium font and `audio/`, about 3.3 MB.
- **`source/`:** the TypeScript source (Three.js r172, Vite 6), with `public/audio/` holding the sounds a second time so that it builds on its own. Run `npm install`, then `npm run dev`. `source/scripts/verify-playtest.mjs` is the headless playtest suite, and `source/tools/` holds the film recorder and the checks used on the highlight video.
- **`stills/`:** the hangar, the opening of a battle, and the Citadel with its shield towers.

The game was built with `vite build --assetsDir .`, which puts every bundle beside `index.html`. The game loads its sounds by paths relative to the page, and this site's builder resolves a path relative to the file that mentions it, so with Vite's default `assets/` folder the sounds would not have been published.

Sound: 26 MP3s. The original brief asked for them to be transcoded from ElevenLabs-generated score and effect stems made for an earlier film project; each file has not been traced back to its stem. The two fly-by sounds were rebuilt from the game's engine and bolt sounds during the rework. Font: Oxanium, under the SIL Open Font License.

## Verification & Observations

- TypeScript type check: clean.
- Headless playtest suite on the real GPU: 135 checks passed, 0 failed (2026-12-07). Scripted pilots win both missions, and an idle player loses both.
- Two small changes came after that run: the hangar header (markup and style) and one line of victory text. They were checked by loading the hangar and starting a battle, not by running the suite again.
- Played from this site's build in Chromium: every request answered, no console errors, a battle started from the hangar with mouse clicks and ran at 60 fps.
- **Not checked:** nobody has listened to the sound in this build. Only Chromium was tested.
- The playtest suite runs in real time, so its frame-stall checks fail if anything else loads the machine while it runs.
