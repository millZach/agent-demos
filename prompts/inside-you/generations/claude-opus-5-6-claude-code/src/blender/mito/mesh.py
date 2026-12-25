"""Distance fields to closed meshes. python mesh.py <field dir> <out dir> <triangles in thousands: outer ims pface mface>
   Writes <layer>.npz (v in units of 100 nm, z up as in Blender; n; f) for outer, ims, inner, matrix and the dense surfaces hi_*.npz"""
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib'))
import numpy as np
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from skimage.measure import marching_cubes
from scipy import ndimage as ndi
A = sys.argv; FD, OUT = A[1], A[2]; os.makedirs(OUT, exist_ok=True); M = json.load(open(FD + '/meta.json')); H = M['h']; lo = np.array(M['lo']); T0 = time.time()
CEN = np.array([800.0, 60.0, 20.0])                       # nm, becomes the origin
def say(*a): print('%5.1f s' % (time.time() - T0), *a, flush=True)
def slab(a):
    name, level, x0, x1 = a; f = np.load(FD + '/' + name + '.npy', mmap_mode='r')[x0:x1 + 1]
    f = np.array(f)
    if f.min() >= level or f.max() <= level: return None
    v, t, _, _ = marching_cubes(f, level); v[:, 0] += x0; return v.astype(np.float32), t
def surface(ex, name, level):
    n = np.load(FD + '/' + name + '.npy', mmap_mode='r').shape[0]; st = 40
    r = [x for x in ex.map(slab, [(name, level, x, min(x + st, n - 1)) for x in range(0, n - 1, st)]) if x]
    V = np.concatenate([a for a, _ in r]); o = np.cumsum([0] + [len(a) for a, _ in r]); F = np.concatenate([t + k for (_, t), k in zip(r, o)])
    _, i, inv = np.unique(np.round(V * 2048).astype(np.int64) @ np.array([1, 1 << 21, 1 << 42]), return_index=True, return_inverse=True)
    F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; return V[i], F
def vol(v, f): a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; return float(np.einsum('ij,ij->', a, np.cross(b, c)) / 6)
def parts(v, f):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    e = np.r_[f[:, :2], f[:, 1:]]; return cc(coo_matrix((np.ones(len(e), np.uint8), (e[:, 0], e[:, 1])), (len(v), len(v))), directed=False)
def biggest(v, f):
    n, l = parts(v, f)
    if n == 1: return v, f
    k = np.argmax(np.bincount(l[f[:, 0]])); f = f[l[f[:, 0]] == k]; u, inv = np.unique(f, return_inverse=True); return v[u], inv.reshape(-1, 3)
def closed(f):
    e = np.sort(np.r_[f[:, :2], f[:, 1:], f[:, [2, 0]]], 1); k = e[:, 0].astype(np.int64) * (int(f.max()) + 1) + e[:, 1]; _, c = np.unique(k, return_counts=True); return int((c != 2).sum())
def reduce(v, f, n, err, lock=None):
    import meshoptimizer as mo, ctypes as ct, meshoptimizer.simplifier as ms
    g = ms.lib.meshopt_simplifyWithAttributes; I, F_, Z = ct.POINTER(ct.c_uint), ct.POINTER(ct.c_float), ct.c_size_t; g.argtypes = [I, I, Z, F_, Z, Z, F_, Z, F_, Z, ct.POINTER(ct.c_ubyte), Z, ct.c_float, ct.c_uint, F_]; g.restype = Z    # the package forgets these
    v = np.ascontiguousarray(v, np.float32); idx = np.ascontiguousarray(f, np.uint32).ravel(); d = np.zeros_like(idx); e = np.zeros(1, np.float32)
    if lock is None: k = mo.simplify(d, idx, v, target_index_count=n * 3, target_error=err / H, options=mo.SIMPLIFY_ERROR_ABSOLUTE, result_error=e)
    else: k = mo.simplify_with_attributes(d, idx, v, np.zeros((len(v), 1), np.float32), np.zeros(1, np.float32), vertex_lock=lock.astype(np.uint8), target_index_count=n * 3, target_error=err / H, options=mo.SIMPLIFY_ERROR_ABSOLUTE, result_error=e)
    f = d[:k].reshape(-1, 3).astype(np.int64); u, inv = np.unique(f, return_inverse=True); del idx, d; return v[u], inv.reshape(-1, 3), float(e[0]) * H
def normals(v, name, sign):
    f = np.load(FD + '/' + name + '.npy', mmap_mode='r'); g = np.zeros((len(v), 3), np.float32); st = 60
    def one(x0):
        m = (v[:, 0] >= x0) & (v[:, 0] < x0 + st)
        if not m.any(): return
        a = max(0, x0 - 3); b = np.asarray(f[a:x0 + st + 4]); p = (v[m] - [a, 0, 0]).T
        for i in range(3): d = np.eye(3)[i][:, None]; g[m, i] = ndi.map_coordinates(b, p + d, order=1) - ndi.map_coordinates(b, p - d, order=1)
    with ThreadPoolExecutor(12) as t: list(t.map(one, range(0, f.shape[0], st)))
    g *= sign; return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9)
