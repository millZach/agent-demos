#!/bin/bash
# share.sh <total> <dir that takes the rest> <other dirs...> : keeps the number of render jobs of several drive.py runs at <total>. The others keep their own JOBS number,
# the first one gets what is left. A driver that has ended counts as none. Ends when the first one's driver has ended
cd /root/work/alice/out/film; total=$1; me=$2; shift 2
run() { local s=$(cat $1/STATUS.txt 2>/dev/null); echo "$s" | grep -q "running" || { echo 0; return; }; echo "$s" | grep -o 'running [0-9]*' | grep -o '[0-9]*'; }
alive() { local p=$(cat ../../logs/$1.pid 2>/dev/null); [ -n "$p" ] && kill -0 $p 2>/dev/null; }
declare -A LOG=([v2]=v2a [v2b]=v2b [v2c]=v2c)
sleep 2
while alive ${LOG[$me]}; do
  n=0; for d in "$@"; do alive ${LOG[$d]} && n=$((n + $(run $d))); done
  j=$((total - n)); [ $j -lt 1 ] && j=1; [ "$(cat $me/JOBS)" = "$j" ] || { echo $j > $me/JOBS; echo "$(date -u +%H:%M:%S) $me $j, others $n"; }
  sleep 8
done; echo "$me has ended"
