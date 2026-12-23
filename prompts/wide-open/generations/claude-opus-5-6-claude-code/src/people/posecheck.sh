#!/bin/bash
# people/posecheck.sh      after EVERY change of cast.py or src/clock.py (no card, 20 s): do the assets still stand in the pose api.py starts from, do skin and teeth stay together?
# Three "wrong: 0" lines are right. Frames of one call lie close together: headcheck.py prepares every frame in between.
cd /root/work/wideopen; b(){ blender -b --factory-startup -t 1 --python-exit-code 3 -P people/$1.py -- "${@:2}" 2>&1 | grep -E "WRONG|DONE|HEAD|rror"; }
b posecheck & b headcheck 560 617 & b headcheck 4090 4150 & wait
