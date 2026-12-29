"""Checks a folder of finished pictures (python3, no Blender): check_clip.py <folder> <first> <last>
missing or broken files, brightness steps, even/odd flicker, single wrong pictures. Prints OK or the frames to look at."""
import sys, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = list(range(a, b + 1))
def small(f):
    try:
        im = Image.open(f'{d}/{f:05d}.png').convert('RGB'); im.load(); return np.asarray(im.resize((96, 54), Image.BOX), float)
    except Exception as e: return None
with ThreadPoolExecutor(8) as ex: P = list(ex.map(small, F))
bad = [f for f, p in zip(F, P) if p is None]
print('missing or broken:', bad or 'none')
G = [(f, p) for f, p in zip(F, P) if p is not None]; X = np.stack([p for _, p in G]); f = np.array([q for q, _ in G])
m = X.mean((1, 2, 3)); s2 = np.abs(m[1:-1] - (m[:-2] + m[2:]) / 2); i = s2.argsort()[::-1][:4]
print('brightness', m.min().round(1), 'to', m.max().round(1), ' largest single step out of line', [(int(f[k + 1]), s2[k].round(2)) for k in i])
e = m[1:-1] - (m[:-2] + m[2:]) / 2; sg = np.where(f[1:-1] % 2 == 0, 1, -1); print('even/odd flicker of the whole picture', np.abs((e * sg).mean()).round(3), '(noise', e.std().round(3), ')')
# a wrong single picture is one whose places differ from both neighbours far more than the same places do in the pictures around it
b2 = np.abs(X[1:-1] - (X[:-2] + X[2:]) / 2).mean(3); n = len(b2)
r = np.zeros(n); at = np.zeros(n, int)
for k in range(n):
    N = [j for j in range(max(0, k - 5), min(n, k + 6)) if abs(j - k) > 1]
    q = b2[k] / (np.percentile(b2[N], 80, 0) + 2.5); r[k] = np.sort(q.ravel())[-5]; at[k] = q.argmax()   # 5th largest: at least five places
i = r.argsort()[::-1][:6]
print('single pictures unlike their neighbours (above 2 look at them):', [(int(f[k + 1]), r[k].round(2), [int(q) for q in np.unravel_index(at[k], b2[k].shape)][::-1]) for k in i], ' typical', np.median(r).round(2))
print('black or white pictures:', [int(q) for q, v in zip(f, m) if v < 8 or v > 235] or 'none')
