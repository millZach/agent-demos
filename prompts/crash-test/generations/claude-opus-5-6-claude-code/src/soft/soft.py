import numpy as np, sys
sys.path.insert(0, '/work/crash/src'); import clock as ck
_E = float(ck.D(34.5)); _R = .022
def Db(t):
    """where the joint between butter and rubber wants to be on the way back (as a shift D): leaves softly, then is the car's own D"""
    u = (float(ck.D(t)) - _E) / _R; return _E + _R * (u if u > 30 else np.log1p(np.exp(u)))

def edges_apart(v, f, deg=38):
    """own points for every side of a sharp edge, so light never bleeds round a rim. Returns (source point of every new point, new triangles). Twin points share one path: nothing can open"""
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]).astype(np.float64); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20); F = len(f); c = np.arange(3 * F).reshape(F, 3)
    a = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); k = np.concatenate([c[:, [0, 1]], c[:, [1, 2]], c[:, [2, 0]]]); w = a[:, 0] > a[:, 1]; a[w] = a[w][:, ::-1]; k[w] = k[w][:, ::-1]; o = np.lexsort((a[:, 1], a[:, 0])); a, k = a[o], k[o]
    s = np.nonzero((a[1:] == a[:-1]).all(1))[0]; ok = (n[k[s, 0] // 3] * n[k[s + 1, 0] // 3]).sum(1) > np.cos(np.radians(deg)); s = s[ok]; i = np.concatenate([k[s, 0], k[s, 1]]); j = np.concatenate([k[s + 1, 0], k[s + 1, 1]])
    m, lab = connected_components(sp.coo_matrix((np.ones(len(i), np.int8), (i, j)), (3 * F, 3 * F)), directed=False); src = np.empty(m, np.int64); src[lab] = f.ravel(); return src, lab.reshape(F, 3).astype(np.int32)

def vnormals(v, f):
    """smooth normals from triangles (area weighted)"""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); i = f.ravel(); o = np.stack([np.bincount(i, np.repeat(n[:, k], 3), len(v)) for k in range(3)], 1); return (o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-20)).astype(np.float32)
class Shade:
    """normals for a moving mesh that look exactly like the original car at rest: original normals + how far the surface has turned since. d = np.load(mesh.npz)"""
    def __init__(s, d): s.f = d['tris']; s.n0 = d['nrm0']; s.g0 = vnormals(d['rest'], s.f)
    def __call__(s, p): n = s.n0 + (vnormals(np.asarray(p, np.float32), s.f) - s.g0); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def thin(q):
    """evens the depth of the hidden inner layer: along rims it takes the smallest depth nearby, so no saw teeth show at overlapping panels. q = dict of <zone>_mesh.npz; changes rest and nrm0, returns (inner, outer, factor)"""
    F, pt, x = q['tris'], q['part'], q['rest'].astype(np.float64); I, O, R = [], [], []
    for k in range(len(q['parts'])):
        f = F[pt == k]
        if len(f) == 0: continue
        a, b = int(f.min()), int(f.max()) + 1; h = (b - a) // 2; m = int((f.max(1) < a + h).sum())
        if (b - a) % 2 or m == 0 or len(f) < 2 * m or not (f[m:2 * m] == f[:m, ::-1] + h).all(): continue
        g = f[:m] - a; e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); n = np.maximum(np.bincount(e[:, 0], minlength=h), 1)
        d = np.linalg.norm(x[a + h:b] - x[a:a + h], axis=1); t = d.copy()
        for _ in range(2): u = t.copy(); np.minimum.at(u, e[:, 0], t[e[:, 1]]); t = u
        for _ in range(8): t = np.minimum(t, .4 * t + .6 * np.bincount(e[:, 0], t[e[:, 1]], h) / n)
        if str(q['parts'][k]) == 'trunk':      # its edge is pulled wide open in the crash: inner and outer skin meet at the rim, otherwise the uneven side walls show as teeth
            w = f[2 * m:] - a; r = np.unique(w[w < h]); r = r[(np.abs(x[a + r, 0] - x[:, 0].min()) > 1e-3)]; X = x[a:a + h]; dist = np.full(h, 9.)
            for c in range(0, len(r), 64): dist = np.minimum(dist, np.linalg.norm(X[:, None] - X[r[c:c + 64]][None], axis=2).min(1))
            t = np.minimum(t, .0002 + .35 * dist)
        I.append(np.arange(a + h, b)); O.append(np.arange(a, a + h)); R.append(np.clip(t / np.maximum(d, 1e-7), 0, 1))
    I, O, R = np.concatenate(I), np.concatenate(O), np.concatenate(R).astype(np.float32); y = q['rest'].copy(); y[I] = q['rest'][O] + (q['rest'][I] - q['rest'][O]) * R[:, None]
    old, new = vnormals(q['rest'][q['src']], q['tris2']), vnormals(y[q['src']], q['tris2']); own = (old * q['nrm0']).sum(1) > .9999; q['nrm0'] = np.where(own[:, None], new, q['nrm0']).astype(np.float32); q['rest'] = y; return I, O, R
DROP = ('crossmember', 'fuel_tank', 'rail_', 'rear_axle', 'trailing_arm', 'drum_', 'rim_', 'spare', 'jack', 'body_mounts', 'rear_spring', 'rear_shock', 'rear_brake')      # hidden parts, simulated but not written
