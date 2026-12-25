#!/bin/bash
# movie.sh <folder name> <step> [first] [end] : pictures -> <folder name>.mp4 (H.264, yuv420p), fade to black from 59.4 to 59.95 s (only here, the pictures stay unfaded). MUS=/path/to/music.wav adds sound. Missing pictures are held.
cd /root/work/christmas/film; N=$1; ST=$2; A=${3:-0}; B=${4:-3600}; L=tmp/$N/list.$$.txt; O=tmp/$N/movie.$$.mp4; : > $L; last=""
for f in $(seq $A $ST $(( B - 1 ))); do p=/root/work/christmas/film/tmp/$N/film_$(printf %04d $f).png; [ -f $p ] && last=$p; [ -n "$last" ] && echo "file '$last'" >> $L && echo "duration $(awk "BEGIN{printf \"%.6f\", $ST/60}")" >> $L; done
R=$(( 60 / ST )); S=$(awk "BEGIN{print $A/60}"); V="fade=t=out:st=$(awk "BEGIN{print 59.4-$A/60}"):d=0.55"; M=(); [ -n "$MUS" ] && M=(-ss $S -i "$MUS" -map 0:v -map 1:a -c:a aac -b:a 192k -shortest)
ffmpeg -v error -y -r $R -f concat -safe 0 -i $L "${M[@]}" -vf "$V" -r $R -c:v libx264 -crf ${CRF:-20} -preset ${PRESET:-fast} -pix_fmt yuv420p -movflags +faststart $O && rm $L && { [ $(ffmpeg -v error -i $O -f null - 2>&1 | wc -l) = 0 ] || { echo "MP4 IS BROKEN: $O"; exit 1; }; } && mv $O $N.mp4 && ls -la $N.mp4          # own file per call, decoded once as a test: two calls at the same time once wrote a broken film
ls tmp/$N/*.png | wc -l
