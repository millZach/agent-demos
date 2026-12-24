#!/bin/bash
# The five stills in finished quality, 2560x1440 -> look/final/. 1 to 3 minutes each on an RTX 5090 that does nothing else. bash lead/stills.sh [numbers, for example 1 3 5]
cd "$(dirname "$0")/.."; mkdir -p look/final; want=${*:-1 2 3 4 5}; S=2560x1440; ok='SHOT|Error|error'
for n in $want; do case $n in
1) tools/b lead/still1.py -- final $S 512 thr=.007 ex=4.4 foam=d seed=1 golden=0 lamp=.35 card=1.3 look=High_Contrast wb=5000,6 gloss=32 "views=-5,1.5,62,92,7,1.4,.14,-.05,6" out=look/final/1_foam.png ;;
2) tools/b lead/still2.py -- final $S 384 storm=s2 ex=2.8 out=look/final/2_planet.png ;;
3) tools/b lead/still3.py -- final $S 384 ex=4.2 wb=5700,3 hull=1 out=look/final/3_girl.png ;;
4) tools/b lead/still4.py -- final $S 256 ex=1.15 d=22 lamps=17 out=look/final/4_window.png ;;
5) tools/b lead/still5.py -- final $S 384 thr=.007 foam=d dim=200369 gain=.25 f=28 ex=4.35 lamp=.5 card=1.3 look=High_Contrast wb=5000,5 out=look/final/5_web.png ;;
esac | grep -E "$ok"; done
