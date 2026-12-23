#!/bin/bash
# _go.sh name script args...   starts it detached, log in out/face/go_<name>.log ;  _go.sh wait name seconds   waits for its end
cd /root/work/wideopen
if [ "$1" = wait ]; then for i in $(seq $3); do grep -q "^END" out/face/go_$2.log 2>/dev/null && break; sleep 1; done; cut -c1-240 out/face/go_$2.log | grep -vE "HIP"; exit; fi
n=$1; shift; (setsid nohup bash -c "bash $* ; echo END \$(date +%H:%M:%S)" > out/face/go_$n.log 2>&1 < /dev/null &); echo started $n
