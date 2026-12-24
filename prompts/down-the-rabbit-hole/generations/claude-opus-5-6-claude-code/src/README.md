# Alice falls down the rabbit hole: how to build and render the film

One unbroken shot, 40 seconds, 2,400 frames at 60 frames a second, 2560x1440. Made with Blender 5.2.1 LTS (Cycles), run without a window on a Linux machine with NVIDIA cards.

## What is in this folder

- `src/film/` the film itself: `timeline.py` (the fall as numbers), `build.py` (puts the well together), `kit.py` (helpers), `section.py` (cuts the film into light pieces), `shoot.py` (renders frames), `drive.py` (renders the whole film in small resumable pieces), `fades.sh` with `mend.py` and `stretch.py` (special copies of the sections in which shadows fade in and out, see below), `soften.py` (puts the slow lamp changes into a file built before them), `grade.py` (haze, bloom, dust, colour, grain), `qc.py` (checks the frames; `src/tools/whole.py` reads every rendered picture completely and compares it with its neighbours, `src/tools/steps.py` finds one-frame light jumps, `src/film/lampray.py` sends a ray along the path of every falling lamp to see that none goes through anything solid, `src/tools/joins.py` the borders between sections), `assemble.sh` (makes the MP4).
- `src/<family>/` one folder per builder: `books clocks dress earth hands joinery lamps props rabbit sleeves sound`, each with its own scripts and `SOURCES.md`.
- `assets/` the finished models (`.blend`) and lists (`.json`), and `sound.wav`.
- `tex/` surface textures (CC0) and pictures drawn by the scripts.
- `cache/` moving cloth (`dress`, `sleeves`, Alembic files) and `rabbit`.
- `build/` the assembled film (`film_t36.blend` is the current one) and its light list for the haze (`film_t36_glow.npz`). `cache/uses_film_t36.txt` lists every outside file it needs.
- `assets/library_layout.json` where every bookcase, book row and lamp of the library stands, so that each new build has the same library as the preview (`freeze_library.py` wrote it, `deckfit.py` moved a few things clear of the railing, `rebook.py` put other books on nine shelves where neighbouring cases had shown the same ones). Delete it and `build.py` deals a new library.

Paths inside the files start with `/root/work/alice`. Unpack everything there, or make a link with that name.

## Render it again

```
cd /root/work/alice
blender -b --factory-startup -P src/film/build.py -- build/film_FINAL.blend          # about 30 seconds
SECS= bin/sections.sh build/film_FINAL.blend                                          # nine lighter pieces, about 2 minutes
src/film/fades.sh film_FINAL                                                          # six special copies: fade_FINAL_0378_0400.blend and so on
blender -b --factory-startup -P src/film/shoot.py -- build/sec/film_FINAL_0726_0959.blend out/film/final 864 --res 2560x1440 --spp 192     # one frame
cache/venv/bin/python src/film/drive.py film_FINAL out/film/final --over fade_FINAL --spp 192 --thr 0.015 --jobs 6    # all frames, even ones first; start it again to continue
python src/film/grade.py out/film/final build/film_FINAL_glow.npz out/film/final_g all --ext png --keep
python src/film/qc.py out/film/final_g png
src/film/assemble.sh out/film/final_g png assets/sound.wav out/alice.mp4
```

`shoot.py` calls `repair.py` on every section it opens: it holds the corrections made after the first version (the watch's path, softer metal, flatter glass, varnish without shine edge on). `--asbuilt` leaves them out. `src/tools/join.py` puts newly rendered pictures into an existing film with a short fade at both ends.

Her hands and her dress only exist while they are needed. They appear and leave out of the picture, but their shadows on the walls are in it. For those moments (frames 378-400, 640-668, 712-750, 1710-1770 and 1980-2012) `fades.sh` makes copies of the sections in which they turn solid or clear over about half a second, so the light never jumps. `drive.py --over` uses these copies first.

A few steps of light come from the renderer itself: it chooses among many lamps, and that choice can change from one frame to the next. `src/tools/stepmap.py` measures such a step in the raw pictures and writes `build/film_FINAL_even.npz`. `grade.py` finds that file by its name and spreads the step over 24 frames. `src/tools/evenup.sh` does both for finished pictures: it measures the listed steps, writes the file and grades the pictures around them again.

The colour curves over time (exposure, white balance, haze, dust, skin tone, fade) are the tables at the top of `src/film/comp.py`; `grade.py` reads them. The finished colour of a frame can be made again in about 5 seconds without rendering.

`drive.py` calls the shared machine's queue command `gpu` before `blender`; on another machine put a small script named `gpu` on the path that runs its arguments (`exec "$@"`).
A frame takes about 12 to 60 seconds on an RTX 5090 and needs about 7 GB of card memory and 7 GB of normal memory. `grade.py` needs Python with numpy, numba, OpenImageIO and OpenColorIO.

## Check it

```
src/tools/finalcheck.sh out/film/final_g 1 check                       # missing or repeated pictures, borders between sections, light, things that pop
python src/tools/whole.py report.txt 10 out/film/final                  # is every render whole
python src/tools/pairs.py out/film/final out/film/final_g report.txt 8  # does every finished picture belong to the render beside it
python src/tools/steps.py out/film/final_g 0 2399 8                     # light that jumps from one frame to the next, movement taken out
src/tools/filmcheck.sh out/alice.mp4 out/film/final_g assets/sound.wav check      # the finished MP4: decodes it all and compares every frame with its picture
```

`steps.py` found what no single picture shows: five small jumps of light. `lightsat.py` lists what every lamp does between two frames.

## Rules this film was made under

Every object is modelled in code for this film. The hands are the one part with an older base: they start from our own earlier model of an adult hand and are reshaped into a child's (`src/hands/geom.py`). Only surface textures, lighting images, fonts and sound recordings with free licences (CC0, OFL, Apache) were downloaded; every one is listed in the `SOURCES.md` files. The only story sources are Lewis Carroll's 1865 text and John Tenniel's engravings.
