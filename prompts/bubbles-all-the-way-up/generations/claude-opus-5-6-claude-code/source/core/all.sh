#!/bin/bash
# Nothing heavy is kept and nothing has to be worked out beforehand: core/place.py starts core/shape.py by itself, which makes the shapes a few pictures ahead of the drawing and forgets them again.
# This only clears what broken runs left behind and warms up the small numba cache (2 MB).   bash core/all.sh
cd "${PLANCK:-.}"; mkdir -p out/core; for d in out/core/geo_p*; do [ -d "$d" ] && [ ! -d "/proc/${d##*_p}" ] && rm -rf "$d"; done
t=$(mktemp -d); PYTHONPATH=lib:src NUMBA_CACHE_DIR=$PWD/out/core/numba NUMBA_NUM_THREADS=8 py/bin/python core/shape.py $t 30 9 160 205 225 246; rm -rf "$t"; du -sm out/core
