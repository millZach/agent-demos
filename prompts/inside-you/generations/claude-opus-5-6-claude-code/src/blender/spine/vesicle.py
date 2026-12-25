"""Vesicle: closed shell 40.9 nm wide with a lumen, studded with its proteins; and the filling."""
import numpy as np, sys; sys.argv = ['x', 'web', 'none']
from cellmesh import *
O = '/root/work/insideyou/spine/tmp/mol'; r = np.random.default_rng(4)
C = []                                                                       # proteins of the coat: small uneven heaps of beads, some patches bare, a few large ones
for k in unit(r.normal(0, 1, (900, 3))):
    if rough(k[None], 1, .75, 9)[0] < r.uniform(-.55, .25): continue
    big = r.random() < .07; n = r.integers(7, 12) if big else r.integers(1, 5); e = r.normal(0, .017 if big else .009, (n, 3)); lift = r.uniform(0, .022 if big else .009, n)
    for q, w in zip(e, lift): u = unit((k * .195 + q)[None])[0]; C.append(np.r_[u * (.1885 + w), r.uniform(.009, .015)])
    if len(C) > 640: break
C = np.array(C); print('beads', len(C), 'widest nm', round(float((np.linalg.norm(C[:, :3], axis=1) + C[:, 3]).max()) * 200, 1))
BT = cKDTree(C[:, :3])
def out(P):
    d = np.linalg.norm(P, axis=1) - .1885 - rough(P, .0035, .16, 5); e = np.full(len(P), 1.0); i = np.where(np.abs(d) < .06)[0]
    if len(i): q, k = BT.query(P[i], k=6, workers=4); e[i] = (q - C[k, 3]).min(1)
    return smin(d, e, .0045)
inn = lambda P: np.linalg.norm(P, axis=1) - .142
fill = lambda P: np.linalg.norm(P, axis=1) - .139
for k, (a, b) in dict(web=(560, 140), fine=(26000, 1600)).items():
    h = .010 if k == 'web' else .0042
    v, t = surface(out, [-.27] * 3, [.27] * 3, h, a); w, u = surface(inn, [-.2] * 3, [.2] * 3, h, b); np.savez(f'{O}/vesicle_{k}.npz', v=np.vstack([v, w]).astype(np.float32), t=np.vstack([t, u[:, ::-1] + len(v)]).astype(np.int32), n=np.vstack([unit(grad(out, v)), -unit(w)]).astype(np.float32)); print(report('vesicle', np.vstack([v, w]), np.vstack([t, u[:, ::-1] + len(v)])))
    v, t = surface(fill, [-.2] * 3, [.2] * 3, h, b); np.savez(f'{O}/vesicle_lumen_{k}.npz', v=v.astype(np.float32), t=t.astype(np.int32), n=unit(v).astype(np.float32))
