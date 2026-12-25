#!/bin/bash
# fn_lane.sh <lane>   (farm, in lead/) runs INSIDE one place: takes stretch after stretch of the final from fn.txt. All stop after their stretch: touch out/fn/STOP. One lane stops at once and gives its stretch back: fn_guard.sh does that (out/fn/STOP_<lane>)
cd /root/work/holdstill/lead || exit 1; . ./fn.env; export HS_LANE=$1 HS_VIEW=B HS_HERO=/root/work/holdstill/share/hero_f OPENBLAS_NUM_THREADS=6 OMP_NUM_THREADS=6; rm -f out/fn/STOP_$1; echo "place taken $(date +%T)"
while [ ! -e out/fn/STOP ] && [ ! -e out/fn/STOP_$1 ]; do
  L=$(flock fn.lock bash -c "head -n1 fn.txt; sed -i 1d fn.txt"); [ -z "$L" ] && { echo "list empty $(date +%T)"; exit 0; }
  echo "--- $L $(date +%T)"; s=$SECONDS
  blender -b --factory-startup -t 8 --python-exit-code 3 -P src_f/roll.py -- r=$L fps=60 pct=100 spp=24 out=out/fn skip=1 blur=1 keep=1 tris=${TRIS:-1.6e6} tip2=1 firs2=1 low2=1 dense=$DENSE < /dev/null 2>&1 | grep --line-buffered -E "PIC|rror|trouble|Traceback|File \"|blur of"
  [ -e out/fn/STOP_$1 ] && { flock fn.lock bash -c "echo '$L' >> fn.txt"; echo "gave back $L"; }
  echo "ended $L after $((SECONDS - s)) s"
done
