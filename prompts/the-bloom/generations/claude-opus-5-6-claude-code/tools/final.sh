#!/usr/bin/env bash
# The finished film: 1,200 frames in Blender, in pieces of 50, then the MP4. bash tools/final.sh <soundtrack.wav, made by tools/sound.py>
cd "$(dirname "$0")/.." || exit 1
for a in $(seq 0 50 1199); do [ -s "out/final/f$(printf %04d $((a + 49))).png" ] || blender -b --factory-startup --python-exit-code 1 --python src/film.py -- --out out/final --frames $a-$((a + 49)) --size 1080x1920 --samples 64 || exit 1; done
ffmpeg -v error -y -framerate 60 -i out/final/f%04d.png -i "$1" -t 20 -vf scale=out_color_matrix=bt709:out_range=tv -g 60 -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart out/final.mp4
