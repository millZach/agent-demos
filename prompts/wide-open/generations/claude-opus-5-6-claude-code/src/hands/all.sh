#!/bin/bash
# Everything from nothing: shapes, grips, asset. At most 4 processor threads, about 3 minutes. No graphics card.   all.sh fast = only what our own view needs
cd /root/work/wideopen; export NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(py/bin/python hands/sculpt.py R --h 0.62 | tail -1) & (py/bin/python hands/sculpt.py L --h 0.62 | tail -1) & (py/bin/python hands/lap.py; bash hands/fits.sh left; bash hands/fits.sh right) & wait
bash hands/make.sh
[ "$1" = fast ] && exit
(NUMBA_NUM_THREADS=2 py/bin/python hands/sculpt.py S --h 0.72 | tail -1) & (bash hands/fits.sh rim rim_left; bash hands/fits.sh grab) & wait
bash hands/make.sh
