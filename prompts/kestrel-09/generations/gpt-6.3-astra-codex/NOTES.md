# Kestrel 09 · Coming Home

[Download the film](https://github.com/millZach/agent-demos/releases/download/kestrel-09-gpt-6-3-astra-v1/kestrel-09-coming-home.mp4) · [View the scene generator](https://github.com/millZach/agent-demos/tree/main/prompts/kestrel-09/generations/gpt-6.3-astra-codex/source) · [Read the prompt](https://github.com/millZach/agent-demos/blob/main/prompts/kestrel-09/prompt.md)

A small shuttle crosses the edge of a blue planet. As it lands inside the frigate, the sound comes in with the air handlers and a metal latch. The camera passes a suit locker and an engineering catwalk before reaching the bridge. Outside, the ship falls silent again.

## Building the ship

The selected exterior study fixed the split bow, twin engine housings and painted 09. Four interior studies guided the rest. Blender geometry and procedural materials carry the detail from the wide shot down to the hangar deck. Only those five images guided the build.

The same shuttle and hangar appear from both sides of the cut at eight seconds. All four feet seat on frame 337. The cabin drops a further 74 mm over seven frames as the struts compress. The landing pads stay put.

## Production record

GPT-6.3 Astra ran in Codex at maximum reasoning effort. The build finished on 2026-12-12 after 11 hours 35 minutes elapsed, including review holds. The builder was active for 4 hours 25 minutes. Its recorded usage corresponds to an estimated $78.73 at [standard API prices](https://developers.openai.com/api/docs/models/gpt-6.3-astra).

Blender 5.2.1 rendered the 900 frames with Cycles and OptiX. An RTX 4060 handled the studies and an RTX PRO 6000 Blackwell Server Edition rendered the final film. Each batch of 100 passed SHA-256 and full PNG decoding checks. FFmpeg assembled the film on the CPU and copied the approved 48 kHz stereo mix.

The finished H.264 film runs exactly 30 seconds at 30 fps, 1080 × 1350. Every frame was checked against its source. The soundtrack measures −16.0 LUFS integrated with a −4.1 dB true peak.

The [source folder](https://github.com/millZach/agent-demos/tree/main/prompts/kestrel-09/generations/gpt-6.3-astra-codex/source) includes the 21 scene and render modules. Run the build in a fresh copy of that folder with its empty tests directory in place. Building and rendering require a supported Cycles GPU. The saved scene contains the animation. Sound is mixed separately.

    blender -b --factory-startup --python-exit-code 1 --python build.py -- r15 save
    blender -b final.blend --python-exit-code 1 --python render_final.py -- --start 1 --end 1 --out frames

## Sound recordings

These five [CC0](https://creativecommons.org/publicdomain/zero/1.0/) Freesound recordings were edited, layered and mixed for the interior shots.

- [Machine room air fan by thaighaudio](https://freesound.org/people/thaighaudio/sounds/349685/)
- [Industrial blower by sonic wolf](https://freesound.org/people/sonic%20wolf/sounds/335560/)
- [Sliding door by wlabarron](https://freesound.org/people/wlabarron/sounds/509114/)
- [Metal gate latch by NapierFreesound](https://freesound.org/people/NapierFreesound/sounds/710871/)
- [Air compressor valve by soneproject](https://freesound.org/people/soneproject/sounds/185515/)
