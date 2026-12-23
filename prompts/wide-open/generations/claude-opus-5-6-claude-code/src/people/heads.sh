#!/bin/bash
# people/heads.sh seat ...    paints and builds heads, two at a time (two threads each)
cd /root/work/wideopen; export PYTHONPATH=people OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; printf "%s\n" "$@" | xargs -P 2 -I{} py/bin/python people/kithead.py {}; echo HEADS DONE
