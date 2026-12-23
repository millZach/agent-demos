#!/bin/bash
# finalcheck.sh <graded dir> <step> <name> : every check of the finished frames that a machine can do, one report in tmp/<name>.txt and the worst spots as a picture in tmp/<name>.jpg
cd /root/work/alice; d=$1; s=$2; n=$3; PY=/root/tools/py/bin/python; V=cache/venv/bin/python; R=tmp/$n.txt; last=$((2400 - s))
nice -n 8 $PY src/film/qc.py $d png 0 $last $s > tmp/$n.qc 2>&1 & nice -n 8 $PY bin/light.py $d $s > tmp/$n.light 2>&1 & nice -n 8 $PY bin/joins.py $d $s > tmp/$n.joins 2>&1 & wait
nice -n 8 $V bin/pops.py $d $s tmp/$n.jpg > tmp/$n.pops 2>&1
{ date -u +%H:%M:%S; for k in qc joins light pops; do echo "== $k"; cat tmp/$n.$k; done; } > $R; echo CHECKED
