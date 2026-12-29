#!/usr/bin/env bash
# all.sh plus every check, checks side by side
cd "$(dirname "$0")"; ./all.sh ${1:-2048} | grep -E "tris|Error|fill|SAVED|line"
cp ../work/engine_look.png ../work/engine_prev.png; ../blender.sh background check_glb.py 2>&1 | grep -E "FILE|LOOP|bounds|toes|fingers|belly|Error" & (cd ../tools; node validate.mjs | head -1) & (cd ../tools; timeout 90 node engine.mjs stills ${2:-far2,back,face,front,side,feet} | tail -1) & wait
