#!/bin/bash
# Rough pass of every new shot at 24 fps, small and grainy. Usage: bash draft.sh [shot ...]   Skips frames that exist.
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; export PYTHONHASHSEED=0; S=${SAMPLES:-12}; K=${SCALE:-0.34}; O=${OUT:-d24}; mkdir -p $O
go() { # name script from to [cast]
  local z=$SECONDS; CAST=$5 "$B" -b --factory-startup -P $2 -- shot $O/$1 $3 $4 24 $S $K > r/d24_$1.log 2>&1
  grep -E "Traceback|rror:" r/d24_$1.log | head -3; echo "$1 $(ls $O/$1 | wc -l) frames, $((SECONDS - z)) s"; }
for n in ${@:-dive time swap planet crowd nothing home}; do case $n in
  dive) go dive cockpit.py 5.75 6.5;; time) go time w_time.py 0 8;; swap) go swap cockpit.py 0 7 swap;; planet) go planet w_planet.py 0 9;;
  crowd) go crowd w_crowd.py 0 7;; nothing) go nothing w_nothing.py 0 9.5;; home) go home cockpit.py 0 7 home;; esac; done; echo ALL DONE
