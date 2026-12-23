#!/bin/bash
# go.sh <tag> : build under the test name, then look and film pictures at the same time (farm)
cd /root/work/alice; export WHO=alice; T=6 nice -n 10 bin/bl src/rabbit/build.py -- --test 2>&1 | grep -E "over|lowest|tris|worst|light|height|Error|error|Trace|line" ; [ -f assets/rabbit_test.blend ] || exit 1
LIGHT=1 bin/blg src/rabbit/view.py look out/rabbit/$1_look ${LOOK:-2262,2268,2274} --cam ${CAM:-back,side,quarter} --file rabbit_test --spp 48 > logs/rbt_look.log 2>&1 &
[ "$NOFILM" ] || bin/blg src/rabbit/view.py film out/rabbit/$1_film ${FILM:-2240,2262,2290,2320,2350,2362} --res ${RES:-480x360} --spp 96 --file rabbit_test > logs/rbt_film.log 2>&1 &
wait; grep -hE "Error|Traceback" logs/rbt_look.log logs/rbt_film.log; echo GO DONE $1
