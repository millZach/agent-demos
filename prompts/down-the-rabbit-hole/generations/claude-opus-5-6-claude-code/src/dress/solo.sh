#!/bin/bash
# solo.sh <command...>  pause my own long simulation, run one other Blender job, let the simulation go on
cd /root/work/alice
p=$(pgrep -x blender -a | grep "src/dress/sim.py" | awk '{print $1}' | tr '\n' ' ')
[ -n "$p" ] && kill -STOP $p
trap '[ -n "$p" ] && kill -CONT $p' EXIT
"$@"
