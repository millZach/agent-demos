#!/bin/bash
# preview.sh <blend> <first:last:step> <tag> <fps> [shot args]   small moving preview on a card
cd /root/work/alice; b=$1; r=$2; t=$3; fps=$4; shift 4; rm -rf tmp/drs_pv_$t; mkdir -p tmp/drs_pv_$t
bash src/dress/card.sh tmp/drs_pv_$t/p.png --blend $b --f $r --res 640x360 --spp 16 "$@" | tail -1
ffmpeg -y -loglevel error -framerate $fps -pattern_type glob -i "tmp/drs_pv_$t/*.png" -c:v libx264 -crf 20 -pix_fmt yuv420p out/dress/$t.mp4; ls -la out/dress/$t.mp4
/root/tools/py/bin/python - "$t" <<'P'
import sys, glob
from PIL import Image
f = sorted(glob.glob('tmp/drs_pv_%s/*.png' % sys.argv[1])); f = f[::max(1, len(f) // 20)][:20]; s = Image.new('RGB', (5 * 390, 4 * 222))
for i, x in enumerate(f): s.paste(Image.open(x).convert('RGB').resize((386, 217)), (i % 5 * 390, i // 5 * 222))
s.save('out/dress/%s_strip.png' % sys.argv[1])
P
