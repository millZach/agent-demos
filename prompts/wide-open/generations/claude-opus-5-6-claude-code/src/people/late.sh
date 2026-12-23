#!/bin/bash
# people/late.sh seat ...    only the danced clothes of the late scene, two people at a time, two threads each; one log per person
cd /root/work/wideopen; export PYTHONPATH=people OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'py/bin/python -u people/wardrobe.py {} late > logs/people_late{}.log 2>&1'; tail -qn 1 logs/people_late?.log
