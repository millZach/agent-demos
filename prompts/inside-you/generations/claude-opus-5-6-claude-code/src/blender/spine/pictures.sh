#!/bin/bash
# pictures.sh <w> <h> <samples> <view ...> : one after another on one card place
cd /root/work/insideyou/spine; W=$1 H=$2 S=$3; shift 3
for v in "$@"; do /root/work/insideyou/lead/card.sh timeout 170 blender -b --python show.py -- ${L:-web} tmp/$v.png $v $W $H $S > tmp/show_$v.log 2>&1; grep -E "Error|Saved" tmp/show_$v.log | grep -v HIP; done
