#!/bin/bash
# shots.sh <log name> <arguments for shot.py>: one short card job on the finished scene, detached
cd /root/work/insideyou; L=tmp/$1.log; shift
/root/work/insideyou/lead/card.sh blender -b neuron/neuron.blend -t 8 --python-exit-code 3 -P neuron/shot.py -- "$@" > $L 2>&1 < /dev/null; echo "ended $?" >> $L
