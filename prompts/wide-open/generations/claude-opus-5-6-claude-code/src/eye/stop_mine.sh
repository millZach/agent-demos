#!/bin/bash
# stop_mine.sh <name>: ends my own waiting or running job that writes to look/eye/<name> (never anybody else's)
for p in $(ps -eo pid,args | grep "look/eye/$1 *\|look/eye/$1;" | grep -v -E "grep|stop_mine" | awk '{print $1}'); do kill "$p" 2>/dev/null && echo "ended $p"; done; sleep 1; echo "left: $(ps -eo args | grep "look/eye/$1" | grep -v -E 'grep|stop_mine' | wc -l)"
