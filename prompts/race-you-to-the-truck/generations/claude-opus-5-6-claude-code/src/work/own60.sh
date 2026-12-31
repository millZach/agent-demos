#!/bin/bash
# own60.sh OUT SECONDS SPP N0 N1 [PROGRAMS]: his snout and front legs at 2560x1440, 60 a second, only what is missing, stops after SECONDS
cd /root/collie/work; O=$1; Q=${6:-6}; mkdir -p ../raw/$O; export PUPIL=.12 SHUT=.30 BLY=0,.058,.076,.088,.098,.107 BLW=.0036,.0046,.0068,.0105,.0180,.0320 NSPEC=.06 NROUGH=.28
j=(); for k in $(seq 0 $((Q-1))); do TLIM=$2 ../blender/blender -b -P own60.py -- $(($4+k)) $5 /root/collie/raw/$O $Q 2560x1440 $3 > ../cache/${O}_$k.log 2>&1 & j+=($!); done; wait ${j[@]}; echo "$O $(ls ../raw/$O | wc -l) pictures"; grep -h "OWN done" ../cache/${O}_*.log
