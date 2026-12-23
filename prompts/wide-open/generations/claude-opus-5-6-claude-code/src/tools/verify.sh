#!/bin/bash
# verify.sh FILM.mp4 [frames]      size, rate, number of pictures, length, colour tags, sound, plays to the end without an error, loudness, md5
f=$1; n=${2:-6442}
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_frames,duration,bit_rate,color_space,color_transfer,color_primaries,color_range -of default=nw=1 "$f" | tr '\n' ' '; echo
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,duration,bit_rate -of default=nw=1 "$f" | tr '\n' ' '; echo
ffprobe -v error -show_entries format=duration,size,bit_rate,start_time -of default=nw=1 "$f" | tr '\n' ' '; echo
( e=$(ffmpeg -v error -nostats -threads 16 -i "$f" -map 0:v -f null - 2>&1 | head -5); echo "video decodes to the end: ${e:-no error}" ) &
( ffmpeg -nostats -hide_banner -i "$f" -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -E '^ +(I|LRA|Peak):' | tr -s ' ' | tr '\n' ' '; echo ) &
( c=$(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$f"); echo "pictures in the file: $c, wanted $n" ) &
( md5sum "$f" ) & wait
