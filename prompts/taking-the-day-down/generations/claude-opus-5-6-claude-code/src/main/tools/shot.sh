#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# Draw and finish one picture.  SHOT=band tools/shot.sh name "scene keys" "comp keys"
cd $FILM/projects/taking-the-day-down; export SHOT=${SHOT:-ridge}
tools/draw.sh out=out/look/$1 $2 || exit 1
CPU=1 NEED=2500 GNEED=2000 tools/run.sh .venv/bin/python src/comp.py out/look/$1.exr out/look/$1.png $3 2>&1 | grep -E "^out|Error|error|line [0-9]"
