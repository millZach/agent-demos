#!/bin/bash
set -e
export TMPDIR=$PWD/tmp XDG_CACHE_HOME=$PWD/tmp
bash go.sh rest expressions motion game stress
./blender.sh background check_source.py > tests/source.log 2>&1 || { tail -60 tests/source.log;exit 1; }
tail tests/source.log
bash compare.sh
python3 replay.py
python3 compare_motion.py > tests/motion.log
tail -8 tests/motion.log
./blender.sh window ui.py > tests/layout.log 2>&1 || { tail -25 tests/layout.log;exit 1; }
tail -8 tests/layout.log
