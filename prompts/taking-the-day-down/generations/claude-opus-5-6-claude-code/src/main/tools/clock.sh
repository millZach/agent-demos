#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# The way over the summit on another clock, and a quick film of it without Blender.   tools/clock.sh <new name> <keys: film second:second of the movement,...> [until=20.4]
cd $FILM/projects/taking-the-day-down; export SHOT=race FLY=whole; t=$1
.venv/bin/python src/remap.py g4w $t keys=$2 since=16.3 until=${3:-20.4}
NEED=4000 LIMIT=300 tools/run.sh .venv/bin/python src/roll.py $t strip=24 w=960 out=out/roll/$t 2>&1 | grep -v -E "^Warp|^   |^Module|^Kernel|^$"; echo "clock all done"
