#!/bin/bash
set -e
./blender.sh background src/playblast.py >build/video.log 2>&1
ffmpeg -loglevel error -framerate 30 -i views/glb/step%04d.png -vf 'loop=loop=2:size=32:start=0,setpts=N/(30*TB)' -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart -y views/walk.mp4
ffprobe -v error -show_entries stream=width,height,duration,nb_frames,r_frame_rate views/walk.mp4
