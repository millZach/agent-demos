"""List attacks (time, strength, place in eighths of the asked grid). python tools/onsets.py file bpm from to"""
import sys; sys.path.insert(0, 'tools'); from ears import *
f, bpm, a, b = sys.argv[1], *map(float, sys.argv[2:5]); m = load(f, 1)[:, 0]; n, h = 512, 48; m = m[int(a * SR):int(b * SR)]; S = spec(m, n, h); fr = np.fft.rfftfreq(n, 1 / SR); L = np.log1p(3 * S); o = np.r_[np.zeros(3), np.maximum(L[3:] - L[:-3], 0)[:, fr > 500].mean(1)]; o = gaussian_filter1d(o, 2); q = 60 / bpm / 4; out = []; w = 60
for i in range(w, len(o) - w):
    if o[i] == o[i - w:i + w + 1].max() and o[i] > np.median(o) + .12 * (np.percentile(o, 99.7) - np.median(o)): t = a + i * h / SR; k = round(t / q); out.append(f'{k // 16}.{k % 16:02d}{(t - k * q) * 1000:+4.0f}({o[i] / np.percentile(o, 99.7):.1f})')
print(f, a, b); [print('  ' + ' '.join(out[i:i + 12])) for i in range(0, len(out), 12)]
