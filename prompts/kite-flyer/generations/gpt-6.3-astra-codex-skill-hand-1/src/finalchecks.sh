#!/bin/bash
set -e
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1
./quality.sh final >test/final-qa.log 2>&1
cp test/cross4.log test/finalcross.log
cp test/cand4.log test/finalbuild.log
python feature_colors.py >test/colors-final.log
./blender.sh background clearance.py final/kite.blend >test/finalclearance.log 2>&1
./startup.sh final/kite.blend >test/finallaunch.log 2>&1
magick test/native.png -resize 64% -depth 8 test/reopened.png
tail -8 test/finalcross.log;tail -6 test/finalclearance.log;tail -5 test/finallaunch.log
