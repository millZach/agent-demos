# This Week in AI — Episode 1 (Film & Mini-Game)

## The plan (Zach approved it)

Series: "This Week in AI" — each week's biggest AI headline becomes a 30-second boss level,
and the tech CEOs are the bosses. Episode 1 is the week of Nov 9, 2026.

The facts on screen (verified; use exactly these, add no others):
- Nov 12, 2026: Jensen Huang resigned as Nvidia CEO, "effective immediately". No reason given.
- CFO Colette Kress is interim CEO and stays CFO.
- Nvidia's Q3 earnings are Tuesday, Nov 17.
- Nov 10: Google's Gemini 4 Carbon went GA at $2 / $10 per million tokens, rising to
  $4 / $20 after Nov 30.
Leave out the board investigation, any spy story and any person other than the two named
above. No claims about why he left.

**Subject.** An original 16-bit-era side-scrolling run-and-gun. Our own hero: a commando in a
hoodie and headset whose gun fires glowing cursor-arrow bolts. Two bosses as named pixel
caricatures: JENSEN HUANG (black leather jacket, black tee, swept grey-black hair, big grin)
and COLETTE KRESS (sharp business suit, shoulder-length hair, holding a giant earnings report).
Caricature the outfit, pose and attitude, never the person's ethnicity or body; keep both
affectionate and recognisable. Bosses lose comically (no blood, no gore, no death).
Originality: this is the run-and-gun genre, not a copy of any game. No Contra (or other
existing game) characters, sprites, logos, title lettering, level layouts or melodies.
Every sprite, tile, background and the pixel font are drawn by your code. Nothing downloaded:
no images, fonts, sounds or music.

**Look.** Night-time chip-fab city: layered parallax skyline with lit fab towers, cooling
towers and neon, server-rack platforms and catwalks in the foreground. A limited palette per
sprite with a strong accent colour (Nvidia-ish green for the boss arena, Google-ish
multicolour for the drone stretch, used as colour only, no logos). Juice: hit flashes, screen
shake on big hits, sparks, debris, muzzle flash, shell casings. Pixels stay crisp: draw at
360x450 and scale 3x with nearest-neighbour, no smoothing, no sub-pixel blur.

**Story, second by second (30 s at 60 fps = 1800 frames).**
- 0-2 s: the hero mid-jump, firing, with a huge leather-jacket silhouette looming behind and
  "THIS WEEK IN AI · EP 1" over the action. Frame 1 is the thumbnail: it must already look
  great and must not be black or a plain title card.
- 2-9 s: run-and-gun stretch. Gemini 4 Carbon price-tag drones ("$2") fly in; shot ones
  split into two "$4" drones; a sign scrolls past: "PRICE DOUBLES NOV 30". The hero runs,
  jumps between racks, clears them.
- 9-19 s: the screen locks into the boss arena. Title flash "BOSS: JENSEN HUANG". He throws
  bouncing GPUs that shatter into chips; the hero dodges and fires; his health bar drains
  steadily to about half.
- 19-22 s: the payoff. The music cuts dead. The health bar flashes "RESIGNED — EFFECTIVE
  IMMEDIATELY". He drops the leather jacket (it falls and lands with real physics) and
  strolls off screen. A beat of near-silence.
- 22-27 s: the health bar renames itself "INTERIM BOSS: COLETTE KRESS (ALSO CFO)" and refills.
  She steps in holding the giant earnings report, which reads "Q3 EARNINGS: NOV 17".
  "TO BE CONTINUED" lands.
- 27-30 s: end card, still in the game's world and style: "NEXT WEEK'S BOSS?" over three
  "?" boss silhouettes.

**Physics.** Arcade game physics done properly: gravity, jump arcs, bouncing GPUs, falling
debris and the falling jacket. Nothing passes through platforms, walls or the floor;
everything lands and settles on a surface.

**Camera.** Side-scroller that follows the hero with a little lead, locks for the boss
arena, shakes on big hits. The hero and bosses read clearly at phone size; bosses are big
(at least a third of the screen height).

**Format.** 1080x1350 (4:5), 60 fps, 30 s. Sound: chiptune music and sound effects
synthesized in code (pulse, triangle and noise channels like an old console), approved by
Zach in place of real recordings. No watermark. No "made by Claude" text on screen.

**Playable game.** The same code is a game anyone can play in a browser: keyboard (arrows or
WASD, jump, shoot) and on-screen touch buttons for phones, 360x450 canvas scaled to fit with
crisp pixels, sound starts on first input. Self-contained in game/ (index.html plus JS, no
CDN, no network requests), runs from a plain static file server. Do not publish it anywhere;
the manager asks Zach before anything goes online.

