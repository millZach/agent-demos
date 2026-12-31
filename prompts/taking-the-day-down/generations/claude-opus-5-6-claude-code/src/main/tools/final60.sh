#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# The final film: 2560x1440, 60 pictures a second. One part at a time.
#   tools/final60.sh prep <part>                everything the pictures of this part need: a net between every two, the silk on the rock, the land sorted, the shapes
#   tools/final60.sh draw <part> [from] [to]    draws what is missing and finishes it beside the drawing: $OUT/<part>/p_0001.png ..., counted from the first second of the part (ending: film pictures)
#   tools/final60.sh snow race                 the layer of loose snow over the race, after its drawing
#   tools/final60.sh have <part>                how many pictures are there, of how many
#   tools/final60.sh drop <part>                throws the prepared data of the part away (it can be made again)
# WIN="6.9 7.3"  only this stretch of the film (a trial): the prepared data then has "_try" in its name.   SIDE= how many Blenders side by side (2)   FINISHERS= how many finish on the processor (6)   STOP= seconds after which a Blender starts no new picture (530)   CPUPREP=1 prepares on the processor
unset FIN          # src/filmprep.py takes FIN for the folder of the summit
R=$FILM/projects; M=$R/taking-the-day-down; V=$R/tdd-village; E=$R/tdd-finale; export HOME=$FILM FLY=whole FPS=60 OPENBLAS_NUM_THREADS=1 IRON=1; OUT=${OUT:-$M/out/final}; do=${1:-} part=${2:-}; W=${W:-2560} SPP=${SPP:-96}
say() { echo "$(date +%H:%M:%S) $*"; }; q() { grep --line-buffered -v -E "^Warp|^   |^Module|^Kernel|^$|Deprecation|^[[:space:]]*$"; }
case $part in          # shot, movement, first and last film second, keys for the drawing, folder of the project, first picture that the film uses
  ridge)   s=ridge   m=g6    a=0    b=10.4 keys="birds=0 rimed=${RIMED:-.2}" d=$M first=1;;
  lake)    s=lake    m=g4s   a=9.9  b=13.7 keys="" d=$M first=1;;
  village) s=village m=g4v   a=13.2 b=16.9 keys="" d=$V first=17;;
  race)    s=race    m=race7 a=16.4 b=21.1 keys="" d=$M first=5; export LEFTDAY=1;;
  ending)  s=moon    m=      a=20.1 b=27.99 keys="" d=$E first=1;;
  *) echo "parts: ridge lake village race ending"; exit 1;;
esac
t=${part}60; [ -n "${WIN:-}" ] && { set -- $WIN; a=$1 b=$2 t=${part}60_try${TRY:-} first=1; }
k0=1 k1=$(python3 -c "print(round(($b - $a) * 60) + 1)"); [ $part = ending ] && { k0=$(python3 -c "print(round($a * 60) + 1)") k1=$(python3 -c "print(min(round($b * 60) + 1, 1680))"); first=$k0; }
o=$OUT/$t; cd $d; export SHOT=$s TDD=$d; mkdir -p $o logs
there() { ls $o 2>/dev/null | grep -cE '^p_[0-9]{4}\.png$'; }

if [ "$do" = have ]; then echo "$part $(there) of $((k1 - first + 1))"; exit; fi
if [ "$do" = drop ]; then case $part in ending) rm -rf data/fin/shape60;; *) rm -rf data/film_$t data/film_${t}h data/pull/${m}_60; [ $part = village ] && [ -z "${WIN:-}" ] && rm -f data/pull/d4/f_*.npy;; esac; exit; fi

