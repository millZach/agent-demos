#!/bin/bash
# alone.sh (farm, in lead/): finishes the film without anybody watching. Keeps drawing and finishing alive, then searches for flashes, joins with score C, checks, and moves the film to /root/done/holdstill. Log: logs/alone.log
cd /root/work/holdstill/lead || exit 1; . ./fn.env; N=2892; D=/root/done/holdstill; F=Hold_Still_1440p60.mp4; say() { echo "$(date +%T) $*"; }; have() { ls out/fnf | grep -c '^[0-9]*\.jpg$'; }; lanes() { pgrep -fc "^bash fn_lane.sh"; }
[ "$(md5sum < ../sound_final/mix_C.wav | cut -d' ' -f1)" = bff624dcc19b1fa2a6ed1211465494de ] || { say "score C is not the right file"; exit 1; }
idle=0; say "watching, finished $(have)"
wait_all() {
  while [ "$(have)" -lt $N ]; do
    sleep 20; [ -n "$DEADLINE" ] && [ "$(date -u +%Y%m%d%H%M)" -ge "$DEADLINE" ] && return 1      # DEADLINE=yyyymmddHHMM in UTC, only if the machine has an end
    if [ "$(lanes)" -lt 1 ] && ! pgrep -f "^bash make_room.sh" > /dev/null; then idle=$((idle + 1)); else idle=0; fi
    if [ $idle -ge 12 ]; then
      if [ -s fn.txt ]; then say "no drawing program although the list is not empty: starting four"; for k in 1 2 3 4; do rm -f out/fn/STOP_$k; (WHO=holdstill setsid nohup gpu nice -n 5 bash fn_lane.sh $k >> logs/fn_$k.log 2>&1 < /dev/null &); sleep 40; done
      elif ! pgrep -f "fn_all.sh" > /dev/null && [ "$(ls out/fn/*.exr 2>/dev/null | wc -l)" -eq 0 ]; then say "pictures missing, fn_all.sh again, finished $(have)"; rm -f out/fn/DONE; (setsid nohup bash fn_all.sh ${LANES:-3} >> logs/fn_all.log 2>&1 < /dev/null &); sleep 60; fi; idle=0
    fi
    if ! pgrep -f "fn_fin.py procs" > /dev/null; then rm -f out/fn/DONE; say "finishing program was gone, starting it"; (WHO=holdstill setsid nohup room 40 nice -n 5 ../py/bin/python -u fn_fin.py procs=$(cat fn_most) >> logs/fn_fin.log 2>&1 < /dev/null &); sleep 30; fi
  done; }
for try in 1 2 3; do
  wait_all || break; say "all $N pictures finished"; sleep 10; ../py/bin/python - > logs/alone_bad.txt <<'P'
import cv2
from multiprocessing.pool import ThreadPool as T
def f(n):
    q = cv2.imread(f"out/fnf/{n:06d}.jpg"); return n if q is None or q.shape[:2] != (1440, 2560) or q.std() < 2 or (q[-40:] == 128).mean() > .9 else None
print(*[n for n in T(12).map(f, range(2892)) if n is not None])
P
  B=$(cat logs/alone_bad.txt); [ -z "$B" ] && break; say "damaged pictures, drawing them again: $B"; for n in $B; do p=$(printf %06d $n); rm -f out/fnf/$p.jpg out/fn/$p.json out/fn/$p.exr; done
done
mkdir -p out/final $D
if [ "$(have)" -ge $N ]; then
  touch out/fn/DONE; nice ../py/bin/python flash.py 1 > out/final/flashes.txt 2>&1; nice ../py/bin/python flash.py 2 >> out/final/flashes.txt 2>&1; say "flash search written"; bash join_final.sh > logs/join_final.log 2>&1; tail -3 logs/join_final.log
else
  say "NOT all pictures in time ($(have)): film of 30 a second from the even ones"; F=Hold_Still_1440p30.mp4; mkdir -p out/even; m=0; for i in $(seq 0 1445); do p=out/fnf/$(printf %06d $((i * 2))).jpg; [ -s $p ] && ln -sf $PWD/$p out/even/$(printf %06d $i).jpg || m=$((m + 1)); done; [ $m = 0 ] || { say "$m even pictures missing too, no film"; exit 1; }
  ffmpeg -y -v error -framerate 30 -i out/even/%06d.jpg -i ../sound_final/mix_C.wav -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 16 -threads 16 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 320k -movflags +faststart out/final/$F
fi
n=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 out/final/$F | tr -d ,); a=$(ffprobe -v error -select_streams a -show_entries stream=codec_name,duration -of csv=p=0 out/final/$F); e=$(ffmpeg -v error -i out/final/$F -f null - 2>&1 | head -3); say "pictures $n, sound $a, faults: ${e:-none}"
{ [ "$n" = 2892 ] || [ "$n" = 1446 ]; } && [ -n "$a" ] && [ -z "$e" ] || { say "check FAILED, film stays in out/final"; exit 1; }
md5sum out/final/$F | sed "s# .*#  $F#" > out/final/$F.md5; cp out/final/$F /root/work/holdstill/.film.tmp && mv /root/work/holdstill/.film.tmp $D/$F && cp out/final/$F.md5 $D/; say "FILM DONE $D/$F $(cut -d' ' -f1 out/final/$F.md5) $(stat -c %s $D/$F) bytes"
