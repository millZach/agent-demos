#!/bin/bash
# judge.sh <burst run> ... : makes a test data set x<run> from each run and prints the ending, the counts and the room around the camera
cd /root/work/ball/lead; P=/root/tools/py/bin/python; S=/root/work/ball/cache/log; mkdir -p $S
for r in "$@"; do $P convert.py ${DRUM:-c2} $r x$r > $S/judge_$r.c 2>&1; done
for r in "$@"; do (
  { echo "== $r $(ls ../cache/$r/balls | wc -l) frames, guard lines $(grep -c GUARD ../cache/$r/burst.txt)"; grep -hE "TAP|^END" ../cache/$r/burst.txt | tail -4 | cut -c1-260; tail -1 $S/judge_$r.c | cut -c1-260
  $P campath.py x$r 2>&1 | grep -E "balls|pieces" | cut -c1-420; echo "pieces near the camera:"; $P near_cam.py x$r 50 62 6; echo "ending:"; $P endlook.py $r | tail -4 | cut -c1-420; } > $S/judge_$r.txt 2>&1 ) & done; wait
for r in "$@"; do cat $S/judge_$r.txt; done; echo JUDGED
