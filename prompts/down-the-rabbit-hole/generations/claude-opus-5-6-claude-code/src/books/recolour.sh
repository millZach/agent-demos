#!/bin/bash
# recolour.sh: record the shelf order, redraw spines and covers with the colour plan (6 threads), rebuild
cd /root/work/alice/src/books; P="nice -n 10 /root/tools/py/bin/python"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 CVT=1
[ -e ../../tex/books/order.json ] || T=6 ../../bin/bl src/books/build.py /root/work/alice/tmp/bk_order.blend --only BK_row
for s in 0 1 2 3; do $P spines.py $s || exit 1; echo SHEET $s $(date +%T); done
CVT=6 $P extras.py covers; echo DRAWN $(date +%T)
cd /root/work/alice; T=6 bin/bl src/books/build.py | grep -E "BUILT|FAILED|Error"; echo REBUILT $(date +%T)
