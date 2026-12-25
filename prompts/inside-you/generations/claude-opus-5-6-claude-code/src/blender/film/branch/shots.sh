#!/bin/bash
# shots.sh <times> <w> <h> <samples> <folder>
cd /root/work/insideyou; O=/root/work/insideyou/film/branch/tmp/$5; rm -rf $O; mkdir -p $O; AGAIN=1 lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P film/branch/shots.py -- branch $1 $2 $3 $4 $O 2>&1 | grep "PICTURE\|BUILT\|LAY\|rror\|line \|Peak" | cut -c1-200
.venv/bin/python film/branch/sheet.py $O $O.jpg ${6:-3} ${7:-640}