def world(v): return ((v * H + lo - CEN) / 100).astype(np.float32)
if __name__ == '__main__':
    K = [int(float(x) * 1000) for x in A[3:7]]; tm, ti = M['t_om'], M['t_im']
    S = dict(om_out=('body', 0.0, 1), om_in=('body', -tm, 1), p=('inner', 0.0, -1), m=('inner', ti, -1))
    with ProcessPoolExecutor(12) as ex:
        R = {}
        def make(k):
            nm, lv, sg = S[k]; v, f = biggest(*surface(ex, nm, lv)); f = f[:, ::-1] if vol(v, f) < 0 else f; say(k, len(f), 'triangles'); return v, f
        with ThreadPoolExecutor(2) as t2: R = dict(zip(('m', 'p', 'om_out', 'om_in'), t2.map(make, ('m', 'p', 'om_out', 'om_in'))))
    from cross import hits; from scipy.spatial import cKDTree
    tgt = dict(om_out=K[0], om_in=K[1], p=K[2], m=K[3]); err = dict(om_out=1.0, om_in=1.0, p=1.2, m=1.2); X = {}; locks = {k: None for k in S}
    def pinched(v, f):                                          # edges with four triangles
        e = np.sort(np.r_[f[:, :2], f[:, 1:], f[:, [2, 0]]], 1); u, c = np.unique(e, axis=0, return_counts=True); return v[u[c != 2]].reshape(-1, 3)
    pairs = (('om_out', 'om_out'), ('om_in', 'om_in'), ('p', 'p'), ('m', 'm'), ('om_out', 'om_in'), ('om_in', 'om_out'), ('p', 'm'), ('m', 'p')); sc = H / 100
    def faults():
        bad = {k: [np.zeros(0, int)] for k in S}
        for i, j in pairs:
            e, t = hits(X[i][0] * sc, X[i][2]) if i == j else hits(X[i][0] * sc, X[i][2], X[j][0] * sc, X[j][2]); bad[i].append(e); bad[j].append(t)
        return {k: np.unique(np.concatenate(w)) for k, w in bad.items()}
    for turn_ in range(2):                                      # round 2 keeps the dense mesh where round 1 went wrong
        with ThreadPoolExecutor(4) as ex: X.update({k: (v, None, f) for k, (v, f, e) in zip(S, ex.map(lambda k: reduce(*R[k], tgt[k], err[k], locks[k]), S))})
        bad = faults(); say('reduced to', {k: len(X[k][2]) for k in S}, 'faulty points', {k: len(b) for k, b in bad.items()}, 'edges with 4 triangles', {k: len(pinched(X[k][0], X[k][2])) // 2 for k in S})
        if turn_ == 0:
            for k in S: w = np.r_[X[k][0][bad[k]], pinched(X[k][0], X[k][2])]; locks[k] = cKDTree(w).query(R[k][0], distance_upper_bound=9 / H)[0] < 1e6 if len(w) else None
    fld = {n_: np.load(FD + '/' + n_ + '.npy') for n_ in ('body', 'inner')}
    def relax(k, q):
        """evens out the triangles around points q and puts the points back on the exact surface"""
        v, _, f = X[k]; q = np.unique(f[np.isin(f, q).any(1)]); t = f[np.isin(f, q).any(1)]; e = np.r_[t[:, :2], t[:, 1:], t[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; s_ = np.zeros((len(v), 3)); c_ = np.zeros(len(v)); np.add.at(s_, e[:, 0], v[e[:, 1]]); np.add.at(c_, e[:, 0], 1); w = v[q] + .5 * (s_[q] / c_[q][:, None] - v[q]); F = fld[S[k][0]]
        for _ in range(3):
            at = lambda p: ndi.map_coordinates(F, p.T, order=1); g = np.stack([at(w + d) - at(w - d) for d in np.eye(3)], 1) / 2; w = w - ((at(w) - S[k][1]) / np.maximum((g * g).sum(1), .1))[:, None] * g
        v = v.copy(); v[q] = w; X[k] = (v, None, f)
    for it in range(25):
        if not sum(map(len, bad.values())): break
        [relax(k, b) for k, b in bad.items() if len(b)]; bad = faults()
    say('repair rounds', it, 'faulty points left', {k: len(b) for k, b in bad.items()}); del fld
    for k in S: v, _, f = X[k]; X[k] = (v, normals(v, S[k][0], S[k][2]), f)
    dense = dict(om_out=500000, om_in=500000, p=1900000, m=1700000)
    with ThreadPoolExecutor(4) as ex: hi = dict(zip(dense, ex.map(lambda k: reduce(*R[k], dense[k], .3), dense)))
    for k, (v, f, e) in hi.items(): np.savez(OUT + '/hi_%s.npz' % k, v=world(v), n=normals(v, S[k][0], S[k][2]), f=f.astype(np.int32)); say('dense', k, len(f), 'error %.2f nm' % e)
    def join(a, b): return np.r_[a[0], b[0]], np.r_[a[1], -b[1]], np.r_[a[2], b[2][:, ::-1] + len(a[0])]
    L = dict(outer=join(X['om_out'], X['om_in']), inner=join(X['p'], X['m']))                # the fillings come from fill.py
    for k, (v, n, f) in L.items(): np.savez(OUT + '/%s.npz' % k, v=world(v), n=n.astype(np.float32), f=f.astype(np.int32))
    say('done', {k: len(x[2]) for k, x in L.items()}, 'sum', sum(len(x[2]) for x in L.values()))
