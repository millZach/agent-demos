#!/usr/bin/env bash
# usage: tools/strip.sh <tag> <Walk|Idle> <views,comma> <frames,comma>   film strips of a clip, one row per view, into renders/<tag>.png
cd /path/to/gecko; ./blender.sh background work/09_animview.py "$@" 2>&1 | grep -v -E "ALSOFT|HIPEW|^$|Time:|Saved|^Blender"
cd renders; l=""; for v in ${3//,/ }; do for f in ${4//,/ }; do l="$l $1_${v}_$(printf %03d $f).png"; done; done; n=$(echo $4 | tr ',' '\n' | wc -l); magick montage $l -tile ${n}x -geometry 430x322+2+2 $1.png; tail -1 ../blender-jobs.log
