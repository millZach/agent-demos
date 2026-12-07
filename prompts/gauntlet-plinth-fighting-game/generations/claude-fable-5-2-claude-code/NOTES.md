# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-plinth-fighting-game`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-18`

## Original Build / Review Notes

# PLINTH - notes

Model: claude-fable-5-2, reasoning effort xhigh. Built 2026-11-19, 03:51 to 06:16, unattended.

## What is here

- `index.html` - the whole game in one file (about 607 KB, 8,400 lines). The only thing it loads is Three.js r187 from the
  jsDelivr import map (`three/webgpu`, `three/tsl` and the bloom and FXAA nodes from `three/addons`). No images, fonts,
  models or audio files exist anywhere: every mesh, material, glyph, animation and sound is code in that file.
- `plinth-demo.mp4` - the full `?demo=1` run: 1920x1080, 60 fps, 1,811 frames (30.18 s), H.264 High yuv420p, AAC 48 kHz
  stereo, faststart, 64 MB. First frame is ORLA on her stand, not black; the last frame is her win pose.
- `src/` - the source fragments `index.html` is built from (`node build.mjs`), `tools/` - the capture and test tools,
  `DESIGN.md` - the module contracts I wrote before building, `shots/` - the screenshots I judged from, round by round.

## What I built

**The fighting engine** (`src/40-sim.js`): a fixed 60 Hz simulation that knows nothing about rendering.
`sim.step([p1Bits, p2Bits])` is the only way in. The same inputs give the same fight: two runs of the same CPU match give
the same state hash, and the demo hashes the same every run.
- Every move has startup, active and recovery frames. Hitboxes and hurtboxes are not hand-placed rectangles: each
  frame the pose is solved (two-bone IK per limb) and the boxes are built from the solved joints, so they move with the
  animation. The same solve drives the 3D model.
- Walk, dash, back-dash (with invulnerable frames), jump, crouch; light, medium and heavy attacks standing, crouching
  and in the air, plus a forward+medium overhead for everyone. Mid, low and overhead guard rules; throws, throw escapes;
  hitstun, blockstun, hit stop, pushback (the attacker slides instead when the defender is cornered); launchers and
  juggles with a limit of three; soft and hard knockdowns; wake-up with invulnerability; counter hits; damage scaling;
  chains and cancels into specials and supers; a combo counter; input buffering through hit stop; motion inputs
  (quarter-circles, dragon-punch, half-circle, charge, double quarter-circle); projectiles that clash; super freeze.
- Best of three, 99-second timer, KO, time-out, double KO.

**Four fighters**, each with 10 normals, a throw, three specials in three strengths and a super:
- ORLA (bronze): slow, heavy damage, heavies and her charge soak one hit. Discus Throw (returns to her hand), Bull Rush,
  Tremor (low shockwave), super Olympian.
- KESH (marble): fast chains. Pirouette, Rising Arabesque (invincible start), Grand Jete (leaping overhead), super
  Danse Macabre.
- VIRE (glass): 830 health, zoner. Shard, Refract (three beam shapes), Mirage (shatter-step teleport), super Spectrum.
- JOINT (wood): long limbs with reversed elbows and knees. Snare (command grab), Long Arm (lunge that pulls you in),
  Cartwheel, super Disassemble (grab).

**CPU** (`src/48-ai.js`): plays through the same input bits as a person. It never sees inputs: it watches the
opponent's visible state through a reaction delay (21, 13 or 8 frames). It blocks (and picks high or low right more
often on harder levels), anti-airs, punishes recovery, techs throws, confirms hits into combos and supers, pressures
knockdowns, and each fighter has its own option tables.

**Modes**: Arcade (the other three, then a mirror match in alternate colours), Versus (two on one keyboard, or
gamepads), Training (dummy modes, hitbox display, frame data panel, input history), and the demo.

