#!/bin/bash
# bake.sh HH:MM [options of bake.py]: all cards older than that time of today, one start of Blender per seven rooms
cd /root/worlds
since=$1; shift
for k in $(seq 16); do
  ./W -m 3 -t 3 src/wall/bake.py "$@" since=$since | tee /root/worlds/cache/wall/bake_$$.log | grep --line-buffered -a 'ROOM\|Error\|CARD\|GROUP\|LEFT\|W '
  grep -aq 'LEFT 0' /root/worlds/cache/wall/bake_$$.log && break
done
rm -f /root/worlds/cache/wall/bake_$$.log
