#!/bin/bash
# final.sh <folder> GO [size] [samples] [thr] [pictures a second]      THE FINAL of the wall, 18.75 to 23.45 s -> raw/<folder>/wall/f#####.exr. ONLY on the lead's word. Runs to its end alone:
#     mkdir -p cache/wall/logs; WALL_HOLD=1 setsid nohup bash src/wall/final.sh final GO >> cache/wall/logs/final.out 2>&1 < /dev/null &
#   1 real rooms, stretch by stretch of film.sh's TABLE, one job at a time    2 waits for the reef (raw/<folder>/reef)    3 reef on its card, cards, light of the rooms (even.py), cards again, both together
# What is there is not drawn again: start it again at any time. A job that crashed starts again, at most 3 times without a new picture, then its stretch is left out and the rest goes on.
# A job that was set aside (tools/aside.py) is NOT started again: it waits until it is back and over. Second start while one runs: ends at once. Everything in cache/wall/logs/<folder>/all.log
[ -n "$1" ] && [ "$2" = GO ] || { sed -n 2,7p "$0"; exit 1; }
cd "${WORLDS:-/root/worlds}" || exit 1
N=$1 Z=${3:-2560x1440} A=${4:-128} THR=${5:-.015} FPS=${6:-60}; EVERY=$((60 / FPS)); NAP=${NAP:-60}; G=cache/wall/logs/$N; mkdir -p "$G"
[ -n "$FRONT" ] && [ "$FRONT" != -f ] && { echo "FRONT is nothing or -f"; exit 1; }      # FRONT=-f only on the lead's word: to the front of the line
exec 9> "$G/lock"; flock -n 9 || { echo "final.sh $N runs already"; exit 1; }
say() { echo "$(date -u +%T) $*" >> "$G/all.log"; }
tell() { say "$*"; printf '\n%s wall (final.sh) -> lead: %s\n' "$(date -u +%H:%M)" "$*" >> src/crowd2/TALK.md; }
export WALL_HOLD=${WALL_HOLD:-0}; case "$WALL_HOLD" in 0|1) ;; *) tell "NOT STARTED, WALL_HOLD=$WALL_HOLD is neither 0 nor 1"; exit 1;; esac      # not set = 0, as in film.py; g4/final_here.py calls it so for the first wall
read -r O0 O1 < <(PYTHONPATH=src python3 -c 'from wall import scene; print(*scene.OVER)' 2>> "$G/all.log"); A0=18.75 A1=23.45      # as scene.py has it for this camera
[ -n "$O1" ] || { tell "NOT STARTED, no OVER in src/wall/scene.py"; exit 1; }
[ -e cache/lead/BLUR_LIVE ] || { tell "NOT STARTED, cache/lead/BLUR_LIVE is missing"; exit 1; }
# numbers of the pictures from second $2 to $3 that folder $1 does not have
missing() { awk -v a="$2" -v b="$3" -v e=$EVERY 'BEGIN { for (n = int(a * 60 + .5); n <= int(b * 60 + .5); n++) if (n % e == 0) printf "f%05d.exr\n", n }' | while read -r f; do [ -s "$1/$f" ] || echo "$f"; done; }
count() { missing "$@" | wc -l; }
aside() { grep -lF -- "$1" cache/lead/aside/*.sh 2>/dev/null | head -1; }
# until <folder> <from> <until> <name> <words by which the job is known> <command ...>: again until all its pictures are there
until_there() { local d=$1 a=$2 b=$3 name=$4 key=$5 left was tries=0 c; shift 5
  left=$(count "$d" "$a" "$b")
  while [ "$left" -gt 0 ]; do
    if [ -n "$(aside "$key")" ] || pgrep -f -- "$key" > /dev/null; then          # set aside by the lead, or back and running
      [ -z "$said" ] && say "$name is set aside or runs already, waiting"; said=1; sleep "$NAP"; left=$(count "$d" "$a" "$b"); continue
    fi
    said=; was=$left; "$@" >> "$G/$name.log" 2>&1 < /dev/null 9>&-; c=$?
    left=$(count "$d" "$a" "$b"); say "$name ended with $c, $left pictures left"
    [ $c = 7 ] && { tell "$name NOT DRAWN, other settings than the pictures in $d have: $(grep -a 'OTHER SETTINGS' "$G/$name.log" | tail -1 | cut -c1-300)"; return 7; }
    [ "$left" = 0 ] && break
    [ -n "$(aside "$key")" ] && continue
    [ "$left" -lt "$was" ] && tries=0 || tries=$((tries + 1))
    [ $tries -ge 3 ] && { tell "$name GIVEN UP after 3 starts without a new picture, $left pictures missing, log $G/$name.log. The rest goes on"; return 1; }
    [ $c = 0 ] || sleep "$NAP"
  done; return 0; }
# once <name> <command ...>: a small job that has to end with 0
once() { local name=$1 k; shift; for k in 1 2 3; do "$@" >> "$G/$name.log" 2>&1 < /dev/null 9>&- && { say "$name done"; return 0; }; say "$name ended with an error ($k)"; sleep "$NAP"; done; return 1; }

say "START $N $Z $A thr=$THR $FPS a second, WALL_HOLD=$WALL_HOLD, rooms to cards $O0 to $O1"
bash src/wall/film.sh parts $A0 "$O1" > "$G/parts"; [ -s "$G/parts" ] || { tell "NOT STARTED, film.sh parts gives nothing"; exit 1; }
awk -v a=$A0 -v b="$O1" 'NR == 1 && $1 > a + .001 { bad = 1 } NR > 1 && $1 > y + .0168 { bad = 1 } { y = $2 } END { exit bad || y < b - .001 }' "$G/parts" || { tell "NOT STARTED, the TABLE in film.sh does not cover $A0 to $O1 s (OVER in scene.py) without a gap: $(tr '\n' ';' < "$G/parts")"; exit 1; }
# the last stretch before the cards has 256 rays at the large size (lead, 12-30 19:45: mole and hare jumped), all others $A. So one folder has two settings: the word mix, as in the sets of g4/list/final.json
LAST=$(awk 'END { print $4 }' "$G/parts")
while read -r x y g last <&3; do
  RAYS=$A; [ "$last" = "$LAST" ] && [ "${Z%x*}" -gt 1300 ] && RAYS=256
  WALL_UNTIL=$last until_there "raw/${N}_real/wall" "$x" "$y" "rooms_$x" "run.py wall $x $y $Z $RAYS fps=$FPS q=move thr=$THR mix from=${N}_real" ./W $FRONT -m "$g" -t 4 src/film/run.py wall "$x" "$y" "$Z" "$RAYS" fps="$FPS" q=move thr="$THR" mix from="${N}_real"
done 3< "$G/parts"
k=0; while [ "$(count "raw/$N/reef" "$O0" 21.75)" -gt 0 ]; do                       # without it the reef on its card stands still
  [ $k = 0 ] && tell "waits for the reef: raw/$N/reef from $O0 to 21.75 s, $(count "raw/$N/reef" "$O0" 21.75) pictures missing"
  k=$((k + 1)); [ $k -gt $((${REEF_HOURS:-14} * 3600 / (NAP > 0 ? NAP : 1))) ] && { tell "REEF NEVER CAME, cards and mix not done. Start final.sh $N GO again when it is there"; exit 1; }; sleep "$NAP"; done
[ "${Z%x*}" -gt 1300 ] && B=48x1 || B=12; F="$Z:$B:$N"          # moments in the open shutter. Large: 48 with one ray each, .46 points apart at the edge. 12 with 2 x 2 stand 1.85 apart at 2560x1440, thin lines fell into a comb (lead, 12-30 18:36)
once reef_cards ./W $FRONT -m 2 -t 1 src/wall/reef_cards.py "$N" || { tell "reef_cards FAILED, stopped here, log $G/reef_cards.log"; exit 1; }
if [ -e src/wall/even.py ]; then rm -f "raw/${N}_far/even.npy"
  once cards_plain ./W $FRONT -m 3 -t 4 -p src/wall/far.py film="$O0:$O1:$FPS:$F:plain" && once even ./W $FRONT -m 2 -t 2 src/wall/even.py "$N" || tell "light of the rooms NOT evened out (log $G/even.log), goes on without"; fi
once cards ./W $FRONT -m 3 -t 4 -p src/wall/far.py film="$O0:$A1:$FPS:$F" || { tell "cards FAILED, stopped here, log $G/cards.log"; exit 1; }
once mix ./W $FRONT -m 2 -t 2 src/wall/mix.py "$N" $A0 $A1 "$FPS"
# far too small: under 60 % of both neighbours, or (several broken in a row) under 30 % of the five before and of the five after. Not against the mean: at the start the wall is a thin frame, and rooms and cards are packed differently
left=$(missing "raw/$N/wall" $A0 $A1); small=$(ls -l raw/"$N"/wall/f*.exr 2>/dev/null | awk '{ s[NR] = $5; f[NR] = $9 } END { for (i = 1; i <= NR; i++) { p = q = a = b = 0; for (k = 1; k <= 5; k++) { if (i > k) { a += s[i - k]; p++ } if (i + k <= NR) { b += s[i + k]; q++ } } a = p ? a / p : b / q; b = q ? b / q : a; l = i > 1 ? s[i - 1] : s[2]; r = i < NR ? s[i + 1] : s[NR - 1]; if (s[i] < .6 * l && s[i] < .6 * r || s[i] < .3 * (a < b ? a : b)) print f[i] } }')
[ -z "$left$small" ] && { tell "WALL FINAL COMPLETE, raw/$N/wall, $(ls raw/"$N"/wall/f*.exr | wc -l) pictures"; exit 0; }
tell "WALL FINAL NOT COMPLETE, missing: $(echo $left | cut -c1-300) far too small: $(echo $small | cut -c1-200)"; exit 1