**Presentation**: two arenas, four materials with persistent damage (bronze dents and scuffs, marble chips and
spreading cracks, glass holes that re-form and leave seams, wood splinters and loose joints), fragments that stay on
the floor for the whole match, sparks, dust, swing trails, beams, a camera that tracks and zooms and cuts away for
intros, supers, the KO and the win pose, an original typeface, HUD and menus, and synthesised sound and music.

## How it was made

I wrote the design and contracts, the rig and pose system, the simulation, all four movesets, the CPU, the effects,
camera, game flow, demo and tools. Six modules were built in parallel by helper workers - forks of this same session,
so the same model at the same effort: audio, the Great Hall, the Foundry, the typeface and HUD, and the fighter models
(ORLA and JOINT; KESH and VIRE). I integrated and tuned their work.

## Checks I ran (finish criteria)

1. **Opens with no console errors, holds 60 fps.** Loaded from `file://` in headless Chromium 152 on this machine's
   RTX 4060, on both the WebGPU and the WebGL2 backend: zero console messages.
   Measured at 1920x1080 on the RTX 4060, running the whole demo in real time:

   | Backend | Average | Frames over 20 ms | Worst frame |
   |---|---|---|---|
   | WebGPU | 60.0 fps | 0 of 931 | 16.8 ms |
   | WebGL2 fallback | 58.8 fps | 22 of 1,059 | 33.4 ms |

   With the frame cap off, the same content runs at 2.8 to 3.4 ms a frame on WebGPU (about 300 to 360 fps) and
   2.5 to 2.7 ms on WebGL2 (about 370 to 395 fps).
   **This was not measured on a laptop.** An RTX 4060 desktop card is roughly two to three times a mid-range laptop
   GPU, so I expect 60 fps there with room to spare, but that is an estimate. If frames run long for more than a
   second the game lowers the 3D resolution a step and leaves the HUD sharp; that fallback never triggered here, so it
   is untested.
2. **Four fighters, full movesets.** All 84 moves (21 per fighter: normals, air normals, every special strength, throw,
   super) were run start to finish next to an opponent in the headless sim; CPU matches across all 16 pairings finish
   without errors.
3. **The fighting works.** Scripted rule checks pass: a low beats a standing guard and is blocked crouching; an
   overhead beats a crouching guard and is blocked standing; a throw beats a guard; a throw is escaped when the
   defender presses throw; armour soaks a hit and the heavy still lands; KESH's light, medium, heavy into Pirouette
   counts 7 hits; a launched body takes three more hits and then nothing; a double KO gives nobody the round.
   Training mode with hitboxes on: `shots/t-train-5M.png`. The checks are in `dev/rules-main.js`.
4. **Modes.** Driven with synthetic key presses, in real time and stepped: title, menu, select, versus card, arcade
   fight, victory, pause with move list, training. Versus with both halves of the keyboard works. Gamepads were checked with a mocked Gamepad
   API only - there is no pad on this machine. Easy against hard in mirror matches: hard won 12 of 12.
5. **Damage shows and persists** through rounds; debris stays on the floor until the match ends.
6. **The video.** See below.

## How the video was captured

`node tools/capture.mjs` loads `index.html?demo=1&capture=1` in Chromium with the real GPU (adapter reported:
`nvidia lovelace`, WebGPU backend). Each video frame is exactly one 1/60 s step of the game, rendered by the GPU, read
back and piped to ffmpeg. So the video is frame-exact, not a screen recording: it cannot show a dropped frame. The
real-time numbers above are the honest measure of speed.

Two things forced that route. Headless Chromium on this box will not present a WebGPU canvas to the compositor (a bare
WebGPU clear also comes back empty), so frames are read from an offscreen target through the same render path. And
there is no display in this session to record.

The sound is the game's own Web Audio code. In capture mode every audio call is logged with its time, then replayed
through an `OfflineAudioContext` in the same page and muxed in. Loudness is -16.4 LUFS, peak -2.4 dBFS.

