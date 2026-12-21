# Hanagasumi

[Watch the film with sound](https://raw.githubusercontent.com/millZach/agent-demos/main/prompts/hanagasumi/generations/gpt-6.3-astra-codex/final.mp4) · [Read the brief and follow-ups](../../prompt.md)

GPT-6.3 Astra built this film directly in Codex with xhigh reasoning on December 21, 2026. The follow-up asked for a separate film without subagents. The render ran locally on an NVIDIA GeForce RTX 5070 Laptop GPU.

## Five views of the city

The opening starts below the pagoda roofs, with the sun above two waterfalls. A boatman works an oar while an angler watches a float. The next shot passes a flowering bough at the foot of a vermilion bridge. Birds cross the sun as the camera circles the main pagoda. An aerial pullback reveals the island above the clouds.

The city is a stylized 3D miniature. The architecture, blossoms, characters, boats, cliff geometry and camera paths were built in Python. The renderer uses OpenGL 4.3 through ModernGL. It draws a mirrored camera view for the harbor, two shadow maps, atmospheric scattering, clouds, depth-dependent lens blur and two time samples per frame. Small flowers use clustered texture cards. The bridge bough has individual modeled petals. Character movement uses simple joint and vertex offsets.

## Music

*Petals on the Current* is an original eight-bar fingerpicked guitar piece at 96 beats per minute. The melody uses D, E, F, A and B-flat. The code models plucked strings with a short attack, evolving harmonics, soundboard resonance and stereo reflections. Filtered noise and small synthesized water sounds sit beneath the music. All visual and musical assets were generated for this film.

## Rebuild

Run these commands in a working copy of this generation directory with Python 3.11, FFmpeg and an OpenGL 4.3 GPU. The master encoder in the script uses NVIDIA NVENC. The final command checks both freshly encoded films. Rebuilding replaces the local HD copy.

```sh
python -m pip install -r src/requirements.txt
python src/world.py
python src/film.py --movie --hq --width 3840 --fps 48
python src/score.py
python src/finish.py
python src/verify.py
```

## Verification

The 4K master stays local. The archive includes the [1080p edition](https://raw.githubusercontent.com/millZach/agent-demos/main/prompts/hanagasumi/generations/gpt-6.3-astra-codex/final.mp4), four stills and all generation code. Both H.264 files decoded through all 960 frames at 48 fps. Each has exactly 20 seconds of 48 kHz stereo AAC audio. Checks found no duplicate frames. The largest four frame changes landed at frames 210, 420, 570 and 750, matching the edit. The encoded score measured −15.0 LUFS integrated and −0.9 dB true peak.
