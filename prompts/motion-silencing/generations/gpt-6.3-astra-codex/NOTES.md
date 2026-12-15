# Motion Silencing

GPT-6.3 Astra (`gpt-6.3-astra`) ran in Codex with `xhigh` reasoning effort on 2026-12-14.

[Watch with narration](https://millzach.github.io/agent-demos/freeze.mp4) or [play the silent cut](https://millzach.github.io/agent-demos/freeze-silent.mp4). Both versions run for 20 seconds at 1080 by 1920 pixels and 60 frames per second.

## How to watch

Keep your eyes on the white cross while the dots begin to spin. Follow the outlined dot on the next turn. Look back at the cross while the ring is still moving. The color changes can be much easier to see when your eyes follow a dot.

## How it works

The video uses a new arrangement of 100 dots inspired by [Suchow and Alvarez's 2011 study](https://suchow.io/assets/docs/suchow2011silencing.pdf). Each dot advances by 1.2 degrees of hue per frame, completing four color cycles. The ring turns at 120 degrees per second between short acceleration and deceleration intervals. Motion and color have independent clocks. A white outline appears during the pause between spins so viewers can find the target.

## Rebuild

Download the [source folder](https://github.com/millZach/agent-demos/tree/main/prompts/motion-silencing/generations/gpt-6.3-astra-codex/source). Install FFmpeg and Python with NumPy, opencv-python, Pillow, fonttools and Brotli. Run `python source/film.py` from the parent folder. The film is written to `export/final.mp4`. Use `--silent` for the captioned cut without narration. Save each output before rendering the next version.

The source includes the narration and the DM Sans font with its license. To regenerate the voice, install kokoro-onnx 0.6.1, soundfile and SciPy in Python 3.12. Place `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the [Kokoro model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) in `voice-model/` alongside `source/`. Run `python source/voice.py` to synthesize the cues on the CPU.

## Checks

The Windows CPU render was decoded with FFmpeg. The verification script sampled all 100 dots on all 1,200 frames of each version. All sampled half-second intervals showed continuing hue changes. The narrated version played through in Edge at a portrait viewport of 396 by 704 with zero dropped frames. Perception of the effect varies by viewer.
