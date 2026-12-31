#!/bin/bash
# run60.sh: works through ../cache/plan60.txt (one job per line: NAME command ...; # = skip) in turns on the shared card: no new job after 7 minutes of a turn, then the card is free for 5 seconds. Finished jobs have ../cache/ok60_NAME; a job that fails is tried twice, then stops the queue.
cd /root/collie/work; L=../cache/plan60.log; PL=../cache/plan60.txt; touch $PL; say() { echo "$(date +%H:%M:%S) $*" >> $L; }
next() { while read -r n c; do [ -z "$n" ] && continue; [ "${n:0:1}" = "#" ] && continue; [ -f ../cache/ok60_$n ] || { echo "$n $c"; return; }; done < $PL; }
while [ ! -f ../cache/plan60.stop ]; do
  l=$(next); [ -z "$l" ] && { sleep 2; continue; }
  say "waiting for the card"; exec 9>/root/shared/card.lock; flock 9; t0=$(date +%s); say "my turn"
  while l=$(next); [ -n "$l" ] && [ ! -f ../cache/plan60.stop ]; do
    [ $(( $(date +%s) - t0 )) -gt 420 ] && break; n=${l%% *}; c=${l#* }; say "start $n"; a=$(date +%s)
    if bash -c "$c" > ../cache/job60_$n.log 2>&1 || { sleep 5; bash -c "$c" >> ../cache/job60_$n.log 2>&1; }; then touch ../cache/ok60_$n; say "ok $n $(( $(date +%s) - a )) s"; else say "FAILED $n"; flock -u 9; exit 1; fi; done
  flock -u 9; exec 9>&-; say "card free"; sleep 5
done
