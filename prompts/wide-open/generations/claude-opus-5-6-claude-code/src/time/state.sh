#!/bin/bash
# bash time/state.sh <film frame> ...      every frame alone (3 at a time) and all in one run, compared; no card, about a minute
cd /root/work/wideopen; rm -rf /tmp/time_state; mkdir -p /tmp/time_state; r(){ n=$1; shift; nice -n 10 timeout 200 blender -b --factory-startup -t 4 --python-exit-code 3 -P time/state.py -- $n "$@" > /tmp/time_state/$n.log 2>&1 || { echo "$n FAILED"; grep -E -A6 'Traceback|rror' /tmp/time_state/$n.log | head -12; }; }
r all "$@" & N=(); for f in "$@"; do while [ $(jobs -rp | wc -l) -ge 4 ]; do sleep .3; done; r a$f $f & N+=(a$f); done; wait; py/bin/python time/state.py compare "${N[@]}" all
