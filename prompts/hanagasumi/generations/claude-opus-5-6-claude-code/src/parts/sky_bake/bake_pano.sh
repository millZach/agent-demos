#!/usr/bin/env bash
# Bakes the far clouds into assets/pano.exr. Run on Linux from the folder that holds src/ and assets/.
run() { nice "$@"; }
set -e; B=src/parts/sky_bake; R=assets/raw; W=${1:-8192}; mkdir -p $R; gcc -O3 -march=native -ffast-math -fopenmp $B/pano.c -o /tmp/sakura_pano -lm; run /tmp/sakura_pano $R/pano.raw $W -6 42 ${2:-1}; run python3 $B/toexr.py $R/pano.raw $W assets/pano.exr; ls -la assets/pano.exr
