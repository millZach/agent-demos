#!/bin/bash
# card.sh <command>: like `WHO=insideyou gpu <command>`, but at most TWO Inside You card runs at a time,
# the second only while 40 GB of the machine's memory are free. First come, first served: one run waits at the door (gate), the others queue behind it. TOOL="timeout 120 gpu-browser" for browser tests
D=/root/work/insideyou/tmp; export WHO=insideyou
exec 8> $D/gate.lock; flock 8
while :; do for i in 1 2; do
  if [ $i = 2 ]; then f=$(gpu --status 2>/dev/null | grep -o "free memory [0-9]*" | grep -o "[0-9]*$"); [ "${f:-0}" -ge 40 ] || continue; fi
  exec 9> $D/card$i.lock; flock -n 9 && { exec 8>&-; ${TOOL:-gpu} "$@"; exit $?; }; done; sleep 2; done
