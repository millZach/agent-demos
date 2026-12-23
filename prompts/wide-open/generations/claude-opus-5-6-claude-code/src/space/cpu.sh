#!/bin/bash
# frames size samples folder      see cpu.py
cd /root/work/wideopen && CUDA_VISIBLE_DEVICES= nice -n 12 blender -b --factory-startup -t 4 --python-exit-code 3 -P space/cpu.py -- ${PART:-space} "$1" --res "$2" --spp "$3" --force --out "$4" 2>&1 | grep --line-buffered -v -E '^(Fra:|Saved:|Read blend|$)|Sample [0-9]+/|Synchronizing|Updating|Compositing'
exit ${PIPESTATUS[0]}
