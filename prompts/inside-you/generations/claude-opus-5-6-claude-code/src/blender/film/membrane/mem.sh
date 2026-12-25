#!/bin/bash
# mem.sh <seconds>: most card memory that a run of this scene takes
m=0; for i in $(seq $(($1/2))); do for p in $(pgrep -f "stage.p[y] -- membrane"); do v=$(nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits | grep "^$p," | cut -d, -f2 | sort -n | tail -1); [ -n "$v" ] && [ $v -gt $m ] && m=$v; r=$(awk "/VmHWM/{print \$2}" /proc/$p/status 2>/dev/null); done; sleep 2; done; echo "card MiB $m main memory KB $r"
