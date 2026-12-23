#!/bin/bash
# all three stretches at once, processor only, about a minute
for r in "0 90" "300 330" "700 730"; do set -- $r; nice -n 10 blender -b --factory-startup -t 2 --python-exit-code 3 --python src/meadow_sway.py -- $1 $2 ${N:-400} > sway_$1.txt 2>&1 & done; wait
for r in 0 300 700; do grep -h "SWAY\|Error\|error\|line " sway_$r.txt | sed 's/^SWAY //'; done
