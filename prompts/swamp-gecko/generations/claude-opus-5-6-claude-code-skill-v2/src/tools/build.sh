#!/usr/bin/env bash
# usage: tools/build.sh <texture size> [from-step]   steps: 1 sculpt, 2 low mesh, 3 uv, 4 bake, 5 paint. Stops on the first failure.
set -e; cd /path/to/gecko; S=${1:-1024}; F=${2:-1}; q() { grep -v -E "ALSOFT|HIPEW|^$|Time:|Saved|^Blender|Info|stretch|islands|faces outward|mirror" || true; }
[ $F -le 1 ] && ./blender.sh background work/01_sculpt.py .0019 save face detail 2>&1 | q
[ $F -le 2 ] && python3 work/retopo.py | grep -E "verts|TOTAL"
[ $F -le 3 ] && ./blender.sh background work/04_uv.py 2>&1 | q
[ $F -le 4 ] && ./blender.sh background work/05_bake.py 2048 2>&1 | q
[ $F -le 5 ] && python3 work/06_paint.py $S | grep -E "overlap|misses|done"
tail -4 blender-jobs.log
