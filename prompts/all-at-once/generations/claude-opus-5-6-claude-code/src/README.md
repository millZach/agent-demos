# How to draw the film

Needs Blender 5.2, an NVIDIA card with at least 12 GB for one program, Python 3 with numpy, scipy and OpenCV, ffmpeg and a C compiler. Run everything from this folder. Together the downloads are about 4 GB.

    python3 v3/fetch.py v3/ph                 # models, textures and panoramas of the forest
    python3 utopia/fetch.py                   # skies, firs and rocks of the valley
    python3 utopia/land_make.py               # carves the valley, about 15 s
    bash v3/pano.sh snow autumn night blossom young dusk     # our own forest in other seasons, seen from its middle

One picture of the forest, and one of the valley:

    STATE=film MOOD=gold FPS=60 BLUR=1 SHUT=1.0 KEEP=0 blender -b --factory-startup -P v4/forest.py -- --shot hole --res 2560x1440 --spp 64 --out try/ --frames 1500
    cd utopia && FPS=60 blender -b --factory-startup -P utopia.py -- --t 10 --res 2560x1440 --spp 64 --out ../try/valley.jpg

The whole film, with 3 programs at the same time (about 14 card-hours of an RTX 5090):

    python3 v4/final.py 3
    bash v4/finish.sh 60                      # opening pictures, joining and sound (put a 57-second v4/mix_b.flac there first)

## What is where

- `v4/forest.py`: moss, trunks, drops, light. `v4/shot_hole.py`: camera and everything that happens from 0 to 39 s. `v4/hole.py`, `v4/hole_mat.py`: the black hole.
- `v3/clock.py`: when each drop wakes, on the notes. `v3/way.py`, `v3/way_make.py`: paths of the drops without touching. The `.npz` files hold the finished results.
- `utopia/`: the valley and its worlds from 40.4 s on, see `utopia/NOTES.md`.
- `v4/opening.py`: the way out of the black, made from round pictures.
- `v4/cmpfin.py`, `v4/smooth.py`: tests for broken pictures, jumps and flicker.
- `v4/models.py`: saves the two models.
