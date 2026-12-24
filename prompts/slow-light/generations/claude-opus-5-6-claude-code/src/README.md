# Code of Slow Light

The Python code that modelled, moved, lit, rendered and mixed the film. It runs in Blender 5.2.1 (Cycles) and in ordinary Python 3.

## What is where

| Folder | What |
|---|---|
| `src/` | The slow light itself (`slowlight.py`), the plan of the 25 seconds (`plan.py`), mist, clouds, water and materials |
| `take/` | The path of the eye (`path.py`), the film scene (`film.py`), its six sections (`sections.py`), how they are joined, and the repair of the middle (`repair.py`) |
| `land/`, `walk/`, `far/` | The far land and the ground we walk on |
| `plants/` | Every plant, how it moves and where it stands |
| `alien/`, `hand/` | Our own body, and its hands in close-up |
| `giant/`, `designb/`, `designc/` | The giants: body, walk and hide |
| `runner/` | The animal that is faster than light |
| `air/` | Small animals and dust |
| `sound/` | The mix, and where every recording comes from (`SOURCES.md`) |
| `finish/` | Grain, lens and colour, and the last repair of the pool |
| `tex/SOURCES.md` | The nine borrowed surface pictures |
| `tests/` | Measurements: flicker, levels, bright points |
| `tools/` | The render run, the final film file and the Blender file |

The rule of light is short: a thing is seen as it was at `t - distance / 4`. A shadow and a mirror image are each late by their own path of light. Start with `src/slowlight.py`, then `take/late.py`.

## What is missing here

- **Shapes, textures and caches:** The sculpted meshes, hair, pictures and saved movement are too large for this archive. The scripts below make them.
- **Recordings and surface pictures:** `python -I sound/fetch.py` gets the recordings from their public pages. The surface pictures have to be downloaded by hand from the pages in `tex/SOURCES.md` into `tex/ph/`.
- **Working papers and machine helpers:** Some comments mention notes that are not here, such as `RIG.md`. "The farm" is the rented machine. `tools/blend.py` is a short stand-in for the launcher used there, so `--who`, `--what` and `--need-gb` do nothing.

## Order of the steps

These are the main steps, in the order the scripts' own notes give. The parts were built side by side and many times over, so the list has never been run from start to end in one go, nor in this folder.

```
# land and ground
python land/sky.py
python tools/blend.py land/tables.py
python land/stars.py
python land/shape.py build
python land/build.py --px 1.0
python take/ground.py
python walk/build.py

# our body and hands
python alien/export.py fine
python alien/export.py low head
python alien/export.py rest
python alien/maps.py
python tools/blend.py alien/build.py
python hand/sculpt.py R        # then coat.py R, paint.py R, pack.py R, and the same for L
python hand/stones.py

# giants and runner
python giant/cast_new.py floor
python giant/body.py near mid far
python giant/bind.py near mid far
python giant/softfeet.py
python designb/moves.py bake
python designb/moves.py prints
python designc/hide.py body=near look=hero
python designc/hide_maps.py body=near
python giant/calm.py
python giant/leaf.py
python runner/make.py

# plants and small life
python tools/blend.py plants/build.py
python plants/place.py
python plants/clear.py
python plants/marks.py
python plants/veil.py
python tools/blend.py --gpu air/bake.py

# the take
python take/bones.py --fps 60
python take/unseen.py
python take/mist.py --out out/air/film

# sound
python sound/flyers.py
python sound/from_prints.py
python -I sound/fetch.py
python sound/mix.py
python sound/check.py

# the film
python tools/blend.py finish/lut.py
python tools/final.py start --fps 60 --w 2560 --samples 64
python finish/flashes.py out/final/png out/final/png_before
python tools/join.py out/final/png out/sound/slow_light.wav out/final/slow_light.mp4 --fps 60 --frames 1500

# the repair: frames 797 to 1108 again, with the eyes following the sound to the right (GAZE in src/plan.py)
python take/unseen.py R
python take/join_seen.py
python take/mist.py --frames 391-571 --out out/air/film_new
python tools/blend.py --gpu take/film.py -- --section R --frames 797-1108 --w 2560 --samples 64 --blur --fps 60 --air out/air/film_new --out out/r
python finish/run.py out/r/R/raw out/r/R/png --w 2560 --air none
python sound/mix.py
python sound/splice.py old.wav out/sound/slow_light.wav out/sound/repaired.wav
python take/repair.py old.mp4 out/r/R/png out/sound/repaired.wav new.mp4 --first 797 --last 1108 --fade 12 --keys 14.55,17.35
```

`src/plan.py` holds the repaired film. The first version differs in one place, the turn of the eyes between 13.45 and 18.25 seconds. `take/clench_first.npz` keeps the plants that snap shut at the moments they had in the first version.

`tools/final.py` was made for a machine with several graphics cards. It ties its helper jobs to processors 234 to 281; change the line `CPU =` for another machine. One frame needs about 12 GB of memory and about half a minute on a fast card.

A single picture is quicker to try:

```
python tools/blend.py --gpu shots/still.py -- --t 2.7 --name shadow --w 1920 --samples 48 --air
python finish/finish.py out/still/shadow.npz shadow.png --no-air
```

Python needs numpy, scipy, numba, Pillow, OpenCV, soundfile, shapely, contourpy and matplotlib. Joining the film needs ffmpeg.
