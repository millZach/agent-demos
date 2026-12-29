#!/bin/bash
# people_sim.sh "<who mo pics> ..."   e.g. people_sim.sh child:haul:0,25,105 woman:haul:0,40,235:from=shawl      all at the same time, then the front/side/back sheet of each
cd /work/atease; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2; T=people/tmp
for j in "$@"; do IFS=: read w m p f <<< "$j"; ( LIGHT=1 WHO=atease gpu people/py/bin/python src/people_dress.py $w $m $f > $T/d_${w}_$m.log 2>&1; g=trousers,pullover; [ $w = woman ] && g=skirt,blouse,apron,shawl,scarf; CUDA_VISIBLE_DEVICES= people/py/bin/python src/people_dbg.py $w $m $g $p > $T/dbg_${w}_$m.log 2>&1 || tail -3 $T/dbg_${w}_$m.log ) & done; wait
for j in "$@"; do IFS=: read w m p f <<< "$j"; grep -h "CHECK\|Error\|line [0-9]" $T/d_${w}_$m.log | cut -c1-300; done
