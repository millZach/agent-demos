#!/usr/bin/env bash
# usage: tools/view.sh <script.py> <tag> <views,comma> [extra]   runs a view script and tiles its renders into renders/<tag>.png
cd /path/to/gecko; ./blender.sh background work/$1 "${@:2}" 2>&1 | grep -v -E "ALSOFT|HIPEW|^$|Time:|Saved|^Blender"
cd renders; magick montage $(echo "$3" | tr ',' '\n' | sed "s/.*/$2_&.png/") -tile 3x -geometry 860x660+2+2 "$2.png"; tail -1 ../blender-jobs.log
