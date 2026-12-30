#!/bin/bash
set -eu
cd /path/to/kite
./blender.sh background src/qa.py "$@" > check/qa.log 2>&1 || { tail -40 check/qa.log; exit 1; }
tail -32 check/qa.log
