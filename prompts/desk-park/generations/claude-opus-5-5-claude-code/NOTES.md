# Desk Park: build notes

- **Prompt:** [`desk-park`](../../prompt.md)
- **Models:** `claude-fable-5-2`, then `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning effort:** 25 (lead), xhigh (sub-agents)
- **Date:** `2026-12-19`

A fingerboard game in the browser. One realistic hand rides a small board round a skate park built on a desk, a low table and a window sill.

## How to play

- Phone, held sideways: the left thumb rolls and steers. Hold the right thumb and the board pops by itself onto ledges and rails; let go for an ollie, swipe for a flip (left kickflip, right heelflip, down shove-it, up 360 flip). Thumb still down on landing is a manual.
- Keyboard: W A S D, Space, F kickflip, G heelflip, V shove-it, R 360 flip. A gamepad works in theory; none was tested.
- On a rail, keep the ball in the bowl with sideways nudges.
- Menu: three looks, five songs, 24 goals (tick up to six to try, every fourth one earns a deck), nine decks, and the replay of the last and the best combo, which can be saved as a wide or an upright video.

## Who did what

- Claude Fable 5.2 led the first stage: the hand, the board, the first park and the controls. Claude Opus 5.5 led from the new looks onward: the 4x park in three looks, music, balance, goals, replays and clips. Sub-agents were Opus 5.5 at xhigh.
- The lead thread reported its reasoning level as 25 when asked; the harness gave no name for it.
- The work took several rounds of play and feedback over about 29 hours, most of it in two sittings.

## How it is made

- **Hand.** A CC0 base mesh, rigged, unwrapped and painted by scripts in headless Blender. No keyframes: two fingertip targets are solved every frame and the wrist follows on a spring.
- **Park.** `source/blender/layout_big.py` is the park as plain data. Scripts turn it into the model, a height map the board rides on, painted textures for each look and baked room light. The lamp or the sun is worked out live, so the hand casts a real shadow.
- **Riding.** `src/skate.js`: free roaming over the height map with help built in (low kerbs are hopped, a held thumb pops at the right distance, near misses of a rail are lined up).
- **Replay and clips.** The game records the board and every bone of the hand, plays rows back through new cameras with slow motion, and renders the film again at 1080p60 with WebCodecs and a small MP4 writer. Browsers without it film the canvas.
- **Sound.** Effects from ElevenLabs, five original songs from ElevenLabs Music with words written for the game. The prompts and words are in `source/audio/`. No band was named in a prompt.
- **Highlight film.** `highlight.mp4`, 20 seconds: ten scripted rides in the real game, rendered frame by frame through its replay cameras and cut on the beats of the last chorus of "Gravity Owes Me One". The board sounds are the game's own. `source/tools/highlight.mjs` films it, `highlight_sound.mjs` mixes it, `highlight_assemble.sh` joins them.
- The page is plain ES modules with no build step. `assets.json` only lists the files, so a static-site tool can find them all.

## Checks

All in headless Edge on a Windows laptop, with scripted touches on the built showcase site (2026-12-19). The scripts are in `source/tools/`.

- 124 checks pass on the build with the repaired rails: menus, a ride and a combo in each look, picking and doing goals, replay and saving both kinds of clip, music. Phone sizes 844x390 and 390x844. Two failed on the first run and pass since the test scripts were made steadier: one compared positions while the board was still rolling (or doing the kickflip the menu shows every nine seconds), the other missed one swipe right after taking a picture, and that miss did not come back in 15 more rides.
- Frame times: median 16.7 ms, worst 17.0 ms.
- Every one of the 24 goals can be done, and no goal in the test was ticked by a wrong trick (`goalcheck.mjs`).
- Replay cameras over 463 combos of random play, 926 films: inside something 0.01% of the time, board hidden 0.16%, never out of the picture (`filmcheck.mjs`).
- 42 minutes of random play: the board never got stuck and never fell through anything (`soak.mjs`). 47,112 starting poses round the three repaired pieces: it could ride away from every one (`wedgesweep.mjs`).
- A 4.5 second combo becomes a 1080p60 clip in about 3 seconds, 11 MB.

## Changes after the first release

- **Rails on stairs.** The handrail on the big stairs, the ledge beside it and the rail on the four stair sloped less than their steps, so their top ends sank into them. They now follow the steps and start above the top one. `source/tools/railclear.py` measures the gap under every rail and ledge in the park.
- "Grind the stair rail" now counts on an ordinary ride down that rail. Before, the grind was a little shorter than the goal asked for.

## Known limits

- Not tested on a real iPhone (speed, thumb feel, sound, saving a clip) or with a real gamepad.
- One place to skate. The best combo can be replayed only until the page is closed.
- In about 0.4% of rolling moments something pokes through the deck, and in the far corner of the park a replay camera can lose sight of the board for a moment.

## Sources

- Hand base mesh: Blender Studio "Human Base Meshes" bundle v1.4.1, CC0, https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip
- three.js r187, MIT (`lib/three/LICENSE`).
- Everything else, board, park, textures, deck art and room, was made by the scripts in `source/blender/`. Names and deck designs are original.
