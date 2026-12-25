#!/bin/bash
# join_final.sh (farm, in lead/): all 2892 finished pictures + score C -> Hold_Still_1440p60.mp4. Refuses if a picture is missing or damaged
cd /root/work/holdstill/lead || exit 1; ../py/bin/python - <<'P' || exit 1
import cv2, sys
from multiprocessing.pool import ThreadPool as T
def f(n):
    q = cv2.imread(f"out/fnf/{n:06d}.jpg", cv2.IMREAD_REDUCED_COLOR_4); return n if q is None or q.shape[:2] != (360, 640) or q.std() < 2 else None
b = [n for n in T(12).map(f, range(2892)) if n is not None]; print("bad or missing", len(b), b[:20]); sys.exit(bool(b))
P
mkdir -p out/final; WHO=holdstill nice -n 5 ffmpeg -y -v error -framerate 60 -start_number 0 -i out/fnf/%06d.jpg -i ../sound_final/mix_C.wav -frames:v 2892 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 16 -profile:v high -threads 16 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 320k -movflags +faststart out/final/Hold_Still_1440p60.mp4 && ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of csv out/final/Hold_Still_1440p60.mp4 && ls -la out/final && md5sum out/final/Hold_Still_1440p60.mp4 && echo JOINED
