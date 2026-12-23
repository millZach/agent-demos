#!/bin/bash
# enc.sh <tag> : mp4 of the moving tests, real speed and a quarter of it (farm)
cd /root/work/alice/out/rabbit; for d in $1 $1_bk $1_sd; do [ -d $d ] || continue; s=$(ls $d | head -1 | cut -c1-5 | sed 's/^0*//'); nice ffmpeg -v error -y -threads 4 -framerate 60 -start_number $s -i $d/%05d.png -c:v libx264 -crf 17 -pix_fmt yuv420p $d.mp4; done
[ -f $1_bk.mp4 ] && nice ffmpeg -v error -y -threads 4 -i $1_bk.mp4 -i $1_sd.mp4 -filter_complex "[0][1]hstack,setpts=4*PTS" -r 60 -c:v libx264 -crf 18 -pix_fmt yuv420p $1_slow.mp4; ls -la $1*.mp4
