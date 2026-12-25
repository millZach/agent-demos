#!/bin/bash
# blocks.sh <folder> <w> <h> <samples> <from to step>...: draws several blocks one after the other, each a run of its own
f=$1; w=$2; h=$3; s=$4; shift 4; i=0
while [ $# -gt 0 ]; do i=$((i+1)); bash /root/work/insideyou/film/spine/draw.sh b_$(basename $f)_$i spine $1 $2 $3 $w $h $s $f; shift 3; done; echo done > /root/work/insideyou/film/spine/log/b_$(basename $f).end
