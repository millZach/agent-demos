#!/bin/bash
# final_run.sh (on the pod): the final, 2560x1440, every picture G 1..3828, 80 samples, snapshot r1s -> film/f1440. Start again any time: pictures already there stay. Stop after a turn: touch tmp/STOP
A=/work/atease; cd $A; mkdir -p film/f1440; cp src/batch.sh tmp/run_final_batch.sh; export BUNDLE=all DEBUGLOG=1 ATEASE=$A/snap/r1s GB=13 TOTAL=48 EXTRA=0
[ -s film/f1440/02893.png ] || { echo "2868 2893 1" > tmp/l_final1.txt; MAX=2 bash tmp/run_final_batch.sh $A/tmp/l_final1.txt $A/film/f1440 2560 1440 80 290 twin=1; }      # the wet roofs first: the place that flickered
h=$(cat tmp/HOLD 2>/dev/null || echo 290); n=$((h/16)); [ $n -gt 90 ] && n=90        # seconds of drawing per turn (tmp/HOLD): 290 beside another film, 900 alone; n = pictures a program could manage in that time, never more than 90 (long runs can go black)
STEP=1 TWO="$n 1 3828 1915" exec bash tmp/run_final_batch.sh none $A/film/f1440 2560 1440 80 $h twin=1
