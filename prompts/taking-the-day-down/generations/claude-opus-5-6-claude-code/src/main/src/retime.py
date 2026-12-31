"""The same movement with a heavier, slower release: up to `t0` seconds it runs as it was worked out, then it eases down to `rate` of its speed. The camera keeps its own time.
python retime.py <movement> <new name> [t0=2.5] [ease=.4] [rate=.6] [dur=5.6]     writes data/pull/<new name>; pictures that do not change are the same files. Says which picture is the first that differs."""
import glob, os, sys, time
sys.path.insert(0, 'src')
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from layout import DATA

a, b = sys.argv[1:3]; kv = {k: float(v) for k, v in (q.split('=', 1) for q in sys.argv[3:])}; T0, EASE, RATE, DUR = (kv.get(k, d) for k, d in (('t0', 2.5), ('ease', .4), ('rate', .6), ('dur', 5.6))); P, Q = f'{DATA}/pull/{a}', f'{DATA}/pull/{b}'; os.makedirs(Q, exist_ok=True); n = len(glob.glob(f'{P}/x_*.npy')); t1 = time.time()
fine = np.linspace(0, DUR, int(DUR * 6000) + 1); u = np.clip((fine - T0) / EASE, 0, 1); rate = 1 - (1 - RATE) * u * u * (3 - 2 * u); when = np.r_[0, np.cumsum((rate[1:] + rate[:-1]) / 2 * np.diff(fine))]; N = int(round(DUR * 60)) + 1; S = np.interp(np.arange(N) / 60, fine, when) * 60; S[np.arange(N) / 60 <= T0] = np.arange(N)[np.arange(N) / 60 <= T0]
assert S[-1] <= n - 1, f'the movement is too short: {S[-1]:.0f} of {n - 1}'


def one(k):
    s = S[k]; i = int(np.floor(s + 1e-6)); f = s - i; dst = f'{Q}/x_{k:04d}.npy'
    if os.path.exists(dst): os.remove(dst)
    if f < 1e-4: os.link(f'{P}/x_{i:04d}.npy', dst); return 0
    p = [np.load(f'{P}/x_{min(max(i + j, 0), n - 1):04d}.npy') for j in (-1, 0, 1, 2)]; w = (.5 * (-f + 2 * f * f - f**3), .5 * (2 - 5 * f * f + 3 * f**3), .5 * (f + 4 * f * f - 3 * f**3), .5 * (-f * f + f**3)); np.save(dst, sum(np.float32(c) * q for c, q in zip(w, p)).astype(np.float32)); return 1


with ThreadPoolExecutor(8) as io: new = sum(io.map(one, range(N)))
if not os.path.exists(f'{Q}/meta.npz'): os.link(f'{P}/meta.npz', f'{Q}/meta.npz')
first = int(np.argmax(np.abs(S - np.arange(N)) > 1e-4)) + 1; print(f'{N} pictures, {new} of them new, first={first}; the movement ends at {S[-1]/60:.2f} s of {(n-1)/60:.2f} s; lets go (2.70 s) at {np.interp(2.70, when, fine):.2f} s, all free (3.18 s) at {np.interp(3.18, when, fine):.2f} s; {time.time()-t1:.0f} s')
