#!/bin/bash
set -eu
cd /path/to/kite
export PYTHONDONTWRITEBYTECODE=1
python src/palette.py
./blender.sh background src/build.py "$@" >check/build.log 2>&1 || { tail -60 check/build.log; exit 1; }
tail -32 check/build.log
