# Claude Fable 5.2 (xhigh) — Build Notes

- **Prompt:** [`clawd-dimensions`](../../prompt.md)
- **Model:** `claude-fable-5-2`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-12-04`

## Original Build / Review Notes

# REVIEW: Clawd climbs the dimensions (Stop 2, second pass after notes 4)

The five faults in notes 4 are fixed and measured below. I have stopped here. The final render is not started. The Stop 2 review is kept as `review/REVIEW_stop2.md`; everything in it that this page does not mention is unchanged.

One thing changed that you did not ask for: the watermark's place in 4D to 7D. The bigger net now crosses its old place, so it had to move. See "Watermark".

## What to open

| What | Where |
|---|---|
| Low-quality whole video, changed stretches rendered again | `lowq/lowq.mp4` (45.0 s, 540x676, every second frame, frame number and watermark on). The Stop 2 one is `lowq/lowq_stop2.mp4` |
| Dense sheets, 1321 to 2261, every 6th frame | `lowq/dense_n4_1321_1639.png`, `lowq/dense_n4_1641_1919.png`, `lowq/dense_n4_1921_2261.png` |
| The "2D" label, 441 to 839 | `lowq/dense_n4_2D_label_441_839.png` |
| Twelve frames as the final contact sheet will look | `lowq/contact-sheet-lowq.png` |
| 51 frames at final quality, 1080x1350, from the changed stretches | `timing_n4/frames/` |
| New and reworded cues as "frame before, cue frame" pairs | `cues/pairs_n4_wide.png` |
| Cue list | `CUES.md`, `cues.json` (208 lines) |
| The render bundle | `final.blend` (4.25 MB, md5 `ab204c4723de10ca64e2758a72c78799`) + `render_final.py` (108 KB, md5 `c2944f43b5ce4c6b925945c5031b6d45`). Both files changed: replace both on the laptop |

## Frames whose picture changed

**448 to 833** and **1347 to 2271**. Nothing else.

Proof: the Stop 2 bundle and this one rendered the same 30 frames outside those stretches at the same settings, and every one matches to within 1 level in 255. That includes the frames at each boundary (446, 447, 834, 1346, 2272) and frames 1 and 2700. The first and last frames inside each stretch do differ (448, 833, 1347, 2271).

For the 720x900 preview that is 656 frames: 449 to 833 and 1347 to 2271, odd frames.

```
blender -b final.blend --python render_final.py -- --preview --start 448 --end 833 --out preview
blender -b final.blend --python render_final.py -- --preview --start 1347 --end 2271 --out preview
```

**The script skips frames that already exist.** Move the old frames of those two stretches out of the preview folder first, or render into a new folder and copy them over. Otherwise it prints `DONE 0 frames` and `RENDER FINISHED`, the chunk script counts that as a success, and the old pictures stay.

## The five faults

All widths are shares of the frame width, measured on the 540-wide low-quality frames or from the tracker that follows every block corner.

### 1. The "4D" label

How: the label is now an object in the scene near him, not on the monitor. The monitor no longer shows a big label from frame 1345, so there is only one "4D".

| Asked | Measured |
|---|---|
| Readable no later than 1348 | Whole on frame 1347, with a 7-frame flash, in the air over his head. 24% of the frame wide |
| Readable through the first look | It holds over his head from 1347 to 1433, through the whole first look (1348 to 1400) |
| Must not cover him | Its letters never touch his tracked box in any of the 925 frames from 1347 to 2271. Over his head it stays 5 to 10% of the frame height clear of him |
| Whole in the frame | Always. Closest to an edge: 2.7% from the left at frame 1481, as it swings round him |
| Pace and cue frames unchanged | Unchanged. From 1434 it swings round the left of him and is in its old place under him at 1500, the same frame and the same cue words as before |

### 2. 4D in the dark, 1500 to 1790

| Asked | Measured |
|---|---|
| No empty band wider than a fifth for more than a second | No band over a fifth at any frame. Widest: right 19.4% (frame 1623), left 15.0%, bottom 12.9%, top 6.2%. The same measure on the Stop 2 frames gives left 27%, right 30%, top 35%, each for over a second |
| Clawd at 45% of the width or more, low in the frame | 51.3% on average, least 46.5% (frame 1504). He sits between 50% and 84% of the way down the frame |
| The turn inside out excepted | 49.1% on average, least 38.7% (frame 1837, the slab) |
| The room big behind and above him | The cube alone is 59 to 61% of the width (frames 1560 to 1600) |
| Room never under about a third once it has fallen away | Least 33% (frame 1700), through to the end of 4D. The net spans the whole width; its right side runs off the edge from 1636 and its top from 1796. It is 29% while it fades out in the first second of 5D |
| The edges light him | Three warm lights stand where the net is and light only him: a warm rim on his top and sides |
| The edges glow | Edge glow raised 2.4 times and the bloom from 0.35 to 0.80 (held back in the middle of the turn inside out, which you said to leave) |
| The dark has depth | 520 dust motes that drift and catch the light, and a slow gradient: wide indigo with a warm core behind the net. No fog volumes: the gradient is in the background and the motes are tiny lit shapes |

### 3. 5D to 7D, 1921 to 2225

| Asked | Measured |
|---|---|
| Clawd at 40% or more | 47.4% on average. Under 40% only while he spins edge-on: frames 2162 to 2167 and 2176 to 2183, least 22.9% at 2179. Outside the spin the least is 42.0% |
| The picture fills the frame | Widest empty band 17.3% (bottom, frame 2225). The Stop 2 frames had 30 to 37% on three sides |
| 5D: every figure plainly a Clawd, fewer and bigger | Six whole Clawds, each about a fifth to a quarter of the frame wide, with eyes, arms and legs. He splits in two (first seen 1938), then each of the two splits again (1974). A fan behind and above him on six threads, whole at 1999 |
| 6D: few, big, folded, glowing | One Calabi-Yau surface, about a third of the frame wide, in the heart of the tree. It is the real shape (a slice of the quintic), opens from 2050 to 2101 and turns slowly. Glow on its rims |
| 7D: reads as doubling | A twin slides out from behind each of the six (first seen 2158, all out by 2192): two clear rows where there was one |
| Tick frames and hand-over kept | 1921, 2041, 2141, 2226 unchanged. From 2272 the camera and the picture are exactly as at Stop 2 |

### 4. The "2D" label

It now goes just over half of his walk with him (frames 448 to 610) and is whole in every frame until it goes out at 834. Checked on all 193 low-quality frames. Nearest the left edge: 10.7% of the width (frame 579). Nearest the top edge in the side view: 2.4% of the height (frame 809).

### 5. `RENDER FINISHED`

The script prints `DONE n frames in Ns`, then checks that every frame it was asked for is on disk and not empty, then prints `RENDER FINISHED` as its last line. If a frame is missing it prints `RENDER INCOMPLETE: ...` instead and exits with code 4. A run that finds every frame already there prints `DONE 0 frames` and `RENDER FINISHED`.

**Blender itself prints after the script ends.** On <build-host> the log ends:

```
RENDER FINISHED
BlenderMCP addon unregistered

