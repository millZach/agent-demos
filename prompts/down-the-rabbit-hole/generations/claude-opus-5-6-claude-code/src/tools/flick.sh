#!/bin/bash
# flick.sh <film> <out dir> <first frames, e.g. "926 1652 2196"> [how many in a row 6] : runs of neighbouring frames at final quality, four at a time through the queue
cd /root/work/alice; film=$1; o=$2; n=${4:-6}; mkdir -p $o logs/flick
for a in $3; do
  for b in build/sec/${film}_*.blend; do r=${b%.blend}; e=$((10#${r##*_})); r=${r%_*}; s=$((10#${r##*_})); [ $a -ge $s ] && [ $((a+n-1)) -le $e ] && break; done
  WHO=alice bin/shoot.sh $b $o $(seq -s, $a $((a+n-1))) --res ${RES:-2560x1440} --spp ${SPP:-192} --thr ${THR:-0.015} > logs/flick/$a.log 2>&1 &
  while [ $(jobs -r | wc -l) -ge ${JOBS:-4} ]; do sleep 1; done
done; wait; echo FLICK DONE; grep -h "^FRAME" logs/flick/*.log
