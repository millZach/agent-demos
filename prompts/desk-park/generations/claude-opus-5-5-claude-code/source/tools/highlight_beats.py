"""Exact beat times of the final chorus, and where it stops. Writes highlight_beats.json next to this file. usage: python tools/highlight_beats.py <the song as wav>"""
import json, sys, numpy as np
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import stft
sr, x = wavfile.read(sys.argv[1]); x = x.astype(np.float32) / 32768
hop = 64; fr = sr / hop; _, t, S = stft(x, sr, nperseg=512, noverlap=512 - hop); M = np.log1p(200 * np.abs(S)); fl = np.maximum(0, np.diff(M, axis=1))
on = fl.sum(0) + 2 * fl[1:5].sum(0); on = np.maximum(0, on - np.convolve(on, np.ones(171) / 171, "same")); on /= on.std(); on = np.convolve(on, np.hanning(9) / 4, "same")
a, b = int(92 * fr), int(115.2 * fr); o = on[a:b]; P = 60 / 172.0 * fr
score, back = o.copy(), np.full(len(o), -1)
for i in range(len(o)):  # the best chain of beats about a beat apart
    lo, hi = int(i - 1.12 * P), int(i - 0.88 * P)
    if lo < 0: continue
    g = np.arange(lo, hi + 1); c = score[lo:hi + 1] - 60 * np.log((i - g) / P) ** 2 * 8; k = int(c.argmax())
    if c[k] > 0: score[i] += c[k]; back[i] = g[k]
i = len(o) - int(0.5 * fr) + int(score[-int(0.5 * fr):].argmax()); beats = []
while i >= 0: beats.append((i + a) / fr); i = back[i]
beats = np.array(beats[::-1])
bass = fl[1:6].sum(0); st = [on[int((q - .03) * fr):int((q + .03) * fr)].max() for q in beats]; bs = [bass[int((q - .03) * fr):int((q + .03) * fr)].max() for q in beats]
for k, q in enumerate(beats): print(f"{k:3d} {q:8.3f} step {q - beats[k - 1] if k else 0:.3f} hit {st[k]:.1f} bass {bs[k]:.1f}")
json.dump([round(float(q), 4) for q in beats], open(Path(__file__).with_name("highlight_beats.json"), "w"))
e = lambda q: 20 * np.log10(np.sqrt((x[int(q * sr):int((q + .02) * sr)] ** 2).mean()) + 1e-9)
print("end:", " ".join(f"{q:.2f}:{e(q):.0f}" for q in np.arange(114.2, 115.4, .04)))
