"""Small crumpled spots that the silk carries along all the time (for src/iron.py): points that stand out of the cloth around them in every net of all movements. No card.   python tools/knots.py g6:0:620 g4s:600:822 ../tdd-village/data/pull/g4v:800:1010 race7:980:1240 [step=40] [d=8]"""
import os, sys
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter, label, maximum_filter
kv = {k: float(v) for k, v in (q.split('=') for q in sys.argv[1:] if '=' in q)}; step, d = int(kv.get('step', 40)), kv.get('d', 8); low = None; every = {}


def out(p):
    X = np.load(p).astype(np.float32); return np.linalg.norm(X - np.stack([gaussian_filter(X[..., k], 3., mode='nearest') for k in range(3)], -1), axis=-1)


for a in [q for q in sys.argv[1:] if '=' not in q]:
    n, u, v = a.rsplit(':', 2); f = n if '/' in n else f'data/pull/{n}'; ps = [p for p in (f'{f}/x_{k:04d}.npy' for k in range(int(u), int(v) + 1, step)) if os.path.exists(p)]
    with ThreadPoolExecutor(5) as io: C = np.stack(list(io.map(out, ps)))
    C = maximum_filter(C, size=(1, 3, 3)); m = C.min(0); every[os.path.basename(f)] = m; low = m if low is None else np.minimum(low, m); print(os.path.basename(f), len(ps), 'nets', flush=True)
for name, m in [*every.items(), ('all of them', low)]:
    lab, c = label(m > d); s = sorted(((m[lab == w].max(), w) for w in range(1, c + 1)), reverse=True)[:14]; print(f'{name}: {c} spots:', '; '.join(f'{h:.0f} m rows {np.nonzero((lab == w).any(1))[0][0]}-{np.nonzero((lab == w).any(1))[0][-1]} columns {np.nonzero((lab == w).any(0))[0][0]}-{np.nonzero((lab == w).any(0))[0][-1]} ({(lab == w).sum()})' for h, w in s))
