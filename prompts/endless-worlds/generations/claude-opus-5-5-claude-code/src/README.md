# Endless Worlds: how to build and render the film

This is the code the final film was rendered with. It needs Blender 5.2.1, an NVIDIA card with OptiX, and Python with numpy, scipy and Pillow.

## What is in this folder

- `src/timeline.py` writes the beat grid and the camera path. `src/worlds.py`, `src/kit.py` and `src/render.py` are the rough version with plain shapes.
- `full/base.py` holds what all worlds share: nesting, copies, haze and light. `full/globes.py` makes the globes the camera falls through. `full/still.py` sets up the steady zoom and renders frames.
- `full/world1.py` to `full/world8.py` are the worlds. Files that start with `w1_` to `w8_` are their parts.
- `music/A.plan.json` is the request sent to ElevenLabs Music. `tools/finals.py` lines the music up with the picture, with help from `tools/check_music.py`.

## Get ready

1. Make the folders `out` and `assets`.
2. Put `kloppenheim_01_puresky_4k.hdr` and `industrial_sunset_02_puresky_4k.hdr` from Poly Haven in `assets`.
3. Run `python src/timeline.py out`.
4. Run `python full/w8_maps.py` to make the pictures for the galaxy in `assets/w8`.

## Render

The film has 1,800 main frames and 1,800 frames half-way between them.

```
blender -b --factory-startup --python full/still.py -- --frames 0-1799 --size 2560x1440 --samples 96 --blur 0.25 --out out/main
blender -b --factory-startup --python full/still.py -- --frames 0-1799 --size 2560x1440 --samples 96 --blur 0.25 --half 1 --out out/half
```

Use shorter frame ranges to split the work. A frame took about 5 to 23 seconds on an RTX 5090 with nothing else running on it.

To make the film, take one frame from `out/main`, then the one with the same number from `out/half`, and so on, at 60 frames per second.

## Music

The chosen track is recipe `A` in `tools/finals.py`. The final film leaves out its `stop` step, which made the last beat before 0:30 silent.
