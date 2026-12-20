# Loop the Room: build notes

- **Prompt:** [`loop-the-room`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning effort:** 25
- **Date:** `2026-12-19`

A toy car racing game in the browser. Six cars, one open track round a bedroom, three laps, and a lot in the way.

## How to play

- Phone, held sideways: slide the left thumb to steer, right thumb to use your item or brake. The car drives itself forward.
- Keyboard: W gas, A and D steer, S brake, Space uses the item, C camera, M sound, R restart.
- Items: a rocket, marbles to drop behind you, a shockwave, and nitro, which also takes you through marbles.
- In the way, in lap order: the desk jump, a wrecking ball, a loop, a shark that snaps, a robot vacuum, a crossing where the track cuts through itself, a bucket of marbles, a cat. On the last lap a pile of books comes down and becomes a ramp.

## Who did what

- Claude Opus 5.5 in one thread, no sub-agents. It reported its reasoning level as 25 when asked; the harness gave no name for it.

## How it is made

- **Race.** `src/sim.js` is the whole race with no drawing: driving, contact, weapons, hazards and five bots that look ahead. Whole races run in Node, so changes were checked over 120 races at a time.
- **Track.** One curve with an "up" at every point, so the loop is ordinary track.
- **Room.** Built and lit by scripts in headless Blender. The soft light is baked, the sun is live, so cars throw real shadows. Floor, wood and cloth are photographed surfaces.
- **Cars, shark, cat, vacuum, crane.** Sculpted from formulas in Python (`source/tools/sculpt.py`), no modelling program. The cat has layered fur.
- **Lens.** Shallow focus, as when filming something this small, a little glow, and an exposure that follows the light.
- **Sound.** Effects and three original songs from ElevenLabs; the prompts are in `source/audio/`. No band was named in a prompt. Nothing is synthesised in code.
- **Logo.** Outlines worked out in Python, then rendered as a real object in Blender.
- **Video.** Every shot is the real game. `source/film/director.js` stages a race, tries up to 160 starting points until the hit lands on the beat, and draws each frame as the average of 12 pictures for real motion blur. The sound is the game's own, made in step with the picture. The cuts follow the last 20 seconds of "Tin Can Drag Strip".
- The page is plain ES modules with no build step. `assets.json` only lists the files, so a static-site tool can find them all.

## Checks

All on a Windows laptop with its own graphics card, in headless Edge (2026-12-19).

- 120 races by computer: no car stuck, every car finishes.
- A driver who never steers is hit by the vacuum 27%, the ball 22% and the bucket 25% of the time, and nearly always had a free lane.
- Whole races through the real controls, by keyboard and by scripted touch, from menu to results and "race again": no errors.
- Frame times steady at 16.7 ms at 1280x720, 1920x1080 and 844x390 at double sharpness. The first 0.4 seconds of the countdown have a few slow frames.
- Sound: the song starts on Go, every switch works and is remembered.
- Bad connections: a file that fails, never comes or comes very late. The button offers "Try again" and the game starts after it.

## Known limits

- Not checked by the model on a real phone (speed, thumb feel) or with a real gamepad.
- One track. About 18 MB to download on a phone, with the song.

## Sources

- Surfaces: Poly Haven, CC0 (`source/tools/get_textures.py` lists them).
- three.js r187, MIT (`lib/LICENSE`).
- Lettering in the logo and the video: Titan One, SIL Open Font License.
- Everything else was made by the scripts in `source/`. Names, cars and designs are original. Not connected to any toy maker.
