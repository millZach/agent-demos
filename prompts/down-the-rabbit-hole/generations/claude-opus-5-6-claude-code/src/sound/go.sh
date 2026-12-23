#!/bin/bash
# go.sh [parts...]  buses, mix, measurements, close-ups, detached; follow with: go.sh wait
L=/root/work/alice/logs/sound_go.log
if [ "$1" = wait ]; then for i in $(seq 48); do grep -q ALLDONE $L && break; sleep 1; done; grep -av "^watch\|^step\|^chime\|^lamp\|^jar\|^boot\|^drop \|^cup\|same as\|^length\|^possible clicks \[\]\|ALLDONE" $L; grep -q ALLDONE $L || echo "[still running]"; exit; fi
if pgrep -f 'src/sound/(mix|check|clocks|foley|air|music|zoom|compare)\.py|^/root.*(mix|check|zoom|compare)\.py' > /dev/null; then echo 'busy: a run is still going'; exit 1; fi
export Z X; rm -f $L; setsid nohup bash -c 'cd /root/work/alice/src/sound; V=../../cache/sound/venv/bin/python; [ "$1" != mix ] && bash render.sh "$@" | grep -i "fail\|error\|Trace"; bash mixdown.sh; [ -n "$Z" ] && $V zoom.py zoom $Z; [ -n "$X" ] && $V $X; echo ALLDONE' go "$@" > $L 2>&1 < /dev/null &
