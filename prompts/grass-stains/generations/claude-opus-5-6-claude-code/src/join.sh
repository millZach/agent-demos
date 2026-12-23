#!/bin/bash
# Grass Stains: phone look, then one MP4. bash src/join.sh <name> <WxH> <out.mp4> <sound.wav> [crf] [most Mbit/s]
name=$1; size=$2; out=$3; wav=$4; crf=${5:-17}; top=${6:-60}
nice -n 10 ../venv/bin/python src/post.py out/$name out/${name}_p --size $size --workers 24 || exit 1
n=$(ls out/${name}_p/[0-9]*.png | wc -l); [ "$n" = 1440 ] || { echo "only $n pictures"; exit 1; }
nice -n 10 ffmpeg -v error -y -framerate 30 -start_number 0 -i out/${name}_p/%04d.png -i $wav -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf $crf -maxrate ${top}M -bufsize $((top * 2))M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -t 48 -movflags +faststart -threads 20 $out.part.mp4 && mv $out.part.mp4 $out || exit 1
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,sample_rate -of csv=p=0 $out; ls -la $out; md5sum $out
