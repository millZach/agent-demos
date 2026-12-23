#!/bin/bash
# every.sh [jobs at a time]      on the farm, processor only: every single FILM frame through lead/shutter.py (does anything change inside the open shutter in a way the blur cannot follow?), in short runs, only while our project has memory to spare. JOBS="part:first-last ..." in front: only these
# Results logs/every/<part>-<first>.log; a stretch that is done is skipped, so delete its log after a change in that part
cd /root/work/wideopen; mkdir -p logs/every; N=${1:-2}
run(){ nice -n 12 timeout 2400 blender -b --factory-startup -t 6 -P lead/shutter.py -- $1 $2 $3 1 film > logs/every/$1-$2.log 2>&1; }
J=${JOBS:-"eye:5095-5215 eye:5216-5330 eye:5331-5450 eye:5451-5577 eye:4687-4800 eye:4801-4940 eye:4941-5094 worlds:3240-3420 worlds:3421-3600 worlds:3601-3780 worlds:3781-3960 worlds:3961-4140 worlds:4141-4320 worlds:4321-4500 worlds:4501-4686 room:5578-5700 room:5701-5830 room:5831-5917 room:5918-6040 room:6041-6170 room:6171-6300 room:6301-6441 space:1740-1840 space:1841-1940 space:1941-2040 space:2041-2140 space:2141-2284 room:0-89 room:90-210 room:211-326 room:327-440 room:441-560 room:561-690 room:691-818 room:819-993 room:994-1130 room:1131-1275 room:1276-1400 room:1401-1530 room:1531-1660 room:1661-1752 time:2285-2420 time:2421-2560 time:2561-2700 time:2701-2820 time:2821-2965 worlds:2966-3060 worlds:3061-3150 worlds:3151-3239"}
for j in $J; do p=${j%%:*}; r=${j##*:}; grep -qs "SHUTTER DONE" logs/every/$p-${r%%-*}.log && continue
  while [ $(jobs -rp | wc -l) -ge $N ] || [ $(cut -d' ' -f1 /root/share/gpu/mem/wideopen) -ge 20 ] || [ $(cut -d' ' -f1 /root/share/gpu/mem/free) -lt 52 ]; do sleep 2; done
  run $p ${r%%-*} ${r##*-} & sleep 6; done; wait; echo "EVERY DONE $(date +%H:%M:%S)"
