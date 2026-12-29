#!/bin/bash
set -e
ffmpeg -hide_banner -loglevel error -y -framerate 24 -i tests/frames/stride%02d.png -c:v libx264 -crf 16 -pix_fmt yuv420p -threads 4 -preset fast tests/cycle.mp4
ffmpeg -hide_banner -loglevel error -y -stream_loop 5 -i tests/cycle.mp4 -c:v copy -movflags +faststart tests/walk.mp4
ffprobe -loglevel error -show_entries format=duration,size -show_entries stream=codec_name,width,height,nb_frames tests/walk.mp4
