# The Living Blueprint

[Watch the film](https://github.com/millZach/agent-demos/releases/download/living-blueprint-origami-gpt-6-3-astra-v1/living-blueprint-origami.mp4) · [Opening frame](https://github.com/millZach/agent-demos/releases/download/living-blueprint-origami-gpt-6-3-astra-v1/target.png) · [Contact sheet](https://github.com/millZach/agent-demos/releases/download/living-blueprint-origami-gpt-6-3-astra-v1/contact-sheet.png) · [Download the Blender project](https://github.com/millZach/agent-demos/releases/download/living-blueprint-origami-gpt-6-3-astra-v1/living-blueprint-origami-source.zip)

No. 27 starts as ink on a sheet of cotton paper. A line of gold moves from the nose to the rear wing, turning the drawing into painted carbon. As the car passes the steel ruler, the oak desk gives way to asphalt. On the final straight, the drafting lines return to measure the finish.

## From the brief to the final cut

The [original brief](../../prompt.md) called for a 25-second tabletop film. Later direction kept the workshop sequence, widened the shot of the completed car to clear the front wing, and added 15 seconds of racing against three rivals. The final cut runs 40 seconds at 2560 × 1440 and 60 fps.

GPT-6.3 Astra built the scene in Python with Codex at maximum reasoning effort. The camera moves through 24 shots. The folding stock has two slots, and attached pieces form details such as the suspension and tires. A traveling material mask connects the paper and carbon surfaces. Cycles omits deformation blur where the mesh topology changes.

## Sound

The first folds are close and dry. Carbon latches pick up the rhythm as the instrumental score builds. At ignition, near and distant engines, shifts, road noise and trackside passes take the foreground. The mix combines an original ElevenLabs Music cue, twelve takes from ElevenLabs Sound Effects and a quiet procedural layer. The project includes the finished 48 kHz, 24-bit stereo mix.

## Render and checks

Blender 5.2.1 LTS rendered the full sequence in Cycles with OptiX rendering and denoising on an NVIDIA RTX PRO 6000 Blackwell Server Edition. All 2,400 images were rendered at delivery resolution. Every frame passed SHA-256 verification and a full PNG decode. The render resumed at frame 686, and the adjacent frames were checked for continuity. The final H.264 file uses BT.709 primaries with the original sRGB transfer curve and stereo AAC at -16.2 LUFS integrated.

## Reproduce the film

The [source package](https://github.com/millZach/agent-demos/releases/download/living-blueprint-origami-gpt-6-3-astra-v1/living-blueprint-origami-source.zip) contains the packed scene, the Python scripts and the stereo mix. Unpack it in a writable folder. Use Blender 5.2.1 with an OptiX-capable NVIDIA GPU and a driver that includes the OptiX denoiser weights. The finishing script needs Python, Pillow, NumPy, FFmpeg and ffprobe.

Run these commands from that folder to render the packed scene and assemble the movie.

```sh
blender -b final.blend --python-exit-code 1 -P render_final.py -- --reuse --frames 1:2400
python finish.py --frames frames
```

To render a shorter range, change `1:2400` to the desired first and last frame. The finishing command expects the full sequence. Use a clean frames folder when changing the scene because the renderer skips existing images.

To regenerate the artwork and rebuild the scene from Python, work in a separate copy of the package and run these commands before rendering. The artwork scripts use the Liberation fonts on Linux or their Windows equivalents.

```sh
python artwork.py
python raceart.py
blender -b --factory-startup --python-exit-code 1 -P render_final.py -- --save
```

[Sound design and cue prompts](source/sound-design.json) · [Render checks and file hashes](source/verification.json)
