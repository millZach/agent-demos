#!/bin/bash
# Cut at 20.0667, not at 20.1: with that one picture 24 more places and 12 more rooms come in
# the wall as film, 18.2 to 24.0 s, 960x540, 30 pictures a second -> out/wall/move1.mp4
#   film.sh real 18.2 19.0   one stretch of real rooms (Blender) -> raw/move1real/wall/f#####.jpg. The stretches are independent, two or three may run side by side
#   film.sh far              21.2 to 24.0 s from the cards, goes over from the real rooms between 21.2 and 21.45 s -> raw/move1/wall/f#####.jpg
#   film.sh cut              all pictures together -> out/wall/move1.mp4
#   film.sh side             nine rooms before a still camera, 19.0 to 22.8 s -> out/wall/move1_side.mp4
#   film.sh all              everything in a row
#   film.sh gb 20.3          what a job with this second has to ask for;  film.sh parts 20.0 21.0   the stretches it is drawn in
#   film.sh pairs [21.3 ..]  the wall as built and with the lighter rooms, for looking (pair.py), one job after the other
#   WALL_HOLD=1 SPP=192 film.sh rough3   the same for the second version, with more samples
#   film.sh rough|dry [19.62]  what orders/rough.md wants (from this second on, when the beginning is drawn already): 18.75 to 23.45 s as linear EXR -> raw/rough/wall/f#####.exr. Again after a break: what is there is not drawn again
cd /root/worlds
L=cache/wall/logs
# THE TABLE, the only place for it: last second of a stretch (it begins one picture after the one before), GB of the real rooms as built, GB with the lighter rooms (light.py; ? = not measured yet, then the first number is taken).
# The gate ends a job above 1.15 x GB + .5. Measured with q=move, 1280x720: 18.75-19.6 4.8; 19.63-20.07 8.8; 20.1-20.8 16.0 (12.0 own + 3 to 6 in the large pages of the machine); 20.83-21.1 15.3; 21.13-21.45 17.0. The same rooms took 10.1 at 960x540 before 03:00 (20.53-20.8); why more now is not known yet. From 21.45 s on only cards (0.9)
TABLE="
18.7333 4  ?
19.6    5  ?
20.0667 9  ?
20.8    16 ?
21.1    16 ?
21.45   18 ?"
A=21.2 B=21.45                                          # from real rooms to cards, as OVER in scene.py
# WALL_HOLD=1, the second version (hold.patch, 15:20 lead): the camera slows down at 19.25 to 20.45 s and catches up. Same limits at the same number of places: 25, 49, 143, 441
[ "${WALL_HOLD:-0}" = 1 ] && A=21.5 B=21.7 TABLE="
18.7333 4  ?
19.6667 5  ?
20.6833 9  ?
21.3667 16 ?
21.7    18 ?"
light() { [ "${WALL_FINE:-0}" != 0 ]; }
# parts <from> <until>: "from until GB last-second-of-the-row" for every stretch of the table that is touched
parts() { echo "$TABLE" | awk -v a=$1 -v b=$2 -v l=$(light && echo 1 || echo 0) 'BEGIN { p = 18.1833 } NF == 3 { f = p + 1 / 60; if (f < b + .001 && $1 > a - .001) printf "%.4f %.4f %s %s\n", (f > a ? f : a), ($1 < b ? $1 : b), (l && $3 != "?" ? $3 : $2), $1; p = $1 }'; }
gb_for() { parts $1 $1 | awk '{ print $3 }' | grep . || echo 3; }
# job <log> <words of ./W>: straight into the log, so that a job that is set aside comes back with the same log. Not 0 = stopped or set aside: then the row ends too, nothing starts behind it
job() { local g=$L/$1.log; shift; ./W "$@" >> $g 2>&1 < /dev/null; local r=$?; echo "$(tail -n 400 $g | grep -a 'PICTURE\|DREW\|MORE\|OTHER\|LIGHT\|PAIR\|rror\|W: \|W done' | tail -n 12)"; return $r; }
# real <from> <until> <size> <samples> <folder> <words>: the real rooms in stretches of the table
real() { local a=$1 b=$2 p; shift 2
         parts $a $b > $L/parts.$BASHPID; while read -r x y g _ <&3; do WALL_UNTIL=$y job film_$x -m $g -t 4 src/film/run.py wall $x $y "$@" || { echo "ROW ENDED at $x-$y"; rm $L/parts.$BASHPID; exit 1; }; done 3< $L/parts.$BASHPID; rm $L/parts.$BASHPID; }
