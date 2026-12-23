#!/bin/bash
# pic.sh <out name> <run> <frames> [more scene.py settings] : one queue job with pictures of the film scene -> /root/work/ball/shots/<out name>
# A job that dies (once in 60 jobs the card gave "illegal memory access", 2026-12-23) goes back into the queue, three times at most; pictures that are there are not drawn again.
cd /root/work/ball/lead; mkdir -p ../shots/$1; L=../shots/$1/log_${3//[:,]/_}.txt; : > $L
for i in 1 2 3; do WHO=ball gpu env LD_PRELOAD=/root/share/bundle.so blender -b --factory-startup -t 16 --python-exit-code 3 -P scene.py -- run=$2 frames=$3 out=/root/work/ball/shots/$1 "${@:4}" >> $L 2>&1 && exit 0; echo "TRY $i ended with an error $(date -u +%T)" >> $L; sleep 5; done; exit 1
