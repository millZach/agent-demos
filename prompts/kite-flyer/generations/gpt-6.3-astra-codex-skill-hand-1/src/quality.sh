#!/bin/bash
set -e
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$PWD
./cand "$@" >test/cand4.log
path=test/candidate
if [ "$1" = "final" ];then path=final/kite;fi
for ext in blend glb; do ./blender.sh background bvh_hands.py "$path.$ext" >"test/hands-$ext.log" 2>&1; tail -6 "test/hands-$ext.log";done
./blender.sh background verify.py "$path.glb" >test/numeric.log 2>&1; tail -6 test/numeric.log
./proofs.sh "$path.glb"
./blender.sh background ~/.agents/skills/blender-game-assets/scripts/clip_check.py "$PWD/$path.glb" 48 >test/cross4.log 2>&1;tail -12 test/cross4.log
