# Grass Stains: how to build and render the film

One take, 48 seconds, 1,440 frames at 30 frames a second, 2560x1440. Made with Blender 5.2.1 (Cycles, OptiX), run without a window on a Linux machine with NVIDIA cards. Python 3 with numpy, scipy, opencv, pillow, OpenEXR and mujoco.

There is no `.blend` file. `film.py` builds the whole scene from `cache/` and `tex/` each time it starts.

## Folders

The scripts expect the project in `/work/grass`:

- `film/src/` these scripts. Run everything from `film/`.
- `cache/` movement, phone path, seeds and footprints, all written by the scripts.
- `tex/` four ground textures from Poly Haven.
- `mocap/100STYLE/` the motion capture set.
- `sound/raw/` the recordings.
- `venv/` the Python environment.

What to download, and from where, is in `SOURCES.md`.

## Order

    python src/motion_build.py 1             # movement -> cache/motion.npz, events.json, footprints
    python src/camera.py                     # the friend and the phone -> cache/camera.npz
    OMP_NUM_THREADS=1 python src/meadow_burst.py    # the flying seeds, about two and a half minutes
    python src/sound_bank.py                 # cuts the recordings, once
    python src/sound_mix.py                  # -> sound/mix.wav
    bash src/render_all.sh final 2560x1440 64 55 0 1440 48 8
    bash src/join.sh final 2560x1440 out/final.mp4 ../sound/mix.wav

`render_all.sh` keeps pictures that are already drawn, so the same command continues after a stop. It sends every piece through a queue command called `gpu`. Without such a queue, put a script named `gpu` on the PATH that only runs its arguments: `exec "$@"`.

## Main files

| file | what it does |
|---|---|
| `timeline.py`, `terrain.py`, `wind.py`, `skeleton.py` | the shared clock, hill, wind and joints |
| `robot.py`, `geo.py` | the robot |
| `motion_*.py` | steps, run, fall, sitting, hands, ears |
| `meadow*.py` | grass, flowers, dandelions, seeds, valley, sun and sky |
| `friend.py` | the person with the phone, seen only as a reflection and a shadow |
| `camera.py` | the phone in the friend's hand |
| `film.py` | puts it all together and renders linear EXR pictures |
| `post.py` | turns them into phone footage |
| `sound_*.py` | cuts, places and mixes the recordings |

The rest are checks: `flicker.py`, `shake_check.py`, `near_check.py`, `edge_check.py`, `frame_check.py`, `png_check.py`, `same.py`, `strip.py`, `sheet.py`, `tone.py`, and the smaller `meadow_*`, `motion_*` and `sound_*` scripts that compare, measure or draw test pictures.
