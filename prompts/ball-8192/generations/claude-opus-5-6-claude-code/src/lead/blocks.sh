#!/bin/bash
# blocks.sh <name> <run> <from> <to> <step> <pictures in a block> [scene.py settings] : a stretch of film in blocks, each its own Blender and its own place in the queue -> shots/<name>/<frame>.jpg|png. Run again to fill gaps.
N=$1; R=$2; A=$3; B=$4; ST=$5; K=$6; shift 6; cd /root/work/ball/lead; mkdir -p ../shots/$N
for ((a=A; a<B; a+=K*ST)); do b=$((a+K*ST)); [ $b -gt $B ] && b=$B; miss=0; for ((f=a; f<b; f+=ST)); do p=$(printf ../shots/$N/%05d $f); [ -e $p.jpg ] || [ -e $p.png ] || { miss=1; break; }; done; [ $miss = 0 ] && continue; setsid nohup bash pic.sh $N $R $a:$b:$ST "$@" > /dev/null 2>&1 & sleep .4; done
