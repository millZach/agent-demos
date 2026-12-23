#!/bin/bash
# slowlog.sh [part] [film frames]     draws a few pictures of the final as always and lets Cycles tell what it does; the card's memory beside it. Then tools/move/gaps.py. For the last 5.5 s, which took 125 s a picture.
cd /root/work/wideopen; P=${1:-room}; F=${2:-6330,6332,6334}; O=logs/slowlog_$P; mkdir -p logs; rm -rf out/slowlog/$P
( while [ ! -e $O.end ]; do echo "$(date +%H:%M:%S) $(nvidia-smi --query-gpu=index,memory.used,memory.total,utilization.gpu --format=csv,noheader | tr '\n' ';')"; sleep 2; done > $O.card ) & rm -f $O.end
WHO=wideopen gpu blender -b --factory-startup -t 12 --python-exit-code 3 --log cycles --log-level debug -P src/render.py -- $P $F --film --final --out out/slowlog/$P > $O.txt 2>&1; touch $O.end
grep -E "^FRAME|^LOADED|^ALL DONE|Error" $O.txt; python3 tools/move/gaps.py $O.txt 12; echo "most memory on a card:"; tr ';' '\n' < $O.card | grep -oE "[0-9]+, [0-9]+ MiB" | sort -t, -k2 -n | tail -3
