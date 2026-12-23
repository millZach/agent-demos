#!/bin/bash
# gpu bash time/ones.sh <folder> <frames> <frames> ...     several runs of src/render.py one after another in ONE slot (every item is a run of its own, a fresh Blender): 2500 = that film frame alone, 2500,2530,2700 = all in one run
cd /root/work/wideopen; o=$1; shift
for f in "$@"; do d=$o/one; case $f in *,*) d=$o/all;; esac; mkdir -p $d; echo "== $f"; timeout 240 blender -b --factory-startup -t 12 --python-exit-code 3 -P src/render.py -- time $f --film --out $d --res 640x360 --spp 16 --force 2>&1 | grep -E 'LOADED|FRAME|rror|DONE|NOT REAL'; done
