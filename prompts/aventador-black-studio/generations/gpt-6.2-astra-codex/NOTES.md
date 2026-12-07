# GPT-6.2 Astra (max) — Build Notes

- **Prompt:** [`aventador-black-studio`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `max`
- **Date:** `2026-11-21`

## Original Build / Review Notes

# Aventador in a black studio · Revision 02

The 25.000-second phone cut is ready for Zach’s review. The first camera circles the parked coupé, travels through the passenger window and settles behind the wheel. At 17.000 seconds the film cuts to the exhaust. The second camera follows the release around to the illuminated nose and holds through the third rev. Watch the review with sound (`reviews/pass-02/preview-25s.mp4`)

**432 × 540 · 4:5 · 30 fps · 750 rendered time steps · stereo AAC.** The opening and closing photographs come from the encoded movie. Opening frame (`reviews/pass-02/decoded/frame_0001.png`) · Closing frame (`reviews/pass-02/decoded/frame_0750.png`) · Camera, audio and playback receipt (`reviews/pass-02/receipt.json`)

## Picture and timing

Frame 1 starts at 0.000 seconds. Each numbered frame lasts 1/30 second. The last picture starts at 24.967 seconds and holds to 25.000.

| Native frames | Screen time | Action |
| --- | --- | --- |
| 1–277 | 0.000–9.200 s | A complete 360° circle from the front passenger quarter, across the nose and driver’s flank, past the tail and back along the passenger side to the original position and heading. |
| 278–359 | 9.233–11.933 s | The same lens leaves the circle, closes on the right door and passes the mirror, sash and sill. |
| 360–434 | 11.967–14.433 s | The camera enters the cabin, passes the orange passenger cushion, console and starter cover, and pans across the stitched wheel. The cluster begins to wake at 398. The V12 catches at 404 and the display reaches full power at 406. |
| 435–510 | 14.467–16.967 s | The seated tach stays framed. The needle rises from idle to its first redline at **472 / 15.700 s**, then falls to 1,080 rpm by 510. The original N and 0 km/h stay fixed. |
| 511–560 | 17.000–18.633 s | The single cut lands on the plate, running lamps and common exhaust. The second redline is **547 / 18.200 s**. Second lift is **555 / 18.467 s**. |
| 561–668 | 18.667–22.233 s | A pullback opens the rear quarter into a continuous arc around the passenger side. Both factory light guides, projector surfaces and localized floor beams ramp up from 622 to 647. |
| 669–750 | 22.267–25.000 s | The camera holds the headlight-on front for 82 frames. The third recorded rise peaks at **701 / 23.333 s** and returns to idle before the cut ends. |

The warm flame is visible for nine frames, **554–562**. Its strongest shape is **558 / 18.567 s**. The changing tongue and its reflection originate at the common outlet. Ignition, all three crests and the release (`reviews/pass-02/revs-and-front-proof.jpg`) · Rear-to-front move at 30 fps with sound (`reviews/pass-02/rear-to-front-30fps.mp4`) · Closing arc and hold (`reviews/pass-02/closing-proof.jpg`)

## One circle and one window opening

The camera centre follows a 6.250 m radius at a fixed 1.320 m height. Its unwrapped bearing goes from +50° to −310°, a signed travel of **−360.000°**. Cruise speed is 40.72°/s with short eases. Frame 277 matches frame 1 in position and heading. The sampled exterior silhouette keeps at least 4.78% of frame width between the car and the nearer side edge. Eight views from the encoded lap (`reviews/pass-02/orbit-proof.jpg`)

Only the right movable door pane is lowered on the film copy. The camera crosses the original outer glass surface at frame **359.461**, at world coordinates **(1.122, 0.698, 0.915) m**, and its inner surface at **359.734**. At entry the centre clears the belt trim by **153 mm**, the A-pillar by **285 mm**, the header by **138 mm** and the mirror by **538 mm**. The closest point anywhere on the approach is the inner roof rail, **114 mm** away at 366.5. A 25 mm-radius virtual lens retains at least **85 mm** of clearance in the window passage. Window and cabin progression (`reviews/pass-02/entry-proof.jpg`) · Passage sampled every two frames (`reviews/pass-02/window-proof.jpg`) · Passenger window at full 30 fps with sound (`reviews/pass-02/passenger-window-30fps.mp4`)

The geometry check swept 632 quarter-frame segments against the registered vehicle surfaces and found zero crossings with solid trim, seats, wheel or lowered glass. The fixed quarter glass, passenger mirror, seals, sash, windshield and seats retain their fitted transforms. All four tyre bounds meet the floor at 0.000 m. The two cameras switch exactly once, between 510 and 511. Camera position, heading, focal length and focus distance remain constant during both holds. Native scene measurements (`reviews/pass-02/logs/native-receipt.json`)

## Target and visual review

The opening target established the Arancio Argos body, black wheels, tyre contact and restrained floor reflection. The reference comparison covers the supplied front, rear, cabin and instrument pictures. Working target (`reviews/pass-02/target/frame_0001.png`) · Supplied replica beside revision frames (`reviews/pass-02/source-comparison.jpg`)

| Pass | Pictures inspected | Adjustment |
| --- | --- | --- |
| 1 · 32 pictures at 432 × 540 | Orbit (`reviews/pass-02/round1-orbit.jpg`) · Approach and cabin (`reviews/pass-02/round1-entry.jpg`) · Cues (`reviews/pass-02/round1-events.jpg`) | The frontal crossing exposed a white rectangular reflection. Isolating the lights located the overhead blade. The cabin mirror and headliner also caught excess light. Light isolation (`reviews/pass-02/look-tests/isolation.jpg`) |
| 2 · 43 pictures at 496 × 621 | Window at two-frame intervals (`reviews/pass-02/round2-window.jpg`) · Ignition, gauges, exhaust and front (`reviews/pass-02/round2-events.jpg`) | Flagged the overhead reflections, reduced their reflected card and restricted the cabin lighting on the roof and mirror. The original trim and seat edge read throughout the crossing. |
| 3 · 40 pictures at 540 × 675 | Circle (`reviews/pass-02/round3-orbit.jpg`) · Passenger-side entry (`reviews/pass-02/round3-entry.jpg`) · Performance frames (`reviews/pass-02/round3-events.jpg`) | Reduced the warm reflection on the opening passenger shoulder and lifted wheel fill by 18%. Checked the light transition, steering-wheel detail, both end images and the shape of the flame. |

The saved scene has separate power curves for the original Y-guides, projector optics and left and right floor beams. Both floor beams read 0 W at 622 and 9 W at 647, 669, 701 and 750. The emitted headlight shapes and the localized floor reflections are visible in the decoded front. Powered front (`reviews/pass-02/decoded/frame_0750.png`) · Lighting and packed-scene readings (`reviews/pass-02/logs/portable-package.json`)

## Sound, source and credit

**Engine** — “Flame throwing Lamborghini aventador (revs and acceleration)” by **Supercars of the Nation**, published 30 April 2018 under CC BY 3.0. The uploader supplies the recording credit. The source pictures establish a first-generation LP700-4 coupé, with a fixed roof, early front treatment, triangular intake and recessed common outlet. The uploader leaves the recording car’s exact year and exhaust equipment unspecified. The film uses Zach’s commissioned 2011 model. All three revs come from distinct parked events in this recording. [Original recording](https://www.youtube.com/watch?v=zjpCwHToxIo) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) · Uploader’s license field (`audio/zjpCwHToxIo-credit.txt`) · Source pictures at each cue (`reviews/pass-02/audio/parked-source-cues.jpg`)

**Room** — “Very Quiet Indoor Roomtone” by **IENBA**, an empty conference room recorded in stereo with a Zoom H4n. Source seconds 1.000–26.000 run under film seconds 0.000–25.000, high-pass filtered with level and endpoint fades. [Original recording](https://freesound.org/people/IENBA/sounds/761024/) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

| Cue | Original recording, seconds | Film, seconds | Edit and perspective |
| --- | --- | --- | --- |
| Crank and catch | 51.130–53.160 | 13.045–15.075 | Original speed, close cabin, opens under the starter and cluster. |
| First throttle | 85.130–87.720 · crest 86.420 | 14.420–17.010 | Original speed, narrower in-cabin stereo and softer upper frequencies. |
| Second throttle | 80.650–85.700 · crest 81.790 · lift 82.030 | 16.920–22.523 | Pitch-preserving 0.90× tempo. Wider and brighter at the exhaust. The release decays under the arc. |
| Third throttle | 15.580–18.890 · crest 16.850 | 22.280–25.000 | A separate take from the parked car beside the painted wall. Pitch-preserving 1.21× tempo, filtered for the front perspective, with its own rise and decay. |

The excerpts are trimmed, stereo-adjusted, filtered, crossfaded and normalized. The engine note and its pitch changes are from the recording. The three animation peaks are calibrated to the instrumented LP700-4 redline of **8,500 rpm**. The manufacturer power rating peaks at 8,250 rpm. The source recording carries no tach telemetry. Recorded contours and timing keys (`reviews/pass-02/cues.json`) · [Car and Driver specification sheet](https://s3.amazonaws.com/amv-prod-cad-assets/files/2012-lamborghini-aventador-lp700-4-road-test-review-car-and-driver2012-lamborghini-aventador-lp700-4-specs.pdf)

The packed 48 kHz, 24-bit stereo master measures **−16.00 LUFS integrated and −2.85 dBTP**. The encoded AAC measures **−16.03 LUFS, −2.87 dBTP and 4.30 LU loudness range**. Its waveform aligns to the master to the sample at the crank and all three crests. The harmonic plot shows the separate climbs and recoveries. Source and mix spectra show the motor and room bed. The speech detector flagged **0 intervals** at its 0.35 threshold. The manager verified complete unmuted playback and decoded audio in Edge. The owner’s creative review is pending. Stereo master (`reviews/pass-02/audio/mix.wav`) · Three climbs and recoveries (`reviews/pass-02/audio/mix-harmonics-0.jpg`) · FFmpeg spectra of each recording region and the mix (`reviews/pass-02/audio/source-spectra.jpg`) · Speech screen (`reviews/pass-02/audio/speech-check.json`)

## Playback and portable scene

All 750 PNGs came from the revised cameras using background Cycles and OptiX on the build host’s NVIDIA GeForce RTX 4060. The MP4 presents each original time step exactly once at 1/30-second spacing. Every decoded frame was paired with its native PNG and the PNGs were checked against the original render manifest. Mean RGB difference was **1.31/255**. Through frames 343–373 the 95th-percentile luminance stayed at or above **35.1/255** with recognizable aperture or cabin detail. The camera and sampling seed remain fixed during the final hold. That hold accounts for equal pictures, with **744 distinct native RGB images and 732 distinct decoded RGB images** across the 750 time steps. Frame and stereo verification (`reviews/pass-02/logs/mux-receipt.json`) · Native render manifest (`reviews/pass-02/logs/render-manifest.json`)

The manager independently played the exact file through a mobile-sized Edge player with audio enabled. Edge presented **750 frames, zero dropped**. The manager passed the orbit, passenger entry, gauge, rear release, three rises and headlight finish for owner review. Manager handoff (`review-handoff-02.txt`) · Playback receipt (`reviews/pass-02/logs/manager-playback.json`)

The portable scene has a 1080 × 1350 gate and 96 adaptive Cycles samples, a 12-sample minimum, 0.022 noise threshold and GPU OptiX denoising. Exterior and cockpit use their approved denoising guidance. The two-file package was opened in isolation, its packed stereo soundtrack mixed back to PCM and compared with the master, and the installed lights read at the actual end camera. The source still contains all 384 registered parts. The review frames use 24 samples at 432 × 540. Portable scene (`final.blend`) · Standalone render script (`render_final.py`) · Revision build script (`reviews/pass-02/scripts/build.py`) · Camera moves (`reviews/pass-02/scripts/camera.py`) · Mix script (`reviews/pass-02/scripts/mix.py`) · Phone renderer (`reviews/pass-02/scripts/render_phone.py`)

Measured the build host seconds per frame for this **phone review** include denoising and saving PNGs. Each 50-frame batch starts a fresh Blender process. Future cross-GPU probes are frame 70 for paint and wheel, 359 for the window, 408 for the stitched rim, 472 for the gauge, 558 for the flame and 750 for both headlamps. Revision 02 production timings await approval for full-resolution rendering.

| Review section | Frames | Median | Mean |
| --- | --- | --- | --- |
| Exterior lap | 1–277 | 0.334 s | 0.369 s |
| Passenger entry | 278–434 | 0.471 s | 0.464 s |
| Steady tach | 435–510 | 0.593 s | 0.637 s |
| Exhaust | 511–560 | 0.367 s | 0.423 s |
| Rear to front | 561–668 | 0.356 s | 0.388 s |
| Steady front | 669–750 | 0.359 s | 0.380 s |

## Provenance and review status

The SHA-256 of the owner’s MP4 is `df6112eef0c0a9985bd7b13a03ec919540fc1822ee841e8662faefb08c6bb24b`. The matching portable scene is `9cb9d2a2c0343e445eb02e6b614ee6b5e5ccf025151c4fd258684b5c167a6deb`, the scene digest recorded when the 750 native frames were rendered. The same sole Codex builder session produced the original cut, revision and handoff using **gpt-6.2-astra, max**, thread `01a1ff93-ab32-7ee1-bb49-88fab4a96c79`. The provenance receipt includes checksums for the scene, master, manifest, scripts and builder session records. Provenance digests (`reviews/pass-02/provenance.json`)

The original phone film remains at its original path. Its private scene and report snapshot predates this revision. The manager holds the next production gate. Original phone cut (`reviews/preview-25s.mp4`) · Previous review and original probes (`reviews/pass-01-snapshot/REVIEW.md`) · Snapshot checksums (`reviews/pass-01-snapshot/SHA256SUMS`)
