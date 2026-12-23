#!/bin/bash
# A small moving test through our eyes: film.sh name from to step [WxH] [spp]   -> look/hands/<name>.jpg (sheet) and <name>.mp4 (at true speed). SHOT, HIM, TEE, JOB as in shot.sh
cd /root/work/wideopen; n=$1; mkdir -p look/hands/mov_$n; rm -f look/hands/mov_$n/*.jpg; OUT=look/hands/mov_$n SHOT=${SHOT:-real} bash hands/shot.sh film ${5:-640x360} ${6:-16} mov:$2:$3:$4 | grep -E "Error|line|READY" 
py/bin/python - "$n" "$2" "$4" <<'P'
import glob, sys, math
from PIL import Image, ImageDraw
n, a, d = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); F = sorted(glob.glob(f"look/hands/mov_{n}/*.jpg")); c = 6; w, h = 320, 180; W = Image.new("RGB", (c * w, math.ceil(len(F) / c) * h))
for i, f in enumerate(F):
    q = Image.open(f).convert("RGB").resize((w, h)); ImageDraw.Draw(q).text((5, 4), f"{a + i * d:.2f}", fill=(255, 255, 90)); W.paste(q, (i % c * w, i // c * h))
W.save(f"look/hands/{n}.jpg", quality=88); print(len(F), "frames")
P
ffmpeg -v error -y -framerate $(python3 -c "print(1/$4)") -pattern_type glob -i "look/hands/mov_$n/*.jpg" -c:v libx264 -pix_fmt yuv420p -crf 20 look/hands/$n.mp4 && ls -la look/hands/$n.mp4 | cut -c20-
