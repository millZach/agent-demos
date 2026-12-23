# bash drum/all_stills.sh [jobs at once]     the 87 square year pictures, 1440 x 1440, into out/stills_v1. Years that are there already are kept; start it again after a stop
cd /root/work/lastminute; mkdir -p out/stills_v1; N=${1:-2}
dec() { y=""; for i in 0 1 2 3 4 5 6 7 8 9; do k=$(($1 + i)); [ $k -ge 1940 ] && [ $k -le 2026 ] && [ ! -s out/stills_v1/$k.jpg ] && y="$y $k"; done; [ -z "$y" ] && { echo "STILLS $1 complete"; return; }
  s=$(date +%s); tools/b drum/stills.py -- $1 1440 192 $y > out/stills_v1/log_$1.txt 2>&1; echo "STILLS $1 exit $? $(( $(date +%s) - s )) s, now $(ls out/stills_v1/*.jpg | wc -l) of 87"; }
export -f dec; printf '%s\n' 2020 2010 2000 1990 1980 1970 1960 1950 1940 | xargs -P $N -I{} bash -c 'dec {}'; echo "STILLS finished: $(ls out/stills_v1/*.jpg | wc -l) of 87"
