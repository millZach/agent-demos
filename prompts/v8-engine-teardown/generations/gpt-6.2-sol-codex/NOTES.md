# GPT-6.2 Sol (xhigh) — Build Notes

- **Prompt:** [`v8-engine-teardown`](../../prompt.md)
- **Model:** `gpt-6.2-sol`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

# V8 engine teardown

Audio was checked by spectrogram and measured after encoding. Listening is pending.

Motion preview (`review/teardown-preview.mp4`) · 12-frame preview sheet (`review/contact-sheet.jpg`) · Exploded target (`review/exploded-target.jpg`) · Third-round stills (`review/last-round-stills.jpg`) · Windows render package (`review/windows-render.zip`)

The visual target is the open engine at 0:21.10 (frame 634). Warm cream studio light separates the graphite casting, milled aluminum and polished journals. The crank is below the open block, the pistons are above their bores, and the exposed near head shows the springs and gallery. Full-quality target PNG is `renders/bench/frame_0634.png`.

## Shots and render timings

Frame numbers are inclusive. The time in the second column begins on the shot's first frame. Render ranges are measured from the 1080 × 1350 Cycles/OptiX samples on the build host's RTX 4060, including PNG writes. Other the build host activity varied during startup and the wide exploded samples. See `logs/motion.log` after `BENCHMARK START`.

| Frames | Time | What to look for | Last frame before cut | the build host seconds per frame |
|---|---|---|---:|---:|
| 1–90 | 0:00.000–0:03.000 | Orbit around the dressed engine. The first frame is the thumbnail. | 90 | 6.71–7.37 |
| 91–244 | 0:03.000–0:08.133 | Threaded cover screws turn out. The near cover lifts past the coils and reveals the paired rockers. | 244 | 7.15–7.67 |
| 245–371 | 0:08.133–0:12.367 | Intake and throttle lift, the belt and pulleys clear the front, and head bolts release before the decks open. | 371 | 6.78–6.90 |
| 372–503 | 0:12.367–0:16.767 | Rod caps separate underneath. Watch the first polished skirt rise at 0:14.57, then the next pistons follow. | 503 | 6.97–7.29 |
| 504–599 | 0:16.767–0:19.967 | Wet sump and timing drive clear the path. The crank drops out of its saddles at 0:17.63 and moves forward. | 599 | 5.42–10.13 |
| 600–746 | 0:19.967–0:24.867 | Slow drift through the exploded hold. The crank and pistons return first from about 0:22.3, then the heads and accessories seat. | 746 | 8.29–11.09 |
| 747–900 | 0:24.867–0:30.000 | Starter at 0:25.00, catch around 0:25.75, idle, and one rev around 0:28.6. Watch the belt, witness marks, throttle plate and mount movement. | 900 ends video | 7.97–12.94 |

## Still rounds

- Target study. Set the exploded arrangement and photographed frame 634 in `renders/target/frame_0634.png`.
- Round 1. Shot the assembled, exposed, extraction and startup beats. The stage edge showed, the wide crop clipped the bank and the near cover crossed the rockers. `renders/round-1/strip.jpg`
- Round 2. Built the warm circular sweep, darkened the casting, reframed the wide and close views and rerouted the cover. Ray tests found a collapsed head casting. `renders/round-2/strip.jpg`
- Round 3. Rebuilt the heads with blind combustion pockets and open spring galleries, added cam timing hardware and aligned the rods as they lifted. Added throttle motion and checked both sides of each cut. `renders/round-3/strip.jpg`
- Motion pass. Rendered every second frame, checked the removal and return sequence, and moved the watermark clear of the cover and the end mounts. `review/teardown-preview.mp4`

Geometry checks confirmed the cylinder-head pockets and bore openings, the eight seated piston and crankpin alignments, and positive rod clearance through the sampled liner envelopes. See `logs/candidate.log`.

## Recordings

The preview measures **−16.6 LUFS integrated and −1.9 dBTP** after AAC encoding. Both streams are 30.000 seconds. The Ford recording supplies the solenoid, crank, catch and idle. A short crossfade joins the second V8 recording for the single throttle blip. The four donor files were screened with FFmpeg spectrograms in `sound/spectrograms/`.

- “Ratchet Wrench Fast Multiple” by Rudmer_Rotteveel. CC0 1.0. Individual ratchet strokes follow visible releases. [Recording](https://freesound.org/people/Rudmer_Rotteveel/sounds/591529/) · [License](https://creativecommons.org/publicdomain/zero/1.0/)
- “Metal click” by xkeril. CC0 1.0. Metal contacts, seating and low room tone. [Recording](https://freesound.org/people/xkeril/sounds/742595/) · [License](https://creativecommons.org/publicdomain/zero/1.0/)
- “Starting of Ford V8 5 Liter engine” by noiseloop. CC BY 3.0 Unported. Trimmed, filtered, level-adjusted and crossfaded. The license allows commercial adaptation with author credit, a license link and a description of the changes. [Recording](https://freesound.org/people/noiseloop/sounds/455925/) · [License](https://creativecommons.org/licenses/by/3.0/)
- “v8 engine rev.wav” by overmedium. CC0 1.0. Selected one throttle blip and mixed it into the idle. [Recording](https://freesound.org/people/overmedium/sounds/651534/) · [License](https://creativecommons.org/publicdomain/zero/1.0/)

CC0 recordings allow commercial editing and redistribution without an attribution requirement. The Ford recording requires the following caption credit.

> Engine start and idle adapted from “Starting of Ford V8 5 Liter engine” by noiseloop, CC BY 3.0. Trimmed, filtered and mixed. [Original recording](https://freesound.org/people/noiseloop/sounds/455925/) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

## Portable render

Extract `review/windows-render.zip` on the laptop. Run from the extracted folder in PowerShell, setting the Blender executable path to the portable installation.

```powershell
$Package = (Get-Location).Path
$Blender = "C:\Path With Spaces\Blender\blender.exe"
& $Blender -b "$Package\final.blend" --python "$Package\render_final.py" -- --start 1 --end 900 --out "$Package\frames"
python "$Package\encode_final.py" --frames "$Package\frames"
```

The frame bounds are inclusive. Use the same `frames` folder in each chunk. The renderer validates PNG dimensions and checksums before skipping a frame. The scene uses procedural materials and Blender's built-in font. The encoder adds the watermark and the WAV and writes `v8-engine-teardown.mp4` and `contact-sheet.jpg`.

## Review limits

The preview uses 432 × 540 imagery sampled at 15 poses per second and encoded at 30 fps. Final settings use 1080 × 1350, 30 poses per second and shutter blur. Some of the small far-bank pieces overlap in projection during the wide hold. They read more clearly in the earlier close-ups. Laptop execution and listening remain for review.

The full 900-frame render is awaiting the review decision.
