#!/usr/bin/env bash
set -e
export TMPDIR=$PWD/work OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
./check bake
python -B packorm.py
./check save
python -B glinfo.py |tee qa/export.log
./blender.sh background verify.py >qa/equivalence.log 2>&1
cat qa/equivalence.log
./check reimport cameraqa move test pose
cp work/log qa/review.log
bash compare.sh
