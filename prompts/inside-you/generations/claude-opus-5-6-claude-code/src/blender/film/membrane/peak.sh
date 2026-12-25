#!/bin/bash
# peak.sh <from s> <to s> <step> <w> <h> <samples> <folder>: like shot.sh, and says how much card and main memory the run took at most
cd /root/work/insideyou/film; bash membrane/shot.sh "$@" & J=$!; m=0; r=0
while kill -0 $J 2>/dev/null; do
  for p in $(pgrep -f "stage.p[y] -- membrane"); do
    case "$(cat /proc/$p/comm 2>/dev/null)" in blender*) ;; *) continue;; esac
    v=$(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits | awk -F, -v p=$p '$1==p{print $2+0}' | sort -n | tail -1); [ -n "$v" ] && [ "$v" -gt $m ] && m=$v
    k=$(awk '/VmHWM/{print $2}' /proc/$p/status 2>/dev/null); [ -n "$k" ] && [ $k -gt $r ] && r=$k
  done; sleep .4; done
echo "card MiB $m, main memory MiB $((r/1024))"
