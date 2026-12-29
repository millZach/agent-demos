#!/bin/bash
set -e
export PYTHONDONTWRITEBYTECODE=1
python make.py "$@"
./blender.sh background blender_build.py "$@" > tests/build.log 2>&1 || { tail -35 tests/build.log; exit 1; }
tail -5 tests/build.log
if [[ " $* " == *" turn "* ]]; then magick tests/{front,side,back,angle}.png +append tests/turn.png; fi
if [[ " $* " == *" portrait "* ]]; then magick tests/{face,profile,bust,rear,smile}.png -resize 460x +append tests/heads.png; fi
