#!/bin/bash
# redrive.sh <film> <out dir> [first JOBS] [drive.py options] : waits for the running render script (job "final", stopped with a STOP file) to end, then starts it afresh, so it reads its new settings
cd /root/work/alice; film=$1; o=$2; j=${3:-3}; shift 3; p=$(cat logs/final.pid)
while kill -0 $p 2>/dev/null; do sleep 2; done
rm -f $o/STOP; echo $j > $o/JOBS; bin/job final cache/venv/bin/python -u src/film/drive.py $film $o --spp 192 --thr 0.015 --jobs 3 "$@"; sleep 3; echo "$(date -u +%H:%M:%S) STARTED AGAIN pid $(cat logs/final.pid)"
