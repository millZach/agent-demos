#!/bin/bash
# go.sh STAGE [odd]      on the farm: starts the pieces of the final for which the files are there (see start.sh). Even pictures; with "odd" the odd ones. The same line again is harmless: what exists is skipped.
#   house1 (needs A1)   house 1 and the forest, and the loop that finishes pictures as they arrive
#   house2 (A2)         the last 5.5 s first (LAST=seconds a picture takes there: 24 since bloom/api.py takes the blur off the trees that have drawn back, 125 before), then the rest of house 2
#   eye (B and bakes)   the eye
#   worlds (C and bakes) time and worlds
cd /root/work/wideopen || exit 2; export WHO=wideopen; O=; T=; [ "$2" = odd ] && { O=--odd; T=_odd; }; mkdir -p logs/final out/final out/final_done
b() { n=$1$T; shift; [ -e logs/final_$n.txt ] && mv logs/final_$n.txt logs/final_$n.$(date +%H%M%S).old; (setsid nohup py/bin/python tools/batch.py final --gb ${GB:-200} --step 2 $O "$@" > logs/final_$n.txt 2>&1 < /dev/null &); echo "started $n: $*"; sleep .5; }
case "$1" in
house1) rm -rf out/sent; ps -eo args | grep -q "^bash tools/finishloop.sh" || (setsid nohup bash tools/finishloop.sh 4 > logs/finishloop.txt 2>&1 < /dev/null &)
        b house1 --part room --from 0 --to 1752 --minutes 8 --at ${AT:-12}; b forest --part space --minutes 8 --at ${AT2:-4};;
house2) b last --part room --from 6112 --to 6441 --minutes $([ ${LAST:-24} -gt 60 ] && echo 17 || echo 8) --at ${AT:-8}; b house2 --part room --from 5578 --to 6111 --minutes 8 --at ${AT2:-6};;
eye)    b eye --part eye --minutes 8 --at ${AT:-6};;
worlds) b time --part time --minutes 8 --at ${AT:-4}; b worlds --part worlds --minutes 8 --at ${AT2:-8};;
*)      echo "house1 | house2 | eye | worlds   [odd]"; exit 2;;
esac
