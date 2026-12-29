"""Single wrong pictures in a moving film (python3, no Blender): check_jump.py <folder> <first> <last> [sheet.jpg]
Every picture is cut into blocks; each block looks for itself in the picture before and after (moved by up to 10 of 320 points). What
cannot be found again is new. A wrong picture has much more of it than the pictures around it. Rain is new in every picture, so only
the ratio to the neighbours counts."""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = list(range(a, b + 1, int(os.environ.get("STEP", 1)))); W, H, B, R = 320, 180, 20, 10
def load(f):
    im = Image.open(f'{d}/{f:05d}.png').convert('RGB'); im.draft('RGB', (W * 2, H * 2))
    return np.asarray(im.resize((W, H), Image.BOX).filter(ImageFilter.GaussianBlur(1.2)), np.float32)
def rest(p, q):
    """per block: smallest mean difference over all shifts"""
    best = np.full((H // B, W // B), 1e9, np.float32); Q = np.pad(q, ((R, R), (R, R), (0, 0)), 'edge')
    for y in range(0, 2 * R + 1):
        for x in range(0, 2 * R + 1):
            if (x + y) % 2 and max(abs(x - R), abs(y - R)) > 3: continue
            e = np.abs(p - Q[y:y + H, x:x + W]).mean(2).reshape(H // B, B, W // B, B).mean((1, 3)); np.minimum(best, e, out=best)
    return best
with ThreadPoolExecutor(12) as ex:
    P = list(ex.map(load, F)); n = len(P)
    E = np.stack(list(ex.map(lambda k: np.minimum(rest(P[k], P[k - 1]), rest(P[k], P[k + 1])) if 0 < k < n - 1 else np.zeros((H // B, W // B), np.float32), range(n))))
r = np.zeros(n)
for k in range(1, n - 1):
    N = [j for j in range(max(1, k - 6), min(n - 1, k + 7)) if j != k]
    q = E[k] / (np.percentile(E[N], 90, 0) + 1.); r[k] = np.sort(q.ravel())[-3]
i = r.argsort()[::-1][:8]
print('new things unlike the pictures around (1 = usual, above 1.6 look):', [(F[k], round(float(r[k]), 2), [int(v) * B * 8 for v in np.unravel_index((E[k] / (np.percentile(E[[j for j in range(max(1, k - 6), min(n - 1, k + 7)) if j != k]], 90, 0) + 1)).argmax(), E[k].shape)][::-1]) for k in i])
if len(sys.argv) > 4:
    S = Image.new('RGB', (3 * 640, 3 * 360))
    for y, k in enumerate(i[:3]):
        for x, j in enumerate((k - 1, k, k + 1)): S.paste(Image.open(f'{d}/{F[j]:05d}.png').convert('RGB').resize((640, 360)), (x * 640, y * 360))
    S.save(sys.argv[4], quality=88)
