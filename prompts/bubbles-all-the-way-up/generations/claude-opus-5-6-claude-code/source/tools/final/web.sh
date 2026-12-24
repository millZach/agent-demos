#!/bin/bash
# Finished pictures of the web, for tools/night.py.   bash tools/final/web.sh <web|web_back|web_front> <from s> <to s> <fps> <WxH> <folder of the film, from the project's root>
# The soap (from 52.2 s) is drawn on a card, the grains on the processor, web/join.py adds both.
cd "${PLANCK:-.}"; o=$6; l=; case $1 in *_back) l=back;; *_front) l=front;; esac; export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-10}
a=$(awk -v a=$2 'BEGIN{print (a < 52.2) ? 52.2 : a}'); s=$o/web_soap; soap=0
if [ -z "$l" ] && awk -v a=$a -v b=$3 'BEGIN{exit !(b > a + 1e-6)}'; then soap=1; tools/b src/render.py -- web/soap $a $3 fps=$4 size=$5 spp=${SPP:-64} out=$s || exit 3; fi
PYTHONPATH=lib nice -n 5 py/bin/python web/join.py $2 $3 fps=$4 size=$5 soap=$s out=$o/web moving=1 ${l:+layer=$l} || exit 4
# the soap of the pictures that are joined now is not needed any more
if [ $soap = 1 ]; then python3 -c '
import os, sys
s, a, b, fps = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
for f in range(round(a * fps), round(b * fps)):
    p = f"{s}/{f:05d}.exr"
    if os.path.exists(p): os.remove(p)' $s $2 $3 $4; fi
