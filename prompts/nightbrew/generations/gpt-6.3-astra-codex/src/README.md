# Nightbrew · render notes

Nightbrew is a six-bar loop. A glass flask materializes, tilts over a moving whirlpool and leaves a thread of dye in the water. The staff pulls the potion into a pearl. At 9.375 seconds it drops and a crown of liquid breaks into colored jets.

The primary still is a [Moonbloom](https://github.com/ChetasLua/moonbloom/tree/41d6cd7acd43dd2da30c48fbdc21867c01d3ba59) scene. The film uses a fresh render from that scene as a surface texture. Articulated relief meshes hold the paint. Three auxiliary studies supply the cloth, hidden background, closed eyelids and beard behind the stirrer. A CPU depth buffer also draws the fluid, the stirring tool, the bottle, the candlelit room and the airborne droplets.

## Run the local project

The private studio package includes the production inputs in `sources`. The public archive contains source and the [generation prompts](ART-DIRECTION.md). It omits artwork, sound recordings, fitted numbers and finished movies. The rig and cut lines assume the supplied composition, so a newly generated study would also need its landmarks adjusted.

Use Python 3.14 with the dependencies below and FFmpeg with libx264 and ffprobe on PATH. The production build used Python 3.14.4 and FFmpeg 9.0.1 on Windows. Run these commands from the project directory that contains `src` and `sources`.

```sh
python -m pip install -r src/requirements.txt
python src/rebuild.py proof
python src/rebuild.py preview --workers 2
python src/rebuild.py master --workers 4
```

The proof renders key poses and the wrist contact sheet. It compares the opening exposure against an independently rendered exposure at 15 seconds. The 800-pixel preview renders at 30 fps. The master integrates 2160 × 2160 exposures, downsamples to 1440 × 1440, and encodes 900 frames at 60 fps. Select a fresh `--out` directory on repeat runs. The finished file is `build/master/Nightbrew.mp4`.

- `sources/paint.png` is the 2508-pixel projection from the ellipse scene. The private studio package already includes it.
- `shop.png`, `underpaint.png` and `robe.png` are matching 1254-pixel square studies. The original fit starts from `wizard.png`.
- `syrup.wav`, `boil.wav`, `pop.wav`, `pour.wav` and `rush.wav` are the 48 kHz stereo originals. The alternative preview track was `orbit.wav`. The selected score is Syrup at 96 BPM.

The separate executable `Nightbrew.zip` contains the ellipse data, the original renderer and its MIT license. Leave that ZIP intact. Once the Python dependencies are installed, these commands reproduce the illustration and a smaller copy entirely offline.

```sh
python Nightbrew.zip --threads 6 -o still.png
python Nightbrew.zip --bits 16 --threads 6 -o print.png
python Nightbrew.zip --long-edge 2508 --threads 6 -o projection.png
python src/check_art.py Nightbrew.zip still.png
```

## Change a shot or the sound

- Edit `cues.py` for the beat, staging, gaze and camera. The frame interval is half open, so the opening pose is never repeated at the end of the encoded stream.
- `shapes.py` contains Bézier outlines in the original 1254-unit square. `puppet.py` assigns the paint to modeled surfaces. The sleeve, wrist and palm share control points in the forearm and hand coordinate systems. `check_rig.py` renders the joint at twelve poses.
- `stage.py` rasterizes triangles. `matter.py`, `cauldron.py`, `elixir.py` and `fountain.py` generate moving geometry. `optics.py` computes refraction and highlights. `astral.py` draws the cast and folded sky. `finish.py` adds steam, spill light and the camera response.
- `film.py` renders three time samples per frame and five during the fastest spray when using the master settings. `check_camera.py` checks margins at 240 Hz. All render workers use the CPU.
- `score.py` edits original Sound recordings with a circular crossfade and a peak check. The main track starts 3.125 seconds into Syrup. `pair.py` adds the score without re-encoding the video. `check_loop.py` decodes the resulting streams, verifies duration and levels, and measures the transition across the join.

To revise the mix without redrawing the film, leave the silent picture in place and use a new folder.

```sh
python src/score.py sources build/remix --music syrup
python src/pair.py build/master/picture.mp4 build/remix/syrup-mix.wav build/remix/Nightbrew.mp4
python src/check_loop.py build/remix/Nightbrew.mp4
```

## Refit the illustration from the study

This optional step uses two CPU super-resolution passes before fitting. The local project includes the pinned Moonbloom script and license in `upstream`. For the source-only archive, first obtain that revision.

```sh
git clone https://github.com/ChetasLua/moonbloom upstream
git -C upstream checkout 41d6cd7acd43dd2da30c48fbdc21867c01d3ba59
```

For `prepare.py` use a Python environment with CPU PyTorch, NumPy, Numba, Pillow and OpenCV. The production cache used Python 3.12.14 with PyTorch 2.16.0+cpu. Moonbloom fetches and checks the public Real-ESRGAN weights on first use. The following stages run locally. The fitting and playback stages work without PyTorch.

```sh
python src/prepare.py upstream sources/wizard.png build/sr --threads 6
python src/brew.py upstream sources/wizard.png build/sr build/fit --passes 128 --count 10000000 --threads 8 --master
python build/fit/Nightbrew.zip --threads 6 -o build/fit/replay.png
python src/check_art.py build/fit/Nightbrew.zip build/fit/Nightbrew.png --replay build/fit/replay.png --prepared build/fit/field.npy
```

The result is a 5760 × 5760 normalized field of ten million colored Gaussian ellipses. `check_art.py` independently evaluates 580 pixels from the saved numbers at double precision and checks that every ellipse has a positive footprint. The prepared target includes glow and both detail passes. Its error measurement describes fidelity to that target, not recovery of missing information in the screenshot.

## Credits

ChetasLua wrote Moonbloom, distributed under the [MIT license](https://github.com/ChetasLua/moonbloom/blob/41d6cd7acd43dd2da30c48fbdc21867c01d3ba59/LICENSE). The upstream CPU detail passes use [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN). The original reference was a user-supplied wizard illustration. The new studies were produced with built-in ImageGen. GPT-6.3 Astra created the original music and sound effects through the Sound plugin in Codex.
