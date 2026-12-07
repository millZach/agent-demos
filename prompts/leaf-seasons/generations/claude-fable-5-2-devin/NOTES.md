# Claude Fable 5.2 (xhigh, Devin) — Build Notes

- **Prompt:** [`leaf-seasons`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `devin`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-21`

## Original Build / Review Notes

# Leaf seasons: review before the final render (pass 3, Zach's notes)

Everything is in `<PROJECT_DIR>/leaf-seasons/`. `frames/` is empty: I stopped before the final render.
All six changes from the pass 2 notes are in. One thing went wrong on <build-host> while I worked; it is under
"What went wrong" below and needs no action now.

## Watch and look

| What | File |
|---|---|
| Preview, 24 s, with sound | preview.mp4 (`<<PROJECT_DIR>/leaf-seasons/preview.mp4>`) |
| The same video played twice in a row | preview-twice.mp4 (`<<PROJECT_DIR>/leaf-seasons/preview-twice.mp4>`) |
| Frames 1438, 1439, 1440, 1, 2, 3 side by side, final quality | loop-check.png (`<<PROJECT_DIR>/leaf-seasons/loop-check.png>`) |
| 12 frames evenly round the turn (every 120 frames), final quality | tests/orbit.png (`<<PROJECT_DIR>/leaf-seasons/tests/orbit.png>`) |
| Target picture (deep red, 14.0 s, final quality) | target.png (`<<PROJECT_DIR>/leaf-seasons/target.png>`) |
| Last round's test images, 15 moments, final quality | tests/last-round.png (`<<PROJECT_DIR>/leaf-seasons/tests/last-round.png>`) |
| Green, red and dead leaf at twice their size from three points of the turn | tests/closeups.png (`<<PROJECT_DIR>/leaf-seasons/tests/closeups.png>`) |
| Green, red and dead leaf from 8 points of the turn | tests/all-sides.png (`<<PROJECT_DIR>/leaf-seasons/tests/all-sides.png>`) |
| The colour changes, one small frame every half second | tests/melt.png (`<<PROJECT_DIR>/leaf-seasons/tests/melt.png>`) |
| Back light on (top) and off (bottom) | tests/backlight.png (`<<PROJECT_DIR>/leaf-seasons/tests/backlight.png>`) |
| The leaf from underneath and from the side | tests/underside-and-side.png (`<<PROJECT_DIR>/leaf-seasons/tests/underside-and-side.png>`) |
| Each final-quality still at full size | `<PROJECT_DIR>/leaf-seasons/tests/final_check/frame_NNNN.png` (26 frames) |
| One frame every 2 s, decoded back out of preview.mp4 | tests/preview-decoded-sheet.png (`<<PROJECT_DIR>/leaf-seasons/tests/preview-decoded-sheet.png>`) |

**The preview plays at 30 fps; the final is 60 fps.** The preview is every second frame (1, 3, ... 1439) at
full size, 1080x1350, 128 samples a pixel. The final renders all 1440 frames at 384 samples, so its motion is
twice as smooth as what the preview shows. Pass 2's files are kept in `archive/pass2/`.

## The six changes

1. **Length.** 24.000 s, 1440 frames, 60 fps, 1080x1350. Every animated value is computed from
   `(frame - 1) mod 1440`. Frame 1441 holds exactly the scene of frame 1: camera, leaf placement, every vertex and
   every shader value differ by 0. Rendered, the two differ by at most 1 level of 255, the same as frame 1
   rendered twice.
2. **Camera.** One full turn round the leaf, 0.25 degrees every frame, never faster or slower. It looks down from
   46 degrees above level through a 55 mm lens, 31 to 38 cm from the leaf. The lamps are fixed in the room: a soft
   light above, two low fills, and the light that shines up through the blade. Frame 1 is the upright maple shape
   with the stem towards the viewer.
3. **Floating.** The view is three-quarter from every side: the blade is cupped, the lobe tips droop, the stem
   hangs below the blade and swings past the camera. The leaf rises and falls 37 mm (it is 130 mm across), rocks
   16 to 18 degrees from end to end, and flexes with the gusts measured from the sound. In the frame that is a
   drift of up to 59 px sideways and 82 px up and down. Nothing is under or around it.
4. **Slow colours.** The story runs at half speed, as in the notes: 0-3 s spring green, 3-6 s summer green,
   6-14 s yellow then orange then red, 14-20 s brown and curl, 20-24 s green returns and the leaf uncurls. Each
   change is now a melt: a patch of leaf takes 2.0 to 3.7 s to go from one colour to the next (pass 2: about 0.3
   to 0.7 s), and 2.0 s for the returning green (pass 2: about 0.13 s). Directions are kept: in from the edges,
   in from the tips, out from the stem.
5. **No reflection.** The floor is gone from the scene. Every pixel off the leaf is 0 in all 1440 frames.
6. **Sound.** The same recording and treatment, rebuilt as a 24.000 s loop: -16.0 LUFS, no click or dip at the join.

## Motion check

First on all 1440 frames at quarter size, then again on the 720 full-size preview frames. The two agree.

| Measure | All 1440 frames, quarter size | 720 preview frames, full size |
|---|---|---|
| Leaf area, share of the frame | 0.111 (frame 896) to 0.199 (frame 32) | 0.105 to 0.190 |
| Smallest area against largest | 0.56 | 0.55 |
| Leaf width, share of the frame | 0.67 to 0.89 | 0.68 to 0.89 |
| Leaf height, share of the frame | 0.40 to 0.72 | 0.40 to 0.72 |
| Nearest the leaf comes to an edge | 4.8% (left, frame 1089; right, frame 8) | 4.7% (left, frame 1137) |
| Largest change between neighbours against the median | 1.43 (frame 480 to 481) | 1.37 |
| Loop join against the median step | 1.20 | 1.27 |
| Pixels off the leaf that are not 0 | 0 | 0 |

- **Never edge-on.** The angle between the camera's line of sight and the leaf's plane stays between 42 and
  64 degrees (90 would be flat-on, 0 edge-on).
- **Loop join.** The seven steps round the join measure 0.938, 0.926, 0.938, 0.953 (1440 to 1), 0.952, 0.958,
  0.945. The join is above the median only because the fresh leaf at the start is large in the frame.
- **No side goes dull.** With the leaf frozen in one state and seen from 8 points of the turn, its average
  brightness stays within 154 to 174 (green), 143 to 161 (red) and 125 to 152 (dead) of 255.
- **Glow through the blade.** With the back light off, the leaf drops to 60% (green), 59% (red) and 69% (dead)
  of its brightness.
- **Nothing clips.** Brightest pixel across the 26 final-quality stills: 241 of 255.
- **Shimmer.** A quarter of a frame's motion changes the picture 0.32 to 0.36 as much as a whole frame (0.25 is
  ideal, 1.0 would be shimmer), measured at final quality in green, yellow, red and dead.
- **Thin parts.** In 8 of the 720 preview frames, 1 to 3 pixels of a tooth tip or the stem sit 2 to 5 px apart
  from the rest of the leaf. They are leaf, thinner than a pixel at that spot.

## How slow the colours are, measured on the preview

| Change | 10% of the leaf has changed at | 90% at | Middle 80% of the leaf takes |
|---|---|---|---|
| Green to yellow | 6.7 s | 8.6 s | 1.9 s |
| Yellow to orange | 9.0 s | 11.1 s | 2.1 s |
| Orange to red | 11.5 s | 13.3 s | 1.8 s |
| Brown to green | 21.3 s | 23.3 s | 2.0 s |

At 7.0 s, 77% of the leaf is part-way between green and yellow; at pass 2's matching moment it was 17%, with the
rest already done or untouched. For the returning green the figures are 60% now and 15% in pass 2.

Three things make it a melt. The fronts are far wider: for the autumn colours half of each sweep is mid-change at
any moment, where it was about a fifth; for the returning green a third, where it was 7%. The colour of a patch
now steps through
the hues (green, lime, yellow, orange, red, rust, tan); mixed as paints, a fifth of the yellow already looked
yellow, so a wide front still read as a line. And each change is paced so the leaf turns at a steady rate; left
alone, most of the blade turned within a third of the time.

## Sound

- Clip: "019607_WIND AND LEAVES", <https://pixabay.com/sound-effects/nature-019607-wind-and-leaves-53914/>
- Author: freesound_community (the Pixabay account that hosts field recordings brought over from Freesound; the
  page names no individual recordist).
- Licence: Pixabay Content License, <https://pixabay.com/service/license-summary/>. Free to use, no credit needed.
  **Credit line: none required.** If you want one: "Sound: Wind and Leaves by freesound_community (Pixabay)".
- Not labelled AI-generated.
- Loop: 37.0 to 63.0 s of the 68 s recording. Its last 2 s are cross-faded (equal power) into its first 2 s, giving
  exactly 1,152,000 samples (24.000 s).
- Loudness: `sound/wind_loop.wav` measures -16.0 LUFS, true peak -2.4 dBTP. The AAC in preview.mp4 measures
  -16.2 LUFS, peak -2.5 dBFS.
- Join, decoded from preview-twice.mp4: the level in the 100 ms steps round 24 s is -24.0 to -21.2 dB against
  -24.2 to -17.4 dB for the whole track, and the largest sample step at the join is 0.090 against 0.194 for
  ordinary moments. No click, no dip.
- Spectrogram I checked: sound/spec/mix-twice-spectrogram.png (`<<PROJECT_DIR>/leaf-seasons/sound/spec/mix-twice-spectrogram.png>`)
  (the loop played twice). Even broadband rustle, no voice bands, no line at 24 s.
- Treatment as before (rumble below 70 Hz out, 3 dB off the top, level drift evened, a 1.2 dB swell). One addition:
  this longer stretch holds a leaf snap 19 dB above the wind around it, where pass 2's loop topped out at 16 dB.
  Ten snaps are turned down by up to 4.3 dB so none stands more than 15 dB proud. That touches 0.3% of the loop.

## Final render

```
blender -b final.blend --python render_final.py -- --start A --end B --out frames
```

- `<PROJECT_DIR>/leaf-seasons/final.blend` (329 MB, seven textures packed, sha256 starts `4454cea255cf948f`)
  and `<PROJECT_DIR>/leaf-seasons/render_final.py` (sha256 starts `568b4bce1c527637`), for frames 1 to 1440.
- Tested from an empty folder holding only those two files, with the project's `tex/` folder hidden: it rendered
  seven ranges across the film, skipped a finished range on a second run, ended with `RENDER FINISHED` as the very
  last line,
  refused frame 1441, and with the card hidden printed `RENDER DEVICE: none ...` and exited with code 1.
  Log: `logs/portable.log`.
- Changed in the script since pass 2: the range is 1 to 1440, and a frame that fails is tried three times with
  the reason printed, 20 s apart.
- The device line on <build-host>: `RENDER DEVICE: GPU | OPTIX | NVIDIA GeForce RTX 4060 | denoiser OpenImageDenoise on GPU`
- **Camera cuts: none.** One continuous shot, so the 1440 frames can be split anywhere between <build-host> and the laptop.
- `scripts/encode_final.sh` has now run end to end on 1440 stand-in frames: 60 fps, 24.000 s, H.264, AAC at -16.2 LUFS.

Seconds per frame on <build-host> (RTX 4060) with the card to itself; the first frame of a run takes 1.3 s more:

| Part | Frames | s per frame |
|---|---|---|
| 0-3 s spring green | 1-180 | 3.8 |
| 3-6 s summer green | 181-360 | 3.0 |
| 6-14 s autumn | 361-840 | 3.1 |
| 14-20 s brown and curl | 841-1200 | 3.4 |
| 20-24 s green returns | 1201-1440 | 3.8 |

All 1440 frames on <build-host> alone: about 80 minutes. While another agent's render shared the card I measured 7 to 9 s
per frame.

## Rounds in this pass

- Round A (`renders/p3a/`): first stills from 8 points of the turn. The far side went dark and small; the leaf's
  centre was not the centre of the picture.
- Rounds B to D (`renders/p3b/` to `renders/p3d/`): green, red and dead leaf from the same 8 points. Fitted the
  camera's distance and centring to the leaf's outline, added the lean towards the camera, deepened the cup and
  droop, hung the stem below the blade, and moved the lamps so no side went dull.
- Rounds E to I (`renders/p3e/` to `renders/p3i/`): full-size stills. Summer green had cyan veins and a crisp yellow
  rim; changed to a 55 mm lens at 46 degrees for more depth; three lamp set-ups compared.
- Rounds J to L (`renders/p3j/` to `renders/p3l/`): widened the colour fronts and lengthened the ramp in from the
  margin; a red blotch at 17 s softened.
- Motion checks (`build/motion/`): four runs of all 1440 frames at quarter size. Made the drift three times larger
  after the first; re-fitted the camera after each change.
- Rounds M to Q (`renders/p3m/` to `renders/p3q/`): a rolled-over tip showed grey, so the underside became matt;
  colours changed from paint mixing to hue steps; each change paced evenly over its sweep.

## What I decided where the notes left it open

- **The leaf leans towards the camera all the way round.** It floats near level, tipped 3 degrees, and leans a
  further 7 degrees towards wherever the camera is: one slow circular sway per turn. With a fixed tip of 15 to
  25 degrees, the side tipped away from the camera shrank to about half the area or less (0.42 to 0.53 across my
  framing tests), so I used this instead. Say if you want the fixed tip back.
- **The camera's distance is not constant.** Its angle advances steadily, but it comes 18% nearer while the leaf is
  curled and breathes about 5% with the leaf's outline, so the leaf keeps its size in the frame. These changes run
  once or twice per turn; none has a start or stop. A truly fixed distance leaves the dead leaf at 0.60 of the
  frame width, against 0.67 now.
- **The dead leaf is only seen from one quarter.** It is fully curled from 19.8 to 20.1 s, when the camera is near
  300 degrees. Seen from the far side it would cover as little as 0.057 of the frame (`tests/all-sides.png`,
  bottom row), but the film never shows that.
- **Underside.** Built as a real one: paler, matt, veins standing proud. The film camera only ever sees it on the
  rolled margin and curled tips of the dead leaf.
- **Leaf changes beyond the notes.** A deeper cup and more droop at the lobe tips, the stem angled down from the
  blade, and summer green a touch lighter, all so the leaf reads as a solid thing from the side.
- **No lens blur at all.** Nothing but the leaf is in the picture, and it is sharp from tip to stem from every side.

## What went wrong

At 13:39 <build-host> ran out of memory while my render test (a 3 GB Blender) overlapped another agent's Blender render.
The memory watchdog ended a dozen processes. The one that matters is **Zach's irrigation service**: systemd
restarted it 10 seconds later, the controller was back online at 13:40:08, nothing was watering, there are no
alarms, and both programs still start at 05:00. Also ended, and all running again: the Hollowed ssh tunnel, a
dopamine-gt3rs guard, the secrets keyring, and a desktop accessibility service (that one I restarted myself).
Not recovered by me: one shell command in another agent's session that was writing
`previews/round-4/critique.txt`. That agent may need to write the file again; I do not know which project it is.

What I changed: every heavy job of mine now runs through `scripts/heavy.sh`. It refuses to start with less than
5 GB of memory available and marks the job as the first thing to end, so a shortage takes my render and not a
service. At 14:00 memory ran short again and the watchdog took my test run and nothing else, as intended. My
test's scratch folder also moved off `/tmp`, which on <build-host> is a RAM disk and was 77% full. At 14:08, with none of
my jobs running, the watchdog ended another agent's helper (`meshy-mcp-server`); since 14:10 it has ended nothing.
Memory on <build-host> is tight whenever two renders overlap, mine or not.

## What I could not check

- I cannot watch video or hear sound. Motion, the loop, the colour melt and the drift are judged from per-frame
  measurements and stills; the sound from spectrograms and meters. Whether the leaf now reads as floating is for
  Zach's eyes.
- The laptop render is untested from here: the script is written for Windows too, but it has only run on <build-host>.
