#!/bin/bash
set -e
./blender.sh background build.py "$@" >work/build.log 2>&1 || { tail -30 work/build.log; exit 1; }
tail -4 work/build.log
./blender.sh background evaluate.py >work/eval.log 2>&1 || { tail -25 work/eval.log; exit 1; }
tail -7 work/eval.log
./blender.sh background ~/.agents/skills/blender-game-assets/scripts/clip_check.py "$PWD/final/kite.glb" 24 >work/clips.log 2>&1 || { tail -10 work/clips.log; exit 1; }
sed -n '/MOVING, "Walk"/,$p' work/clips.log
