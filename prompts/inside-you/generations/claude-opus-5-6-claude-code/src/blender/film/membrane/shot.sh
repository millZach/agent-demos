#!/bin/bash
# shot.sh <from s> <to s> <step> <w> <h> <samples> <folder>: draws pictures of this scene
cd /root/work/insideyou; lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P film/stage.py -- membrane "$@" 2>&1 | grep -E "rror|BUILT|PICTURE|Traceback|File|line|Peak|waiting" | grep -v HIP
