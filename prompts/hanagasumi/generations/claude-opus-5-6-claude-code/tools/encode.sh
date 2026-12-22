#!/usr/bin/env bash
# Frames plus music to MP4. Usage: bash tools/encode.sh <frame dir> <music.mp3> <music trim in seconds> <out.mp4> [crf]
cd "$(dirname "$0")/.." || exit 1
ffmpeg -v error -y -framerate 30 -start_number 0 -i "$1/f%04d.png" -ss "$(printf %.3f "$3")" -i "$2" -t 20 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -af "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=19.0:d=1.0:curve=qsin" \
 -c:v libx264 -preset slow -crf "${5:-16}" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$4" && ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact "$4"
