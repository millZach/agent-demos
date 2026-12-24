# Between Beats: how to build and render the film

One unbroken zoom of 50 seconds: 3,000 frames at 60 frames a second, 2560x1440. Made with Blender 5.2.1 LTS (Cycles), run without a window on a Linux machine with NVIDIA cards.

## What is in this folder

- `src/zoom.py` is the film's one camera: where it is at every moment, how wide the view is, when one place takes over from the next, when the heart beats. Every other script asks it.
- `src/render.py` draws pictures of one place with that camera, `src/film.py` lays the places over each other, calculates the snap back and finishes the colour, `src/look.py` holds the shared render settings, `src/parts.py` lets one place use another one's files.
- The places, one folder each, with a `scene.py`:

| Folder | Frames | Unit | What it holds |
|---|---|---|---|
| `person` | 0 to 284, 2751 to 2999 | 1 cm | her, the basin, the room, the falling drop |
| `skin` | 262 to 558 | 1 mm | her cheek from close by, down into the pore |
| `blood` | 432 to 1122 | 1 micrometer | the tissue, the vessels, the white cell and its cup |
| `cell` | 978 to 1404 | 10 nanometers | the inside of the cell, the wall of the nucleus |
| `dna` | 1272 to 1974 | 1 nanometer | the DNA, its atoms, the mist round the chosen atom |
| `atom` | 1880 to 2230 | 1 picometer | the shells of the atom, a shader (`field.osl`) |
| `core` | 2130 to 2700 | 1 femtometer | the nucleus, the storm, the water, a shader (`field.osl`) |

- `sound` makes the 50 seconds of sound. `sound/CREDITS.md` lists every recording.
- `tools` has the setup, the queue, the final and the checks.

The scripts expect to lie in `/root/work/beats`. Copy this folder there, or make a link with that name.

## Set it up

```
mkdir -p /root/work && cp -r source /root/work/beats && cd /root/work/beats
chmod +x tools/b tools/gpu_alone
bash tools/setup.sh            # needs root and apt; about 10 minutes
```

`setup.sh` installs Blender and the Python packages, fetches the open face model and the molecules, and lets the scripts make everything the scenes load: her head, hair, shirt and skin maps, the relief of her cheek, the molecules, the membranes (`tools/bake.mk`). What is already there is skipped. `bash tools/setup.sh look` only says what is missing.

## Draw it

```
export PATH=$PWD/tools:$PATH
tools/b src/render.py -- blood 600-780:60 --res 1280x720 --spp 32          # a few quick pictures, as jpg in out/rough/blood
tools/b src/render.py -- person 170 --final                                 # one picture as in the film, raw light in out/final/person/0170.exr
echo "yes, me, today" > YES && bash tools/final.sh 4                         # the whole film with four pictures at a time
```

The final starts only when somebody has written their yes into the file `YES`. It draws 3,574 pictures (33 hours of drawing, with about four pictures sharing one RTX 5090), joins them, looks for holes and jumps, and encodes the film without sound. Given again after a stop, the same line goes on where it was. `tools/encode.sh` then makes the three encodes we delivered: the 1440p60 master, a 1080p60 version and the small one for the page. `BUNDLE=1` uses a helper library of the shared machine we worked on; without it the cell and the DNA take about twice as long and look the same.

## Two places that were drawn twice

In two places a scene switches off something that can no longer be seen, and its light would go with it from one frame to the next. There a second version was drawn and `tools/soften.py` fades one into the other:

```
CLEAN=1 tools/b src/render.py -- blood 826-861 --final --out out/final_clean/blood
GONE=1664 tools/b src/render.py -- dna 1664-1699 --final --out out/final_clean/dna
py/bin/python tools/soften.py blood 826 861 out/final_clean/blood
py/bin/python tools/soften.py dna 1664 1699 out/final_clean/dna
```

## The repair of the drops

The code in this folder is the repaired film: the drops are on her face from the first frame. Drawing the whole film with it needs none of the steps below. We drew only the two ends again and put them into the finished film:

```
py/bin/python tools/batch.py final --part person --final --at 4 --gb 110      # her, 534 pictures
tools/b src/render.py -- skin 262-294 --final                                 # the skin behind the blend
py/bin/python src/film.py 0-294,2751-2999 --raw out/final --out out/new/done --jobs 32
bash tools/splice.sh                                                          # new ends, the middle stays bit for bit; expects the three encodes in /root/done/beats
```

`person/things.py spray` chooses where the drops on the rest of her face sit. In `person/scene.py`, `calm()` is the water seen from afar and `near()` says when it turns into real glass.

## Check it

```
py/bin/python tools/neighbors.py --jobs 16                                  # every raw picture against the one before and after it
py/bin/python tools/pairs.py look/pair.jpg dna:1698,1700                    # two pictures, and what movement does not explain between them
py/bin/python tools/check.py out/final/done 0 2999 --sheet look/sheet.jpg   # the joined film: brightness, flicker, a sheet
py/bin/python tools/steps.py out/final/done                                 # small steps of light in one part of the picture, which check.py misses
py/bin/python tools/slit.py out/a/dna out/b/dna look/slit.jpg                # two versions of a stretch, one row of the picture over time: shows what boils
```

`atom/peek.py` draws small pictures of the two shaders on the processor, without Blender.

## Sound

`sound/go.sh` and `sound/one.sh` mix the versions A to F; the film uses E. They need the recordings listed in `sound/CREDITS.md` as `sound/sfx/raw/<number>.mp3` and the piano take, which `sound/eleven/piano.py` ordered from ElevenLabs Music. Every order gives another performance, so ours cannot be made again. The mix reads the take as plain numbers:

```
ffmpeg -v error -i sound/eleven/E.mp3 -ac 2 -ar 48000 -f f32le - | py/bin/python -c "import sys, numpy as np; np.save('sound/eleven/E.npy', np.frombuffer(sys.stdin.buffer.read(), np.float32).reshape(-1, 2))"
```
