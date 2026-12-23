#!/bin/bash
# people/face1.sh out.jpg size spp seat@t:width ...   one light job of faces.py, waits up to 90 s for the picture (TINT=1: gum blue, tongue green)
cd /root/work/wideopen; rm -f "$1"; nohup tools/b light people/faces.py -- "$@" > logs/people_face1.log 2>&1 < /dev/null &
for i in $(seq 45); do sleep 2; grep -q "^FACES\|^Traceback\|Blender quit" /root/work/wideopen/logs/people_face1.log && break; done; grep "^FACES\|^Traceback" /root/work/wideopen/logs/people_face1.log | tail -3
