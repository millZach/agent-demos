#!/bin/bash
# our whole part in small pictures, one block after the other (4 threads):  bash space/sweep.sh NAME SIZE SAMPLES "FRAMES" "FRAMES" ...
n=$1; r=$2; s=$3; shift 3; k=0
for f in "$@"; do k=$((k+1)); bash space/job $n "$f" $r $s; mv out/space_$n.log out/space_${n}_$k.log; done; echo done > out/space_${n}_all.log