if [ "$do" = prep ]; then
  [ -n "${CPUPREP:-}" ] && export DEV=cpu CPU=1          # no turn on a shared card for hours of preparing
  exec 6>>$OUT/.prep_$t; flock -n 6 || { say "$part is being prepared already, waits for that"; flock 6; }          # two programs may want the same part
  case $part in
    ridge|lake|race) [ -s data/film_$t/ready ] && { say "$part was ready"; exit; }; n=$t; [ $part = ridge ] && n=${t}h
      python=.venv/bin/python; CPU=1 NEED=3000 LIMIT=900 tools/run.sh $python $M/tools/between.py $m since=$(python3 -c "print(max(0, $a - .2))") until=$(python3 -c "print($b + .2)") 2>&1 | q
      NEED=9000 LIMIT=${PREPLIMIT:-3000} tools/run.sh $python src/filmprep.py ${m}_60 as=$n since=$a until=$b 2>&1 | q; [ -s data/film_$n/film.npz ] || { say "no film.npz"; exit 1; }; say "land sorted"
      NEED=6000 LIMIT=${PREPLIMIT:-3000} tools/run.sh $python src/filmprep.py ${m}_60 shapes=1 as=$n 2>&1 | q; say shapes
      [ $part = lake ] && { CPU=1 DEV=cpu NEED=5000 LIMIT=1800 tools/run.sh $python src/wake.py $n 2>&1 | q; NEED=5000 LIMIT=1800 tools/run.sh $python src/filmprep.py $n golds=1 2>&1 | q; say "maps of the water"; }
      [ $part = ridge ] && { $python tools/spirefilm.py $n $t data/spire_fin.npz 2>&1 | tail -n 1; }
      [ $(ls data/film_$t/ | grep -c '^shape_') -ge $k1 ] && touch data/film_$t/ready && echo ok > data/film_$t/ready; rm -rf data/pull/${m}_60; ls data/film_$t | wc -l; du -shL data/film_$t | cut -f1;;
    village) [ -s data/film_$t/ready ] && { say "$part was ready"; exit; }
      # the fine cloth over the houses is never kept: 15 s on the card, also when everything else is prepared on the processor; on a shared card in one turn of its own
      [ -s data/pull/d4/f_1032.npy ] || env -u CPU -u DEV NEED=3000 LIMIT=2400 tools/run.sh bash -c '${CARDLOCK:+flock -w 2200 $CARDLOCK} timeout 110 .venv/bin/python src/drape.py d4 of=g4v' 2>&1 | q | tail -n 2
      for x in g4v d4; do CPU=1 NEED=3000 LIMIT=900 tools/run.sh .venv/bin/python $M/tools/between.py $x since=$(python3 -c "print($a - .2)") until=$(python3 -c "print($b + .2)") 2>&1 | q; done
      NEED=9000 LIMIT=${PREPLIMIT:-3000} tools/run.sh .venv/bin/python src/vprep.py g4v_60 fine=d4_60 as=$t since=$a until=$b 2>&1 | q; [ -s data/film_$t/film.npz ] || { say "no film.npz"; exit 1; }
      CPU=1 NEED=6000 LIMIT=3000 tools/run.sh .venv/bin/python src/vprep.py g4v_60 shapes=1 as=$t 2>&1 | q | tail -n 2; [ $(ls data/film_$t/ | grep -c '^shape_') -ge $k1 ] && echo ok > data/film_$t/ready; rm -rf data/pull/g4v_60 data/pull/d4_60; du -sh data/film_$t | cut -f1;;
    ending) export SHAPES=shape60; unset SHOT FLY; n=$(( (k1 - k0 + 6) / 6 )); [ -z "${WIN:-}" ] && [ -s data/fin/shape60/ready ] && { say "$part was ready"; exit; }; mkdir -p data/fin/shape60
      for i in 0 1 2 3 4 5; do x=$((k0 + i * n)); y=$((x + n - 1)); [ $y -gt $k1 ] && y=$k1; [ $x -gt $k1 ] || CPU=1 NEED=3000 LIMIT=3000 tools/run.sh .venv/bin/python src/fin_shapes.py from=$x to=$y many=4 > logs/shapes60_$i.log 2>&1 & sleep 2; done; wait; tail -qn 2 logs/shapes60_?.log | grep finished | wc -l; [ -z "${WIN:-}" ] && [ $(ls data/fin/shape60 | grep -c '_threads\.npz$') -ge $((k1 - k0 + 1)) ] && [ -s data/fin/shape60/net.npz ] && echo ok > data/fin/shape60/ready; du -sh data/fin/shape60 | cut -f1;;
  esac; say "$part prepared"; exit
