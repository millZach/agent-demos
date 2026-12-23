#!/bin/bash
# Test pictures. One light job of ours at a time (waits for the one before); with JOB=normal one normal job beside it. Arguments go to hands/shots.py; SHOT, CROP from outside.
cd /root/work/wideopen; kind=${JOB:-light}; exec 6>/tmp/wideopen-hands.$kind.lock; flock 6
if [ $kind = light ]; then tools/b light hands/shots.py -- "$@"; else tools/b hands/shots.py -- "$@"; fi 2>&1 | grep -E "Error|line [0-9]|PICT.*look/|READY"
