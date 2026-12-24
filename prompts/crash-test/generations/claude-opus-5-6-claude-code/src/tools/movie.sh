#!/bin/bash
# tools/movie.sh <folder> <fps> <out.mp4> [sound.wav] [crf]     pictures -> film, first picture = start of the sound (give the offset of the first picture in seconds as SS=...)
cd /work/crash; f=$1; r=$2; o=$3; w=$4; q=${5:-18}; A=(); [ -n "$w" ] && A=(-ss ${SS:-0} -i $w -c:a aac -b:a 256k -shortest)
ls out/lead/$f/*.jpg > /dev/null || { echo "no pictures in out/lead/$f"; exit 1; }
X=nice; command -v room > /dev/null && X='env WHO=crash room 2'          # room: waits until the shared machine has 2 GB of memory to spare
cat out/lead/$f/*.jpg | $X ffmpeg -v error -y -f image2pipe -c:v mjpeg -r $r -i - "${A[@]}" -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p" -c:v libx264 -threads 12 -preset slow -crf $q -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart $o; ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact $o; ls -la $o
