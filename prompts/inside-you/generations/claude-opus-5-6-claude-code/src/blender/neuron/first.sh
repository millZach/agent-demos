#!/bin/bash
# Build and first picture in one short card job
cd /root/work/insideyou/neuron
SHOT="whole /root/work/insideyou/tmp/n_whole.png 1600 1000 48" /root/work/insideyou/lead/card.sh /usr/bin/time -f "%M kB, %e s" blender -b --factory-startup -t 8 --python-exit-code 3 -P scene.py -P shot.py -- surface2.npz skeleton.npz neuron.blend > scene.log 2>&1 < /dev/null
