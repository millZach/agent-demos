# Crash Test: how to build and render the film

One take, 47 seconds, 2,820 pictures at 60 a second, 2560x1440. Made with Blender 5.2.1 (Cycles, OptiX), run without a window on a Linux machine with NVIDIA cards.

The scripts make the car, the hall, the broken pieces and the simulations, and `src/film.py` puts them together each time it starts. The set before the crash is also there as a finished Blender file, `../models/crash-test.blend`, written by `tools/models.py`.

## Order

The scripts expect this folder at `/work/crash`. `tools/rebuild.sh` makes a link there by itself. All paths here start in this folder, so `src/film.py` is in the folder `src` next to this file.

    bash tools/rebuild.sh env parts break steel soft collide check      # Blender, Python, car, pieces, steel, butter and rubber, collisions
    cd sound && bash setup.sh && bash build.sh && cd ..         # instruments and echoes, three scores, effects, mixes
    tools/b src/film.py -- --at 21.4 --res 2560x1440 --spp 96 --out out/test        # one moment of the film
    tools/crew.sh final 60 4 12 "0:47" --res 2560x1440 --spp 96 --noise .03 --quality 98 --keep     # the whole film, up to four jobs at once (set the first number in notes/SLOTS to 4)
    O="--t0 1.5 --t1 1.7 --fps 60 --res 2560x1440 --spp 96 --noise .03 --quality 98 --keep"
    tools/b src/film.py -- $O --out out/lead/soft_crash; WHOLE=2 tools/b src/film.py -- $O --out out/lead/soft_whole
    py/bin/python tools/soft_start.py                           # a short dissolve from the whole car to the crash model at 1.5 s
    tools/movie.sh final 60 crash-test.mp4 sound/out/mix_A.wav 14

`crew.sh` keeps pictures that are already drawn, so the same command continues after a stop. It draws every second picture first, which is already a complete film at 30 a second. Every card job goes through a queue command called `gpu`. If the machine has none, `rebuild.sh` puts in a stand-in that only runs its arguments. The number of card jobs at once is the first number in `notes/SLOTS`.

The sound effects are not in this folder: they are 46 WAV files (38 sounds, eight of them in two takes) made with OpenAI's Astra 6.3. Their orders are in `sound/astra/`, so you can order them again and save them there under the same names. New takes will sound a little different, and the cutting times in `sound/effects.py` belong to the original files. Without the effect sounds `sound/build.sh` stops; `bash play_all.sh` in `sound/` makes the three pieces of music alone. `sound/setup.sh` downloads the instruments for the music and the two measured hall echoes.

## Main files

| file | what it does |
|---|---|
| `src/clock.py` | every time and position of the film: slow motion, where the wall has got to, which material when, the way back |
| `src/cam.py` | the camera |
| `src/film.py` | builds the scene and draws any moment |
| `body/`, `mech/`, `cabin/` | the car in parts: panels and chrome, engine and chassis, seats, dashboard and dummy |
| `look/` | the hall, the lamps and all materials, with the change from paint to glass, wood, ice, butter and rubber |
| `frac/` | cuts glass, wood and ice into pieces (`shatter.py`), moves them (`move.py`), makes everything collide (`balls.py`, `hit.py`), adds grains and slivers (`dust.py`) |
| `steel/` | crash solver for the front of the car |
| `soft/` | simulation of butter and rubber |
| `sound/` | scores, players, effects and mixes; `hits.py` reads from the simulation when something hits something |
| `tools/` | the build, the drawing and the checks: `deep.py` (measures on the exact shapes what still overlaps, and what of it the camera sees), `clay.py` (a gray film of the pieces in two minutes), `jump.py` (sudden moves), `vol.py` (splinters that are squashed or turned inside out), `watch.py` (damaged pictures and brightness jumps while drawing) |
