#!/bin/bash
cd /root/work/christmas/w_carousel && WHO=christmas room 4 blender -b --factory-startup -t 24 --python-exit-code 3 -P build.py -- --out ${1:-world.blend} > tmp/build.log 2>&1; grep -v "^Blender\|^$" tmp/build.log | tail -${2:-25}
