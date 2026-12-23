#!/bin/bash
# after after.sh: seat 2's danced clothes once more, then the late assets with the mended maps
cd /root/work/wideopen; while pgrep -f "^bash people/after.sh" > /dev/null; do sleep 1; done
SKIP="head hair" bash people/make.sh late 2 > logs/people_makelate3.log 2>&1; SKIP="head hair cloth" bash people/make.sh late 3 9 6 7 5 >> logs/people_makelate3.log 2>&1
