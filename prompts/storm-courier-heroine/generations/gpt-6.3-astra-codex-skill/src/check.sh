#!/bin/bash
set -e
./blender.sh background validate.py "$@" > tests/validate.log 2>&1 || { tail -20 tests/validate.log; exit 1; }
tail -10 tests/validate.log
magick tests/re_{front,left,back}.png -resize 50% +append tests/body.png
magick tests/body.png tests/re_head.png -gravity north -background '#dddada' +append tests/sheet.png
magick tests/re_walk{0,6,12,18}.png -resize 360x +append tests/validation.png
