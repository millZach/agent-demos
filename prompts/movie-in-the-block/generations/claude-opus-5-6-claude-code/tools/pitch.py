"""True pitch, length and loudness of every recorded note, saved for the score. python tools/pitch.py <out.json> <files>"""
import json, subprocess, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
SR = 48000; N = 'C C# D D# E F F# G G# A A# B'.split()
def one(f):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').astype(float); e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, 'same')); on = int(np.argmax(e > .1 * e.max())); s = x[on + SR // 4:on + SR // 4 + SR]; s = s * np.hanning(len(s)); A = np.abs(np.fft.rfft(s, 1 << 19)); fr = np.fft.rfftfreq(1 << 19, 1 / SR); best = (0, 0)
    for m in np.arange(22, 100, .1):      # the note whose overtones hold the most
        g = 440 * 2 ** ((m - 69) / 12); w = 0
        for h in range(1, 9): q = g * h; i = int(q / fr[1]); d = max(int(q * .006 / fr[1]), 2); w += np.log1p(A[max(i - d, 0):i + d].max() / A.max() * 200) / h ** .55 if q < 20000 else 0
        if w > best[0]: best = (w, m)
    m = best[1]; pk = []      # fine tuning from the strongest overtones
    for h in range(1, 6): q = 440 * 2 ** ((m - 69) / 12) * h; lo, hi = int(q * .985 / fr[1]), int(q * 1.015 / fr[1]); k = lo + int(np.argmax(A[lo:hi])); pk.append((A[k], fr[k] / h))
    f0 = max(pk)[1]; m = 69 + 12 * np.log2(f0 / 440); return f.split('/')[-1], dict(midi=round(float(m), 2), name=N[int(round(m)) % 12] + str(int(round(m)) // 12 - 1), on=round(on / SR, 3), dur=round(len(x) / SR, 2), rms=round(float(20 * np.log10(np.sqrt((x[on:on + 2 * SR] ** 2).mean()) + 1e-9)), 1))
with ThreadPoolExecutor(4) as ex: R = dict(ex.map(one, sys.argv[2:]))
json.dump(R, open(sys.argv[1], 'w'), indent=0)
for k, v in R.items(): print(f"{k}: {v['name']} ({v['midi']}), starts {v['on']}, {v['dur']} s, {v['rms']} dB")
