#!/bin/bash
# jobs.sh "<script args>" ...   run python drawing jobs detached, log to logs/books_<n>.log
cd /root/work/alice/src/books; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
for a in "$@"; do l=../../logs/books_$(echo $a | tr ' .,' '___').log; setsid nohup bash -c "/root/tools/py/bin/python $a > $l 2>&1; echo EXIT \$? \$(date +%T) >> $l" > /dev/null 2>&1 & done
