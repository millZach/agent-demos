#!/bin/bash
# clip.sh <name in out/> <first frame> <last frame> <step> [A B C]      one stretch of the film (FILM frames, src/film.py) as MP4 with each track, from out/<name>/<part>/: out/<name>_<track>.mp4
cd /root/work/wideopen || exit 2; n=$1; a=$2; b=$3; s=$4; shift 4; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
nice -n 10 py/bin/python src/finish.py $a-$b:$s --jpg --raw out/$n --out out/${n}_done --jobs 6 | tail -1
fps=$(python3 -c "print(60 / $s)"); t0=$(python3 -c "print($a / 60)"); len=$(python3 -c "print(($b - $a + $s) / 60)"); fo=$(python3 -c "print(($b - $a + $s) / 60 - .5)")
rm -f /tmp/$n.txt; for f in $(seq $a $s $b); do p=$(printf "%s/out/%s_done/%04d.jpg" $PWD $n $f); [ -e $p ] || { echo "missing $f"; exit 1; }; echo "file '$p'" >> /tmp/$n.txt; echo "duration $(python3 -c "print(1 / $fps)")" >> /tmp/$n.txt; done
for v in "${@:-B}"; do
  nice -n 10 ffmpeg -v error -y -f concat -safe 0 -r $fps -i /tmp/$n.txt -ss $t0 -t $len -i music/mix/wide-open_$v.wav -map 0:v -map 1:a -af "afade=t=in:d=0.25,afade=t=out:st=$fo:d=0.5" -c:v libx264 -crf 20 -preset slow -pix_fmt yuv420p -r $fps -c:a aac -b:a 192k -t $len -movflags +faststart out/${n}_$v.mp4 && ls -la out/${n}_$v.mp4 | awk '{print $5, $9}'
done
