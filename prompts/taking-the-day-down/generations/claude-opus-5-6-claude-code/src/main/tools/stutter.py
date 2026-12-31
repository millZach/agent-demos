"""Does a part of the picture stand still for one picture or jump two steps at once (a stale or torn picture of the silk)? Compares, block by block, the movement into a picture with the movement out of it: they must be nearly alike.
python tools/stutter.py stills/film/rough [from] [to]"""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
cv2.setNumThreads(1); d = sys.argv[1]; a, b = (int(v) for v in (sys.argv[2:4] + [1, 840][len(sys.argv[2:4]):])); W, H, C = 960, 540, 30; FPS = float(_o.environ.get('FPS', 30))
gray = lambda k: cv2.resize(cv2.imread(f'{d}/f_{k:04d}.png', 0), (W, H), interpolation=cv2.INTER_AREA)


def flow(k): f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(gray(k), gray(k + 1), None); return k, np.median(f[:H // C * C, :W // C * C].reshape(H // C, C, W // C, C, 2).transpose(0, 2, 1, 3, 4).reshape(H // C, W // C, C * C, 2), axis=2)


with ThreadPoolExecutor(int(_o.environ.get('N', 8))) as io: F = dict(io.map(flow, range(a, b)))
out = {}
for k in range(a + 1, b):
    p, q = F[k - 1], F[k]; s = np.hypot(*(p + q).transpose(2, 0, 1)) / 2; u = np.hypot(*(p - q).transpose(2, 0, 1)) / 2; m = s > .35; out[k] = (int((m & (u > .55 * s)).sum()), int(m.sum()), np.argwhere(m & (u > .55 * s)))
n = {k: v[0] for k, v in out.items()}; bad = []
for k in n:
    around = np.median([n[j] for j in range(k - 6, k + 7) if j in n and j != k])
    if n[k] > 2 * around + 7: y, x = np.median(out[k][2], axis=0); bad.append(f'{k} ({(k - 1) / FPS:.2f} s): {n[k]} blocks of {out[k][1]} that move (usual {around:.0f}), round x {x * C * 2 + C:.0f} y {y * C * 2 + C:.0f}')
print(f'{d} {a}-{b}; pictures in which a part stands still or jumps:', *(bad or ['none']), sep='\n  ')