**Recording.** Deterministic: fixed 60 Hz timestep, seeded randomness, and a scripted input
track that plays the level for the video. Render each of the 1800 frames from the real game
code (e.g. headless Chromium stepping the game one frame at a time and reading the canvas),
never by screen-capturing in real time. The audio track comes from the same synth code and
the game's event log, so every sound lands on the frame its action is first seen.

Sound rules from Zach's earlier videos: one sound per visible action, its attack on the
frame the action is first seen; not every tiny event layered at once ("too busy"), and no
long dead gaps except the deliberate beat after the music cuts at 19 s. A driving music loop
under 0-19 s, cut dead at the resignation; a lighter, uneasy sting when the interim boss
arrives; a short jingle on the end card. Mix to about -16 LUFS.

## Quality bar

Aim at the best of the 16-bit era and today's top pixel-art indies.
- Art: clean hand-made-looking pixel art with deliberate clusters and shading, readable
  silhouettes, 3-5 frame walk/run cycles, squash on landings, no stray single pixels, no
  mixed pixel sizes, no smoothing. Caricatures recognisable at a glance.
- Motion: snappy, weighty game feel: anticipation on boss attacks, hit-stop on big hits,
  particles that fall and settle. Something new happens every one to three seconds.
- Text: your own pixel font, crisp, spelled exactly as in the plan, on screen long enough to
  read on a phone (at least 1.5 s for each headline line).
- Finish: no flicker, tearing, missing frames or popping; the thumbnail frame already looks good.

## Reporting
- Keep PROGRESS.md in your folder: one short plain line per milestone with the time,
  e.g. "14:05 hero sprite done, now the drones".
- First stop, style frames: once the hero, Jensen and one level screen are drawn, save
  style-hero.png, style-jensen.png and style-level.png (at 1080x1350, 3x scaled), write
  REVIEW.md listing them, and end your turn. The manager answers "go" or sends notes.
- Second stop: after your test rounds and the quick low-quality version, stop before the
  final render. Write REVIEW.md: the target picture, your last round's test images, the
  low-quality video, and one line per round on what you changed. Then end your turn. The
  manager answers "go" or sends notes; fix the notes and stop at the same point again.
- On "go" at the second stop: render all 1800 frames to frames/frame_0001.png onward, make
  final.mp4 and contact-sheet.png, and end your turn.
- Finished means final.mp4, contact-sheet.png and a working game/ in your folder and "done"
  as the last line of PROGRESS.md.
- No single command or wait longer than 4 minutes. Start long jobs in the background with
  their output in a log file, and check the log with `sleep 240` or less between checks.

## Zach's rules (from his video workflow, adapted to a 2D game)

Always run in the background: headless Chromium, node, python and ffmpeg only, at low
priority (nice) so the machine stays usable. Never open a window on a screen. Build
everything in code: sprites, tiles, backgrounds, font, animation, physics, music and sound.
After each build stage, render preview stills of several moments and look at them before
continuing. Never call something done from the code alone.

🔍Step 5: Test, look, improve
This is the most important rule. Don't go straight to the final render. Work in rounds:
Make a target picture first: once a rough scene is built, render one image of the best moment, make it look as good as possible, and aim everything at it.
Render a few test images from the key moments of the video, e.g. the start, the big moment and the end.
Look at them and be honest about anything that doesn't match the plan or looks wrong, e.g. flat materials, harsh light, objects floating or clipping through each other, the camera too far away.
Fix it, render the test images again and compare with the target picture and the last round.
Repeat at least three rounds. Then render a quick low-quality version of the whole video to check the movement and timing before the final render.
Don't show me anything until it matches the plan and you can't spot any mistakes.

🎬Step 6: Final render (adapted)
Render every frame from the game, then turn the frames into an MP4 with ffmpeg (H.264, yuv420p, AAC sound) so it plays on phones and X. Then make me a contact sheet: one image with 12 frames from across the video, so I can check the whole thing at a glance.

📱Step 7: Make it ready for X
Keep it 4:5. Vertical 9:16 videos can get cut off at the sides in X fullscreen on a lot of phones.
Never start on a black frame. The first frame is the thumbnail.
Sound for this video is chiptune synthesized in your own code (no downloaded sound or music). Mix the sound to about -16 LUFS so it isn't too quiet.
