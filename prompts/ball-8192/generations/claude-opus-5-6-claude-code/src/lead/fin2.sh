#!/bin/bash
# fin2.sh [from to] : the final of the corrected film (t8) in blocks of K pictures -> shots/final2. Programs at once: shots/final2/LINE (read before every block). Can be started again: what is there stays. shots/final2/STOP ends it after the running blocks.
RUN=t8; N=final2; A=${1:-856}; Z=${2:-3720}; K=${K:-32}; cd /root/work/ball/lead; D=../shots/$N; mkdir -p $D; declare -A TRY
exec 9> ../shots/$N.lock; flock -n 9 || { echo "already running"; exit 1; }
B=(); for s in 8 4 2 1; do for ((p=0; A+p*K<Z; p+=s)); do [ $s = 8 ] || [ $((p % (2*s))) != 0 ] || continue; B+=($((A+p*K))); done; done; echo "${#B[@]} blocks"
while :; do LINE=$(cat $D/LINE 2>/dev/null || echo 2); FLOOR=$(cat $D/FLOOR 2>/dev/null || echo 80); run=$(pgrep -af "pic.sh $N $RUN "); open=$(echo -n "$run" | grep -c .); left=0; F=$(python3 avail.py); go=0; [ "${F:-0}" -ge $FLOOR ] && [ ! -e $D/STOP ] && go=1
  for a in ${B[@]}; do b=$((a+K < Z ? a+K : Z)); m=0; for ((f=a; f<b; f++)); do printf -v p %05d $f; [ -s $D/$p.png ] || { m=1; break; }; done; [ $m = 0 ] && continue; left=$((left+1))
    case "$run" in *"$N $RUN $a:$b "*) continue;; esac; [ $go = 1 ] && [ $open -lt $LINE ] || continue; t=${TRY[$a]:-0}; [ $t -ge 3 ] && continue; TRY[$a]=$((t+1)); setsid nohup bash pic.sh $N $RUN $a:$b w=2560 s=48 q=film keep=0 still=0 fmt=png > /dev/null 2>&1 9>&- & open=$((open+1)); go=0; done
  [ $left = 0 ] && break; [ -e $D/STOP ] && [ $open = 0 ] && { echo "STOPPED $(date -u +%T)"; exit 0; }
  echo "$(date -u +%T) blocks left $left, jobs $open of $LINE, free $F GB (line $FLOOR), pictures $(ls $D | grep -c png)" > $D/status.txt; sleep 8; done; echo "FINAL DRAWN $(date -u +%T)"
