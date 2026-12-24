#!/bin/bash
# final.sh A|B [drawings at the same time] : the whole film
# Draws all 984 pictures anew at 2560x1440 with 24 samples, checks them, encodes and adds the chosen mix. Safe to start again: finished pictures are kept.
# TEST=t0:t1 draws only that part into tmp/final_test.
command -v gpu > /dev/null || { gpu() { "$@"; }; export -f gpu; }          # gpu and room were the queues of the shared machine
command -v room > /dev/null || room() { shift; "$@"; }
set -u; cd /root/work/anime; M=${1:?A or B}; P=${2:-3}; [ -s sound/out/mix_$M.wav ] || { echo "no mix $M"; exit 1; }
D=tmp/final; CUTS="0 1.625 3.2 4.75 6.5 7.8 9.2 11.0 12.5 14.1 15.8 17.7 19.3 20.9 22.1 24.5 25.8 27.2 28.5 29.9 32.3 33.8 35.4 37.0 38.5 39.75 41"
[ -n "${TEST:-}" ] && { D=tmp/final_test; CUTS="${TEST/:/ }"; }
mkdir -p $D/log; S=$SECONDS
pairs() { set -- $CUTS; while [ $# -gt 1 ]; do echo "$1 $2"; shift; done; }
draw() { pairs | WHO=anime xargs -P $P -L 1 bash -c 'gpu blender -b --factory-startup -t 8 --python-exit-code 3 -P src/stage.py -- play '$D' $0 $1 pct=100 spp=24 step=1 res=2560x1440 q=96 > '$D'/log/$0.txt 2>&1; echo "$0 $1 code $? $(date +%T)" >> '$D'/log/done.txt'; }
check() { WHO=anime room 3 nice -n 15 python3 - $D $CUTS <<'P'
import sys, os
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
d, c = sys.argv[1], [float(x) for x in sys.argv[2:]]
fs = range(int(round(c[0]*24)), int(round(c[-1]*24)))
def bad(f):
    p = f'{d}/f_{f:04d}.jpg'
    try:
        im = Image.open(p); assert im.size == (2560, 1440); im.draft('L', (640, 360)); a = np.asarray(im.convert('L'), float); assert a.mean() > 6 and (a.std() > 4 or a.mean() > 200)
    except Exception as e:
        if os.path.exists(p): os.rename(p, p + '.bad')
        return f
with ThreadPoolExecutor(8) as x: b = [f for f in x.map(bad, fs) if f is not None]
print(len(fs), 'pictures wanted, missing or bad:', b); sys.exit(bool(b))
P
}
for n in 1 2 3; do draw; check && ok=1 && break; done
[ "${ok:-}" ] || { echo "STOPPED: pictures missing"; exit 2; }
echo "drawn in $((SECONDS-S)) s"
F=$(ls $D/f_*.jpg | head -1 | sed 's/.*f_0*\([0-9]\+\).jpg/\1/'); O=$D/anime_remake_1440p_$M.mp4
WHO=anime room 3 nice -n 15 ffmpeg -y -loglevel error -threads 24 -framerate 24 -start_number $F -i $D/f_%04d.jpg -ss $(python3 -c "print($F/24)") -i sound/out/mix_$M.wav -map 0:v -map 1:a \
 -vf scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset slow -tune animation -crf 14 -maxrate 50M -bufsize 100M -g 48 \
 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 320k -shortest -movflags +faststart $O || exit 3
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration,bit_rate -of csv=p=0 $O; md5sum $O; echo "DONE in $((SECONDS-S)) s"
