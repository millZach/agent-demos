#!/bin/bash
# lists my own render jobs on the farm; "stop" ends the waiting tests of _tests.sh (only processes that run face/strip.py or _tests.sh)
for p in $(ps -eo pid=,args= | grep -E "_test[s]\.sh|face/stri[p]\.py|face/slee[v]e\.py" | awk '{print $1}'); do [ -r /proc/$p/cmdline ] || continue; a=$(tr '\0' ' ' < /proc/$p/cmdline); case "$a" in *sleeve.py*) echo "leave $p $a";; *) echo "$p $a" | cut -c1-140; [ "$1" = stop ] && kill $p;; esac; done
