#!/bin/bash
# parts.sh [skeleton] [moon] [islands] : geometry, side by side
cd /root/work/anime; B="nice -n 12 blender -b --factory-startup -t 3 --python-exit-code 3 -P env/parts.py --"
for p in ${*:-skeleton moon islands}; do
 if [ $p = islands ]; then for i in $(seq 0 11); do $B islands $i 12 & done; else $B $p & fi
done 2>&1 | grep -E 'PART|rror|line'
wait; echo PARTSDONE
