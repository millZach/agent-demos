#!/bin/bash
# fin62.sh OUT: finishes the pictures on the processor as soon as their sharpened blocks are there (fin62.py), until all 2700 exist; stop with ../cache/fin62.stop
cd /root/collie/work; O=$1; L=../cache/fin62.txt; P=../cache/venv/bin/python; say() { echo "$(date +%H:%M:%S) $*" >> $L; }; say "start $O"
ok() { [ -f ../cache/ok60_u$(printf %02d $1) ]; }
for b in $(seq 0 22); do
  while ! ok $b; do [ -f ../cache/fin62.stop ] && exit 0; sleep 4; done
  if [ $b = 0 ]; then A=0; else A=$((117*b+8)); fi; [ $b = 22 ] && A=2575
  B=$((117*b+116)); [ $b = 21 ] && B=2574; [ $b = 22 ] && B=2699
  # the overlap with the block before (first 8 pictures) is made now, because it needs both blocks
  [ $b -gt 0 ] && A=$((117*b)); [ $b = 22 ] && A=2575
  a=$(date +%s); N=${N:-12} nice -n 6 $P fin62.py $O $A $B >> $L 2>&1; say "block $b: $A-$B $(( $(date +%s) - a )) s, $(ls ../raw/$O | wc -l) pictures"
done; say "all $(ls ../raw/$O | wc -l)"; echo ok > ../cache/$O.done
