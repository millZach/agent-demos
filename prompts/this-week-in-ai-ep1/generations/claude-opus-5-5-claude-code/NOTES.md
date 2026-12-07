# Claude Opus 5.5 (high) — Build Notes

- **Prompt:** [`this-week-in-ai-ep1`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `high`
- **Date:** `2026-11-15`

## Original Build / Review Notes

# Review stop 2: test rounds + low-quality video (before the final render)

All 8 style-frame notes are fixed (see round 0 below). The whole level now runs as a real game. The video is
the game replaying a scripted input track (`game/js/track.js`), one frame at a time in headless Chromium.

## Target picture
- `review/target_boss_fight.png` (frame 784, 13.1 s): the hero leaps a bouncing GPU while firing cursor bolts,
  Jensen winds up the next throw, chips and casings lie on the deck, and the boss bar drains.

## Last round's test images (all 1080x1350, frames straight from the game)
- `review/test_00s_thumbnail.png`: frame 1, the thumbnail. "THIS WEEK / IN AI" logo with an EP 1 badge, the hero
  mid-jump firing, a $2 drone, and the boss silhouette looming behind the skyline (swept hair, collar, grin).
- `review/test_01s_split.png`: a $2 drone splits into two $4 drones ("X2" pop).
- `review/test_05s_price_sign.png`: the "PRICE DOUBLES NOV 30" billboard passing (on screen about 2.5 s).
- `review/test_09s_boss_title.png`: the arena locks (the shutter slams), the "BOSS: JENSEN HUANG" title card,
  and Jensen lands with a shake while the bar fills.
- `review/test_15s_fight.png`: mid-fight.
- `review/test_19s_resigned.png`: the music cuts, the bar turns grey and reads "RESIGNED — / EFFECTIVE
  IMMEDIATELY" in flashing red, and a "?" appears over the hero.
- `review/test_20s_jacket_drop.png`: he drops the jacket. It falls with gravity and lands in a heap with dust.
  He waves, then strolls off screen in his tee.
- `review/test_22s_interim.png`: the bar renames to "INTERIM BOSS: / COLETTE KRESS (ALSO CFO)" in gold and
  refills. She walks in holding the giant report "Q3 / EARNINGS: / NOV 17".
- `review/test_25s_tbc.png`: "TO BE CONTINUED" drops and lands with a bounce and a shake.
- `review/test_28s_endcard.png`: the end card in the game's world. "NEXT WEEK'S BOSS?" over three spotlit "?" silhouettes.

## Low-quality video
- `preview_lq.mp4`: 720x900, 60 fps, 30.0 s, with the full synthesized soundtrack, normalised to about -16 LUFS.
  The final render will be 1080x1350 at high quality.

Timeline (from the game's event log):
- 0.0 s: intro title.
- 0.9 s: first split.
- 8.9 s: arena lock.
- 9.7 s: boss lands.
- 18.95 s: resignation and music cut.
- 20.05 s: jacket lands.
- 22.05 s: rename and Colette's sting.
- 24.9 s: TO BE CONTINUED.
- 27.05 s: end card.
- 27.3 s: jingle.

## Rounds
- Round 0 (style notes): Jensen got layered silver swept-back hair with a forehead and a quiff, and heavier legs
  in a wide stance. The silhouette is rebuilt from his sprite (swept hair, collar, grin), and the moon moved off the
  title. The hero is now ~68 px with a 6-frame stride (contact, passing and push-off on each leg) and distinct
  jump-tuck, fall and squash-land frames. Drones are 1.4x bigger. Bolts are the tilted mouse pointer at every angle.
  The background layers are darker, and the catwalk sits higher. The floor is raised into a deck with a lit hazard face.
- Round 1 (first full run): replaced the solid-white boss hit flash (it read as flicker) with a one-tone brighten.
  White now flashes only on big hits, with hit-stop. The falling jacket was hidden behind him, so it now draws in
  front. The report covered Colette's face, so it was lowered. The hero moved off the gate.
- Round 2 (timing and fairness): the bot stalled 3 s on a high drone, so the arena locked at 9.6 s. Split drones now
  drop into the firing line faster, and the lock is back at 8.9 s. GPUs bounced too high to dodge, so bounces are
  lower and bolts ricochet off them (so they visibly bounce three times and shatter). The hero keeps facing the boss
  in the arena. There are no hits on the hero in the video. On sound: the beat after the cut was pure digital
  silence, so faint room tone was added, and a 0.8 s dead gap before the end card is now bridged by a longer
  TO BE CONTINUED chord.
- Round 3 (polish): bolts spark off Jensen while he's invulnerable (they used to pass through him). The drone hit
  flash is shorter, and new $4 drones don't flash. Spotlight streaks are fixed. A big two-line logo was added for
  the thumbnail.
- Round 4 (checks): the playable game was tested in headless Chromium with keyboard and touch (phone viewport):
  no errors, zero network requests, touch buttons below the canvas. Camera jitter was measured (only 1 px at
  run start/stop). The walk-off and entrance strips were checked.

## Known deviations, for your call
- The run cycle is 6 frames, not 3-5, because your note asked for contact, passing and push-off on each leg.
- The end card adds a small "THIS WEEK IN AI" line under "NEXT WEEK'S BOSS?" (series name, not a new fact).
