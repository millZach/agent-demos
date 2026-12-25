#!/bin/bash
# blocks.sh <first frame> <last frame> <step> <w> <h> <samples> <folder> <pictures per run>: short card runs one after the other; pictures that exist stay
cd /root/work/insideyou; O=/root/work/insideyou/film/branch/tmp/$7; mkdir -p $O; L=$O.log
for ((a=$1; a<=$2; a+=$3*$8)); do b=$((a+$3*($8-1))); [ $b -gt $2 ] && b=$2; t=""; for ((f=a; f<=b; f+=$3)); do [ -f $O/$(printf %05d $f).png ] || t="$t,$(awk "BEGIN{printf \"%.5f\", $f/24}")"; done; [ -z "$t" ] && continue
lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P film/branch/shots.py -- branch ${t:1} $4 $5 $6 $O 2>&1 | grep "PICTURE\|BUILT\|LAY\|rror\|line " | grep -v HIPEW | cut -c1-200 >> $L; done; echo BLOCKS DONE >> $L
