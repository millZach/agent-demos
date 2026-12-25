"""Numbers for the patch: room for each lipid without the proteins, lipids that reach into a protein, tails of the two layers against each other, height of the layers."""
import numpy as np, sys, os, json; sys.argv = ['x', 'web', 'none']; sys.path.insert(0, '/root/work/insideyou/spine'); sys.path.insert(0, '/root/work/insideyou/membrane')
from cellmesh import *; from scipy.spatial import cKDTree; from scipy.spatial.transform import Rotation as Ro
T = '/root/work/insideyou/membrane/tmp'; P = ['bk_open', 'cav21', 'nav16', 'ampar_open', 'pump_na', 'pump_k', 'eaat', 'gabaa', 'mglur1', 'pmca']; A = []
for k in P:
    a = np.load(f'{T}/mol/{k}_atoms.npy') / 10
    for q in np.load(f'{T}/inst/{k}.npy'): A.append(Ro.from_quat(q[3:7]).apply(a) + q[:3] * 100)
A = np.vstack(A); tree = cKDTree(A); print('protein atoms', len(A)); hits = {}
for f in sorted(os.listdir(f'{T}/inst')):
    k = f[:-4]
    if not k.startswith(('head', 'tail', 'chol', 'glycan')): continue
    q = np.load(f'{T}/inst/{f}'); v = np.load(f'{T}/mol/{k}_web.npz')['v'].astype(float); v = v[::max(1, len(v) // 60)]; W = np.stack([Ro.from_quat(x[3:7]).apply(v) * x[7] + x[:3] for x in q]) * 100
    d = tree.query(W.reshape(-1, 3), workers=8)[0].reshape(W.shape[:2]); deep = (d < .10).sum(1); hits[k] = (len(q), int((deep > 0).sum()), int((deep > .15 * len(v)).sum())); print(k, 'count', len(q), 'touching atoms closer than 0.1 nm', hits[k][1], 'more than 15 % inside', hits[k][2], flush=True)
import re; src = open('/root/work/insideyou/membrane/patch.py').read(); i = src.index('def rise'); j = src.index('def up('); ns = dict(globals()); exec(src[i:j], ns); e = src.index('def edge'); exec(src[e:src.index('\n', e)], ns)
g = np.random.default_rng(3); X = g.uniform(-34, 34, (300000, 2)); X = X[ns['edge'](X[:, 0], X[:, 1]) < 0]; area = len(X) / 300000 * 68 ** 2
for side, n in ((1, 'out'), (-1, 'in')):
    c = len(np.load(f'{T}/inst/_points_{n}.npy')); p, N = ns['frame'](X[:, 0], X[:, 1]); free = 1 - np.mean([(tree.query(p + N * side * h, workers=8)[0] < .33).mean() for h in (2.03, 1.1, .5)]); print(n, 'lipids', c, 'patch nm2', round(area, 1), 'free of protein', round(free, 3), 'nm2 for each lipid', round(area * free / c, 3))
