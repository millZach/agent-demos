#!/bin/bash
# A quick look at part of a film that is still being drawn. bash src/look.sh <name> <from> <to> <step> <columns> <width> <out.jpg>
d=out/look_$1_$2; rm -rf $d ${d}_p; mkdir -p $d; for f in $(seq $2 $(($3 - 1))); do s=$(printf %04d $f); [ -f out/$1/$s.exr ] && ln -s $PWD/out/$1/$s.exr $d/$s.exr; done
nice -n 10 ../venv/bin/python src/post.py $d ${d}_p --size ${SIZE:-1280x720} --workers 16 | tail -1; ../venv/bin/python src/strip.py ${d}_p $7 $2 $3 $4 $5 $6; [ -n "$FLICKER" ] && ../venv/bin/python src/flicker.py ${d}_p $2 $3 $FLICKER 2>/dev/null
