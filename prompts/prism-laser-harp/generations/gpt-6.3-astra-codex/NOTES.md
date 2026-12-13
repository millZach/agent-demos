# The Prism Laser Harp

[Download the film](https://github.com/millZach/agent-demos/releases/download/prism-laser-harp-gpt-6-3-astra-v1/prism-laser-harp.mp4) · [Open the Blender scene](https://github.com/millZach/agent-demos/releases/download/prism-laser-harp-gpt-6-3-astra-v1/final.blend) · [Get the rebuild kit](https://github.com/millZach/agent-demos/releases/download/prism-laser-harp-gpt-6-3-astra-v1/prism-laser-harp-source.zip) · [Browse the source](https://github.com/millZach/agent-demos/tree/main/prompts/prism-laser-harp/generations/gpt-6.3-astra-codex/source)

The lamp comes on in a dark gallery. Two seconds in, a crystal finger pulls the red beam out of line. The camera moves from the diamond to the spring inside the arm, follows the scale around the joint, then climbs to the shutters. As the ring comes into view, the arms trade a rising phrase. The last high D rings out for four seconds.

## The director’s cut

The [original brief](https://github.com/millZach/agent-demos/blob/main/prompts/prism-laser-harp/prompt.md) called for a bright opening and a 25-second film. The director asked for a blackout, a separate lighting cue before the first note, more time with the mechanisms and a new piece of music with a faster final passage. The finished cut runs 40 seconds in a 4:5 frame at 1440 × 1800 and 60 fps. The poster shows the first note at frame 120.

GPT-6.3 Astra built the film in Codex at maximum reasoning effort. Completed 2026-12-12. A separate GPT-6.3 Astra reviewer at high effort scored the first preview 7.3/10 and the selected 60 fps preview 9.6/10. The reviewer sampled the picture and heard the full soundtrack. The last change removed a dark line left by an inactive beam under prism 09. The score applies to the preview before that correction.

## Building the instrument

Python creates the gallery, obsidian bench, brass gimbal, optical glass and both articulated arms. The dials follow their joints and the springs compress during contact. Emissive curves trace the strings. The glass refracts the room and reflects the moving arms. Procedural projections supply the colored caustics on the gallery surfaces. The rendering script refreshes Cycles data through the close-up of the green shutter so the triangle disappears when the note releases.

Blender 5.2.0 LTS ran in background mode with Cycles and OptiX. A GeForce RTX 5070 Laptop GPU rendered the previews. A single RTX PRO 6000 Blackwell Server Edition on Colab rendered the 2,400 final frames with adaptive sampling capped at 80 samples per pixel.

## Music

The arms share a score with the audio engine. Each of the 83 plucks has one onset. The fastest notes fall 12 frames apart. Cello, viola and violin enter gradually under the harp. The shutters and the turning ring have separate mechanical cues.

The original composition uses individual CC0 instrument recordings from [Versilian Studios Chamber Orchestra 2 Community Edition](https://versilian-studios.com/vsco-community/), recorded by Sam Gossner and Simon Dalzell and edited by Elan Hickler. The music script pins the [sample revision](https://github.com/sgossner/VSCO-2-CE/tree/440300901dfe9275fd84e0b7763af1f8443ae62e).

## Playing and rebuilding the film

The packed scene includes five Python files and the stereo score. The rebuild kit includes the finished 48 kHz, 24-bit WAV, cue list, source, production settings, stills and contact sheet. For the commands below, extract that kit, open a terminal in its root and put Blender, FFmpeg and FFprobe on the path. Use FFmpeg 9 for the finishing checks. The grayscale downscaler in FFmpeg 6.1 can lift black by three levels during analysis. Rendering requires an OptiX-capable GPU with a compatible driver and denoiser. The finishing script uses NumPy and Pillow 10.1 or newer.

    blender -b --factory-startup --python-exit-code 1 -P render_final.py -- --out frames --width 1440 --samples 80 --save --render
    blender -b --factory-startup frames/final.blend --python-exit-code 1 -P pack.py -- score.wav final.blend
    python finish.py . --crf 15

To recreate the score separately, install NumPy, SciPy, SoundFile and pyloudnorm. The first run of the music script downloads the instruments and caches them locally.

    python score.py remix

## Delivery checks

The H.264 master uses BT.709 and 4:2:0 color with a stereo AAC soundtrack at 48 kHz. All 2,400 frames decoded. The first 20 frames are black. The mix measured -16.0 LUFS integrated and -1.8 dBTP. The onset check matched all 83 notes and found no extra attacks.

Film SHA-256 `79a4b3622235345365bedf339724f6db7f55c99a15c6dce1301746a83ecc9194`.
