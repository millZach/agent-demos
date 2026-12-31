#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# Tries how the silk hangs from the tip of the summit, on the coarse net, and films it quickly.   tools/catch_try.sh <new name> [keys of catch.py]
cd $FILM/projects/taking-the-day-down; export SHOT=race FLY=whole OMP_NUM_THREADS=8; t=$1; shift; q() { grep --line-buffered -v -E "^Warp|^   |^Module|^Kernel|^$|Deprecation"; }
.venv/bin/python src/catch.py race3,race4 $t since=${FROM:-19.0} until=${TO:-20.2} "$@" 2>&1 | q
NEED=4000 LIMIT=300 tools/run.sh .venv/bin/python src/roll.py $t strip=${N:-18} thin=1 w=1280 out=out/roll/$t 2>&1 | q; echo "catch all done"
