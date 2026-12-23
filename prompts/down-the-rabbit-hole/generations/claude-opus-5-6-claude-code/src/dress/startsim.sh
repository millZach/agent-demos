#!/bin/bash
# startsim.sh <name> <sim args...>   stops my earlier simulation (only mine) and starts a new one
cd /root/work/alice; n=$1; shift
for p in $(pgrep -x blender -a | grep "src/dress/sim.py" | awk '{print $1}'); do kill $p; kill -CONT $p; done
T=${T:-4} setsid nohup bin/bl src/dress/sim.py cache/dress/sim_$n.npy "$@" > logs/dress_$n.log 2>&1 < /dev/null &
