#!/bin/bash
# batch.sh <list> <folder> <w> <h> <spp> <hold s> keys...     list: one piece per line "first last step" (film pictures), each inside one part of the clock
# Two programs load their piece, then this script takes the shared card lock and lets them draw; while the lock is held EXTRA more programs join if the machine
# really has the memory. After <hold> seconds all end, the lock is free for the other film, and the next ones load. Finished pictures are skipped: start again any time.
# TWO="n first last split": no list, src/two.py picks the next two pieces before every turn (nobody runs out of work).
# BUNDLE=all (or front = only pieces before 2549): bin/bundle.so sends the small copies for moving things to the card as one.  DEBUGLOG=1: Blender's own time log.
# Stop after the round: touch tmp/STOP.   LOCKOPT=-s: shared lock, the other film may draw at the same time (agreed 2026-12-28 12:00: we 2 programs, 16 GB card, 27 GB memory at most).
cd ${ATEASE:-/work/atease}; A=/work/atease; export PATH=$A/bin:$PATH; L=$1; O=$2; w=$3; h=$4; s=$5; H=$6; shift 6; mkdir -p $O $A/tmp/b; R=$A/tmp/b/$$; N=$(basename $O)
left() { while read a b c; do for ((g=a; g<=b; g+=c)); do [ -s $O/$(printf %05d $g).png ] || { echo "$a $b $c"; break; }; done; done < $L; }
draw() { q=$1; hold=$2; shift 2; e=(); [ "$BUNDLE" = all ] || { [ "$BUNDLE" = front ] && [ ${q%% *} -lt 2549 ]; } && e=(env LD_PRELOAD=$A/bin/bundle.so BUNDLE_SAY=1); g=(); [ -n "$DEBUGLOG" ] && g=(--log cycles --log-level debug); "${e[@]}" blender "${g[@]}" -b -t ${T:-18} -P src/whole.py -- $O $q $w $h $s skipdone=1 keep=1 hold=$hold "$@" >> $A/tmp/b/${N}_${q%% *}.log 2>&1; }; export -f draw; export O w h s A N T BUNDLE DEBUGLOG
n=0; while [ ! -e $A/tmp/STOP ]; do
  K0=$(cat $A/tmp/PAR 2>/dev/null || echo 2); K=$K0; export K                   # programs in one turn: tmp/PAR, else two (three only with the machine manager's yes)
  if [ -n "$TWO" ]; then mapfile -t Q < <(python3 $A/src/two.py $O $TWO $K); else mapfile -t Q < <(left); fi; [ ${#Q[@]} = 0 ] && { echo "ALL THERE $(date +%T)"; break; }
  n=$((n+1)); [ $n -gt ${MAX:-999} ] && { echo "too many rounds"; break; }
  exec 8>>$A/tmp/slot.lock; flock 8                                    # one round of ours at a time, from loading until both programs have ended (tests too)
  [ -e $A/tmp/STOP ] && break
  export GO=$R.$n; pid=(); t=$SECONDS; touch $GO.t
  # as many programs as really fit beside the other film; the last one ends first when it gets tight
  while :; do K=$(bash $A/src/headroom.sh want $K0); [ $K -ge 1 ] && break; sleep 20; done; [ $K -gt ${#Q[@]} ] && K=${#Q[@]}; export K; [ $K -ge 2 ] && echo "$O ${Q[$((K-1))]}" > $GO.mem.third; bash $A/src/headroom.sh watch $GO.mem 8>&- & wm=$!
  for q in "${Q[@]:0:$K}"; do room ${GB:-9} bash -c 'draw "$@"' x "$q" $H "$@" & pid+=($!); done
  while [ $(ls $GO.ready.* 2>/dev/null | wc -l) -lt ${#pid[@]} ]; do a=0; for p in ${pid[@]}; do kill -0 $p 2>/dev/null && a=$((a+1)); done; [ $a -lt ${#pid[@]} ] && break; sleep .3; done
  l=$((SECONDS-t))
  ( flock ${LOCKOPT:-} 9; touch $GO.go; u=$SECONDS; more=(); for q in "${Q[@]:$K:${EXTRA:-0}}"; do TOTAL=44 room ${GB:-9} bash -c 'draw "$@"' x "$q" $((H-25)) "$@" 9>&- & more+=($!); sleep 4; done
    for p in ${pid[@]} ${more[@]}; do while kill -0 $p 2>/dev/null; do sleep .2; done; done; echo $((SECONDS-u)) > $GO.held ) 9>>/work/card.lock
  for p in ${pid[@]}; do wait $p; done; touch $GO.mem.stop; wait $wm; k=$(find $O -name "*.png" -newer $GO.t | wc -l); echo "$(date +%T) round $n: $k pictures in $(cat $GO.held) s of card, whole round $((SECONDS-t)) s (loading $l), $K programs, $(cat $GO.mem), there $(ls $O | grep -c png)"; rm -f $GO.*
  exec 8>&-; sleep .5
  [ -n "$TWO" ] && for q in "${Q[@]:0:$K}"; do [ -s $O/$(printf %05d ${q%% *}).png ] || { echo ${q%% *} >> $O.bad; echo "    piece $q did not start: left out for now, see tmp/b/${N}_${q%% *}.log"; }; done
  if [ $k = 0 ]; then bad=$((bad+1)); [ $bad -ge 6 ] && { echo "nothing drawn six times"; break; }; else bad=0; fi
done
