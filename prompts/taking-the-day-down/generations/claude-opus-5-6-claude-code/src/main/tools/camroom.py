"""How much room the camera has in every picture: to the silk (nearest point, and how high above or below the cloth straight under it) and to the ground.   FLY=whole SHOT=ridge .venv/bin/python tools/camroom.py g4 0 10.6 [step]"""
import glob, os, sys
sys.path.insert(0, 'src'); os.environ.setdefault('DEV', 'cpu')
from concurrent.futures import ThreadPoolExecutor
import numpy as np, warp as wp
wp.config.quiet = True; wp.init()
from layout import *
from land import *
import packed
tag, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); step = int(sys.argv[4]) if len(sys.argv) > 4 else 3; when = lambda p: int(os.path.basename(p)[2:-4]) / 60; fs = [p for p in sorted(glob.glob(f'{DATA}/pull/{tag}/x_*.npy')) if a - 1e-6 <= when(p) <= b + 1e-6][::step]; L = land('cpu')


def one(p):
    t = when(p); c = np.array(flight(t)['pos']); X = packed.load(p).reshape(-1, 3); q = X - c; d = np.linalg.norm(q, axis=1); i = d.argmin(); h = np.hypot(q[:, 0], q[:, 1]); k = h < 6.; return t, c, d[i], q[i], (-q[k, 2]).min() if k.any() else np.nan


rows = list(ThreadPoolExecutor(12).map(one, fs)); z = heights(L, np.array([r[1][0] for r in rows], np.float32), np.array([r[1][1] for r in rows], np.float32))
v = np.linalg.norm(np.diff([r[1] for r in rows], axis=0), axis=1) / np.diff([r[0] for r in rows])
for i, (t, c, d, q, u) in enumerate(rows): print(f'{t:6.2f} s  camera {c.round(0)}  {v[min(i, len(v) - 1)]:4.0f} m/s  ground {c[2] - z[i]:6.1f} m below  silk nearest {d:6.1f} m at {q.round(0)}  straight below {u:6.1f}')
print(f'closest to the silk {min(r[2] for r in rows):.1f} m, to the ground {min(r[1][2] - z[i] for i, r in enumerate(rows)):.1f} m')
