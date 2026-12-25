#!/bin/bash
# rebuild.sh "<light view out width height samples ...>": scene from finished points and fibres, then pictures, in one card job
cd /root/work/insideyou/neuron; L=/root/work/insideyou/tmp/rebuild.log
SHOT="$1" ../lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P scene.py -P shot.py -- surface2.npz skeleton.npz neuron.blend > $L 2>&1 < /dev/null; echo "ended $?" >> $L
