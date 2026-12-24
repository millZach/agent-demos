#!/bin/bash
# Everything of the lead's part from nothing: the weather of the soap film, three foams, the water in their seams, the web of galaxies.
#   bash lead/all.sh            about 6 minutes on 48 processor threads, no graphics card
#   bash lead/all.sh stills     then the five stills too (needs assets/ from girl/all.sh, cabin/all.sh and hull/all.sh and a graphics card)
set -eo pipefail; cd "$(dirname "$0")/.."; export OPENBLAS_NUM_THREADS=8 OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-32}; mkdir -p out look/final
python="nice -n 10 env PYTHONPATH=lib py/bin/python"                       # numba lives in our own lib/: pip install --target lib numba
[ -f out/storm_s2.npy ] || NUMBA_NUM_THREADS=48 $python lead/storm.py s2 2048 7 4 23 3 230 | tail -1
[ -f out/galaxies.png ] || $python lead/sprites.py | tail -1
# the saved foams are kept, so that every bubble stays where it was in the pictures the director has seen. Delete out/foam_*.npz to pack new ones.
foam() { [ -f out/foam_$1.npz ] || $python lead/foamgeo.py "$@" | tail -1; }; foam d .15 3 0 & foam cap .16 5 0 & foam b .22 3 & wait
$python lead/wetgeo.py d .6 .055 -21,17,-2.9,11,-10.5,10.5 2 1.0 | tail -1
$python lead/wetgeo.py cap .5 .08 -28,28,-18,14,-25,25 | tail -1
$python lead/webgeo.py d b 3.2 | tail -1
[ "$1" = stills ] && bash lead/stills.sh || true
