#!/bin/bash
# Grips, two at a time with two threads each (about a minute). The right hand (right) lies over the left one (left), so left comes first.
cd /root/work/wideopen; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
printf '%s\n' ${@:-cup left rim rim_left grab} | xargs -P 2 -I{} sh -c 'py/bin/python hands/fit.py {} 2>&1 | sed "s/np.float64(\([-0-9.]*\))/\1/g" | grep -v "^{.p2"'
