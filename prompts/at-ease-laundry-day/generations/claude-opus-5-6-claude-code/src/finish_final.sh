#!/bin/bash
# finish_final.sh (on the pod): the final. film/f1440 (all 3828, whole) + glow in the glass -> film/f3 (links) -> 1440p60 with Astra's sound, and a 1080p60 for the phone -> whole-film checks
cd /work/atease; export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4; F=film/f1440; mkdir -p film/f3 film/f1440g tmp/fin; A=film/Laundry_Day_1440p60.mp4; B=film/Laundry_Day_1080p60.mp4
PYTHONPATH=pylib python3 - <<"P" || exit 1
import os, sys
from multiprocessing import Pool
from PIL import Image
def ok(g):
    try: i = Image.open(f'film/f1440/{g:05d}.png'); i.load(); return None if i.size == (2560, 1440) else (g, i.size)
    except Exception as e: return (g, type(e).__name__)
if __name__ == '__main__':
    with Pool(24) as p: b = [x for x in p.map(ok, range(1, 3829), 32) if x]
    print('pictures that are missing or broken:', b[:20] or 'none', len(b)); sys.exit(bool(b))
P
for ((g=1; g<=3828; g++)); do f=$(printf %05d $g).png; ln -sfn $PWD/$F/$f film/f3/$f; done
rm -f film/f1440g/*.png; PYTHONPATH=pylib nice python3 src/glint.py $F film/f1440g 3828 ${GF:-3560} 1 ${GX:-1007} ${GY:-551} | tail -4; for f in film/f1440g/*.png; do ln -sfn $PWD/$f film/f3/$(basename $f); done
( PRESET=slow CRF=${CB:-15} bash src/join3.sh film/f3 sound/rough2.wav $A 1 > tmp/fin/big.txt 2>&1; ffmpeg -v error -y -i $A -vf scale=1920:1080:flags=lanczos -c:v libx264 -preset slow -crf ${CS:-19} -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a copy -movflags +faststart $B )
cat tmp/fin/big.txt
( ffmpeg -hide_banner -nostats -i $A -vf blackdetect=d=.03:pix_th=.03,freezedetect=n=.0003:d=.05 -an -f null - 2>&1 | grep -E "black_|freeze_" | head -20 > tmp/fin/bf.txt ) & ( ffmpeg -hide_banner -nostats -i $A -vn -af volumedetect,ebur128=framelog=quiet:peak=true -f null - 2>&1 | grep -E "mean_volume|max_volume|I:|Peak:" > tmp/fin/vol.txt ) & ( ffmpeg -v error -i $B -f null - > tmp/fin/dec.txt 2>&1 ) & ( ffmpeg -v error -i $A -vn -ac 1 -ar 8000 -f f32le tmp/fin/a.f32 -y; ffmpeg -v error -i sound/rough2.wav -ac 1 -ar 8000 -f f32le tmp/fin/s.f32 -y; PYTHONPATH=pylib python3 -c "
import numpy as np
a, s = (np.fromfile('tmp/fin/%s.f32' % x, np.float32) for x in 'as'); print('sound lengths', len(a) / 8000, len(s) / 8000)
for t in (5, 18, 33, 47, 60):
    q = s[t * 8000:t * 8000 + 8000]; c = [float(np.dot(q, a[t * 8000 + d:t * 8000 + d + 8000])) for d in range(-400, 401)]; print('at', t, 's shift', (int(np.argmax(c)) - 400) / 8, 'ms')" > tmp/fin/sync.txt ) & wait
echo "black or frozen:"; cat tmp/fin/bf.txt; echo "sound:"; cat tmp/fin/vol.txt tmp/fin/sync.txt; echo "decoding errors:"; wc -l < tmp/fin/dec.txt; ffprobe -v error -show_entries stream=codec_name,nb_frames,duration,width,height,r_frame_rate -of csv=p=0 $B; ls -la $A $B; sha256sum $A $B; echo FINISH DONE
