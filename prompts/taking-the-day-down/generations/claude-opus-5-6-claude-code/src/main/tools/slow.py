"""The daylight ran over the plain to the horizon in a third of a second and seemed to be switched off. The same movement on a slower clock from there on: a new folder data/pull/<new> with links to everything before.
.venv/bin/python tools/slow.py race6 race7 [t0=20.15] [ease=.3] [rate=.42] [until=21.1667]     prints which second of the movement is shown at which second of the film"""
import glob, json, os, shutil, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'src'); os.environ.setdefault('SHOT', 'race'); os.environ.setdefault('FLY', 'whole'); from layout import DATA
a, b = sys.argv[1:3]; kv = {k: float(v) for k, v in (q.split('=') for q in sys.argv[3:])}; T0, EASE, RATE, END = (kv.get(k, d) for k, d in (('t0', 20.15), ('ease', .3), ('rate', .42), ('until', 21.1667))); P, Q = f'{DATA}/pull/{a}', f'{DATA}/pull/{b}'; shutil.rmtree(Q, ignore_errors=True); os.makedirs(Q)
fine = np.linspace(T0, END + .1, 20001); u = np.clip((fine - T0) / EASE, 0, 1); r = 1 - (1 - RATE) * u * u * (3 - 2 * u); tau = T0 + np.r_[0, np.cumsum((r[1:] + r[:-1]) / 2 * np.diff(fine))]; clock = lambda T: float(T if T <= T0 else np.interp(T, fine, tau)); have = {int(os.path.basename(p)[2:-4]): p for p in glob.glob(f'{P}/x_*.npy')}; last = max(have)


def one(n):
    s = clock(n / 60) * 60; o = f'{Q}/x_{n:04d}.npy'; i = min(int(np.floor(s / 2 + 1e-6)) * 2, last - 2); f = (s - i) / 2
    if f < 1e-4 and i in have: os.link(have[i], o)
    else: X, Y = np.load(have[i]), np.load(have[i + 2]); np.save(o, (X * (1 - f) + Y * f).astype(np.float32))
    return n / 60, s / 60


with ThreadPoolExecutor(6) as io: S = list(io.map(one, range(min(have), int(round(END * 60)) + 1, 2)))
[os.link(f'{P}/{f}', f'{Q}/{f}') for f in ('meta.npz', 'fan.npz') if os.path.exists(f'{P}/{f}')]; k = json.load(open(f'{P}/catch.json')); k['clock'] = [[t, clock(t)] for t in np.r_[19., np.arange(T0, END + .1, 1 / 30)].tolist()]; json.dump(k, open(f'{Q}/catch.json', 'w'))
print(len(S), 'pictures;', ', '.join(f'{t:.2f} -> {s:.2f}' for t, s in S[-32::3])); inv = lambda s: float(np.interp(s, tau, fine)); print('second of the movement -> of the film:', ', '.join(f'{s} -> {inv(s):.3f}' for s in (20.2, 20.3, 20.333, 20.367, 20.4, 20.41, 20.433, 20.455, 20.467, 20.5, 20.533, 20.565, 20.567, 20.6)))
