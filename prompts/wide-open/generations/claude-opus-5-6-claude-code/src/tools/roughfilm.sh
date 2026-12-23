#!/bin/bash
# roughfilm.sh <name> <track> [first film frame] [last film frame]      on the farm: raw rough pictures (every 2nd) -> tone, bars, eyelids (and every odd one that was rendered) -> in-between pictures for the rest -> checks -> out/<name>.mp4 at 60 a second. KEEP=1 in front: finished pictures that are newer than their raw ones stay (then only new ones are made)
cd /root/work/wideopen || exit 2
LAST=$(PYTHONPATH=src python3 -c 'import film; print(film.LAST)'); n=$1; v=$2; a=${3:-0}; b=${4:-$LAST}; d=out/${n}_done; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; say(){ echo "$(date +%H:%M:%S) $*"; }
[ "$KEEP" ] || rm -rf $d; mkdir -p $d; a=$((a - a % 2))
nice -n 10 py/bin/python src/finish.py $a-$b:2 --jpg --raw out/$n --out $d --jobs 12 | tail -2; odd=$(PYTHONPATH=src python3 tools/odd.py $n $a $b); [ "$odd" ] && say "real odd pictures: $(nice -n 10 py/bin/python src/finish.py "$odd" --jpg --raw out/$n --out $d --jobs 12 | tail -1 | cut -c1-120)"
have=$(ls $d | grep -cE '^[0-9]{3}[02468]\.jpg$'); want=$(((b - a) / 2 + 1)); say "$have of $want pictures"
nice -n 10 py/bin/python tools/check.py $d --ext jpg --step 2 --from $a --to $b --jobs 12 > logs/$n-check.txt 2>&1 &
nice -n 10 py/bin/python lead/joins.py $d 2 /tmp/$n-joins.jpg 2>/dev/null & wait; grep -v "mean brightness" logs/$n-check.txt | head -40; nice -n 10 py/bin/python lead/seams.py $n 2 | grep "LOOK\|join"
nice -n 10 py/bin/python tools/between.py $d $a $b --jobs 20; [ $((b % 2)) = 1 ] && cp $d/$(printf %04d $((b - 1))).jpg $d/$(printf %04d $b).jpg
[ $have = $want ] || say "PICTURES ARE MISSING, the film below is shorter than its sound"
bash tools/film.sh $d jpg 60 music/mix/wide-open_$v.wav out/$n.mp4 ${CRF:-20}; say "out/$n.mp4 $(du -h out/$n.mp4 | cut -f1)"