fi

if [ "$do" = snow ]; then          # the race only: the layer of loose snow, needs the raw pictures (they stay in this part); s_XXXX.png counts film pictures
  [ $part = race ] || exit 1; w=$OUT/spray60; mkdir -p $w; m=$(( (k1 + 7) / 8 )); for i in 0 1 2 3 4 5 6 7; do x=$((1 + i * m)); y=$((x + m - 1)); [ $y -gt $k1 ] && y=$k1; [ $x -gt $k1 ] || CPU=1 DEV=cpu NEED=3000 LIMIT=3000 OMP_NUM_THREADS=2 tools/run.sh .venv/bin/python src/spray.py $t $o $w from=$x to=$y many=3 gain=4.5 > logs/f60_snow_$i.log 2>&1 & sleep 2; done; wait; echo "layers of snow: $(ls $w | grep -c '^s_')"; exit
fi

[ "$do" = draw ] || { echo "prep, draw, snow, have or drop"; exit 1; }
from=${3:-$first} to=${4:-$k1}; rm -f $o/enough
left() { for k in $(seq $from $to); do f=$(printf %04d $k); [ -s $o/p_$f.png -o -s $o/e_$f.exr ] || echo $k; done; }
case $part in ending) unset SHOT FLY; export SHAPES=shape60;; esac
finish() { case $part in ending) DEV=cpu nice -n 8 .venv/bin/python src/fin_comp.py dir=$o keep=0 loop=1 slot=$1 slots=$2;; *) DEV=cpu nice -n 8 .venv/bin/python src/filmcomp.py $t dir=$o keep=$([ $part = race ] && echo 1 || echo 0) loop=1 slot=$1 slots=$2;; esac > logs/f60_${part}_$1.log 2>&1; }
blend() { case $part in
    ending) for p in early late; do x=$1 y=$2; [ $p = early ] && [ $y -gt 1336 ] && y=1336; [ $p = late ] && [ $x -lt 1337 ] && x=1337; [ $x -le $y ] && blender -b --factory-startup --python-exit-code 1 --python src/fin_scene.py -- part=$p dir=$o stop=${STOP:-530} from=$x to=$y w=$W spp=$SPP $keys; done;;
    *) blender -b --factory-startup --python-exit-code 1 --python src/scene.py -- film=$t to_dir=$o stop=${STOP:-530} from=$1 to=$2 w=$W spp=$SPP $keys;; esac > logs/b60_${part}_$3.log 2>&1; grep -E "\[scene\]|rror|line [0-9]" logs/b60_${part}_$3.log | tail -n 2 | cut -c1-200; }
turn() { list=($(left)); n=${#list[@]}; [ $n = 0 ] && return; side=${SIDE:-2}; [ $n -lt 14 ] && side=1; for i in $(seq 0 $((side - 1))); do x=$((n * i / side)); y=$((n * (i + 1) / side - 1)); blend ${list[$x]} ${list[$y]} $i & sleep 6; done; wait; }
export -f left turn blend; export o from to part t keys W SPP
[ -n "${LATEFIN:-}" ] || for i in $(seq 0 $((${FINISHERS:-6} - 1))); do finish $i ${FINISHERS:-6} & done          # LATEFIN=1: finishing only after the drawing (a trial that must not take much memory)
bad=0; for r in $(seq 1 200); do n=$(left | wc -l); [ $n = 0 ] && break; [ -e $OUT/STOP ] && { say "stopped by $OUT/STOP"; break; }; say "$part: $n to draw"; NEED=${NEED:-17000} LIMIT=${RUNMAX:-${TURN:-600}} tools/run.sh bash -c turn; [ $(left | wc -l) = $n ] && bad=$((bad + 1)) || bad=0; [ $bad -ge 3 ] && { say "three turns without a new picture, giving up"; break; }; sleep ${GAP:-12}; done
touch $o/enough; [ -n "${LATEFIN:-}" ] && for i in $(seq 0 $((${FINISHERS:-6} - 1))); do finish $i ${FINISHERS:-6} & done; wait; say "$part: $(there) finished of $((to - first + 1))"
