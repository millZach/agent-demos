#!/usr/bin/env bash
# Measures a finished highlight MP4 and cuts the review strips from it.
#
#   tools/verify-film.sh <film.mp4> <camera-track.json> <strips-dir> [smoothness.json]
#
# Prints the streams, the box order (fast start), frame timing, GOP type, loudness, true peak,
# silences, clipping, the loop seam and the smoothness audit. Strips are PNG contact sheets of every
# shot, every cut, the flash into the end card and the loop's two ends.
set -euo pipefail
F=$1 CAM=$2 OUT=$3 JSON=${4:-}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"
ff() { ffmpeg -hide_banner -nostats "$@"; }

echo "== file"
stat -c '%s bytes' "$F"
sha256sum "$F" | cut -d' ' -f1

echo "== streams"
ffprobe -v error -show_entries stream=index,codec_name,profile,level,pix_fmt,width,height,field_order,r_frame_rate,avg_frame_rate,nb_frames,duration,sample_rate,channels,bit_rate,color_space,color_range \
  -show_entries format=duration,size,bit_rate -of json "$F" | python3 -c '
import json, sys
d = json.load(sys.stdin)
for s in d["streams"]: print(s)
print(d["format"])'

echo "== box order (moov must come before mdat)"
python3 - "$F" <<'EOF'
import struct, sys
f = open(sys.argv[1], 'rb'); pos = 0; order = []
while True:
    h = f.read(8)
    if len(h) < 8: break
    size, kind = struct.unpack('>I4s', h)
    if size == 1: size = struct.unpack('>Q', f.read(8))[0]
    order.append(kind.decode()); pos += size; f.seek(pos)
print(order, 'FAST START' if order.index('moov') < order.index('mdat') else 'NOT FAST START')
EOF

echo "== frame timing"
ffprobe -v error -select_streams v:0 -show_entries packet=pts_time,flags -of csv=p=0 "$F" | python3 -c '
import sys
rows = [l.strip().split(",") for l in sys.stdin if l.strip()]
pts = sorted(float(r[0]) for r in rows)
gaps = [b - a for a, b in zip(pts, pts[1:])]
keys = sum(1 for r in rows if r[1].startswith("K"))
print("frames %d, first %.6f, last %.6f, gap %.3f to %.3f ms, keyframes %d" % (len(pts), pts[0], pts[-1], min(gaps) * 1e3, max(gaps) * 1e3, keys))'
head -c 4000000 "$F" | strings -n 8 | grep -o 'open_gop=[01]' | head -1 || echo "open_gop setting not found in the stream"

echo "== loudness and true peak"
ff -i "$F" -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -A14 'Summary:' | grep -E ' I:|LRA:|Peak:'
echo "silences of 100 ms or more below -50 dB: $(ff -i "$F" -map 0:a -af silencedetect=noise=-50dB:d=0.1 -f null - 2>&1 | grep -c silence_start || true)"
ff -i "$F" -map 0:a -af astats=metadata=0:measure_perchannel=none -f null - 2>&1 | grep -E 'Peak level dB|Flat factor|\] Peak count' | sed 's/^.*\] //'

echo "== loop seam (mean absolute luma change between neighbouring frames)"
ff -loglevel error -i "$F" -vf "select='lte(n,1)+gte(n,1198)',scale=270:338,format=gray" -fps_mode passthrough -f rawvideo - | python3 -c '
import sys
import numpy as np
a = np.frombuffer(sys.stdin.buffer.read(), np.uint8).reshape(4, 338, 270).astype(float)
first, second, before_last, last = a
print("last-1 to last %.2f | last to first (the seam) %.2f | first to second %.2f" % (
    abs(last - before_last).mean(), abs(first - last).mean(), abs(second - first).mean()))'

echo "== smoothness"
python3 -B "$HERE/smoothness-audit.py" "$F" --cuts 210,419,576,734,943,1074 --camera "$CAM" ${JSON:+--json "$JSON"} \
  | grep -E 'frames=|duplicate|stutter frames|camera jumps|cam f|luminance events|verdict' | cut -c1-200 \
  || echo "SMOOTHNESS AUDIT FAILED (run tools/smoothness-audit.py for the detail)"

echo "== strips in $OUT"
strip() { ff -loglevel error -y -i "$F" -vf "select='$2',scale=$3,tile=$4:padding=3" -frames:v 1 -update 1 "$OUT/$1.png"; }
strip s1-dogfight "lt(n,210)*not(mod(n,10))" 270:338 7x3
strip s2-fleet-roster "gte(n,210)*lt(n,576)*not(mod(n-210,13))" 270:338 7x5
strip s3-rift-run "gte(n,576)*lt(n,943)*not(mod(n-576,11))" 270:338 7x5
strip s4-det-end "gte(n,943)*not(mod(n-943,8))" 270:338 7x5
strip cuts "between(n,207,212)+between(n,416,421)+between(n,573,578)+between(n,731,736)+between(n,940,945)" 300:375 6x5
strip det-to-end "between(n,1068,1081)" 300:375 7x2
strip loop-tail "gte(n,1194)" 360:450 6x1
strip loop-head "lte(n,5)" 360:450 6x1
ls "$OUT"
