#!/bin/bash
# chain.sh "<script args>" "<script args>" ...   runs them one after another (one Blender at a time), logs per step
# a leading @ means: on a card through the queue
cd /root/work/alice
exec 9>cache/earth/.lock
flock 9
for s in "$@"; do
  b="env T=6 nice -n 10 bin/bl"; s="${s#@}"; [ "${s:0:7}" = "shot.py" ] && b=bin/blg      # every render goes to a card, builds get 6 threads
  n=$(echo "$s" | tr ' /' '__')
  t=$(date +%s)
  $b src/earth/$s > logs/earth_$n.log 2>&1 9>&-
  echo "$(date +%H:%M:%S) $s exit $? $(( $(date +%s) - t ))s $(grep -aE 'Error|error:|line [0-9]+' logs/earth_$n.log | tail -3 | tr '\n' ' ')" >> logs/earth_chain.log
done
