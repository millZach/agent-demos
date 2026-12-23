#!/bin/bash
# tests.sh [from] [to]      on the farm: all tests over every stretch of finished pictures without a gap (at least 24). Writes logs/watch/t/*.txt, prints one line a stretch and what is worth a look.
cd /root/work/wideopen || exit 2; A=${1:-0}; B=${2:-6441}; mkdir -p logs/watch/t; rm -f logs/watch/t/*; P="nice -n 12 py/bin/python"; D=out/final_done
python3 - $A $B <<'P' > /tmp/wo_tests.txt
import os, sys
a0, b0 = map(int, sys.argv[1:]); have = {int(x[:4]) for x in os.listdir("out/final_done") if x[0] != "." and x.endswith(".png")}; a = None
for f in range(a0, b0 + 2):
    if f in have and f <= b0:
        if a is None: a = f
    elif a is not None:
        if f - a >= 24: print(a, f - 1)
        a = None
P
echo "$(date +%H:%M:%S) stretches: $(tr '\n' ';' < /tmp/wo_tests.txt)"
while read -r a b; do
  ( $P tools/check.py $D --from $a --to $b --step 1 --jobs 4 > logs/watch/t/check_$a.txt 2>&1; $P lead/flash.py $D $a $b 1 > logs/watch/t/flash_$a.txt 2>&1 ) & ( $P lead/shimmer.py $D $a $b 6 > logs/watch/t/shimmer_$a.txt 2>&1; $P lead/pops.py $D $a $b 1 8 > logs/watch/t/pops_$a.txt 2>&1 ) & wait
  $P lead/gone.py $D $a $b 1 10 out/t_$a.jpg > logs/watch/t/gone_$a.txt 2>&1
  echo "== $a to $b: $(grep -cE 'POP|JUMP|missing|broken' logs/watch/t/check_$a.txt) bad, stalls $(grep -oE 'hardly change: [0-9]+' logs/watch/t/check_$a.txt | grep -oE '[0-9]+'), flash $(grep -c ' to .*whole' logs/watch/t/flash_$a.txt), shimmer $(grep -oE '^[0-9]+ windows' logs/watch/t/shimmer_$a.txt), pops $(grep -oE '^[0-9]+ steps' logs/watch/t/pops_$a.txt), gone $(grep -oE '^[0-9]+ steps' logs/watch/t/gone_$a.txt)"
done < /tmp/wo_tests.txt; echo "$(date +%H:%M:%S) TESTS DONE"
