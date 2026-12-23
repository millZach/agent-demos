#!/bin/bash
# look2.sh "views" outprefix extra-args   build into assets, then pictures
cd /root/work/alice; T=6 bin/bl src/hands/build.py 2>&1 | grep -E "rror|saved|line"
T=6 bin/blg src/hands/shot.py out/hands --jar --light lamp --at .45,-.15,.30 --watt 14 --ev .5 --res 1200x900 --spp ${2:-24} --views "$1" 2>&1 | grep -E "SHOT|rror|line"
