# GPT-6.2 Astra (xhigh) — Build Notes

- **Prompt:** [`v8-crossplane`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

# Crossplane V8 · 30-second preview for Zach

**Play the revised preview with stereo sound (`preview.mp4`)** · Editable Blender scene (`final.blend`) · Stereo WAV (`sound/mix.wav`) · Eight full-size ending proofs (`tests/rev30/ending-masters.jpg`)

The preview runs **30.000 seconds**, 900 unique frames at 30 fps, 432 × 540. All 660 decoded pictures before startup match the approved pass-2 preview byte for byte. The original mechanical stem also matches sample for sample in those 22 seconds. The added score starts with the opening picture. The production folder contains 660 verified master frames. The revised ending has eight isolated 1080 × 1350 test stills. **Manager action — play the preview for Zach and obtain his final go before rendering the ending.**

## What to watch and hear

Time zero is frame 0001. Frame 0900 is presented at 29.967 s and holds through the 30.000 s endpoint.

| Event | Onset | Peak | Return to idle |
| --- | --- | --- | --- |
| Starter and catch | 0661 · 22.000 s | Catch near 0686 · 22.83 s, settling from the ignition flare | About 0711 · 23.67 s |
| Short throttle blip | 0721 · 24.000 s | **0727 · 24.200 s**, about 947 RPM | 0759 · 25.267 s |
| Longer throttle blip | 0797 · 26.533 s | **0817 · 27.200 s**, about 1,579 RPM | 0860 · 28.633 s |

The engine idles for about 1.27 seconds between the first return and the second onset. After the second release it idles for the final 1.37 seconds. The tight running camera takes over at 0752 and eases to its approved endpoint at 0900. The complete damper and two near-bank coil centers remain in the frame. Starter and catch (`tests/rev30/motion-sound-01.jpg`) · First blip (`tests/rev30/motion-sound-02.jpg`) · Second blip (`tests/rev30/motion-sound-03.jpg`) · Final decay (`tests/rev30/motion-sound-04.jpg`)

The sound is the **same 1951 Mercury flathead V8** as the starter. lonemonk recorded both throttle variations with the same Zoom H2. The short blip uses take 2 at 19.550–21.470 s. The longer one uses take 1 at 20.910–23.200 s. Both retain their source speed and pitch. The edit crossfades their idle shoulders into the original engine bed. Source spectra (`sound/options/checks/rev-survey.png`) · Detailed harmonic traces (`sound/options/checks/rev-detail.png`) · Source files and credits (`SOURCES.md`)

The simulation integrates an RPM curve measured from the exhaust harmonic around each blip and scaled to the rig’s 650 RPM idle. These RPM values are estimates. The same crank phase drives the pistons, rods, camshaft, timing sprockets, damper, belt and driven pulleys. The butterfly opens and closes on its spindle and the loaded mounts react to throttle and crank phase. The evaluated butterfly adds approximately 30° of opening at the short peak and 52° at the longer peak. Evaluated motion checks (`logs/rev30-scene-check.log`)

## Score and mix

Kevin MacLeod’s **“The Complex”** supplies the low cinematic pulse. The excerpt is 13.850–43.850 s from his published 104 BPM instrumental. The un-ducked bed is set to −33 LUFS. It eases down 9 dB for the starter and 12 dB for each rev. It recovers to about −5 dB relative to the base between the blips. Over the final idle it returns to −4 dB and fades at the end. The original tool transients retain their pass-2 levels. Gain automation and edit points (`sound/checks/rev30-cues.json`)

| Measured audio | Integrated | True peak | Loudness range |
| --- | --- | --- | --- |
| Packed stereo WAV · 48 kHz, 24 bit | -16.1 LUFS | -2.9 dBTP | 19.0 LU |
| AAC in the delivered preview · stereo, 48 kHz | -16.2 LUFS | -2.6 dBTP | 19.1 LU |

The source WAV and AAC were checked with the same EBU R128 meter. Five waveform comparisons across teardown, catch, both blips and final idle found zero samples of relative lag. I used spectrograms and decoded audio measurements for sound review. An ear-based judgment of the music balance remains with Zach. Running mix spectrogram (`sound/checks/rev30-mix.png`) · WAV measurement (`logs/rev30-master-r128.log`) · AAC measurement (`logs/rev30-preview-loudness.log`) · Decoded sync and frame checks (`logs/rev30-sync-validation.json`)

**Posting credit.** Engine recordings by lonemonk, music by Kevin MacLeod. The full attribution includes all three Mercury titles, the score, licence URLs, download locations and adaptations. It is saved in the preview metadata, the packed scene and the source file. Exact posting credit and source evidence (`SOURCES.md`)

## Picture lock and technical review

- Ran the production renderer across the entire inclusive 1–660 range. It validated and reused 539 PNGs and rendered 121 missing frames. Verified all 660 frame checksums, dimensions and CRCs. The old ending frames, mix and scene are under `archive/pass-2`. The renderer checks a scene-and-settings fingerprint plus the PNG digest before any post-start frame can be skipped. A deliberately stale frame rendered on the first invocation and skipped on the second. Locked frame manifest (`logs/locked-picture-validation.json`) · Revised proof identities (`logs/rev30-reuse.json`) · Stale rejection (`logs/rev30-resume-check-1.log`) · Resume (`logs/rev30-resume-check-2.log`)
- Compared all 261 previously existing object transforms over the first 660 frames. Their matrix digest matched. The evaluated intake vertices also matched at eight selected protected poses. The preview retains the original encoded picture packets through frame 0660. Original scene comparison (`logs/rev30-old-matrices.json`) · Revised scene comparison (`logs/rev30-new-matrices.json`)
- Checked actual crank rates, butterfly angle, damper and pulley ratios during both events. The 25 moving crank, piston, rod and cap meshes passed contact checks against 13 fixed meshes throughout all 240 running frames. The padded watermark stayed clear at the sampled poses, including the extended final camera move. Running clearances (`logs/rev30-running-fit.log`) · Watermark (`logs/rev30-watermark.log`) · Camera crop (`logs/rev30-crop.log`)
- Opened the packed scene from an empty local folder, rendered and resumed an OptiX frame and exercised the missing-GPU failure. The packed sound digest matches the delivered WAV. Blender also mixed down the packed audio in that folder. Portable render test (`logs/rev30-portable.log`) · Packed playback (`logs/packed-playback.txt`)
- Reviewed the whole movie across its cuts, then checked start, opening, peak, release and idle in the four synchronized strips above. The first audio pass prompted a common-meter gain adjustment to the running stem. The picture and mechanical edit through 0660 stayed locked. All camera cuts in the revised movie (`tests/rev30/whole-preview.jpg`) · Pass-2 visual rounds and before/after findings (`archive/pass-2/REVIEW.md`)

## Camera cuts, proof frames and measured cost

The opening remains the target picture (`target.png`). Each link below opens a native 1080 × 1350 Cycles proof. Cost is mean seconds per master frame observed on the build host, using the completed production frames through 0660 and the isolated proofs thereafter. All proofs at a glance (`tests/last/proof.jpg`)

| Inclusive frames | Seconds | Shot | Mean s/frame | Master PNGs |
| --- | --- | --- | --- | --- |
| 0001–0091 | 0.00–3.03 | Assembled orbit | 4.36 | 0001 (`tests/last/frame_0001.png`) · 0032 (`tests/last/frame_0032.png`) |
| 0092–0169 | 3.03–5.63 | Ignition and fuel disconnection | 4.29 | 0092 (`tests/last/frame_0092.png`) · 0110 (`tests/last/frame_0110.png`) · 0122 (`tests/last/frame_0122.png`) · 0134 (`tests/last/frame_0134.png`) |
| 0170–0218 | 5.63–7.27 | Intake lifts | 4.45 | 0199 (`tests/last/frame_0199.png`) |
| 0219–0300 | 7.27–10.00 | Valve cover and rocker rail | 4.51 | 0240 (`tests/last/frame_0240.png`) · 0270 (`tests/last/frame_0270.png`) |
| 0301–0368 | 10.00–12.27 | Timing chain and sprockets | 4.57 | 0330 (`tests/last/frame_0330.png`) |
| 0369–0411 | 12.27–13.70 | Rod caps | 4.19 | 0401 (`tests/last/frame_0401.png`) |
| 0412–0476 | 13.70–15.87 | Piston through the bore | 4.52 | 0450 (`tests/last/frame_0450.png`) |
| 0477–0508 | 15.87–16.93 | Crank release | 5.14 | 0500 (`tests/last/frame_0500.png`) |
| 0509–0563 | 16.93–18.77 | Exploded hold | 5.00 | 0524 (`tests/last/frame_0524.png`) |
| 0564–0620 | 18.77–20.67 | Return to the decks | 4.81 | 0590 (`tests/last/frame_0590.png`) · 0606 (`tests/last/frame_0606.png`) · 0616 (`tests/last/frame_0616.png`) |
| 0621–0660 | 20.67–22.00 | Connections and last bolt | 4.30 | 0642 (`tests/last/frame_0642.png`) · 0646 (`tests/last/frame_0646.png`) · 0650 (`tests/last/frame_0650.png`) |
| 0661–0751 | 22.00–25.03 | Starter, catch and first blip | 6.11 | 0681 (`tests/last/frame_0681.png`) · 0721 (`tests/last/frame_0721.png`) · 0727 (`tests/last/frame_0727.png`) |
| 0752–0900 | 25.03–30.00 | Near-bank running angle and second blip | 4.77 | 0759 (`tests/last/frame_0759.png`) · 0797 (`tests/last/frame_0797.png`) · 0817 (`tests/last/frame_0817.png`) · 0860 (`tests/last/frame_0860.png`) · 0900 (`tests/last/frame_0900.png`) |
