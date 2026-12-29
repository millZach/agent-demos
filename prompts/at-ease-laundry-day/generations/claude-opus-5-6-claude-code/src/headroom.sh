#!/bin/bash
# headroom.sh want [most]: how many programs fit now (0 to most): tmp/EACH GiB each (or our own highest peak, if that is more); 5 GiB of the machine's limit stay free. The other film's worker counts by what it really holds.
# headroom.sh watch <file>: every 2 s the least free memory (GiB) and card memory (GiB) so far, until <file>.stop exists; also asks for the end of the turn (tmp/BACK2) when it gets tight
A=/work/atease; M=/sys/fs/cgroup; fixed() { awk -v m=$(cat $M/memory.max) '/^(anon|shmem|kernel|unevictable) /{s+=$2} END{printf "%.2f", (m-s)/2^30}' $M/memory.stat; }
peak() { # the most memory one of our programs has ever held (GiB), kept in tmp/HWM
  h=$(for p in $(ps -eo pid,args | awk '$2 ~ /\/atease\/bl\/blender$/ {print $1}'); do awk '/^Rss(Anon|Shmem)/{s+=$2} END{printf "%.2f\n", s/2^20 + .4}' /proc/$p/status 2>/dev/null; done; cat $A/tmp/HWM 2>/dev/null); h=$(echo "$h" | sort -g | tail -1); [ -n "$h" ] && echo $h > $A/tmp/HWM; }      # own memory only (libraries and files read can be given back) + .4 for the driver
if [ "$1" = want ]; then f=$(fixed); m=${2:-2}; e=$(cat $A/tmp/EACH $A/tmp/HWM 2>/dev/null | sort -g | tail -1)      # want [most]: 0 to <most> programs, so that LEAST (5) GiB stay free beside everything that is there now
  # the other film: while any of its programs is there, its worker counts with OTHER (15.5) GiB, also when it is just loading and still small
  o=$(for p in $(ps -eo pid,args | awk '$2 ~ /blender|python/ && /\/root\/alien\/|rel4\// {print $1}'); do awk '/^Rss(Anon|Shmem)/{s+=$2} END{printf "%.2f\n", s/2^20}' /proc/$p/status 2>/dev/null; done | awk -v O=${OTHER:-15.5} '{s+=$1; n++} END{printf "%.2f", (n && s<O) ? O-s : 0}'); g=$f; f=$(awk -v f=$f -v o=$o 'BEGIN{printf "%.2f", f-o}')
  n=$(awk -v e=$e -v f=$f -v m=$m -v L=${LEAST:-5} 'BEGIN{n=int((f-L)/e); if(n<0)n=0; print (n>m ? m : n)}'); echo $n; echo "$(date +%T) want: free without ours $g GiB, kept for the other film's worker $o, counted per program $e, so $n of at most $m" >> $A/tmp/headroom.log; exit; fi
shed() { # <folder> <first> <last>: ends the third program now, by its own number, and throws away a picture it may have left half written
  set -- $1; for p in $(ps -eo pid,args | awk -v k="whole.py -- $1 $2 $3 " 'index($0, k) && /\/atease\/bl\/blender/ {print $1}'); do kill $p; echo "$(date +%T) ended the last program $p ($2 to $3)" >> $A/tmp/headroom.log; done; sleep 1
  python3 -c "
import sys, os
from PIL import Image
for g in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
    f = f'{sys.argv[1]}/{g:05d}.png'
    if os.path.exists(f):
        try: Image.open(f).load()
        except Exception: os.remove(f); print('half a picture removed', g)" $1 $2 $3 >> $A/tmp/headroom.log; }
lo=99; gl=99; while [ ! -e $2.stop ]; do peak; f=$(fixed); g=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | awk '{printf "%.1f",$1/1024}'); lo=$(awk -v a=$lo -v b=$f 'BEGIN{print a<b?a:b}'); gl=$(awk -v a=$gl -v b=$g 'BEGIN{print a<b?a:b}'); echo "least free: $lo GiB memory, $gl GiB card" > $2
  awk -v a=$f -v b=$g -v L=${LEAST:-5} 'BEGIN{exit !(a<L||b<3)}' && { [ -e $2.said ] || echo "$(date +%T) TIGHT: $f GiB memory, $g GiB card free" >> $A/tmp/headroom.log; touch $2.said; [ -s $2.third ] && shed "$(cat $2.third)" && rm -f $2.third; }; sleep 2; done; rm -f $2.stop $2.third $2.said
