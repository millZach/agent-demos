# Claude Sonnet 5.5 (xhigh) — Build Notes

- **Prompt:** [`gauntlet-zombie-shooter`](../../prompt.md)
- **Model:** `claude-sonnet-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-02`

## Original Build / Review Notes

# WRACKLIGHT - hold the lamp until dawn

A top-down zombie shooter in one HTML file. You are a lighthouse keeper on a small rock in the rain, at
night, and the drowned are walking up out of the sea. Open `index.html` in a current desktop Chrome and click.

## What is in it

- **Five tides**, each bigger than the last, ending with a boss. Win and you can stay on for an endless night.
- **The lamp.** The lighthouse beam sweeps the island by itself. Kills charge it. Press F and you take it
  over: aim it with the mouse and it burns whatever it crosses.
- **Six kinds of drowned:** the drowned, skitters, bloats (they burst), haulers (they drag an anchor and
  charge), spitters, and the Tollman, who carries a ship's bell on his back. His toll is a shockwave you can
  dash through, and it calls more of them.
- **Four guns:** Keeper's Six (revolver, never runs out), Gale Gun, Dock Riveter, Whaler's Lance. The last
  three arrive in supply crates.
- Oil flasks that leave fire, a dash, oil drums that explode, health and ammo drops, a kill-chain score
  multiplier, and a choice of one of three upgrades between tides.
- Title, pause, death and dawn screens, a saved best score, and a "watch it play itself" mode.

## Controls

| Input | Action |
| --- | --- |
| WASD or arrow keys | Move |
| Mouse | Aim |
| Left button (hold) | Shoot |
| R | Reload |
| Space or Shift | Dash |
| G, E or right click | Throw an oil flask |
| 1 to 4, or mouse wheel | Swap gun |
| F or Q | Seize the beam (when charged) |
| 1 to 3, or click | Pick an upgrade |
| Esc or P | Pause |
| M | Sound off / on |
| T (title screen) | Watch the autopilot play |
| Enter / R | Continue after dawn / start over |

## How it is made

Everything is code written in this folder. There are no images, fonts, models, sounds or libraries loaded,
and the page makes no network requests (about 235 KB).

- Own WebGL2 renderer: sprites painted with canvas calls at load, with surface normals derived from their
  shapes; many moving lights with real shadows; the beam visible in the rain; animated sea; ground textures
  generated on the GPU; stains and bodies that stay; bloom and grading.
- Lettering is a stroke font drawn by hand in code.
- Every sound and the music are synthesized sample by sample. The score adds layers as the fight gets worse.
- Source is in `src/`; `node build.js` joins it into `index.html`.

## About the demo video (please read)

`zombie-demo.mp4` is 37.4 s, 1920x1080, 60 fps, H.264 yuv420p with AAC audio.

- **The player is the built-in autopilot**, not a person. It writes only the same inputs a keyboard and mouse
  write.
- **It is a scripted late-game night, not a normal run.** It starts at tide 4 with all four guns and 160
  health; enemy packs arrive on cue; the lamp is made to charge slowly and is then filled on cue for the boss
  fight; the Tollman has 2800 health instead of 4200; he takes extra damage after 11.5 s of the fight so the
  clip ends on time; and the autopilot deliberately stands and takes his first toll.
  The same scene is in the game: press T on the title screen.
- **It was not recorded in real time.** The game was advanced exactly 1/60 s per frame in installed Chrome
  (headless, GPU: NVIDIA GeForce RTX 5070 Laptop GPU through ANGLE/Direct3D 11, not software rendering).
  Each frame's pixels from the game's two canvases went straight into ffmpeg (libx264).
- **The sound** is the game's own sound events from that run, rendered by Web Audio offline from the same
  synthesized samples and mix chain the live game uses.

## What was tested

- A script played the live page with real key and mouse events: 44 checks (the controls above, pause, mute, death
  and restart, upgrades, dawn, endless, watch mode, no console errors or warnings) all passed. A 40-enemy
  fight held a mean of 16.7 ms per frame (60 fps) on this laptop.
- The watch mode ran start to finish in real time and returned to the title.
- The autopilot played ordinary games from tide 1 to dawn, which is how a stuck-enemy bug was found and fixed.
- Screens, the video's frames and several window shapes were captured and looked at, over more than three
  rounds of fixes.
- Sound was checked by measurement only (about -13 LUFS, true peak about -1 dBFS, spectrum). **Nobody has
  listened to it**, and **no human has played the game**.

## What was hardest

- **Readability in the dark.** A night game with a dozen lights kept either hiding the keeper and the boss or
  blowing them out to white blobs. The keeper's hat, the boss's brightness and the flames each took several
  rounds.
- **The recording.** The browser's hardware video encoder gave visibly soft, blocky frames, so the capture
  was rebuilt to send raw pixels to ffmpeg. Chrome's debugging connection also stalled on messages over a few
  megabytes, so large transfers are sliced.
- **Staging the demo.** Changing even a particle changes the random sequence, so the fight plays out
  differently and has to be re-checked.
- **The mix.** Gunfire, sea and kick drum piled up below 80 Hz and ate the headroom; the master bus now trims it.

## Known issues

- Desktop only: mouse and keyboard. No touch or gamepad support.
- Needs WebGL2. Tested only in Chrome on this Windows laptop, not in Firefox, Safari or Edge.
- Takes about 5 seconds to open while it paints the art and builds the sounds.
- The picture is a fixed 16:9; other window shapes get black bars.
- Difficulty was tuned against the autopilot, which aims and dodges better than most people and rarely loses
  health. It may be too easy or too hard for you.
- Big enemies can snag on rocks. They slide off, or go under and come up somewhere else.
- The art is flat painted shapes with lighting on top; fire is simple particles.
- On a slow graphics card the game lowers its render resolution to keep up.

## Decisions made along the way

- **Concept:** an original setting (a lighthouse under siege by the drowned) with one signature mechanic, the
  beam you can take over.
- **Own renderer instead of Three.js**, so 2D sprites could have real per-light shadows and the beam could
  show in the air.
- **One fixed island** rather than random maps, so lighting and cover could be tuned.
- **Revolver never runs out**, so an empty reserve can never strand you.
- **No external anything**, including system fonts.
- **Demo:** a scripted late-game scene (details above) so about 37 seconds can show all four guns, the oil,
  an upgrade pick, the boss and the beam.
- **Capture:** fixed-step frames piped into libx264 (CRF 19, 30 Mbit/s cap) for an even 60 fps.
- No helper agents were used, nothing was installed or downloaded.
