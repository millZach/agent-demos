# GPT-6.2 Astra (xhigh) — Build Notes

- **Prompt:** [`corvette-showroom`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-20`

## Original Build / Review Notes

# Corvette showroom · preview review

## Source and staging

The five hierarchies in `source/lineup.blend` retain their geometry, paint shaders, small parts and original parenting. The build replaces the source studio and moves each car with its existing placement empty. The limestone deck is 195 mm above the surrounding terrazzo. The five positions run from −6.70 m to +6.70 m at 3.35 m centers. Their shared −8° parking angle opens the front corners to the moving camera.

## Rendered iterations

| Round | Files under review/rounds | Changes and observations |
|---|---|---|
| 1 | `01/frame_{0526,0001,0205,0750}.png`, `01.jpg` | First target at the Rapid Blue C8, followed by entry, C4 and exit. The 28 mm view left spare space around the cars. The broad reflections washed out the paint, and the closing angle favored the near car. |
| 2 | `02/frame_{0001,0091,0205,0319,0433,0526,0625,0750}.png`, `02.jpg` | A fixed 33 mm lens, tighter reflections, lower exposure and a higher closing position gave the cars stronger silhouettes. The window glass had bright sparkles, and the exterior read as grey. |
| 3 | `03/` | Clear low-iron panes, an exterior sky gradient, separately lit garden canopy, deeper end galleries and more neutral frontal fill. Closing camera pulled out toward the floor side of the display. |

## Camera and delivery

The camera stays level in roll with one fixed prime. The path eases into the opening C3 corner, tracks laterally past C4, C5 and C6, crosses the C8 nose, and rises to the view from the opposite end. The cars stay parked. The final frame range is 1–750 at 30 fps, 1080 × 1350. The master uses Cycles and GPU denoising.

Phone review and explicit approval precede final rendering. Final encoding requires a separate instruction after both machines' frame ranges are present.

The supplemental `reflection-study/` images toggle one gallery light at a time at two poses. The east softbox accounted for the broad white patch across the C8 hood. In round four it was moved, narrowed and dimmed. The overhead strip was softened, and the tracking section lowered to 0.83–0.89 m above the deck. `04.jpg` and the nine PNGs in `04/` record the result. The opener now includes the far C8 within the portrait frame.

The rendered preview sequence uses the same camera on every master frame, 1 through 750 inclusive. Review resolution is 512 × 640, with 32 Cycles samples, fixed sampling seed and OptiX denoising. Each frame is a new render.

## Cross-machine preview evidence

The manager ran the isolated scene and preview script on the Windows RTX 5070. The scene file hashes matched across machines, and the common frame 36 measured 42.43 dB PSNR. the build host supplied poses 1–36. Windows supplies 37–750 with the same 512 × 640, 32-sample settings. This establishes that Windows can open and render the packed template. The final-range CLI's interrupted-write and GPU-unavailable paths have not been exercised on Windows.

## Final render estimate

On the build host's RTX 4060, warmed 512 × 640 preview frames at 32 samples took about 0.77 s in animation batches and 1.03–1.11 s as individual writes. The final image has 4.45 times as many pixels, with a sample ceiling of 96. Scaling by both factors gives roughly 10–15 s per frame, or 2.1–3.1 hours for all 750 on the build host. A comparable effective rate on each GPU would give roughly 65–95 minutes of parallel rendering before file transfer. Adaptive sampling, contention and the laptop's sustained speed can change those estimates. All measured times come from low-resolution previews.

## Completed private preview handoff

Play the 25-second movie on the private phone share (private preview link removed) · Open the 12-frame contact sheet (private preview link removed)

| Time | Frame | Reviewed composition |
|---:|---:|---|
| 0.00 s | 1 | The C3 fills the near corner, with the white, red, yellow and blue cars receding to the right. |
| 3.00 s | 91 | The C3 chrome bumper, rounded fenders and front wheel are clear as the dolly moves along the deck. |
| 6.80 s | 205 | Arctic White C4, with the light separating the hood from the pale stone. |
| 10.60 s | 319 | Torch Red C5, with its low nose and closed headlamp doors visible. |
| 14.40 s | 433 | Velocity Yellow C6, with both the near wheel and swept lamp in view. |
| 17.50 s | 526 | Rapid Blue C8 in front three-quarter view before the camera crosses its nose. |
| 20.80 s | 625 | Frontal view through the C8 arc. |
| 23.20 s | 697 | Opposite C8 three-quarter as the camera rises. |
| 24.97 s | 750 | All five cars are distinguishable from the opposite end, with the platform edge and surrounding floor in frame. |

**Movie verification.** All 750 source PNGs passed CRC, RGB-mode, dimension and pixel-decode checks. The MP4 decoded completely. Its 750 evenly spaced H.264/yuv420p frames occupy exactly 25.000 s at 30 fps and 512 × 640. The stereo 48 kHz AAC track also occupies 25.000 s and decodes to digital silence in both channels. The fast-start index precedes the media data. Comparing each decoded frame to its corresponding numbered input gave a minimum of 42.25 dB and median of 43.47 dB PSNR. The largest frame-to-frame change in mean luma was 0.53 on an 8-bit scale.

**Visual and phone checks.** Inspected the opening, all five hero compositions and the closing reveal from the encoded movie. The contact sheet uses twelve decoded images from that same file. The private URL returned the exact local MP4 bytes and answered a byte-range request with HTTP 206. A 393 × 852 Chromium phone viewport played the URL through 25.000 s with zero reported dropped frames. Seeking to the car moments and 24.96 s worked. The physical-phone approval belongs to Zach.

**Portable handoff.** The production files are `final.blend` and the standalone `render_final.py`. The manager's Windows test establishes packed-scene loading and low-resolution rendering on the second machine. A separate CPU check using a real preview PNG and a simulated render callback exercised valid-frame resume, corrupt-frame replacement and cleanup after an interrupted write. An empty simulated device list raised the GPU-unavailable error. These runner checks are recorded in `logs/runner-cpu-check.log`.

**Files.** The film is `preview.mp4` (12,594,132 bytes), the sheet is `contact-sheet.jpg`, and the extracted stills are under `review/selected/`. The existing private share links to the film and sheet through `phone-preview/`. The verified movie SHA-256 is `174e7382aa81328ec7c936e2d5744b967db782e8647d4de1d9aaafb85373236a`.

The preview handoff is complete. Final frame rendering awaits Zach's explicit approval after phone review. Final encoding awaits a separate instruction once all 750 production frames are present.

## Approved production timing batch

Zach approved the phone preview and production rendering on both GPUs. The scene and standalone runner SHA-256 values match the saved preview inputs. The 45 laptop PNGs for frames 526–570 report a median render time of 9.78 s, with a range of 8.62–18.16 s. Comparison frame 526 is RGB, 1080 × 1350, at the approved 96-sample ceiling. Its embedded render time is 18.16 s, including the first scene synchronization. These measurements come from the delivered Windows PNG metadata.

The manager measured 47.23 dB PSNR between the two final-resolution versions of frame 526 and reported approximately 12.25 s on the build host and 10.6 s per frame on the laptop including startup amortization. the build host owns 1–120 and Windows owns 121–750. The manager monitors the live ranges. The two release commands are in `FINAL-RUNNER.txt`. The prepared CPU encoder converts Blender's sRGB output to limited-range BT.709, encodes at CRF 16, and makes the PNG contact sheet from twelve decoded frames of the final movie.

## Final film delivery

Final film (private preview link removed) · 12-frame contact sheet (private preview link removed)

Completed 2026-11-20T22:25:08-08:00. The canonical sequence contains 749 Windows RTX 5070 frames and one the build host RTX 4060 frame (526). Competing Blender workloads and shared memory pressure limited the build host's contribution. The manager measured 47.23 dB PSNR on the cross-machine overlap and checked frames 525–527 at the transition.

The CPU encoder validated and decoded all 750 canonical RGB8 PNGs, including the zero-padded Blender frame numbers. The final movie decodes completely and presents 750 frames at uniform 1/30-second intervals. Video is 1080 × 1350 H.264/yuv420p, limited-range BT.709, CRF 16. Both the movie and its digitally silent stereo 48 kHz AAC track last exactly 25.000 s. The MP4 fast-start index precedes the media.

Compared every decoded final frame to its approved preview counterpart at 256 × 320 in a common BT.709 color space. Median structural similarity (SSIM) was 0.98911, with a minimum of 0.98673 across all 750 pairs. Visual inspection of twelve frames from the final movie confirmed the C3 opening, each generation’s hero view, the C8 arc and the closing view of all five cars.

The existing private share links to the verified film and PNG sheet. The movie is 38,349,235 bytes. Its SHA-256 is `1bf85fbc246ad30e971873927dbc1eb564ba2c29b71f11006a9e1e1f197fb0d2`. The contact sheet SHA-256 is `950c8047f1527164b2542d10a3c9df4fca42ce3dbc12fc80df04de09b5989bd7`.

## Music edition

Two finished masters are available on the private phone share. The approved silent cut is corvette-showroom.mp4 (private preview link removed), sourced from `final.mp4`. The music cut is corvette-showroom-lofi.mp4 (private preview link removed), sourced from `final-lofi.mp4`. Its music credit (private preview link removed) also appears in the MP4 metadata.

The music is Purrple Cat’s “A Short Walk With You,” from the 2018 self-released album *Up All Night*. The artist lists the groove at 77 BPM. The continuous excerpt runs from 00:53.500 to 01:18.500 at original speed. The opening enters just before the bass comes in. A 0.420 s entrance and 1.720 s closing fade ease the groove into the film and out on the wide reveal. Fixed gain of −5.35 dB preserves the recording’s dynamics. The original MP3 is retained in `music/`. [Artist source](https://purr.to/1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The decoded stereo AAC measures **−16.02 LUFS integrated** and **−5.68 dBTP**, with exactly 1,200,000 samples per channel at 48 kHz. Each channel carries music in every quarter-second window. The opening and closing 50 ms measure approximately −43 and −62 dBFS RMS. Decoded AAC matches the intended faded reference with correlations exceeding 0.9999 in both channels.

Inspected the source passage and the decoded AAC spectrogram. Both show repeating chord harmonics and percussion throughout. The speech detector found zero utterances of 250 ms or longer. Its two shorter candidate transients recur at the same points in later musical phrases. An ungated recognizer looped a phrase over the entire recording without a corresponding speech segment. Evidence is under `logs/lofi-qa/`.

A full audio/video decode completed without errors. All 750 video packets match the silent master in presentation time, decode time, duration, flags and byte count. The FFmpeg Annex B H.264 elementary-stream SHA-256 for both masters is `a293978d4ff239d58ff51f1e3026f74e16ddfca6d68e1d636eabcc8126d1ac60`. Both streams last 25.000 s, the video is 1080 × 1350, 30 fps, BT.709/yuv420p, and the revised MP4 carries the fast-start index before its media data.

Reproduce the music master and credit from the project root with `python tools/mix_lofi.py`. Both new private URLs served the verified file bytes. MP4 SHA-256 is `65640ad39aa3e37932f9c492e913a5b9d979cd54933ae9011006458333be47e7`. Completed 2026-11-20T22:37:15-08:00.
