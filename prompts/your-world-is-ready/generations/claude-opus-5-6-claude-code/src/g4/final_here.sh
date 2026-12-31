#!/bin/bash
# final_here.sh   (render-box)   THE WHOLE FINAL ON THIS MACHINE, runs to its end without anybody. What it does: final_here.py. Only after Zach's yes: it refuses to start without the file g4/FINAL_YES.
#   g4/final_here.sh              the final.   Log: g4/final_log.txt, one line per step with hours done and hours left
#   g4/final_here.sh tiny ...     another round of g4/list (trial), needs no yes
# Bring the pictures home at the same time: on the home server  ~/worlds-film/final_home.sh
cd /root/worlds || exit 1
r=${1:-final}
[ -f g4/list/$r.json ] || { echo "no list g4/list/$r.json"; exit 1; }
[ "$r" != final ] || [ -f g4/FINAL_YES ] || { echo "g4/FINAL_YES is not there: nothing is drawn before Zach's yes. The lead makes that file."; exit 1; }
[ $(df --output=avail -BG /root | tail -1 | tr -dc 0-9) -ge 40 ] || { echo "less than 40 GB free on the disk"; exit 1; }
mkdir -p cache/final_here/$r
setsid nohup python3 g4/final_here.py "$r" "${@:2}" >> cache/final_here/$r/out.txt 2>&1 < /dev/null &
sleep 3; tail -n 2 cache/final_here/$r/out.txt
