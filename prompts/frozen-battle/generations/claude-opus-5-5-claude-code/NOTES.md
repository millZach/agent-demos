# Claude Opus 5.5 — Build Notes

- **Prompt:** [`frozen-battle`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Date:** `2026-12-03` (published `2026-12-05`)
- **Standalone Repository:** https://github.com/millZach/frozen-battle
- **Finished 1080p Film (with sound):** https://github.com/millZach/frozen-battle/releases/tag/v1.0

## Overview & Architecture

Built in a single thread (no sub-agents) with Three.js r187 and zero external 3D models or textures. Every ship, planet, ring, fire volume, debris cluster, and camera move is a pure function of the battle clock (`film/src/timeline.js`), enabling deterministic single-frame rendering and seamless freeze, rewind, and release playback.

### Live Browser Player
- `film/index.html` runs directly in the browser with Play/Pause (`Space`), a timeline scrubber, and shot jump buttons.
- Live playback runs at 1280px wide with 1 sample/frame and sharpens when paused; the full 1080p multi-sample render (up to 128 samples/frame for motion blur and DoF) is hosted on the [v1.0 release](https://github.com/millZach/frozen-battle/releases/tag/v1.0).

### Iterative Polish Highlights
- **Flagship broadside (`film/src/gunnery.js`):** 12 aimed main turrets firing heavy salvos, small-gun streams, and an enemy ship breaking apart at 4.6 s before the fatal capital-ship strike.
- **Fighter clearance (`film/src/ships/fighterpaths.js`):** Six fighter squadrons dynamically bank clear between 6 s and 9.8 s so no ship ever pops out of view.
- **Battle-clock soundtrack:** Sound effects (`sound/events.json`, ElevenLabs score/sci-fi takes + Mixkit recordings) are indexed directly to the battle clock so audio slows, pauses with subtle muffled ambient air, reverses during rewind, and lands frame-accurately on impact.
