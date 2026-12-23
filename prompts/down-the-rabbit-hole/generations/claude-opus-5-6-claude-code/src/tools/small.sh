#!/bin/bash
# small.sh <film.mp4> <out.mp4> <MB> [height 1080] : a smaller version of the finished film at 60 frames a second that stays under <MB>, two passes, sound copied at 192k
cd /root/work/alice; in=$1; out=$2; mb=$3; h=${4:-1080}; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $in); v=$(python3 -c "print(int(($mb*1e6*8/$d-192000)/1000*0.985))"); l=tmp/small_$$
P="-vf scale=-2:$h:flags=lanczos,format=yuv420p -c:v libx264 -preset slower -b:v ${v}k -maxrate $((v*2))k -bufsize $((v*3))k -threads 6 -profile:v high -g 120 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -passlogfile $l"
nice -n 10 ffmpeg -hide_banner -loglevel error -y -i $in $P -pass 1 -an -f null /dev/null && nice -n 10 ffmpeg -hide_banner -loglevel error -y -i $in $P -pass 2 -c:a aac -b:a 192k -movflags +faststart $out.part.mp4 && mv $out.part.mp4 $out; rm -f $l*; ls -la $out
