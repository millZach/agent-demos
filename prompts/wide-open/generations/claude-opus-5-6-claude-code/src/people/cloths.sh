#!/bin/bash
# people/cloths.sh out phase seat seat ...    hang clothes and look at them in clay
export PYTHONPATH=people OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2; o=$1; ph=$2; shift 2
for k in "$@"; do (py/bin/python people/wardrobe.py $k $ph & py/bin/python people/skintest.py $k $ph & wait) & done; wait
tools/b light people/clothshot.py -- look/people/$o.jpg $ph "$@" 2>&1 | grep -E "PICT|Error|error|File"
