"""python check_effects.py [file] : is every listed event really there at its time? For each cue: how far the level jumps (dB, best band) within 60 ms around it. Also clicks and loudness, and pictures look/fx_*.jpg"""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from PIL import Image, ImageDraw
p = sys.argv[1] if len(sys.argv) > 1 else 'out/effects.wav'; y, SR = sf.read(p, dtype='float32'); C = json.load(open('out/cues.json')); y = np.pad(y, ((0, max(0, int(54.2 * SR) - len(y))), (0, 0))); m = y.mean(1); B = {}
for n, lo, hi in (('low', 35, 200), ('mid', 200, 1500), ('high', 1500, 6000), ('top', 6000, 15000)): z = sosfilt(butter(3, [lo, hi], 'band', fs=SR, output='sos'), m); h = SR // 200; B[n] = 10 * np.log10((z[:len(z) // h * h] ** 2).reshape(-1, h).mean(1) + 1e-10)
al = 10 * np.log10((m[:len(m) // h * h] ** 2).reshape(-1, h).mean(1) + 1e-10); weak = []; by = {}
for n, t, w in C:
    i = int(t * 200); j = {b: v[max(0, i - 6):i + 10].max() - np.median(v[max(0, i - 40):max(1, i - 6)]) for b, v in B.items()}; b = max(j, key=j.get); by.setdefault(n, []).append((t, b, round(float(j[b])), round(float(al[max(0, i - 4):i + 20].max()))))
    if w == 'hit' and j[b] < 6: weak.append((n, t, round(float(j[b]), 1)))
for n, v in by.items(): print(f'{n:16s}', ' '.join(f'{t:.2f}:{b}+{d}/{a}' for t, b, d, a in v))
print('WEAK (<6 dB):', weak or 'none'); d = np.abs(np.diff(y, axis=0)).max(1); q = np.argsort(-d)[:400]; k = []
for i in q:
    if all(abs(i - j) > 4800 for j in k): k.append(int(i))
print('steepest steps:', ' '.join(f'{i / SR:.3f}:{d[i]:.2f}' for i in k[:8])); print('peak', np.abs(y).max().round(3), 'full-scale samples', int((np.abs(y) > .985).sum()), 'dc', y.mean(0).round(5), 'length', len(y) / SR)
W, H = 1600, 230; f = np.fft.rfftfreq(4096, 1 / SR); fy = np.geomspace(16000, 35, H); ix = np.searchsorted(f, fy); im = Image.new('RGB', (W, (H + 34) * 4)); dr = ImageDraw.Draw(im); T = 13.5
for r in range(4):
    c = ((r * T + np.arange(W) / W * T) * SR).astype(int); S = np.stack([np.abs(np.fft.rfft(np.pad(m, 2048)[i:i + 4096] * np.hanning(4096)))[ix] for i in c], 1); L = np.clip((20 * np.log10(S + 1e-6) + 45) / 80, 0, 1); rgb = np.stack([L, L ** 1.8, .6 * L ** .6 * (1 - L) + L ** 3], -1); y0 = r * (H + 34); im.paste(Image.fromarray((rgb * 255).astype(np.uint8)), (0, y0 + 17)); e = al[np.clip((c / h).astype(int), 0, len(al) - 1)]; dr.line([(i, y0 + 17 + H - (max(v, -70) + 70) * H / 75) for i, v in enumerate(e)], fill=(90, 255, 120))
    for s in range(int(r * T), int((r + 1) * T) + 1): dr.text(((s - r * T) / T * W, y0 + H + 19), str(s), fill=(255, 255, 255))
    last = -99
    for n, t, w in C:
        x = (t - r * T) / T * W
        if 0 <= x < W:
            dr.line([(x, y0 + 14), (x, y0 + 26)], fill=(255, 220, 90))
            if x - last > 46: dr.text((x, y0 + 2), n[:9], fill=(255, 220, 90)); last = x
im.save('look/' + p.split('/')[-1][:-4] + '.jpg', quality=70)
