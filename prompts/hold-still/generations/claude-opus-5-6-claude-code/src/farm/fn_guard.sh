#!/bin/bash
# fn_guard.sh [most=5]   (farm, in lead/) manager's rule of 24 December: three programs, a 4th and 5th only with more than 45 GB free and all others at full size (3 pictures each); below 25 GB free the newest program ends after its picture. Runs until out/fn/DONE
cd /root/work/holdstill/lead || exit 1; most=${1:-5}; add=${2:-yes}; last=0      # add=no: only watches the memory, never adds a program (they already stand in the line of the cards)
free_() { gpu --status | grep -oE 'free memory [0-9]+' | grep -oE '[0-9]+$'; }
pid_() { for p in $(pgrep -x blender.real); do tr '\0' '\n' < /proc/$p/environ 2>/dev/null | grep -qx "HS_LANE=$1" && echo $p; done; }
while [ ! -e out/fn/DONE ] && [ ! -e out/fn/STOP ]; do
  F=$(free_); run=""; ripe=1; for k in $(seq 1 $most); do p=$(pid_ $k); [ -n "$p" ] && { run="$run $k"; [ "$(tac logs/fn_$k.log | sed '/^---/q' | grep -c '^PIC')" -ge 3 ] || ripe=0; }; done; n=$(echo $run | wc -w)
  if [ "${F:-99}" -lt 25 ] && [ "$n" -gt 1 ]; then
    k=$(for q in $run; do echo "$(ps -o etimes= -p $(pid_ $q | head -1)) $q"; done | sort -n | head -1 | awk '{print $2}'); c=$(grep -c '^PIC' logs/fn_$k.log); touch out/fn/STOP_$k; for i in $(seq 90); do [ "$(grep -c '^PIC' logs/fn_$k.log)" -gt "$c" ] && break; sleep 1; done; p=$(pid_ $k | head -1); [ -n "$p" ] && kill $p; echo "$(date +%T) free $F GB: lane $k ended ($p)"; last=$SECONDS; sleep 60
  elif [ $add = yes ] && [ "${F:-0}" -gt 45 ] && [ "$ripe" = 1 ] && [ "$n" -ge 3 ] && [ "$n" -lt "$most" ] && [ -s fn.txt ] && [ $((SECONDS - last)) -gt 150 ]; then
    for k in $(seq 1 $most); do echo "$run " | grep -q " $k " || break; done; (WHO=holdstill setsid nohup gpu nice -n 5 bash fn_lane.sh $k >> logs/fn_$k.log 2>&1 < /dev/null &); echo "$(date +%T) free $F GB: lane $k added"; last=$SECONDS
  fi
  sleep 8
done
