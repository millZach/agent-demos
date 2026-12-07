# Claude Opus 5.5 (high) — Build Notes

- **Prompt:** [`desktop-breach`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `high`
- **Date:** `2026-11-15`

## Original Build / Review Notes

# Desktop Breach: second stop (test rounds and the low-quality video)

All of the style-frame notes are in: readable XP-style labels, ruled paper sheets peeking out of the folders
with no printed name on the flat icons, the clock with its own space in the tray, a real gun body with the
arrow cursor as its front end, a floor that reads as a surface, popups framed whole, and the wall standing
on a base with the smudge gone.

## Look at these
- **Target picture:** `target.png` (frame 704, the first hit on the bin, final quality).
- **Last round's test images (final quality, from `render_final.py`):** `renders/round3/frame_0001.png`
  (the thumbnail), `0210` (the drop), `0380` (a popup cracks apart while papers rain down), `0704` (the
  bin fight), `0935` (the bin has toppled toward the camera and spills), `1062` (the wall shatters) and
  `1180` (the clean desktop at the end).
- **Earlier rounds:** `renders/round1/` and `renders/round2/`.
- **Low-quality video:** `preview_lowq.mp4`: all 1200 frames at half size and 12 samples, scaled to
  1080x1350, 60 fps, with the final sound mix (−16.1 LUFS, true peak −4.5 dB).

## Rounds
1. **Round 1, after the first full animation:**
   - The paper bursts were giant sheets right at the lens; they are now smaller sheets that fly away
     from the camera.
   - The popups are spread out so each one reads alone when it's shot.
   - Hits on the bin got a star burst, a warm flash light and bigger sparks.
   - The ruled lines on the folder papers now show.
   - The bin fight moved to a 40 mm lens so the bin fills about half the frame.
   - The gun slides up into view instead of growing from nothing.
   - The crack star is bigger.
2. **Round 2:**
   - The cursor swings down to the lower right as an on-screen arrow, then turns into the gun's front.
   - The bin now rocks back from the last hit and topples toward the camera. A short gust along its
     axis as it lands blows the contents out of the mouth, so the spill is in view.
   - The glass cracks are thinner.
   - The end desktop is hidden until the white-out, so it no longer shows through the broken wall.
   - The push through the wall starts later.
   - The whooshes are now recorded swings (the first one looked synthesized on its spectrogram).
3. **Round 3:**
   - The flash light on popup hits is lower, so the popups stay readable as they crack.
   - The paper balls are crumpled paper rather than faceted rocks.
   - Popup debris now falls clear of the camera's dash path.
   - The camera steps around the fallen bin on its way to the wall.
   - The mix is rebalanced so the glass shatter is the loudest moment.

## Story as built (frame = 60 fps)
| Part | Frames | What happens |
|---|---|---|
| Desktop | 1–150 | Frame 1 is the thumbnail with three popups. The fourth pops open at 1.0 s (frame 61) and the taskbar gains its button. |
| Drop | 151–268 | The camera tips forward and falls in. The folders swing up into crates, popups peel off and hover, the bin rises, and the cursor swings down and becomes the gun. |
| Popup wave | 269–600 | Popups fly in. Two error bolts hit New Folder (3) and papers burst out (5.7 s), and another bolt later. Four popups are shot (6.3, 7.3, 8.0, 8.6 s) and break into their parts, which pile up. |
| Bin fight | 601–990 | The lid flips (10.2 s) and six throws arc out of the bin. The camera ducks and dodges between homework and My Computer. Four hits dent the bin and throw sparks. It topples and lands at 15.2 s (shake) and spills. |
| Breach | 991–1127 | The music cuts dead at 16.28 s. Shot one makes a crack star (16.55 s), shot two spreads the cracks (17.08 s), and shot three shatters the wall at 17.6 s. The shards fall and pile, and the camera pushes into the white. |
| End | 1128–1200 | The clean green-hills desktop with the arrow cursor, held to 20 s. |

**Last frame before each camera cut:** 1127. There is one cut, hidden in the white-out, to the clean
desktop; everything before it is one continuous shot.

## Final render (portable)
- `final.blend` (33 MB, every texture packed, every physics simulation baked into keyframes) and
  `render_final.py`. Tested from an empty folder:
  `blender -b final.blend --python render_final.py -- --start A --end B --out frames`.
  It prints `RENDER DEVICE: GPU BACKEND: OPTIX USING: ['NVIDIA GeForce RTX 4060'] DENOISER: OPTIX`,
  stops if it finds no card, writes `frames/frame_0001.png` onward and skips frames that exist.
  Settings: 1080x1350, 128 samples with adaptive sampling, OptiX denoiser, fixed seed.
- **Seconds per frame on <build-host>'s RTX 4060** (warm; the first frame of each run adds about 2 s):

| Part | Frames | s/frame |
|---|---|---|
| Desktop | 1–150 | 4.2 |
| Drop | 151–268 | 3.7 |
| Popup wave | 269–600 | 3.0 |
| Bin fight | 601–900 | 4.1 |
| Bin down and spill | 901–990 | 5.8 |
| Breach | 991–1127 | 3.6 |
| End | 1128–1200 | 0.7 |

  That is about 73 minutes for all 1200 frames on <build-host> alone, under the 8 s target everywhere.
- **One thing to know:** during one low-quality pass, a popup rendered solid black for about 90 frames
  in a row. It didn't happen again in a fresh run of the same frames, so it was most likely a texture
  that failed to load onto the graphics card while other apps were using it, kept by Blender's
  persistent data. The guard: render in runs of about 45 frames (the laptop script already does), and
  I'll scan every frame for sudden dark patches before encoding and re-render any that have them.

## Sound
- **Clips:** real Pixabay recordings, one per visible action, each starting on the frame the action is
  first seen. The eased moves were measured from the rendered frames: the drop shows from frame 154
  and the lid from frame 612.
  - shots
  - the fourth popup opening
  - popups cracking
  - error bolts
  - paper bursts
  - the bin's throws
  - the lid
  - the metal hits on the bin
  - the bin landing
  - the two wall cracks
  - the glass shatter (the loudest moment)
  - a swing for the drop and for the push into the light
- **Music:** "Electronic Retrowave" by The_Mountain (Pixabay Music). Its build-up lands as we land in
  the room. It sits under 0 to 16.28 s and cuts dead before the first wall shot.
- **Checks:** all clips were checked for talking with spectrograms, and none is labelled AI-generated.
  Mixed to −16.0 LUFS, true peak −4.5 dB.
- **Credits:** pages and licence in `sound/SOURCES.md`. Pixabay's licence needs no credit; an optional
  line is "Music: Electronic Retrowave by The_Mountain (Pixabay)".

## Rebuild
`scripts/tex.py` makes the textures, then `scripts/build.py` builds the scene, simulates and bakes
(about 30 s), then `scripts/pack_final.py` makes `final.blend`, then `scripts/mksound.py` makes
`sound/mix.wav` from `events.json`.
