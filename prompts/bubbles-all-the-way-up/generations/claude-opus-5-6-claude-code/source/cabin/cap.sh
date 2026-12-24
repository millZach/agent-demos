#!/bin/bash
# the clump of suds on the water ball, lighter than the one for the still (2.5 instead of 8.3 million points): same bubbles, same recipe (lead/wetgeo.py), coarser net.   bash cabin/cap.sh [grid mm]     3 minutes on a full machine
cd "${PLANCK:-.}"; mkdir -p out/cabin/out; export PYTHONPATH=lib NUMBA_NUM_THREADS=10 OMP_NUM_THREADS=8
sed -e 's#out/new_wet_{NEW}#out/cabin/out/new_wet_{NEW}#g; s#out/wet_{NEW}#out/cabin/out/wet_{NEW}#g; s#T = 48#T = 10#' lead/wetgeo.py > out/cabin/wetgeo_here.py
py/bin/python out/cabin/wetgeo_here.py cap .5 ${1:-.16} -28,28,-18,14,-25,25 | tail -4 || exit 1
PLANCK=$PWD tools/b cpu cabin/cap_blend.py && rm -rf out/cabin/out out/cabin/wetgeo_here.py          # the loose numbers are not needed any more
