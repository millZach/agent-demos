#!/bin/bash
set -e
cd /path/to/build
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 
python -B sculpt.py
if [[ "$*" = *paint* || "$*" = *final* ]]; then python -B texture.py; fi
./blender.sh background assemble.py "$@" > work/build.log 2>&1 || { tail -50 work/build.log; exit 1; }
tail -22 work/build.log
