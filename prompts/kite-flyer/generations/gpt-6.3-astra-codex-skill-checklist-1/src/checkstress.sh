#!/bin/bash
./blender.sh background build.py driver test export >work/stresslog 2>&1 && ./blender.sh background verify.py work/test.glb stress >>work/stresslog 2>&1 && magick montage views/stress{0,1,2,3,4,5}.png -tile 3x2 -geometry 420x604+2+2 views/stress.png
tail -12 work/stresslog
