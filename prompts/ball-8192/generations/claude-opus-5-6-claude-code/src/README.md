# Ball 8,192: how to build and render the film

One unbroken shot, 62 seconds, 3,720 frames at 60 frames a second, 2560x1440. Made with Blender 5.2.1 (Cycles), run without a window on a Linux machine with NVIDIA cards. The simulation is C++, everything around it is Python with numpy, scipy and OpenCV.

## What is in this folder

- `geo.py`: every size, position, colour and motion rule of the machine. All other files read it.
- `machine/`: drum, rail, arm, gate, counter, bolts and glass (`machine.py`), brass, steel, glass and enamel (`materials.py`), and the balls with their split halves (`balls.py`). `check.py` measures the air between all moving parts over one turn.
- `workshop/`: the brick room, its light and dust, stool, rope, bucket and ladder (`workshop.py`, `look.py`). `get.py` downloads the photo textures and `bake.py` makes our own floor and brick maps. `colliders.json` tells the simulation where the room is.
- `breaking/`: how the glass, the brass and the bolts break (`fracture.py`), the broken meshes (`broken_glass.py`, `metal.py`, `broken.py`), the cracks before the burst (`crack.py`) and 4,350 crumbs (`crumbs.py`).
- `lead/`: the simulation of the corrected film (`sim2_before.cpp` with `hook.cpp` for twelve doublings in the closed drum, `sim2.cpp` with the same rule in one readable file, `burst2.cpp` for the burst), the touches after it (`slats_wide.py`, `unpinch.py`, `wheels_run.py`), the count (`count_rounds.py`), the same for the first film (`sim.cpp`, `burst.cpp`, `first_split.py`, `nudge_balls.py`, `wedge.py`, `stud.py`), the camera (`campath.py`, `rise.py`), the brightness over time (`exposure.py`), the list of sounds (`events.py`), the whole scene (`scene.py`), the scripts that draw and join all pictures (`final.sh`, `join.py`) and the checks.
- `sound/`: effects, music and mix. `sound/README.md` explains `events.json`.

Paths inside the files start with `/root/work/ball`, and finished pieces go to `/root/done/ball`. Put this folder there, or make links with those names. Python is expected at `/root/tools/py/bin/python`.

## Make it again

The first 856 pictures (14.3 seconds) come from the first film's data `t5`, everything after that from the corrected data `t8`.

```
cd /root/work/ball
P=/root/tools/py/bin/python
$P workshop/get.py                                                       # photo textures, CC0
(cd workshop; for m in bricks floor grain hero; do $P bake.py $m; done)  # our own maps
bash lead/freeze.sh && bash lead/build2.sh                               # compiles the solvers of both versions into lead/bin
END=old MID=old bash lead/start.sh                                       # data t5: drum, burst, touches, camera: about 6 minutes, no graphics card
bash lead/start2.sh                                                      # data t8: the same for the corrected film, about 8 minutes
bash lead/blocks.sh test t8 2400 2448 2 24 w=960 s=16 q=preview keep=0   # a few small pictures -> shots/test
RUN=t5 N=final bash lead/final.sh 0 856 none /tmp/start.mp4 zach-said-yes
bash lead/fin2.sh 836 3720                                               # the rest -> shots/final2
bash lead/join2.sh /root/done/ball/ball-8192.mp4                         # both parts and the sound
```

The drum is chaotic. `build2.sh` gives the programs of the film bit for bit with g++ 16.2.1 on an x86-64 processor with AVX2. Another compiler gives another run that still doubles every ball, but how well the balls line up in the track is no longer the tested result: `beam2.py` and `chain.sh` search new settings. `sums2.txt` tells whether the numbers are those of the film.

The sound of the corrected film is made by `lead/snd.sh t8 H9` and is called `sound/out/mix_A_t8.wav`.

`final.sh` draws the film in blocks of 24 pictures, restarts blocks that die, saves every finished stretch of 120 pictures, checks all pictures and joins them with the sound. `fin2.sh` does the drawing part for the corrected film. Both can be stopped and started again. `mix_A.flac` is `mix_A.wav` from `sound/make_all.sh A`, saved as FLAC. That script needs the recordings listed in `sound/SOURCES.md` in `sound/raw`.

`pic.sh` calls the shared machine's queue command `gpu` before `blender`. On another machine put a small script named `gpu` on the path that runs its arguments (`exec "$@"`). It also preloads `bundle.so`, a small helper of that machine that sends many small copies to the card as one. Leave it out elsewhere: the pictures stay the same.

A frame takes 15 to 25 seconds on an RTX 5090 that other jobs are using too.

## Other cameras

The simulation is saved ball by ball and piece by piece, so any camera can film the same burst: `scene.py` takes `cam=top`, `below`, `floor`, `ride` (on a flying ball) or `centre`.

## Check it

```
$P lead/count_rounds.py t8 d3                # every ball splits exactly once in every round
$P lead/final_check.py shots/final2          # size, darkness, bright specks, grain, and every picture against its neighbours
$P lead/whites.py t8 shots/final2 856 3720 1 # no ball turned white or hollow
$P lead/near_flash.py t8 2380 3720           # no ball streaks past the lens
$P lead/frames_ok.py shots/final3 0 3720 1   # nothing missing or broken
bash lead/jumps.sh ball-8192.mp4            # black, repeated or jumping pictures in the finished film
```

## Traps we met

- With `use_persistent_data` and motion blur, balls that stop moving are drawn white or hollow. The final keeps nothing between pictures.
- Whole parts change to their broken versions while the picture runs, for example the wall at frame 2406. `swap_cmp.py` draws both versions of the same moment, so the exchange can be checked.
- Give every ball a permanent number, or motion blur joins the wrong balls together.
