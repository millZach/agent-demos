#!/bin/bash
# people/quick.sh 'command'    pauses my own long clothes runs, does the command with four threads, lets them go on
cd /root/work/wideopen; export PYTHONPATH=people OMP_NUM_THREADS=4 NUMBA_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
exec 9>/tmp/wideopen-people.quick; flock 9; ids=$(pgrep -f '[p]eople/wardrobe.py'); [ "$ids" ] && kill -STOP $ids; trap '[ "$ids" ] && kill -CONT $ids 2>/dev/null' EXIT; bash -c "$1"
