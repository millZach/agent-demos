#!/bin/bash
# mixdown.sh  mix, then measure
cd /root/work/alice/cache/sound || exit 1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1; V=$PWD/venv/bin/python; S=/root/work/alice/src/sound
nice -n 10 $V $S/mix.py || exit 1
for k in n e a b; do nice -n 10 $V $S/check.py $k & done; wait
