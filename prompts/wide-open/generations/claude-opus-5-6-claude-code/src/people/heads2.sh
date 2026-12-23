#!/bin/bash
# people/heads2.sh seat ...    kit heads and hair, two people at a time, two threads each
cd /root/work/wideopen; export PYTHONPATH=people OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'py/bin/python people/kithead.py {} 1.3 1024 && py/bin/python people/hairtest.py {}' 2>&1 | grep -v "points hung"
