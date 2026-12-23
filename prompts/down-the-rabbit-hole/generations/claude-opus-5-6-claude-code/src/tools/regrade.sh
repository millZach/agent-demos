#!/bin/bash
# regrade.sh <copies> <exr dir> [<exr dir> ...] : grades corrected frames as they arrive into <exr dir>_g, until a file <first dir>_g.stop exists
cd /root/work/alice; n=$1; shift; first=$1
while true; do
  for d in "$@"; do mkdir -p ${d}_g; for i in $(seq $n); do nice -n 10 cache/venv/bin/python src/film/grade.py $d build/film_t36_glow.npz ${d}_g all --ext png --keep --part $i/$n > logs/regrade_$i.log 2>&1 & done; wait; done
  s=""; for d in "$@"; do s="$s $(basename $d) $(ls ${d}_g | grep -c '^[0-9]*\.png$')"; done; echo "$(date -u +%H:%M:%S) GRADED$s"; [ -f ${first}_g.stop ] && break; sleep 10
done; echo REGRADE DONE
