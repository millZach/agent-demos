# GPT-6.3 Astra (max) · Model Gauntlet v2

[Event prompt](../../prompt.md) · `gpt-6.3-astra` · Codex · `max` · 2026-12-12

Windows 11, Intel Core Ultra 9 275HX, NVIDIA GeForce RTX 5070 Laptop GPU · 41 min 42 s

Four museum sculptures fight in two arenas. Chrome measured 59.95 fps at 1080p on WebGPU and WebGL2. Gamepad tests used virtual controllers.

[Original source](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-plinth-fighting-game/generations/gpt-6.3-astra-codex/index.html) · [WebGPU benchmark](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-plinth-fighting-game/generations/gpt-6.3-astra-codex/verification/bench-full.json) · [WebGL2 benchmark](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-plinth-fighting-game/generations/gpt-6.3-astra-codex/verification/bench-gl.json)

[Foundry exhibition match](https://github.com/millZach/agent-demos/blob/753c6dabc9f811efb5b3fc5f53dc07ef319826fd/prompts/gauntlet-plinth-fighting-game/generations/gpt-6.3-astra-codex/plinth-demo.mp4)

---

# PLINTH

Four sculptures climb down from their pedestals after closing time. Each body carries the record of the fight into the next round.

## Play

Open `index.html` directly in a current desktop browser. The HTML contains the game, its artwork and the audio engine. Its one runtime dependency is the specified Three.js library, loaded by import map from a CDN. An internet connection is needed for an uncached start. Click or press a key to unlock sound if the browser blocks autoplay.

Use **Tab** to switch between Arcade, Versus and Training. Choose a fighter with **Left** or **Right**, switch stages with **R**, set Arcade difficulty with **F**, and press **Enter** to confirm. Versus and Training have a second fighter pick. **M** opens the selected sculpture's moves. **P** pauses a match, **Esc** returns to the gallery, and **0** toggles sound.

| Action | Player one | Player two | Standard gamepad |
| --- | --- | --- | --- |
| Move, jump, crouch | W A S D | Arrow keys | Stick or D-pad |
| Light, medium, heavy | J K L | B N M or numpad 1 2 3 | A X Y |
| Throw or escape | U | G or numpad 4 | B |
| Super | I | H or numpad 5 | Either bumper |

Hold back to block a standing attack or overhead. Down-back blocks a low. Double-tap either horizontal direction to dash. Chain a light into a medium or heavy, then cancel on contact into a special. The three special motions are quarter-circle forward, quarter-circle back and a half-second back charge followed by forward. Finish each with an attack. The directions follow the fighter's facing. Use a full meter for a super.

In Training, **T** shows hurt regions and active attacks, **V** cycles dummy behavior, and **R** resets. The frame strip displays the last move, hit level, damage and startup, active and recovery counts. In Versus, pause before pressing M for the move sheet because P2 uses M for heavy.

## How the sculptures work

- **Orla** has a weighty bronze shell and a sun-patterned discus. Heavy swings absorb one hit. Impact compresses vertices and leaves a discolored rim.
- **Kesh** uses quick steps and sweeping kicks. Veining is part of the marble surface. New chips and branching cracks attach to the struck bone.
- **Vire** has low health and controls space with glass shards and a refracted beam. The faceted shell uses Three.js transmission. Shed glass gradually reforms.
- **Joint** has segmented wooden limbs, brass pins and unusually long command grabs. Hits leave wood slivers and loosen the articulated joints.

I built the bodies from lathed profiles, custom geometry and articulated segments. The same two-bone solver drives both the animation and the collision regions. The combat simulation advances at a fixed 60 Hz. Each CPU sees a delayed history of the other sculpture's visible pose. It commits to a short series of directions and buttons. It has no access to the human controller input.

The Great Hall uses a mirrored copy of each rig below a translucent polished floor. The Foundry uses a moving casting wheel, suspended crucibles, animated pours, rising particles and shimmering light over the hot metal. All texture fields, light masks, typography treatments and sound generators are written in the page. System typefaces supply ordinary text. The title is drawn from strokes. No art, font, audio or motion files are fetched.

## Recording and verification

Open `index.html?demo=1` for the repeating Foundry exhibition. The two controller tracks use a fixed seed and frame-indexed button words. They exercise the ordinary move parser and damage rules. Two independent replays produced the same ordered events as the recorded round.

| Time | Event |
| --- | --- |
| 0.00 s | Orla and Kesh on their plinths |
| 3.45 s | Light and medium cancel into Pirouette |
| 5.00 s and 5.82 s | Overhead and low guarded |
| 7.18 s and 8.32 s | Low and overhead connect |
| 10.97 s | Throw, followed by knockdown |
| 12.52 s | Solar Return projectile |
| 14.72 s | Three-hit sequence into Floor Glissé |
| 16.92 s and 22.35 s | Helios and Pas de Mort cinematic cuts |
| 26.52 s | Final heavy connects, triggering slow motion |
| 28.82 s | Winner's pose |

**Measured speed** was 59.95 fps at 1920 × 1080 on this laptop's NVIDIA GeForce RTX 5070 Laptop GPU in hardware-accelerated Chrome. The display-synchronized WebGPU run logged 1,837 animation frames over 30.625 seconds. Median spacing was 16.7 ms, the 99th percentile was 16.9 ms, and no gap exceeded 25 ms. A separate 12.06-second run with the WebGL2 fallback forced also averaged 59.95 fps. I opened the uninstrumented local gallery and demo and observed no console errors.

**Movie** — `plinth-demo.mp4` contains the entire round and victory, 1,852 frames at 1920 × 1080, constant 60 fps, lasting 30.867 seconds. Chrome reported an NVIDIA Blackwell WebGPU adapter with its software fallback flag clear. I advanced the actual game once per recorded frame, composited only the 3D and HUD canvases, and fed each timestamped frame to WebCodecs. The same Web Audio engine rendered the event schedule on a 48 kHz sample clock. FFmpeg packaged H.264 yuv420p and stereo AAC with fast start. I decoded and inspected frames from the opening, combat, super cuts, KO and ending. Both streams have the same duration. The audio measured −19.5 LUFS integrated and −1.9 dB true peak.

**Gameplay checks** — I drove the keyboard in the local browser and inspected Training with the hit regions on. All 56 character and move combinations connected in controlled training positions. I checked the four high/low guard outcomes, hit stop, armour, cancels, throw escape, jump, back-dash, launch, the three-hit air limit, wake-up, material damage, mark retention across rounds and glass restoration. Twelve CPU matchups across all three levels ended by KO. I checked best-of-three advancement, time-outs and all four Arcade pairings using shortened clocks. Two virtual controllers exercised both Gamepad API slots in Versus.

## Hardest parts and limits

A contact could pass through a nearby opponent when only the hand or foot was tested. Including the forearm or shin made close-range attacks reliable. A brief throw escape could disappear during hit stop, so the simulation now buffers the press. Profiling found first-use stalls on the round-card fade and first health-bar change. Priming those drawing operations before the clock starts removed both stalls in the final benchmark.

The sculptures are stylized. Damage uses local surface deformation, attached details and loose pieces, and the floor reflection is a mirrored rig. Heat shimmer uses moving light layers. Close throws and long extensions can intersect at some camera angles. I tested controller handling with simulated Gamepad API input. I did not test physical gamepads or measure performance on a second GPU.
