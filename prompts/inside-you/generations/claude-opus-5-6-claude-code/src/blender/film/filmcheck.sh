#!/bin/bash
# filmcheck.sh <30|60> [" v2"]: looks at the finished film on the machine. Decodes everything, compares the sound with the mix, makes sheets: whole (1 a second) and strips round every joint
cd /root/work/insideyou; F="film/film/Inside You 1440p$1$2.mp4"; O="tmp/check$1${2// /}"; mkdir -p $O; ls -la "$F"
( ffmpeg -v error -i "$F" -f null - 2> $O/errors.txt < /dev/null; echo "decoding errors: $(wc -l < $O/errors.txt)" ) &
( ffprobe -v error -count_packets -show_entries stream=codec_name,width,height,avg_frame_rate,nb_read_packets,duration,pix_fmt,color_space -of csv=p=0 "$F" ) &
( ffmpeg -v info -i "$F" -vn -af ebur128=peak=true -f null - 2>&1 < /dev/null | tail -n 12 | grep -E "I:|Peak:" | tr "\n" " "; echo ) &
( ffmpeg -y -v error -i "$F" -vn -ar 48000 -ac 2 $O/s.wav < /dev/null; .venv/bin/python - $O/s.wav <<P
import sys, numpy as np; from scipy.io import wavfile
r, a = wavfile.read(sys.argv[1]); q, b = wavfile.read('film/mix_B3.wav'); f = lambda x: (x / (np.iinfo(x.dtype).max if x.dtype.kind == 'i' else 1)).mean(1); a, b = f(a), f(b); n = min(len(a), len(b)); A = np.fft.rfft(a[:n], 2 * n); B = np.fft.rfft(b[:n], 2 * n); c = np.fft.irfft(A * B.conj()); k = int(np.argmax(c)); k = k - 2 * n if k > n else k; m = min(len(a) - max(k, 0), len(b)) - 10; x, y = a[max(k, 0):][:m], b[max(-k, 0):][:m]
print('sound against the mix: rate', r, q, 'shift', round(k / r * 1000, 2), 'ms, alike', round(float(np.corrcoef(x[:m], y[:m])[0, 1]), 5), 'length', round(len(a) / r, 3))
P
) &
( ffmpeg -y -v error -i "$F" -vf "fps=1,scale=512:-1,tile=6x5" -frames:v 1 -q:v 4 $O/whole.jpg < /dev/null ) &
i=0; for t in 4.10 10.10 14.00 18.00 21.00 25.75; do i=$((i+1)); ( ffmpeg -y -v error -ss $t -i "$F" -vf "fps=10,scale=512:-1,tile=6x1" -frames:v 1 -q:v 4 $O/strip$i.jpg < /dev/null ) & done; wait
ffmpeg -y -v error -i $O/strip1.jpg -i $O/strip2.jpg -i $O/strip3.jpg -i $O/strip4.jpg -i $O/strip5.jpg -i $O/strip6.jpg -filter_complex vstack=6 -q:v 4 $O/strips.jpg < /dev/null; ls -la $O/*.jpg | cut -c20-100
