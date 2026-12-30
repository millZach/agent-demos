#!/bin/bash
set -e
export BLENDER_USER_CONFIG="$PWD/test/blconfig" TMPDIR="$PWD" PYTHONDONTWRITEBYTECODE=1
./blender.sh window launchtest.py "$1" >test/launch.log 2>&1
tail -7 test/launch.log
magick test/window.png -resize 72% test/screen.png
