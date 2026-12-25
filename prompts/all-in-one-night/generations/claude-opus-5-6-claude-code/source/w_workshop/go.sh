#!/bin/bash
cd /root/work/christmas/w_workshop && WHO=christmas room 3 blender -b --factory-startup -t 24 --python-exit-code 3 -P build.py -- --out ${1:-world.blend} > build.log 2>&1; grep -v "^Blender\|^$" build.log | tail -${2:-40}
