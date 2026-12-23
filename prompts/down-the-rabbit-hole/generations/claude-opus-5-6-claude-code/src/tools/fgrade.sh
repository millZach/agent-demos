#!/bin/bash
# fgrade.sh <exr dir> <glow.npz> <out dir> <how many frames in the end> [copies 3] : grades finished frames to PNG as they arrive, until all are there or <out dir>.stop exists
# PRE=<command> runs before every round (for example bin/v2.sh, which collects the newest version of every frame)
cd /root/work/alice; d=$1; g=$2; o=$3; want=$4; n=${5:-3}; mkdir -p $o; c() { ls $o | grep -c '^[0-9]*\.png$'; }
while true; do
  [ -n "$PRE" ] && $PRE
  for i in $(seq $n); do nice -n 10 cache/venv/bin/python src/film/grade.py $d $g $o all --ext png --keep --part $i/$n > logs/fgrade_$i.log 2>&1 & done; wait
  echo "$(date -u +%H:%M:%S) GRADED $(c)"; [ $(c) -ge $want ] && break; [ -f $o.stop ] && break; sleep 20
done; echo ALL GRADED
