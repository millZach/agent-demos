#!/bin/bash
# bench.sh <blend> <out> <frames> <extra args>: 2560x1440 EXR frames, time per frame, peak memory of the process and of the card
# run as: WHO=alice gpu src/film/bench.sh ...
cd /root/work/alice; b=$1; o=$2; f=$3; shift 3
blender -b --factory-startup -noaudio -t ${BT:-12} -P src/film/shoot.py -- $b $o $f --res 2560x1440 "$@" & p=$!
card=0; ram=0
while kill -0 $p 2>/dev/null; do
  r=$(awk '/VmHWM/{print int($2/1024)}' /proc/$p/status 2>/dev/null); [ -n "$r" ] && [ "$r" -gt $ram ] && ram=$r
  u=$(nvidia-smi -i ${CUDA_VISIBLE_DEVICES:-0} --query-compute-apps=pid,used_memory --format=csv,noheader,nounits | awk -F', ' -v q=$p '$1==q{print $2}'); [ -n "$u" ] && [ "$u" -gt $card ] && card=$u
  sleep 1.5
done
echo "PEAK ram ${ram} MiB, card ${card} MiB"; nvidia-smi -i ${CUDA_VISIBLE_DEVICES:-0} --query-gpu=index,name,utilization.gpu,memory.used --format=csv,noheader