The demo is ORLA against VIRE in the Foundry: fixed seed, and a recorded input timeline for both sides
(`src/46-demo.js`). It shows the statues stepping off their stands, a blocked shard, ORLA's armoured rush through a
second shard into a knockdown, a low then overhead that VIRE blocks, VIRE's low hit cancelled into a beam, the Mirage
teleport, the Spectrum super with its camera cut, a throw, a low then overhead that lands, and a four-hit combo into
the Olympian super for the KO in slow motion, then the win pose.

## Decisions I made

- **Statues are rigid segments**, one mesh per bone, not skinned. It suits statues, and it is what lets hits dent,
  chip and break individual parts.
- **Demo starts with preset super meters** (ORLA 20, VIRE 78). Two supers cannot be earned from nothing in 30 seconds.
- **The demo's sides are scripted, not live CPU.** The brief asks for pre-recorded inputs; both health bars still say CPU.
- **Motions are judged when the button goes down** and travel with the buffered press, so cancels work through hit stop.
- **Hitboxes reach back to the attacker's body**, so a strike cannot sail past an opponent standing very close.
- **The K.O. card waits** until the slow motion ends, so the final blow plays clean.
- **The video ends on the win pose**, not a fade to black.
- **Text**: no system font is used anywhere, including the HUD. The typeface is drawn from path data in the file.
- **Tied time-out or double KO** gives nobody the round and it is replayed.

## What was hardest

- Getting a real GPU into a headless browser: finding flags that give WebGPU the NVIDIA adapter instead of the
  software one, then discovering the canvas never reaches the compositor.
- Making one pose solve serve both the rules and the picture, with authoring simple enough to write about 200 poses
  by hand.
- Choreographing the demo. Every beat depends on exact frames and distances, so each change meant re-running the
  event log; one balance pass moved the KO from the third discus hit to the first.
- Bronze damage: ten beam hits on one spot first turned ORLA's face into a pale lump. Hits from beams now rake across
  the body and worn metal gives less each time.

## Known issues

- **Nobody has heard the audio or played the game by hand.** Sound was judged from spectrograms and loudness meters;
  play was judged from simulated inputs, CPU matches and screenshots. Feel is unverified.
- **CPU balance is uneven.** In CPU-against-CPU tournaments (24 matches each) VIRE wins most: 17, 18 and 16 on easy,
  normal and hard. ORLA wins 18, 12 and 6; KESH 3, 7 and 14; JOINT 10, 11 and 12. The CPU struggles to get past
  VIRE's zoning.
- **The CPU never uses jumping light or medium**, only jumping heavy. They work for players.
- **WebGL2 fallback hitches** on first use of some effects (the 22 long frames above). WebGPU did not.
- **Loading a match stalls for about a quarter of a second** while shaders compile. It happens behind the black fade.
- **The fighters read as jointed figures**, with visible seams at shoulders, hips and knees, and simple faces.
  Bronze dents are clear in close-ups and subtle at gameplay distance.
- **JOINT's loose joints** drift a few centimetres from his hitboxes when he is badly damaged.
- **A mirror match of two VIREs**: one does not refract the other.
- **Only run in Chromium 152 on Linux, headless.** No other browser, operating system or a real screen was tried.
- **First load needs the network** for Three.js from the CDN.
- **Limbs overlap** when fighters stand very close; a small depth offset hides most of it.
- **Arcade** is four fights with a continue screen and a text ending - no boss, no endings per fighter.

## Controls

- P1: W A S D, F light, G medium, H heavy, F+G (or R) throw.
- P2: arrows, `,` light, `.` medium, `/` heavy, `,`+`.` (or M) throw. Numpad 1 2 3 0 also work.
- Dash: tap forward or back twice. Block: hold back, or down-back for lows. Super: quarter-circle forward twice + heavy
  with a full meter (light+heavy together also works).
- Gamepad: stick or d-pad, X light, Y medium, B or RB heavy, A or LB throw, Start pause.
- Esc pauses and shows the move list. In Training: F1 hitboxes, F2 frame data, F3 dummy mode, F4 reset positions.
- URL switches: `?demo=1`, `?gl=1` (force WebGL2), `?fight=orla,vire&arena=foundry&cpu2=2`, `&mode=training`.
