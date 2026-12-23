#!/bin/bash
# after.sh <exr dir> <graded dir> <name> : waits until all 2,400 pictures are graded, then runs every check: whole pictures, finalcheck.sh, and light steps over the whole film in five parts. Reports in tmp/<name>_*.txt
cd /root/work/alice; e=$1; g=$2; n=$3; V=cache/venv/bin/python; export NUMBA_CACHE_DIR=/root/work/alice/cache/numba OPENBLAS_NUM_THREADS=1
while [ $(ls $g | grep -c '^[0-9]*\.png$') -lt 2400 ]; do sleep 5; done; echo "$(date -u +%H:%M:%S) all graded"
nice -n 10 $V bin/whole.py tmp/${n}_whole.txt 10 $e > /dev/null 2> tmp/${n}_whole.err &
i=0; for r in "0 500" "495 1000" "995 1500" "1495 2000" "1995 2399"; do i=$((i+1)); nice -n 10 $V bin/steps.py $g $r 4 12 > tmp/${n}_steps$i.txt 2>&1 & done; wait; echo "$(date -u +%H:%M:%S) whole and steps done"
bin/finalcheck.sh $g 1 $n > /dev/null 2>&1; echo "$(date -u +%H:%M:%S) ALL CHECKS DONE"
