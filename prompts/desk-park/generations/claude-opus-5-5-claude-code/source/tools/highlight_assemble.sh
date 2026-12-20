#!/bin/bash
# Frames, caption and sound into the finished film. usage: bash tools/highlight_assemble.sh <folder of frames/, caption.png and mix.wav> <out.mp4>    from the project folder
set -e -o pipefail
D="$1"; OUT="$2"; N=$(ls "$D/frames" | wc -l); [ "$N" = 1200 ] || { echo "there are $N frames, not 1200"; exit 1; }
# loudness: -14 LUFS, peaks under -1 dB. Measured first, then one steady gain and a limiter, so that quiet and loud keep their distance
I=$(ffmpeg -hide_banner -nostats -i "$D/mix.wav" -af ebur128=peak=true -f null - 2>&1 | awk '/I:/{v=$2} END{print v}'); G=$(python -c "print(round(-14.0 - ($I) + float('${TRIM:-0}'), 2))"); echo "mix is $I LUFS, gain $G dB"
ffmpeg -v error -y -framerate 60 -i "$D/frames/%05d.jpg" -loop 1 -framerate 60 -i "$D/caption.png" -i "$D/mix.wav" -filter_complex "[0]scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1]format=rgba,fade=in:st=17.75:d=0.3:alpha=1,scale=in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuva420p[c];[v][c]overlay=0:0:shortest=1:enable='gte(t,17.7)',format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[o];[2]volume=${G}dB,alimiter=limit=0.84:attack=1:release=60:level=false:latency=true,aresample=48000[a]" \
  -map "[o]" -map "[a]" -frames:v 1200 -t 20 -c:v libx264 -preset slow -crf 16 -maxrate 14M -bufsize 20M -profile:v high -level 4.2 -bf 2 -g 120 -c:a aac -b:a 256k -movflags +faststart -metadata title="Desk Park" "$OUT"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,color_space,color_range -show_entries format=duration,size,bit_rate -of default=nw=1 "$OUT" | tr '\n' ' '; echo
ffmpeg -hide_banner -nostats -i "$OUT" -af ebur128=peak=true:framelog=quiet -f null - 2>&1 | awk '/I:|LRA:|Peak:/' | tr '\n' ' '; echo
