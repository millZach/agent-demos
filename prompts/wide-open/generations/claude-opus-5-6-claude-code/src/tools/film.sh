#!/bin/bash
# film.sh <frames folder> <ext> <fps of these frames> <sound.wav> <out.mp4> [crf] [first number step]     frames 0000.png ... -> one MP4. Runs on the farm.
cd /root/work/wideopen || exit 2
D=$1; E=$2; F=$3; S=$4; O=$5; C=${6:-15}
ls $D | grep -E "^[0-9]{4}\.$E$" | sort | awk -v d="$PWD/$D" -v f=$F '{printf "file %s/%s\nduration %.8f\n", d, $1, 1/f}' > out/list-$$.txt
nice -n 10 ffmpeg -y -v error -r $F -f concat -safe 0 -i out/list-$$.txt -i "$S" -map 0:v -map 1:a -fps_mode cfr -r $F -c:v libx264 -preset slow -crf $C -threads 16 -profile:v high -pix_fmt yuv420p -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 320k -movflags +faststart -t $(PYTHONPATH=src python3 -c 'import film; print(film.SECONDS)') "$O.part.mp4" && mv "$O.part.mp4" "$O"
rm -f out/list-$$.txt; ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -show_entries format=duration,size,bit_rate -of compact "$O"