case $1 in
  real) real $2 $3 960x540 64 fps=30 q=draft from=move1real jpg;;
  gb) gb_for $2;;
  parts) parts $2 $3;;
  pairs) shift; for t in ${@:-19.87 20.3 20.67 20.97 21.3}; do u=$(parts $t $t | awk '{ print $4 }')
           for k in "light auto" "heavy 0"; do set -- $k; [ -s out/wall/pair/$1_$(printf %.2f $t)_big.jpg ] && continue
             WALL_UNTIL=$u WALL_FINE=$2 job pair_$1_$t -m $(WALL_FINE=$2 gb_for $t) -t 4 src/wall/pair.py wall $t $1 || { echo "ROW ENDED at $1 $t"; exit 1; }; done; done;;
  far) ./W -m 3 -t 4 -p src/wall/far.py film=21.2:24.0:30:960x540:12;;
  cut) mkdir -p raw/move1/wall out/wall
       for f in raw/move1real/wall/f*.jpg; do n=$(basename $f .jpg); n=$((10#${n#f})); [ $n -lt 1272 ] && cp $f raw/move1/wall/; done
       ls raw/move1/wall/f*.jpg | sed "s|.*|file '/root/worlds/&'\nduration 0.0333333|" > cache/wall/move1.txt
       ffmpeg -y -loglevel error -f concat -safe 0 -i cache/wall/move1.txt -r 30 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart out/wall/move1.part.mp4 && mv out/wall/move1.part.mp4 out/wall/move1.mp4
       echo "FILM $(ls raw/move1/wall/f*.jpg | wc -l) pictures"; ls -la out/wall/move1.mp4;;
  side) WALL_SIDE=heron,beetles,angler,hare,mole,mushrooms,snail,hermit,stick ./W -m 4 -t 4 src/film/run.py wall 19.0 22.8 1280x720 48 fps=30 q=draft from=move1_side jpg mp4 ${@:2} | grep --line-buffered -a 'W \|BUILT\|PICTURE\|DREW\|MORE\|rror\|ROOM\|FILM';;
  rough*|dry) z=$([ $1 = dry ] && echo 480x270 8 || echo 1280x720 ${SPP:-48})
       # the first stretch is small (5 GB) and runs beside the others
       if [ -z "$2" ]; then real 18.75 $(parts 18.75 18.75 | awk '{ print $4 }') $z fps=30 q=move from=${1}_real & fi
       real ${2:-$(parts 18.75 $B | awk 'NR == 2 { print $1 }')} $B $z fps=30 q=move from=${1}_real; r=$?; wait
       echo "REAL ROOMS $(ls raw/${1}_real/wall/f*.exr | wc -l) of $(awk -v b=$B 'BEGIN { print int((b * 60 + .01 - 1126) / 2) + 1 }') pictures"
       [ $r = 0 ] || exit 1
       [ -n "$ONLY_REAL" ] && exit                        # cards, far and mix come later by hand
       # the living reef on its card, until 21.75 s (wallb, word of the lead 05:04). Without it the reef freezes at 21.2 s
       ls raw/$1/reef/f0130[45].exr > /dev/null 2>&1 || { echo "REEF MISSING: raw/$1/reef has to be drawn until 21.75 s first. Then start $1 again, what is there is not drawn again"; exit 1; }
       ./W -m 2 -t 1 src/wall/reef_cards.py $1 && ./W -m 3 -t 4 -p src/wall/far.py film=$A:23.45:30:${z/ *}:12:$1 && ./W -m 2 -t 2 src/wall/mix.py $1 18.75 23.45 30;;
  all) $0 real 18.2 21.45 && $0 far && $0 cut;;
esac
