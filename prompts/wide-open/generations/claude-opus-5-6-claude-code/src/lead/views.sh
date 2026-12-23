#!/bin/bash
# views.sh <out name> <res> <spp> "frames" "frames" ...   one job for each group of frames (comma separated), side by side, on the farm. PART=room by default
cd /root/work/wideopen; N=$1; R=$2; S=$3; shift 3; P=${PART:-room}; mkdir -p logs
for g in "$@"; do (l=logs/$N-$P-${g%%,*}.log; LOOSE=1 tools/b src/render.py -- $P $g --res $R --spp $S --force --out out/$N/$P ${X} > $l 2>&1; echo "== $g: exit $? $(grep -E 'LOADED|ALL DONE' $l | tr '\n' ' ')"; grep -E "FRAME" $l | tr '\n' ';'; echo; grep -E "MISSING|Error|error:" $l | grep -v HIPEW | sort | uniq | head -10) & sleep .3; done; wait
