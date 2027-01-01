#!/bin/bash
# run30.sh NAME "PICTURES" "LOOKS" [SIZE]      draws every missing picture of the film with one program after the other, 90 pictures each (long runs of one Blender can go wrong); the card's lock is let go every HOLD seconds; stops when nothing is missing, when raw/NAME/STOP exists or after three programs without a new picture; at the end cache/NAME.all
cd /root/collie/work; N=$1; L=$2; SP=$3; SZ=${4:-2560x1440}; export NEED=1 BLOCK=1 NMAX=${NMAX:-90}; mkdir -p ../raw/$N; dry=0
for ((t=1;t<=400;t++)); do
  [ -f ../raw/$N/STOP ] && { echo "stopped by hand"; break; }
  a=$(ls ../raw/$N | grep -c '^[0-9]*\.exr$'); bash d30.sh $N "$L" $SZ "$SP" 1 1000000 > ../cache/${N}_turn.log 2>&1; b=$(ls ../raw/$N | grep -c '^[0-9]*\.exr$')
  echo "$(date +%T) program $t: $((b-a)) new, $b in all; $(grep -h 'Error\|WITHOUT\|DRAWN' ../cache/${N}_turn.log | head -n 3 | tr '\n' ' ')"
  grep -q "nothing missing" ../cache/${N}_0.log && [ $b -eq $a ] && { echo "everything drawn"; echo ok > ../cache/$N.all; break; }
  if [ $b -eq $a ]; then dry=$((dry+1)); else dry=0; fi; [ $dry -ge 3 ] && { echo "three programs without a new picture"; break; }
  sleep 2
done
