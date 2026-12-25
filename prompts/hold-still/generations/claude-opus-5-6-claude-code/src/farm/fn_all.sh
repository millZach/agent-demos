#!/bin/bash
# fn_all.sh <lanes>   (farm, in lead/) THE FINAL, 2560x1440, 60 a second. ONLY AFTER ZACH'S OWN YES. Even pictures first (out/fn/EVEN when all are finished), then the odd ones. May be started again after a stop: draws only what is missing.
cd /root/work/holdstill/lead || exit 1; . ./fn.env; n=${1:-3}; mkdir -p out/fn out/fnf; rm -f out/fn/STOP out/fn/DONE; [ -d src_f ] || { echo "no src_f"; exit 1; }; [ "$(ls ../share/hero_f/*.npz | wc -l)" -ge 330 ] || { echo "flames of the final are missing"; exit 1; }
pgrep -f "fn_fin.py procs" > /dev/null || (WHO=holdstill setsid nohup room $(( ${W:-14} + 4 > 40 ? 40 : ${W:-14} + 4 )) nice -n 5 ../py/bin/python -u fn_fin.py procs=${W:-14} >> logs/fn_fin.log 2>&1 < /dev/null &)
pgrep -f "bash fn_guard.sh" > /dev/null || (setsid nohup bash fn_guard.sh ${M:-5} $ADD >> logs/fn_guard.log 2>&1 < /dev/null &)
for odd in 0 1; do
  [ $odd = 0 ] && echo 2 > out/fn/HOP || rm -f out/fn/HOP
  for try in 1 2 3 4; do
    ../py/bin/python fn_list.py $odd ${MOST:-90} > logs/fn_list_$odd$try.log; head -1 logs/fn_list_$odd$try.log; [ -s fn.txt ] || break
    for k in $(seq 1 $n); do WHO=holdstill gpu nice -n 5 bash fn_lane.sh $k >> logs/fn_$k.log 2>&1 < /dev/null & sleep ${GAP:-45}; done; wait; while pgrep -f "bash fn_lane.sh" > /dev/null; do sleep 5; done; [ -e out/fn/STOP ] && { echo "stopped $(date +%T)"; exit 0; }
  done
  if [ -n "$GO" ]; then echo "stretches $GO, $( [ $odd = 0 ] && echo even || echo odd ) pictures drawn $(date +%T)"; elif [ $odd = 0 ]; then (while [ "$(ls out/fnf | grep -c '^[0-9]*[02468]\.jpg$')" -lt $((N / 2)) ]; do sleep 10; done; echo "EVEN finished $(date +%T)"; touch out/fn/EVEN) & else while [ "$(ls out/fnf | grep -c '^[0-9]*\.jpg$')" -lt $N ]; do sleep 10; done; echo "$( [ $odd = 0 ] && echo EVEN || echo ALL ) finished $(date +%T)"; touch out/fn/$( [ $odd = 0 ] && echo EVEN || echo ALL); fi
done; [ -n "$GO" ] && echo "waiting for the other stretches" || touch out/fn/DONE
