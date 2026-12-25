#!/bin/bash
# low.sh <scene> <first frame> <last frame> <block> <w> <h> <samples>: draws a scene in blocks, only while no builder of ours waits for the card
cd /root/work/insideyou; s=$1; a=$2; b=$3; n=$4; W=$5; H=$6; S=$7; L=tmp/low_$s.log; : > $L
for ((f=a; f<=b; f+=n)); do g=$((f+n-1)); [ $g -gt $b ] && g=$b
  while pgrep -f "bash .*lead/card.sh|bash lead/card.sh" | grep -vq "^$$\$"; do sleep 2; done
  lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P film/stage.py -- $s $(python3 -c "print($f/24, $g/24)") 1 $W $H $S >> $L 2>&1
done; echo ALL DONE $s >> $L
