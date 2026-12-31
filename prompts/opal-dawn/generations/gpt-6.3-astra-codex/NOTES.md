# Opal Dawn

GPT-6.3 Astra in Codex · Persistent reasoning · 2026-12-30

[Exact prompt and selections](../../prompt.md) · [Production guide](src/README.md) · [Image and sound directions](src/ART-DIRECTION.md) · [Character builder](blender/src/README.md)

## The loop

A violet light rests on the dancer's index nail. Her fingers open in sequence, passing the light from hand to hand. Each pass traces the same figure eight with a different reach. At the middle of the phrase she catches the pearl, closes her eyes and opens the gold wings. The light reappears on the first hand as the wings settle.

The approved design was Opal Dawn in the pearl-lilac Silk Sweep wrap. The film stays front-facing. A reverse portrait is a separate illustration. The model and original drawings depict an adult character.

## Paint and performance

Built-in ImageGen produced the selected illustration, reverse angle and independent set pieces. [ChetasLua's Moonbloom](https://github.com/ChetasLua/moonbloom/tree/41d6cd7acd43dd2da30c48fbdc21867c01d3ba59) supplied the CPU ellipse fitter and rasterizer. Two [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) detail passes prepared each portrait. The color correction keeps the cooler shadows of the approved art. A spatial weighting field favors faces, the nails, hair ornament, silk trim and feather edges.

Each portrait was fitted at 4320 × 7680 with 10,000,000 positive-weight ellipses and 128 optimization passes. The front optimization took 217.8 seconds and the reverse took 303.8 seconds on the laptop. Native-size replays reproduced both exports pixel for pixel. A separate evaluator recomputed 660 points on each portrait within half an 8-bit level. The exported front and rear measured 58.231 dB and 58.531 dB respectively against their prepared fields.

The film uses a smaller direct replay of the front scene as surface paint. Independent fits supply the pool, ponytail and wing. A custom CPU triangle renderer animates the spine, cloth surface, eyes, mouth, individual feather groups, hair, skinned arms, knuckles, tapered nails and trails. The saved ellipse parameters remain fixed through the animation. The film does not require fitting 900 individual images.

## Hands and gaze

A first pass allowed a forearm and thumb to disappear behind the portrait. The revised solve repositions the elbows and uses a dress-edge mask attached to the moving bodice. The shoulder blends by distance to both overlapping silhouettes, which removes a doubled outline. The opening hand on screen right is lower and farther out than in the approved illustration. The original hip timing is preserved.

The motion studies covered [finger rolls](https://www.youtube.com/watch?v=5FuMppADqQg), [figure eights](https://www.youtube.com/watch?v=tCICnGoLq7g), [Tranquil](https://www.youtube.com/watch?v=033pEmNiRP8&t=83s) and [Gummy](https://www.youtube.com/watch?v=VlKE7GrtpgE&t=60s). These were silent visual references. The movement is authored in the project. The gloving technique is translated to bare hands with ten individually animated nail colors. The pearl's path meets the index tips on beats 2, 6, 10, 14, 22, 26 and 30. Its reflection travels across the corneas and silk while the gaze stays on the viewer.

## Right shoulder revision

At the highest reach a piece of the painted arm remained on the torso. The old fold stayed in place and the contact shadow ended in a circle. The revised [right shoulder](src/shoulder.py) reconstructs the exposed side of the torso, rolls the deltoid and traces the underarm fold along the posed ribs. An additional warm light picks up the underside of the upper arm as it turns toward the camera. Shadow casting and shadow reception now fade independently at the joint. The affected shoulder is on the left of the picture. Its highest reach is frame 549, counting from zero, at 9.15 seconds.

The fold moved 85.86 pixels vertically in the study plane. Its largest step between frames was 1.25 pixels, including the loop boundary. The original and revised AAC streams matched byte for byte. The revised render used one to three CPU workers. The recorded wall time includes pauses for other activity on the laptop.

The original hand paths, facial timing, hip sway and music are unchanged. The repair is in the illustrated film renderer. The standalone 3D sculpt already has continuous skin over this region.

## Original music

Velvet Orbit was take A of two original tracks generated with GPT-6.3 Astra in Codex through Sound. The selected 128 BPM passage runs for eight bars. A correlation-adjusted crossfade over 220 milliseconds folds the pre-roll into the end. The 48 kHz stereo source edit contains 720,000 sample frames. The delivery encoder receives a cyclic 44.1 kHz conversion for stereo AAC.

## Editable character

The [Blender character](https://github.com/millZach/agent-demos/blob/main/prompts/opal-dawn/generations/gpt-6.3-astra-codex/blender/output/Opal-Dawn.blend) is a separate sculpt, with a [glTF version](blender/output/Opal-Dawn.glb) and a [15-second action](https://github.com/millZach/agent-demos/blob/main/prompts/opal-dawn/generations/gpt-6.3-astra-codex/blender/output/Opal-Dawn-Dance.blend). It uses [Mesh Wizard](https://github.com/millZach/Mesh-Wizard/tree/4aa3078fbbb62019cfe20c0deb02bda7c43cf436) and its licensed [hand and forearm kit](blender/src/hands/ATTRIBUTION.md). The original 108-bone figure contains 530,196 triangles. The interchange file was reimported, and an independent software skinning check measured maximum sampled point drift below 0.001 mm.

The dance file transfers the film's limb directions and retargets them to the sculpt. It adds 12 upper-arm twist helpers to protect the shoulder volume. A closed-form knee solve anchors the feet. The pearl and tapered trails are animated native objects. The public copy has no music or external dependencies. The face, fabric and wings are distinct interpretations of the illustration. The garment lining, some fine curls, layered feathers and jewelry make internal contacts. The model is built for these camera poses and is not a collision-free cloth simulation.

## Verification and scope

The motion solver was sampled at 3,601 poses. A separate depth check verified visibility of both elbows, forearms, hands and nail centers at all 900 frame times. The shoulder roots share the body surface, and the far upper arm can pass behind the silk edge. The render integrates three samples per exposure and five over the fastest wing movement.

Both encoded tracks last 15 seconds. The master decoded to 900 frames, with no adjacent duplicates. Twelve fresh exposures matched the decoded frames at 35.15–38.02 dB RGB PSNR. The opening exposure and the sample at exactly 15 seconds were pixel-identical. Correlation with the selected score was 0.999989 on the left and 0.999991 on the right.

The native dance was checked at all 901 poses including the return key. The tested arm, finger, ponytail and wing pairs had no intersections. Tests exclude the first 65 mm at the common shoulder joint. The closest tracked fingertip stayed over 114 pixels from a frame edge and the seven light catches fell within 0.51 pixel of the index tips in the camera view. A clean reopen confirmed that the public and studio builds have identical mesh vertices, skeletons and animation curves.

The repository holds text, source code and 3D assets. The fitted fields, source art, score, proof images and movie remain in the private production package and separate deliverables.