Blender quit
```

So match the line (`grep -x "RENDER FINISHED"`), not the last line of the log. If the chunk script reads only the last line, tell me and I will end the process straight after printing it.

## Speed and memory

Final quality, 1080x1350, 59 frames from the changed stretches. **The glass piano render shared the card the whole time**, as at Stop 2, so these are not the card's own speed.

| Stretch | Frames | Seconds a frame | At Stop 2 |
|---|---|---|---|
| 2D: the label walks | 448 to 833 | 5.2 (4.2 to 6.5) | 4.8 |
| 4D: the two looks, on the desk | 1347 to 1500 | 38.2 (12.1 to 54.4) | 39.7 |
| 4D: room falls away and unfolds | 1501 to 1789 | 5.7 (3.2 to 6.6) | 3.8 |
| 4D: the turn inside out | 1790 to 1900 | 15.5 (6.6 to 25.6) | 14.6 |
| 5D to 7D | 1921 to 2225 | 8.4 (4.8 to 11.6) | about 5 |
| Hand-over into the ring | 2226 to 2271 | 5.1 | about 5 |

| Limit | Now | At Stop 2 |
|---|---|---|
| Average 12 s a frame | 8.7 s (6.5 hours on <build-host> alone, card shared) | 8.3 s |
| No part over about 25 s | Slowest part 4D: 16.4 s | 15.6 s |
| Heaviest frame under about 6 GB | Peak 1,651 MiB for this render; the other project's process held up to 2,310 MiB at the same time | 1,545 MiB |

Heaviest frames: 1425 (54.4 s), 1381 (51.8 s), 1365 (50.4 s), 1426 (45.0 s), 1431 (44.0 s). They are the same frames as before: the two looks on the desk, with the 32 see-through layers kept. The whole-video figure uses the Stop 2 sample for the stretches that did not change.

The 4D to 7D frames were timed on the bundle as it stood one number earlier (the "2D" label's walk was 0.60, now 0.55). Nine frames across 1347 to 2271 rendered with the final bundle match that pass to within 1 level, and the 2D frames were timed again on the final bundle.

## Empty-folder test

Run again on the final bundle, in a new folder holding only the two files (`logs2/port_test3.log`). It printed `RENDER DEVICE: GPU OPTIX ['NVIDIA GeForce RTX 4060']` and `DENOISER: OPENIMAGEDENOISE (GPU)`.

| Test | Result |
|---|---|
| Range 1057 to 1060 | 4 frames at 1080x1350, `DONE 4 frames`, `RENDER FINISHED` |
| Same command again | `DONE 0 frames`, `RENDER FINISHED` |
| `--preview`, 1997 to 2002 | Frames 1997, 1999, 2001 at 720x900 |
| Started from another folder | Frames land beside the script |
| Seven frames forwards, then backwards (1, 600, 1372, 1700, 2100, 2241, 2700) | Every frame the same to within 1 level |
| Frame 2100 alone against in a list | Same to within 1 level |
| Frame 1 against frame 2700 | Same to within 1 level: the loop still has no seam |

The script is plain ASCII, holds no machine paths and runs no shell commands. The blend has the same four packed images, no linked files, no fonts and no scripts. Not run on Windows: the laptop is yours.

## Watermark

Added at encode, so this costs no rendering. Three rows of the table changed:

| Frames | Where | Why |
|---|---|---|
| 1266 to 1464 (was to 1486) | In the dark to the upper right of him | The lamp now swings into that place at about 1466 |
| 1528 to 2224 (was 1500 to 2236, under his right half) | In the dark beside his feet, on the left, above the counter | From 1731 to 2000 the net's bottom room crosses the old place. With the frame full, this is the only dark space near him that stays clear from 4D to 7D |
| 2262 to 2462 | Over his head in the ring | Unchanged |

Checked on all 1350 low-quality frames: never inside his tracked box, nothing orange or bright under it. It is hidden for 234 of the 2700 frames (172 before). The new long gap is 1465 to 1527, about a second, while the camera swings from the desk into the dark and the room's edges sweep through every free place.

If you would rather hide it than have it by the left edge, it is one row in `tools/encode.py`.

## Cue list

194 of the 208 lines are word for word and frame for frame as at Stop 2. Every changed cue was looked at as a pair of frames.

**Gone (13):** 1418 "The screen comes back into the picture...", 1434 "Label "4D" lifts off the monitor", 1560 "The room is a small glowing cube, far off", the five "Tree level N of small Clawds grows out..." lines (1927 to 2003), 2051 "Blossoms open at the tips of the tree", 2101 "Blossoms fully open", 2204 "Blossoms close", and the old 6D and 7D tick lines (below).

**New (14):**

```
1347 Counter ticks to 4D (flash): the label "4D" appears in the air over his head [impact]
1434 Label "4D" starts to swing round his side, down towards its place under him
1560 The room is a glowing cube, big behind and above him [comes to rest]
1938 Clawd splits in two: two Clawds slide out from behind him, left and right, on glowing threads
1961 The two are in place [comes to rest]
1974 Each of the two splits again: four more Clawds slide out above them
1999 The tree is whole: six Clawds on threads, in a fan behind and above him [comes to rest]
2041 Counter ticks to 6D (flash) [impact]
2050 A folded Calabi-Yau shape starts to open in the heart of the tree
2101 The Calabi-Yau shape is fully open, glowing, turning slowly [comes to rest]
2141 Counter ticks to 7D (flash) [impact]
2158 A twin slides out from behind every Clawd of the tree
2192 Every Clawd of the tree has its twin: twelve [comes to rest]
2204 The Calabi-Yau shape folds away
```

**The "Counter ticks to ND" lines.** 5D, 8D, 9D, 10D and 11D are unchanged. 6D and 7D keep their frames and their first words but lose the endings ": the tree doubles" and ": the tree doubles again", because the tree no longer doubles on those frames. A look-up on "Counter ticks to 6D" still finds them; a look-up on the whole old line will not. There was no "Counter ticks to 4D" line at Stop 2, because the tick was off camera; there is one now at 1347.

## Still weak

Worst first.

1. **The hand-over into the ring, 2226 to 2266.** For about half a second the tree is a tangle of threads as it swings round into the ring, and "8D" sits among them. It was so at Stop 2; the bigger tree makes it a little busier.
2. **The watermark in 4D to 7D** is 3.2% of the width from the left edge, and at one moment (frame 1921) only 0.5% of the frame height from his tracked box. From 1347 to 1430 it stands level with the "4D" label over his head, 4.4% of the width apart, and the two read as one line.
3. **The 7D spin** takes him edge-on for 14 frames, under the 40% you asked for. The spin is the passed move and I did not change it.
4. **The first second of 5D** (1921 to 1990): the fading net is still behind the first split, so the first two Clawds come out against lines. From 1999 the picture is clean.
5. **The splits answer the ticks late.** New Clawds come out from behind their parent, so the first split is first seen 17 frames after the 5D tick and the twins 17 frames after the 7D tick. The cue list has the frames they are seen.
6. **The "2D" label in the side view** is whole but 2.4% from the top edge (frames 793 to 821). Moving it less brings it nearer the left edge in the walk: the two margins trade one for one.
7. **The prompt line `clawd@desk:~$ climb`** is cut by the left edge from about 553 to 700 as the camera follows him, and leaves through the top by about 720. It was so at Stop 2 and you named only the label, so I left it.
8. **One Calabi-Yau shape, a pale orange.** Its folds read at 540 wide. It is one shape, not three to five.
9. **Dust at final size** is small soft points (see `timing_n4/frames/frame_1701.png`). If they read as stars to you, one number turns them down.
10. **The low-quality frames are soft** (16 samples). I judged the glow, the rim light and the dust on the 51 final-quality frames and on 720x900 tests, not on the low-quality video.

Waiting for your word. After "go" and a frame range I start `render_final.py` as before.
