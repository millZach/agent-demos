#!/usr/bin/env bash
# The finished film: 1,800 frames, then the MP4. It can be stopped and started again, finished frames are kept.
# First: mkdir -p out && python tools/handpan.py out/sound-H.wav      Then: OIDN=<the lib folder of a Blender download for Linux> bash tools/final.sh [samples]
cd "$(dirname "$0")/.." || exit 1; python src/render.py --frames 0-1799 --size 1080x1920 --spp "${1:-160}" --out out/final || exit 1
ffmpeg -v error -y -framerate 60 -i out/final/f%04d.png -i out/sound-H.wav -t 30 -vf scale=out_color_matrix=bt709:out_range=tv -g 60 -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart out/final.mp4
