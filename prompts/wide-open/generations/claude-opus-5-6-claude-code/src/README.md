# Wide Open: how to build and render the film

One unbroken shot, 107.4 seconds, 6,442 frames at 60 frames a second, 2560x1440. Made with Blender 5.2.1 (Cycles), run without a window on a Linux machine with NVIDIA cards. Everything in the picture is modelled, painted and moved by the Python code in this folder.

## What is in this folder

**The film**
- `DESIGN.md`: the plan that let 15 builders work apart: places, people, times, joins.
- `src/`: `film.py` is the map of the film, that is which part shows at which frame and how fast its own clock runs there. `clock.py` holds the beat, `eyes.py` the way our head and eyes move in the room, `look.py` shared helpers. `render.py` renders frames of one part. `finish.py` turns raw light into the finished picture: tone curve, a trace of grain, and the black bars that turn out to be eyelids.
- `tools/`: `batch.py` renders the whole film in small resumable pieces, `finishloop.sh` finishes new frames as they arrive, `film.sh` makes the MP4, `verify.sh` checks it. `tools/bundle/bundle.c` is a small library that packs thousands of tiny uploads to the card into one. On a card that several jobs share, frames with many moving petals came out up to three times faster with it, and the picture is the same.
- `lead/` and `look/`: the tests, see below.

**The room** (0:00 to 0:29 and 1:33 to the end)
- `room/scene.py` puts the house together and decides what is loaded when.
- `maloca/` the round house and its roof, `river/` the sun, the sky, the water and the forest outside.
- `hands/` our hands, the stranger's hand, the cup and the brew. `butterfly/` the blue morpho.
- `people/` the healer and the circle. `face/` the two faces seen close: the stranger, and our own. The head kit in it (skull, muscles, skin, hair) was used for everybody.
- `air/` smoke, dust, the blue that runs over the floor, the lace of the healer's song. `bloom/` the posts that turn back into trees, the orchids, the petals, the pollen.

**The journey** (0:29 to 1:33)
- `space/` the way up over the forest, and the river of stars. `time/` the ribbon of wings, the tree, our own life from baby to old age, the tower of living things.
- `worlds/` the flower of worlds, the gates and worlds 1 to 3 (sea sky, coral city, glass forest). `worlds2/` worlds 4 to 7 (feathers, rice terraces, opal cave, dandelion meadow) and the gold. `folk/` the happy people in them.
- `eye/` the great eye, the view from inside the cup, and the way through our own body.

**The sound**
- `music/`: `tools/gen_music2.py` and `takes/*.plan.json` are the exact orders for the music generator, `tools/gen_sfx.py` those for the effects. `tools/tracks46.py` cuts the takes to the film bar by bar. `cues46.py` is the table of all sounds on film time and `mix46.py` mixes them. `beats_D46.json` holds the beats and loudness curves of the final track.

`NOTES.md` in each folder is the builder's own working log from December 22 and 23, 2026, with frame numbers and settings. It is rough, but it says why things are the way they are. "The farm" in them is the rented Linux machine with eight cards. `tools/farm.py`, which sent the code there, is not in this archive.

## Frame numbers

Every part was built on its own clock. When the film grew from 79 to 107 seconds, nothing was built again. `film.py` lets the parts run more slowly where a world or a flower opens. So a film frame can show a part at a fraction of one of its own frames, and every scene is a plain function of time that can be drawn at any moment, alone and in any order. `src/render.py ... --film` takes film frames, without `--film` it takes a part's own frames.

## Render it again

Paths inside the files start with `/root/work/wideopen`. Unpack everything there, or make a link with that name. `py/` is a Python environment with numpy, scipy, numba, OpenCV, Pillow, scikit-image, trimesh, OpenImageIO and PyOpenColorIO. `tools/b` calls a queue command `gpu` before `blender`. Without a queue, put a small script named `gpu` on the path that runs its arguments (`exec "$@"`).

First the assets, in this order: `hands`, `face`, `people`, `folk`, `maloca`, `butterfly`, `bloom`, then the bakes of `time`, `worlds2` and `eye`. The calls are in the `NOTES.md` of each folder. Then:

```
cd /root/work/wideopen
tools/b src/render.py -- room 330 --res 1280x720 --spp 32 --out out/look          # one frame for looking
py/bin/python tools/batch.py final --step 2 --minutes 6.5 --at 14                 # every even frame of the film; again with --odd for the rest
tools/finishloop.sh 4                                                             # raw light to finished pictures while they arrive
tools/film.sh out/final_done png 60 music/mix/wide-open_D46.wav out/final.mp4 15
tools/verify.sh out/final.mp4 6442
```

A frame took 6 to 90 seconds at 64 samples on one RTX 5090 that several jobs were sharing.

## Check it

```
tools/tests.sh                                                                    # all of the tests below over every finished stretch
python tools/check.py out/final_done --from 0 --to 6441                           # missing or broken pictures, jumps, standstill
python lead/flash.py out/final_done 0 6441 1                                      # light that goes up and down from one picture to the next
python lead/shimmer.py out/final_done 0 6441 6                                    # places that tremble although nothing there moves
python lead/pops.py out/final_done 0 6441 1 8                                     # things that appear from one picture to the next
python lead/gone.py out/final_done 0 6441 1 10 out/gone.jpg                       # things that vanish from one picture to the next
python lead/switch.py out/final_done 0 6441                                       # light or shadow that goes on or off in a single step
python lead/boil_all.py out/final_done 0 6441                                     # patterns that have nothing in common with the next picture
```

`boil_all.py` found the one fault that stills and the other tests had missed. In Blender, 4D noise multiplies W by the scale as well. With `W = time * speed` the ripples in the cup became a new pattern in every single picture. Each picture looked right, but the water boiled. `run()` in `eye/cup.py` is the repair.

`switch.py` found a step of 2 % in the light on the lotus bud, from one picture to the next. Two lamps start at that moment. Even with almost no power a new lamp changes how Cycles shares its rays among all lamps. `lead/soften.py` is the repair: the 60 pictures before the step were drawn a second time with the lamps on, and the film passes over slowly from the first set to the second.

`flash.py` found a blossom that flew right through the lens and turned half of a single picture pink. `lead/near_petals.py` looks for such blossoms in the numbers alone. There were two. `time/tm_us.py` leaves each of them out for the one picture in which it passes our eye.

## Rules this film was made under

No downloaded models, scans or textures, no AI images, no reference pictures. Only the sound uses outside sources: ElevenLabs for the music and the effects, and a few recordings with CC0 or public-domain licences, listed in `music/NOTES.md`.
