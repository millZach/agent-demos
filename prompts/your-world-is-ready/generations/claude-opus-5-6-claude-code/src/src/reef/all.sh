#!/bin/bash
# computes everything in cache/reef again and draws both stills
cd /root/worlds
[ -d cache/reef/pylib/numba ] || python3 -m pip install -q --target cache/reef/pylib --no-cache-dir numpy scipy numba scikit-image
[ -d cache/reef/pylib313/numba ] || $(ls -d blender/[0-9]*/python/bin/python3* | head -1) -m pip install -q --target cache/reef/pylib313 --no-cache-dir --no-deps numba llvmlite      # the same for Blender's own Python
./W -m 4 -t 4 -p src/reef/builds.py "animal_build head suckers mantle far" eye_build shell_build doll_build fish_build
./W -m 3 -t 4 -p src/reef/builds.py "ground_build desk left right back sand"
./W -m 4 -t 4 -p src/reef/builds.py "water_build 15.0 15.75 16.7 17.25 17.7 18.2 18.75" "ink_build 18.2"
./W -m 6 -t 4 src/reef/multi.py 16.7:2560x1440:512:q=still:exr:name=still_16.70c
./W -m 6 -t 4 src/reef/multi.py 18.2:2560x1440:512:q=still:exr:name=still_18.20c
# for the film: one net of light and one sand puff per picture
./W -m 3 -t 4 -p src/reef/net_film.py 15.6 18.9
./W -m 3 -t 4 -p src/reef/puff_film.py
./W -m 3 -t 4 src/reef/puff_film.py
# film: ./W -m 8 -t 4 src/film/run.py reef 15.75 18.75 960x540 32 fps=30 q=move from=move1 jpg mp4
