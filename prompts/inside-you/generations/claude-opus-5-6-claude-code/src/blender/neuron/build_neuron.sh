#!/bin/bash
# Builds the whole-neuron scene once, under the cluster manager's small-job rule (single jobs up to 4 GB).
cd /root/work/insideyou/neuron
ROOM_FLOOR=40 WHO=insideyou room 4 /usr/bin/time -f "%M kB, %e s" blender -b --factory-startup -t 8 --python-exit-code 3 -P scene.py -- surface2.npz skeleton.npz neuron.blend > scene.log 2>&1 < /dev/null
