"""A movement for 60 pictures a second: between every two nets of a movement saved 30 times a second one more, on a smooth curve through its four neighbours.
.venv/bin/python tools/between.py <movement> [since=0] [until=99]     (in the project folder; TDD= another one)
Writes data/pull/<movement>_60: the old nets as links, the new ones beside them (names count sixtieths of a second), for the big nets x_*.npy and the fine cloth f_*.npy."""
import os, shutil, sys, glob, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, 'src')
from layout import DATA

a = sys.argv[1]; kv = dict(q.split('=', 1) for q in sys.argv[2:]); since, until = (int(round(float(kv.get(k, d)) * 60)) for k, d in (('since', 0), ('until', 99))); P, Q = f'{DATA}/pull/{a}', f'{DATA}/pull/{a}_60'; shutil.rmtree(Q, ignore_errors=True); os.makedirs(Q); t0 = time.time(); worst = []
for f in glob.glob(f'{P}/*'):          # what belongs to the movement but is no picture of it
    b = os.path.basename(f)
    if b[:2] not in ('x_', 'f_') and not b.startswith('state_') and os.path.isfile(f): shutil.copyfile(f, f'{Q}/{b}')


def one(job):
    kind, n, have = job; name = lambda k: f'{P}/{kind}_{k:04d}.npy'; dst = f'{Q}/{kind}_{n:04d}.npy'
    if n in have: os.link(name(n), dst); return 0
    v = {k: np.load(name(k)).astype(np.float32) for k in (n - 3, n - 1, n + 1, n + 3) if k in have}; x0, x1 = v[n - 1], v[n + 1]
    if n - 3 in v and n + 3 in v: o = (9 * (x0 + x1) - v[n - 3] - v[n + 3]) / 16
    elif n + 3 in v: o = (3 * x0 + 6 * x1 - v[n + 3]) / 8
    elif n - 3 in v: o = (3 * x1 + 6 * x0 - v[n - 3]) / 8
    else: o = (x0 + x1) / 2
    np.save(dst, o); return float(np.abs(o - (x0 + x1) / 2).max())


for kind in ('x', 'f'):
    have = {int(os.path.basename(p)[2:-4]) for p in glob.glob(f'{P}/{kind}_*.npy')}; have = {n for n in have if n % 2 == 0 and since - 4 <= n <= until + 4}
    if not have: continue
    ns = [n for n in range(max(min(have), since), min(max(have), until) + 1) if n in have or (n - 1 in have and n + 1 in have)]
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 6))) as io: r = list(io.map(one, [(kind, n, have) for n in ns]))
    print(f'{kind}: {len(ns)} pictures from {ns[0] / 60:.2f} to {ns[-1] / 60:.2f} s, {sum(n % 2 for n in ns)} new; the curve leaves the straight line by up to {max(r):.2f} m, {time.time() - t0:.0f} s')
