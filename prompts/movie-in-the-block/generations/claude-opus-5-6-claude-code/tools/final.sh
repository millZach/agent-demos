#!/usr/bin/env bash
# The finished film: 1,440 frames in pieces of 180, then the MP4. It can be stopped and started again, finished frames are kept.
# First: mkdir -p out && python tools/sound.py out/sound      Then: OIDN=<the lib folder of a Blender download for Linux> bash tools/final.sh [samples]
cd "$(dirname "$0")/.." || exit 1; s=${1:-160}; o=out/final; mkdir -p $o
for a in $(seq 0 180 1439); do python src/render.py --frames $a-$((a + 179)) --size 1080x1920 --spp "$s" --out $o --win 1080 || exit 1; done
for i in $(seq 60 1439) $(seq 0 59); do printf "file 'f%04d.png'\n" $i; done > $o/list.txt      # the video begins with frame 60 of the loop, the soundtrack is already shifted the same way
ffmpeg -v error -y -r 60 -f concat -safe 0 -i $o/list.txt -i out/sound-both.wav -r 60 -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart out/final.mp4
