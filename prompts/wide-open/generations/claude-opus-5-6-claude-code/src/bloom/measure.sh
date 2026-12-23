#!/bin/bash
# What bloom costs in memory: the lead's two measurements, and an empty scene to take off. bloom/measure.sh
cd /root/work/wideopen
m() { echo "== $1 $2"; ONLY=$1 tools/b light src/render.py -- room $2 --res 640x360 --spp 12 --q final --out look/bloom/mem_$1 --force 2>&1 | grep -E "LOADED|FRAME|Error|MISSING"; }
m none 900; m bloom 870,930; m bloom 3560,3700; m bloom 1000,1050          # one after the other: only one light job at a time
