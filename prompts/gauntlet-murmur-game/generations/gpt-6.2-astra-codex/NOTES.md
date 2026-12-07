# GPT-6.2 Astra (xhigh) — Build Notes

- **Prompt:** [`gauntlet-murmur-game`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

﻿# MURMUR

Open `index.html` in Edge or Chrome. Choose a flight and select **Take flight**. The mouse steers, holding the left button packs the flock, holding the right button blooms it, and Space splits it. M toggles sound. Enter advances or retries after a flight. Escape returns to flight selection. Append `?demo=1` to replay Storm Canyon.

## The flock

Each of 20,000 starlings has a position, velocity history and survival state on the GPU. Three.js runs the same raster simulation on WebGPU and WebGL2. On each step a bird samples eight changing candidates from its topological neighbourhood, measures their actual 3D distances, and blends separation, alignment and cohesion. Steering moves the flock's preferred formation. The wings flap and bank independently. Collisions send a body tumbling down, and swallowed insects recruit new birds into vacant slots.

The hardest part was keeping individual motion visible inside a readable silhouette. A broad ribbon leaves density differences visible at a distance. The chase camera moves behind a stooping falcon so individual birds and the opening between the halves become visible. Other revisions corrected a foreground mountain crossing the flight path and removed padded GPU readback values from the casualty count.

## Flight checks

| Flight | Gates | Birds at roost | Flight time |
| --- | ---: | ---: | ---: |
| Reed Marsh | 6 | 19,695 | 24.87 s |
| Coastal Wind Farm | 7 | 19,873 | 27.45 s |
| Glass City | 7 | 17,267 | 28.87 s |
| Storm Canyon | 7 | 17,162 | 26.62 s |

All four cleared through the gameplay loop. The city pylon required a split and the final canyon gate required a pack. The canyon recording includes two feeds, three split dodges, lightning, the final constriction and the descent. The recording and real-time replay reached the same count. A separate file-open run exercised real mouse buttons, Space, failure, retry and returning to the menu.

With cursor steering disabled, the flock's RMS radius changed from 16.85 to 14.87 world units over four seconds. In a second controlled test, 84 birds received an initial velocity impulse. By frame 72, the next 216 birds had moved an average of 0.443 units away from their unperturbed trajectories. The 600–999 group changed by 0.150 units and the distant control group remained unchanged to six decimal places.

## Performance and recording

Microsoft Edge used the NVIDIA GeForce RTX 5070 Laptop GPU. At 1920 × 1080 with 20,000 simulation slots, the uncapped browser rendered 1,840 game frames in 2.94 seconds. With display synchronization enabled, a whole-flight sample measured **59.90 fps**, a median frame interval of 16.7 ms and a 99th percentile of 16.8 ms. Two intervals exceeded 25 ms. The rolling seven-second measurement also reached 60.00 fps. The local file loaded with zero console errors under default GPU settings. A separate launch exercised the WebGL2 fallback.

The 32.00-second movie contains 1,920 browser-rendered frames captured from the two game canvases. Its audio uses the same Web Audio instruments and flight event times as gameplay, rendered to stereo at 48 kHz. FFprobe verified H.264, yuv420p, 1920 × 1080, 60 fps and AAC stereo. The MP4 header precedes the media data. Decoded loudness measured −20.2 LUFS with a −3.1 dBFS true peak. The verification folder contains the captured image rounds, measurements and recording harness.

## Limits

The laptop measurement covers one GPU model. The Three.js import map requires access to jsDelivr. Turbine collisions use a rotor envelope, and the glass reflection uses a projected density texture refreshed every 26 simulation frames. The prerecorded controls use a fixed 60 Hz timeline. Browsers that restrict demo autoplay start the sound after a click or keypress.
