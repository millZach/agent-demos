#!/bin/bash
# d30.sh OUT "PICTURES" SIZE SPP PROGRAMS [SECONDS]      draws the missing pictures; with one program (as fast as three) the scene is built without the card's lock and the lock is taken only while drawing, at most HOLD seconds at a time; several programs hold the lock together for the whole turn
# SECONDS counts building the picture and drawing, not waiting; ends with cache/OUT.done; memory grows with the threads: 32 threads 14 GB, 8 threads 7.6 GB
cd /root/collie/work; O=$1; L=$2; SZ=$3; SP=$4; Q=$5; export TLIM=${6:-540}; mkdir -p ../raw/$O; LK=/root/shared/card.lock; T="-t ${TH:-10}"; [ -f /root/5090.lock ] && { LK=/root/5090.lock; T="-t 8"; }; date +%T
if [ "$Q" = 1 ]; then export LOCK=$LK HOLD=${HOLD:-130}; else exec 9> $LK; flock 9; fi
for ((k=0;k<Q;k++)); do PART=$k PARTS=$Q ../blender/blender -b $T -P draw30.py -- /root/collie/raw/$O "$L" $SZ "$SP" > ../cache/${O}_$k.log 2>&1 9>&- & done; wait
grep -h "DRAWN\|Error\|WITHOUT" ../cache/${O}_*.log | sort | uniq -c | grep -v HIP | head -12; ls ../raw/$O | grep -c exr; date +%T; echo ok > ../cache/$O.done
