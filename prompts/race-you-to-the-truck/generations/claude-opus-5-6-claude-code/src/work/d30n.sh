#!/bin/bash
# d30n.sh OUT "PICTURES" SIZE SPP [x] [SECONDS]      like d30.sh, but beside the other film on the same card, without the card's lock (allowed by the manager for stills and samples); PROGS programs at the same time (1)
cd /root/collie/work; O=$1; L=$2; SZ=$3; SP=$4; Q=${PROGS:-1}; export TLIM=${6:-1000000}; mkdir -p ../raw/$O; T="-t ${TH:-8}"; unset LOCK; date +%T
for ((k=0;k<Q;k++)); do PART=$k PARTS=$Q ../blender/blender -b $T -P draw30.py -- /root/collie/raw/$O "$L" $SZ "$SP" > ../cache/${O}_$k.log 2>&1 & done; wait
grep -h "DRAWN\|Error\|WITHOUT" ../cache/${O}_*.log | sort | uniq -c | grep -v HIP | head -12; ls ../raw/$O | grep -c exr; date +%T; echo ok > ../cache/$O.done
