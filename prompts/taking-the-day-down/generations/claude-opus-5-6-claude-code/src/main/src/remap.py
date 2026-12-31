"""The same movement on another clock: keys say which second of the movement is shown at which second of the film. Between the keys the clock runs smoothly, never backwards.
python remap.py <movement> <new name> keys=16.2:16.2,18.8:18.8,19.9:21.9 [since=16.3] [until=20]     writes data/pull/<new name>"""
import glob, os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.interpolate import PchipInterpolator
from layout import DATA

a, b = sys.argv[1:3]; kv = dict(q.split('=', 1) for q in sys.argv[3:]); K = np.array([[float(v) for v in q.split(':')] for q in kv['keys'].split(',')]); since, until = float(kv.get('since', 16.3)), float(kv.get('until', 20.)); P, Q = f'{DATA}/pull/{a}', f'{DATA}/pull/{b}'; shutil.rmtree(Q, ignore_errors=True); os.makedirs(Q); have = sorted(int(os.path.basename(p)[2:-4]) for p in glob.glob(f'{P}/x_*.npy')); at = np.array(have) / 60; clock = PchipInterpolator(K[:, 0], K[:, 1])


def one(n):
    T = n / 60; S = float(clock(np.clip(T, K[0, 0], K[-1, 0]))); i = int(np.clip(np.searchsorted(at, S) - 1, 0, len(at) - 2)); w = (S - at[i]) / (at[i + 1] - at[i]); f = [f'{P}/x_{have[j]:04d}.npy' for j in (i, i + 1)]; o = f'{Q}/x_{n:04d}.npy'
    if abs(w) < 1e-3 or abs(w - 1) < 1e-3: os.link(f[int(round(w))], o)
    else: X, Y = (np.load(p) for p in f); np.save(o, (X * (1 - w) + Y * w).astype(np.float32))
    return S


ns = [n for n in range(int(np.ceil(since * 60)), int(until * 60) + 1) if n % 2 == 0]; S = list(ThreadPoolExecutor(6).map(one, ns)); [shutil.copyfile(f'{P}/{f}', f'{Q}/{f}') for f in ('meta.npz', 'fan.npz') if os.path.exists(f'{P}/{f}')]; print(f'{len(ns)} pictures; film second -> second of the movement: ' + ', '.join(f'{ns[k] / 60:.2f} -> {S[k]:.2f}' for k in range(0, len(ns), max(1, len(ns) // 8))))
