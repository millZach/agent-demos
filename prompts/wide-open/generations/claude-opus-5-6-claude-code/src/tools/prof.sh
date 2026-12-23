#!/bin/bash
# prof.sh PART FRAMES      on the farm: draws a few film frames of the final as always (into out/prof) and lets Cycles tell where the time goes; then tools/move/gaps.py
cd /root/work/wideopen || exit 2; P=$1; F=$2; N=${P}_${F%%,*}; mkdir -p logs/prof; export WHO=wideopen LD_PRELOAD=$PWD/tools/bundle/bundle.so
gpu blender -b --factory-startup -t 12 --python-exit-code 3 --log cycles --log-level debug -P src/render.py -- $P $F --film --final --force --out out/prof/$P > logs/prof/$N.txt 2>&1; echo "PROF $N ready $(date +%H:%M:%S)"; grep "^FRAME" logs/prof/$N.txt
