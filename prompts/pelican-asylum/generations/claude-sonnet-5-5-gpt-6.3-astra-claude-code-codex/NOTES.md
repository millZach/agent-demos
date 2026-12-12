# St. Pelagia's Asylum

[Download the film](https://github.com/millZach/agent-demos/releases/download/pelican-asylum-clockwork-v1/pelican-asylum-clockwork.mp4) · [Read the production prompt](https://github.com/millZach/agent-demos/blob/main/prompts/pelican-asylum/prompt.md) · [Follow the sequence in 20 frames](https://millzach.github.io/agent-demos/stills/pelican-asylum/claude-sonnet-5-5-gpt-6.3-astra-claude-code-codex/sequence.jpg)

A pelican pedals along a boardwalk. The tab closes, the sky opens, and the rider drops into the courtyard of St. Pelagia's. In the day room, one of the patients is trying to build a bicycle out of spoons.

## Making the loop

The [opening drawing](https://github.com/millZach/agent-demos/blob/main/prompts/pelican-asylum/generations/claude-sonnet-5-5-gpt-6.3-astra-claude-code-codex/source/svg/final/pelican.svg) has its own wheel, crank and leg animation. At the lightning strike, the pelican and bicycle take on depth. The shot moves closer after impact so the crest, wet feathers and fallen bike stay visible against the cobbles. Eight frames with a second camera carry the viewer through a patient's eye and into the cell. The last flash brings back the first drawing.

The [shot timeline](https://github.com/millZach/agent-demos/blob/main/prompts/pelican-asylum/generations/claude-sonnet-5-5-gpt-6.3-astra-claude-code-codex/source/shots.py) drives the characters and camera. The [Blender build](https://github.com/millZach/agent-demos/blob/main/prompts/pelican-asylum/generations/claude-sonnet-5-5-gpt-6.3-astra-claude-code-codex/source/film/build.py) uses scripted geometry, lighting and materials. Blender 5.2.1 Cycles ran with OptiX on an NVIDIA RTX PRO 6000 Blackwell Server Edition. The final settings used courtyard haze, up to 224 samples and a 0.020 noise threshold. The [compositor](https://github.com/millZach/agent-demos/blob/main/prompts/pelican-asylum/generations/claude-sonnet-5-5-gpt-6.3-astra-claude-code-codex/source/film/post.py) draws the browser tab, prompt and title over the animation.

## Clockwork

A crooked music-box waltz follows the bird indoors. The wheel squeak returns long after the orderlies have taken the bicycle away. Footfalls change from wet stone to tile. The score drops away for a heartbeat, then the 46 characters of the prompt appear to the sound of individual keys.

ElevenLabs supplied the instrumental music and sound recordings. The [cue sheet](https://github.com/millZach/agent-demos/blob/main/prompts/pelican-asylum/generations/claude-sonnet-5-5-gpt-6.3-astra-claude-code-codex/source/cues.json) records the scene timings. The final mix is in the film. The individual recordings and alternate mixes remain outside this archive.

## Production record

The original scene and drawing were built with Claude Sonnet 5.5 in Claude Code at xhigh effort. GPT-6.3 Astra at max effort contributed to the revised lighting, materials and birds. The continuation, final render, sound edit and verification ran through Codex. This was a multi-stage production with human selection of the look, camera and score.

Completed December 12, 2026. The 60-second master contains 1,440 frames at 1920 by 1080, 24 fps, BT.709 H.264 video and 48 kHz stereo AAC audio. Both streams start at zero and end at 60 seconds. The full file passed a decode check. The picture stream matches the approved silent master, and the audio stream matches the selected Clockwork review cut.

**Master SHA-256**

`5a6a730f0b6286d98de009244c608e26e61d1e3fbca5e941bc29436982a3915d`
