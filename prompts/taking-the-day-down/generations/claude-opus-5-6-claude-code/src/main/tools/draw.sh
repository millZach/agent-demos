#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# Draw with Blender through the shared lock, then print only what matters.  tools/draw.sh key=value ...
cd $FILM/projects/taking-the-day-down; log=$(mktemp)
NEED=${NEED:-4500} GNEED=${GNEED:-3500} tools/run.sh blender -b --factory-startup --python-exit-code 1 --python src/scene.py -- "$@" >"$log" 2>&1; code=$?
grep -E "\[scene\]|Error|error|Traceback|line [0-9]+|run.sh|Peak|waiting|memory" "$log" | grep -v -E "^Fra:.*Sample|HIPEW" | tail -25; rm -f "$log"; exit $code
