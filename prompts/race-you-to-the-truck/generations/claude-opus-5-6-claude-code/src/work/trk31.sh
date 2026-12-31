#!/bin/bash
# trk31.sh K0 K1 SPP TAG: the truck by step (trk31.py), every second step from K0, 4 programs on the card, all four passes
cd /root/collie/work; export FPS=48 F0=$1 F1=$2 N=${N:-4} TAG=${4:-t31}; j=(); date +%T
for k in $(seq 0 $((N-1))); do K=$k ../blender/blender -b -P trk31.py -- --size 1280x704 --spp ${3:-48} --foge .2 --open --noown > ../cache/${TAG}_$k.log 2>&1 & j+=($!); done
wait ${j[@]}; date +%T; for q in c b a i; do ls ../raw/${TAG}$q | wc -l; done; touch ../cache/${TAG}.done
