#!/bin/bash
# start.sh (on the second machine, as root): helps render-box to draw the film. May be started again at any time; a second one ends by itself. What it does: see farm.py
cd /root/worlds/g4 || exit 1
[ -e /root/worlds/W ] && { echo "this is render-box itself: nothing to do here"; exit 1; }
exec 9> /root/worlds/g4/farm.lock
flock -n 9 || { echo "farm.py runs already"; exit 0; }
rm -rf list claims beats test trace                       # these live on render-box only
command -v rsync >/dev/null || { apt-get update -qq; apt-get install -y -qq rsync; }
for i in $(seq 1 500); do                                 # begins again when it breaks; the newest programs first
  timeout 120 rsync -a -e "${G4_SSH:-ssh -o BatchMode=yes -o ConnectTimeout=15}" render-box:/root/worlds/g4/*.py /root/worlds/g4/
  python3 -u /root/worlds/g4/farm.py >> /root/worlds/g4/farm.out 2>&1
  c=$?; echo "$(date -u +%T) farm.py ended with code $c" >> /root/worlds/g4/farm.out
  [ $c = 0 ] || [ $c = 3 ] && break
  sleep 20
done
