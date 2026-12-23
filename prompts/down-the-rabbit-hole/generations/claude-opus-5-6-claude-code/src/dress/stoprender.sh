#!/bin/bash
# stop only my own test renders (shot.py), then let my simulation go on
for p in $(pgrep -f "dress/preview.sh"); do kill $p; done
for p in $(pgrep -x blender -a | grep "src/dress/shot.py" | awk '{print $1}'); do kill $p; done; sleep 2
for p in $(pgrep -x blender -a | grep "src/dress/sim.py" | awk '{print $1}'); do kill -CONT $p; done
