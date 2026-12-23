#!/bin/bash
# final.sh <from> <to> <mix.flac|none> <out.mp4> zach-said-yes : the whole final by itself, on the rented machine: (setsid nohup bash final.sh 0 3720 ../sound/out/mix_A.flac /root/done/ball/ball-8192.mp4 zach-said-yes > ../shots/final_run.txt 2>&1 < /dev/null &)
# ONLY after Zach's own yes to the whole moving film with sound in the finished look.
# 2560x1440, every frame, PNG, 24 pictures in a queue job. Pieces of 120 pictures, spread over the film first, so mistakes show early. Never more than LINE jobs of this film in the queue (every waiting job makes the queue slower for all).
# A block whose job died starts again, 4 times at most. Once a minute complete pieces are saved (final_keep.sh) and a status line is written. At the end every picture is checked and picture and sound are joined. Can be stopped and started again at any time: what is there stays.
# Small test: N=ftest K=8 KEEP=24 LINE=3 SET="w=640 s=4 q=film keep=0 still=0" LIGHT=1 bash final.sh 2400 2448 none /tmp/ftest.mp4
RUN=${RUN:-t5}; N=${N:-final}; A=$1; Z=$2; M=$3; O=$4; [ "$5" = "zach-said-yes" ] || [ $N != final ] || { echo "not started: the final needs Zach's own yes"; exit 1; }
K=${K:-24}; KEEP=${KEEP:-120}; LINE=${LINE:-18}; SET=${SET:-w=2560 s=48 q=film keep=0 still=0}; P=/root/tools/py/bin/python; cd /root/work/ball/lead; mkdir -p ../shots/$N; declare -A TRY
exec 9> ../shots/$N.lock; flock -n 9 || { echo "already running"; exit 1; }          # the children below close it (9>&-), so the lock ends with this script
B=(); for s in 8 4 2 1; do for ((p=0; p*KEEP<Z-A; p+=s)); do [ $s = 8 ] || [ $((p % (2*s))) != 0 ] || continue; for ((a=A+p*KEEP; a<A+(p+1)*KEEP && a<Z; a+=K)); do B+=($a); done; done; done; echo "${#B[@]} blocks, first ${B[*]:0:6}"
t0=0; while :; do
  run=$(pgrep -af "pic.sh $N $RUN "); open=$(echo -n "$run" | grep -c .); left=0; bad=""
  for a in ${B[@]}; do b=$((a+K < Z ? a+K : Z)); m=0; for ((f=a; f<b; f++)); do printf -v p %05d $f; [ -s ../shots/$N/$p.png ] || { m=1; break; }; done; [ $m = 0 ] && continue; left=$((left+1))
    case "$run" in *"$N $RUN $a:$b:1 "*) continue;; esac; [ $open -lt $LINE ] || continue; t=${TRY[$a]:-0}; [ $t -ge 4 ] && { bad="$bad $a"; continue; }
    TRY[$a]=$((t+1)); [ $t -gt 0 ] && echo "$(date -u +%T) block $a starts again ($t)"; setsid nohup bash pic.sh $N $RUN $a:$b:1 $SET fmt=png > /dev/null 2>&1 9>&- & open=$((open+1)); sleep .2; done
  [ $left = 0 ] && break; [ -n "$bad" ] && [ $(echo $bad | wc -w) = $left ] && { echo "STOPPED, these blocks died 4 times:$bad"; exit 1; }
  if [ $((SECONDS - t0)) -ge ${EVERY:-60} ]; then t0=$SECONDS; { bash final_keep.sh $N $KEEP $A $Z | grep -v "^pieces"; echo "$($P progress.py $N $A $Z 1 | head -1) | jobs $open | pieces safe $(ls /root/done/ball/$N/piece_*.tar 2>/dev/null | wc -l)${bad:+ | GAVE UP$bad}"; } & fi; sleep 4; done; wait
bash final_keep.sh $N $KEEP $A $Z; echo "CHECK every picture $(date -u +%T)"; $P frames_ok.py ../shots/$N $A $Z 1; echo "JOIN $(date -u +%T)"; $P join.py ../shots/$N $M $O --first $A --frames $((Z - A)) && bash jumps.sh $O; echo "FINISHED $(date -u +%T)"
