#!/bin/bash
set -e
export TMPDIR="$PWD/tests"
./run.sh ink rig blink sample export final
python inspect_glb.py final/heroine.glb | tee tests/release.log
./check.sh final demo
./movie.sh
