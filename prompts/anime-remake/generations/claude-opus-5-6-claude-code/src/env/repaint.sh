#!/bin/bash
# repaint.sh regex : brush and paint again from the light pictures (one place on a card)
command -v gpu > /dev/null || gpu() { "$@"; }
cd /root/work/anime; L=$(grep -v '^#' env/clouds.txt | grep -E "$1")
n1=$(echo "$L" | awk '$1 ~ /^[FG]/{print $1}'); n2=$(echo "$L" | awk '$1 !~ /^[FG]/{print $1}')
ok(){ for x in $1; do [ -f tmp/env/cl/$x.exr ] && echo $x; done; }
B="blender -b --factory-startup -t 12 --python-exit-code 3 -P env/kuwa.py --"
[ -n "$n1" ] && [ -z "$NOK" ] && $B 3,8 $(ok "$n1") >/dev/null 2>&1; [ -n "$n2" ] && [ -z "$NOK" ] && $B 1.5,5 $(ok "$n2") >/dev/null 2>&1
python3 env/paint.py --gpu $(echo "$L" | while read n a b c d e f g far; do [ -f tmp/env/cl/${n}_k.npy ] && echo $n:$far; done)
