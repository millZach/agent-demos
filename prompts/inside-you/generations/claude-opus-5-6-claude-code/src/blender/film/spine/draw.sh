#!/bin/bash
# draw.sh <log> <arguments of stage.py>: one picture run through lead/card.sh (first come, first served)
cd /root/work/insideyou; l=film/spine/log/$1.log; shift
exec lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P film/stage.py -- "$@" > $l 2>&1
