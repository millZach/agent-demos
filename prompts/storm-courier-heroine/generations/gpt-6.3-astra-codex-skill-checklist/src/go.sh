#!/bin/bash
set -e
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=$PWD/tmp XDG_CACHE_HOME=$PWD/tmp
python3 build.py trim save
python3 motion.py
./blender.sh background make_blend.py check >tests/blend.log 2>&1 || { tail -40 tests/blend.log;exit 1; }
python3 validate.py >tests/validation.log
tail -10 tests/validation.log
./blender.sh background proof.py "$@" >tests/proof.log 2>&1 || { tail -40 tests/proof.log;exit 1; }
tail -20 tests/proof.log
