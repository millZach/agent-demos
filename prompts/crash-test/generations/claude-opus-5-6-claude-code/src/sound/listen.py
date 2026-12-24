"""python sound/listen.py <folder> [names ...]   what is in the Astra sounds, by numbers and pictures: attacks (second:loudness), level, share of low/mid/high, silence between blows, clipping; look: listen.jpg with a spectrogram of each"""
import sys, glob, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from scipy.ndimage import gaussian_filter1d
from PIL import Image, ImageDraw
d = sys.argv[1]; F = sorted(f for f in glob.glob(d + '/[a-e]*.wav') if len(sys.argv) < 3 or any(os.path.basename(f).startswith(n) for n in sys.argv[2:])); W, H = 900, 130; im = Image.new('RGB', (W * 2, (H + 16) * ((len(F) + 1) // 2))); dr = ImageDraw.Draw(im)
for q, f in enumerate(F):
    x, sr = sf.read(f, dtype='float32', always_2d=True); m = x.mean(1); h = sr // 200; e = np.abs(x[:len(x) // h * h]).max(1).reshape(-1, h).max(1); L = 20 * np.log10(gaussian_filter1d(e, .8) + 1e-5); r = L - np.minimum.reduce([np.roll(L, j) for j in range(2, 9)]); fl = np.percentile(L, 30); o = []
    for i in np.argsort(-L):
        if L[i] < max(fl + 6, L.max() - 34) or len(o) > 60: break
        if r[max(0, i - 3):i + 2].max() > 7 and all(abs(i - j) > 24 for j in o): o.append(int(i))
    big = sorted(i for i in o if L[i] > L.max() - 14); b = [20 * np.log10(np.sqrt((sosfilt(butter(3, k, 'band', fs=sr, output='sos'), m) ** 2).mean()) + 1e-7) for k in ([30, 150], [150, 1000], [1000, 5000], [5000, 16000])]; n = os.path.basename(f)[:-4]; mono = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]) if x.shape[1] == 2 else 1
    print(f'{n:20s} {len(x) / sr:5.1f} s peak {20 * np.log10(np.abs(x).max() + 1e-9):5.1f} dB, floor {fl:4.0f}, low/mid/high/top ' + ' '.join(f'{v:4.0f}' for v in b) + f', L/R alike {mono:.2f}, clipped {(np.abs(x) > .999).sum()}, attacks {len(o)}, strong: ' + ' '.join(f'{i / 200:.2f}:{L[i]:.0f}' for i in big)[:230])
    n2 = 2048; fy = np.geomspace(16000, 35, H); ix = np.searchsorted(np.fft.rfftfreq(n2, 1 / sr), fy); c = (np.arange(W) / W * len(m)).astype(int); P = np.pad(m, n2); S = np.stack([np.abs(np.fft.rfft(P[i + n2 // 2:i + n2 // 2 + n2] * np.hanning(n2)))[ix] for i in c], 1); Q = np.clip((20 * np.log10(S / (S.max() + 1e-9) + 1e-6) + 70) / 70, 0, 1); rgb = np.stack([Q, Q ** 1.8, .6 * Q ** .6 * (1 - Q) + Q ** 3], -1); y0, x0 = q // 2 * (H + 16), q % 2 * W; im.paste(Image.fromarray((rgb * 255).astype(np.uint8)), (x0, y0 + 16)); dr.text((x0 + 4, y0 + 2), f'{n}  {len(x) / sr:.0f} s', fill=(255, 230, 90))
    for s in range(int(len(x) / sr) + 1): dr.line([(x0 + s * sr / len(x) * W, y0 + H + 10), (x0 + s * sr / len(x) * W, y0 + H + 16)], fill=(255, 255, 255))
im.save(d + '/listen.jpg', quality=80)
