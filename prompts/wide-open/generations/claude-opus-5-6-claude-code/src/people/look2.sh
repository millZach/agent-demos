#!/bin/bash
# people/look2.sh      small checks that wait for a card, one after the other; results in logs/people_look2.log and look/people
cd /root/work/wideopen; L=logs/people_look2.log; : > $L; p(){ o=$1; r=$2; s=$3; shift 3; tools/b light people/placetest.py -- out/people/$o.jpg $r $s "$@" >> $L 2>&1; }; j(){ out=$1; c=$2; o=$3; shift 3; py/bin/python people/sheet.py look/people/$out.jpg $c $(for t in "$@"; do echo out/people/${o}_$t.jpg; done) >> $L 2>&1; }
E1=$(py/bin/python -c "import sys; sys.path[:0]=['src','people']; import cast; a=cast.flight()[0]; print(*['%g' % round(a+x,2) for x in (.2,.7,1.05,1.6)])")
AT=27,-7 SEATS=2,3,4,5 p end 640x360 24 $E1; j end_a 2 end $E1; echo ONE >> $L
SEATS=2,3,4,5,6 p st 640x360 24 3.5 3.9 4.4 5.15 5.8 6.1; j start_a 2 st 3.5 3.9 4.4 5.15 5.8 6.1; echo TWO >> $L
S="58.4 58.6 58.8 59 59.2 59.4 59.6 59.8 60 60.2 60.4 60.6 60.8 61 61.2 61.4 61.6 61.8 62 62.2 62.4 62.6 62.8 63"; p m 480x270 8 $S; j strip_a 4 m $S; echo THREE >> $L
ONLY=people LOOSE=1 tools/b src/render.py -- room 3512 --res 480x270 --spp 4 --out out/mem/people --force >> $L 2>&1; echo FOUR >> $L
