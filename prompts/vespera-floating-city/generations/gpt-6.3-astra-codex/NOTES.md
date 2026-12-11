# Vespera, the Floating City

GPT-6.3 Astra (`gpt-6.3-astra`) in Codex, max reasoning effort. December 11, 2026.

[Play in the browser](https://millzach.github.io/agent-demos/prompts/vespera-floating-city/generations/gpt-6.3-astra-codex/film/index.html) · [Download the film](https://github.com/millZach/agent-demos/releases/tag/vespera-floating-city-gpt-6-3-astra) · [Read the prompt](../../prompt.md)

## The flight

A slow orbit reveals the city above the clouds. The camera slips past a harbor beacon and a waterfront pavilion, follows a water taxi under a train, then rises past the gardens. Beyond the second crossing it circles a glass conservatory and climbs to the observatory rings before pulling back.

The reference was a silent 12-second square video of a floating New York miniature. The glowing windows, reflections, waterfalls and mist informed the design. The reference footage is omitted from the public archive. The 54-second film uses a new city, a wide frame and a continuous moving camera.

## Playback

Tap the scene or press Space to pause and resume. The arrow keys scrub three seconds at a time. Home restarts the flight. Append `?light` to the web address for lower graphics settings. The encoded films run at 60 fps regardless of browser rendering speed.

## Source and capture

The [scene](https://github.com/millZach/agent-demos/tree/main/prompts/vespera-floating-city/generations/gpt-6.3-astra-codex/film) uses the local Three.js r187 modules. Procedural building skins share geometry buffers, while repeating parts like trains, trees and handrails use instances. A reflected camera supplies the water image. Custom shaders draw wakes, waterfalls, spray, glass and cloud layers. The camera and moving objects use the same clock.

Serve the generation directory with `python -m http.server 8000 --bind 127.0.0.1` and open [the film locally](http://127.0.0.1:8000/film/). The browser needs WebGL 2.

The [capture script](https://github.com/millZach/agent-demos/tree/main/prompts/vespera-floating-city/generations/gpt-6.3-astra-codex/tools) uses Python, Playwright, Chromium and FFmpeg. The master was captured on an NVIDIA GeForce RTX 4060 with Vulkan. To render it again, run this command in the generation directory.

```sh
python tools/render.py --width 3840 --fps 60 --crf 17 --file vespera-4k60.mp4
```

The film is silent. Each H.264 file contains 3,240 frames. Verification covered playback controls in Chromium, presentation timestamps, decoding, frame changes and visual inspection across the route.
