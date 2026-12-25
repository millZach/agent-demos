"""The fillings, made from the finished membranes: same triangles, moved a little inwards, or exactly on the membrane where moving would cross it. python fill.py <mesh dir>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys, time, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib'); sys.path.insert(0, HERE)
from cross import hits
MD = sys.argv[1]
def face2(name):
    d = np.load(MD + '/%s.npz' % name); v, n, f = d['v'], d['n'], d['f'].astype(np.int64)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    _, l = cc(coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(v), len(v))), directed=False); f = f[l[f[:, 0]] != l[f[0, 0]]]; u, i = np.unique(f, return_inverse=True); return v[u], -n[u], i.reshape(-1, 3)[:, ::-1]
for name, src, dist in (('ims', 'outer', .7), ('matrix', 'inner', .8)):
    t = time.time(); v, n, f = face2(src); o = np.full(len(v), dist / 100)
    for r in range(30):
        w = (v - n * o[:, None]).astype(np.float32); h = np.unique(np.concatenate([*hits(w, f), *hits(w, f, v, f), *hits(v, f, w, f)]))
        h = h[o[h] > 0]
        if len(h) == 0: break
        o[h] = o[h] * .5 if r < 2 else 0; 
        if r > 3: q = np.unique(f[np.isin(f, h).any(1)]); o[q] = 0
    np.savez(MD + '/%s.npz' % name, v=w, n=n.astype(np.float32), f=f.astype(np.int32)); print(name, len(f), 'triangles, rounds', r, 'points with the full step %.2f %%, exactly on the membrane %.2f %%' % (100 * (o == dist / 100).mean(), 100 * (o == 0).mean()), '%.0f s' % (time.time() - t))
