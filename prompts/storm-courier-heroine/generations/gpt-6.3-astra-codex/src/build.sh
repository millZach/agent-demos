#!/bin/bash
set -e
cd /path/to/heroine
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python src/build.py
./blender.sh background src/show.py "$@" >work/build.log 2>&1 || { tail -45 work/build.log; exit 1; }
tail -8 work/build.log
