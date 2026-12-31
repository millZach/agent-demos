#!/bin/bash
# Everything of the wall from nothing: cache/wall and raw/wall. Run in /root/worlds. About 40 minutes when the card is free.
# The rooms of wallb and wallc must exist already (src/wallb/all.sh, src/wallc/...), and cache/reef/pylib (numba, scipy, skimage).
set -e
cd /root/worlds
mkdir -p cache/wall/cards raw/wall out/wall
./W -m 3 -t 6 -p src/wall/heron_build.py                      # heron.npz: body, feathers, legs
./W -m 3 -t 6 -p src/wall/beetles_build.py                    # beetles.npz, beetles_core.npz: the heap
./W -m 3 -t 6 -p src/wall/angler_build.py                     # angler.npz: fish, teeth, lure, male
./W -m 3 -t 6 -p src/wall/hare_build.py                       # hare.npz: body, fur
./W -m 2 -t 2 -p src/wall/scene.py                            # prints the plan of the rooms, a check
sleep 61; now=$(date +%H:%M)
src/wall/bake.sh $now a views=1                               # means.json: brightness of every room, look_lut.npz
sleep 61; now=$(date +%H:%M)
src/wall/bake.sh $now film                                    # cards of all rooms at five seconds with the final brightness
./W -m 6 -t 4 src/wall/reef_look.py                          # the reef for its opening (needs src/reef/all.sh)
./W -m 8 -t 4 src/wall/wall_shots.py 19.9:2560x1440:512:still_1990:q=still,exr 20.6:2560x1440:256:still_2060:q=still,exr
./W -m 4 -t 4 src/wall/view.py heron:19.9:-1,0:1600:256:q=still,exr,name=heron_still beetles:19.9:1,0:1600:256:q=still,exr,name=beetles_still angler:19.9:0,-1:1600:256:q=still,exr,name=angler_still hare:20.6:3,1:1600:256:q=still,exr,name=hare_still
./W -m 3 -t 4 -p src/wall/quiet.py 21.5 22.3 23.0 23.4        # measures flicker
./W -m 4 -t 4 -p src/wall/far.py 21.5:2560x1440:still_2150:exr 22.3:2560x1440:still_2230:exr 23.0:2560x1440:still_2300:exr 23.4:2560x1440:still_2340:exr
src/wall/film.sh all                                          # move1.mp4, 18.2 to 24.0 s
src/wall/film.sh side                                         # move1_side.mp4
