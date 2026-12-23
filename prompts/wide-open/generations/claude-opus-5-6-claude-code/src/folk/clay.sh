#!/bin/bash
# folk/clay.sh name turn who:kind:ph ...     grey bodies, drawn on the processor
cd /root/work/wideopen; export PYTHONPATH=folk NUMBA_NUM_THREADS=8 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; mkdir -p folk/cache look/folk; n=$1; export YAW=$2; shift 2
nice -n 10 py/bin/python folk/claybody.py folk/cache/clay_$n.npz "$@" 2>&1 | tail -4
