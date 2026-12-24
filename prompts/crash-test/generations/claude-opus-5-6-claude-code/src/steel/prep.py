"""in_<name>.pkl -> sim_<name>.npz: shell mesh for the solver plus the finer render mesh bound to it. Processor only.   prep.py <name>"""
import sys, os, pickle, numpy as np, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + '/pkgs', H + '/../src']
import pymeshlab as ml
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from concurrent.futures import ProcessPoolExecutor
import clock as ck; XC = ck.ZONE["steel"][2]
def compact(v, f): q, i = np.unique(f, return_inverse=True); return v[q], i.reshape(-1, 3)
def cut(v, f, x=XC):
    """keep what lies in front of the plane car x = x, cut cleanly"""
    s = v[:, 0] - x
    if (s <= 1e-7).all(): return v, f, np.arange(len(f))
    v = list(v); out = []; memo = {}
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in memo: t = s[k[0]] / (s[k[0]] - s[k[1]]); p = v[k[0]] + t * (v[k[1]] - v[k[0]]); p[0] = x; memo[k] = len(v); v.append(p)
        return memo[k]
    keep = (s[f] <= 0).all(1); out = [f[keep]]; new = []; src = list(np.flatnonzero(keep))
    for ti in np.flatnonzero(~keep & (s[f] < 0).any(1)):
        poly = []; t = f[ti]
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if s[a] <= 0: poly.append(a)
            if s[a] * s[b] < 0: poly.append(mid(a, b))
        k = [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]; new += k; src += [ti] * len(k)
    f = np.vstack(out + ([np.array(new)] if new else [])).astype(int); src = np.array(src, int)
    if not len(f): return np.zeros((0, 3)), f, src
    v, f = compact(np.array(v), f); return v, f, src
def cap(v, f, src, x=XC):
    """close the holes that the cut left in a solid"""
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); s = set(map(tuple, e)); nx = {b: a for a, b in s if (b, a) not in s and abs(v[a, 0] - x) < 1e-6 and abs(v[b, 0] - x) < 1e-6}; v = list(v); add = []
    while nx:
        a = next(iter(nx)); L = [a]; b = nx.pop(a)
        while b != a and b in nx: L.append(b); b = nx.pop(b)
        if b != a or len(L) < 3: continue
        c = len(v); v.append(np.mean([v[i] for i in L], 0)); add += [(L[i], L[(i + 1) % len(L)], c) for i in range(len(L))]
    return (np.array(v), np.vstack([f, add]), np.r_[src, np.full(len(add), src[0])]) if add else (np.array(v), f, src)
def remesh(a):
    v, f, L, feat = a
    try:
        m = ml.MeshSet(verbose=False); m.add_mesh(ml.Mesh(v, f)); m.meshing_merge_close_vertices(threshold=ml.PureValue(1e-5)); m.meshing_remove_duplicate_faces(); m.meshing_remove_null_faces()
        m.meshing_isotropic_explicit_remeshing(iterations=12, targetlen=ml.PureValue(L), featuredeg=feat, checksurfdist=False); c = m.current_mesh(); return c.vertex_matrix(), c.face_matrix()
    except Exception as e: print('remesh failed', e); return v, f
def comps(n, f): g = coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)); return connected_components(g, False)[1]
def normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros_like(v); [np.add.at(n, f[:, k], fn) for k in range(3)]; return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
# steel gauge in the solver (metres) by finish, stiffer for structure
def gauge(p):
    n, m, g = p['name'].lower(), p['mat'] if isinstance(p['mat'], str) else p.get('main', p['mat'][0]), str(p['group']).lower()
    if 'tire' in m or 'whitewall' in m: return .014
    if 'bumper' in n or 'bumper' in g: return .0022
    if any(k in n + g for k in ('rail', 'frame', 'cross', 'bracket', 'arm', 'spindle', 'axle', 'drum', 'spring')): return .0030
    if p['mover'].startswith('wheel'): return .0028
    if 'chrome' in m or 'stainless' in m: return .0010
    if any(k in n + g for k in ('radiator', 'battery')): return .0010
    return .0011
if __name__ == '__main__':
    name = sys.argv[1]; L = float(sys.argv[2]) if len(sys.argv) > 2 else .0085; t0 = time.time(); parts = pickle.load(open(f'{H}/in_{name}.pkl', 'rb')); jobs, meta, tiny = [], [], []
    for p in parts:
        wheel = p['mover'].startswith('wheel_F'); v, f = p['v'], p['f']; fm = p.get('fm')
        mats = [p['mat']] if isinstance(p['mat'], str) else list(p['mat'])
        if fm is None: fm = np.zeros(len(f), int)
        if not wheel:
            if v[:, 0].min() >= XC - .004: continue
            if p['kind'] == 'solid' and v[:, 0].max() > XC and p.get('small'): continue
        for mi in np.unique(fm) if p['kind'] == 'sheet' else [-1]:
            vv, ff = compact(v, f[fm == mi]) if mi >= 0 else (v, f); src = np.arange(len(ff))
            if not wheel:
                vv, ff, src = cut(vv, ff)
                if len(ff) and p['kind'] == 'solid': vv, ff, src = cap(vv, ff, src)
            if len(ff) == 0: continue
            q = dict(p, v=None, f=None, mat=mats[mi] if mi >= 0 else mats, fm=None)
            if p['kind'] == 'sheet': size = np.ptp(vv, 0).max(); (jobs.append((vv, ff, L * (1.5 if wheel else 1), 45)), meta.append(q)) if size > .05 else tiny.append((q, vv, ff)); continue
            fs = fm[src]; c = comps(len(vv), ff)[ff[:, 0]]
            for k in np.unique(c):
                a, b = compact(vv, ff[c == k]); e = np.sort(np.ptp(a, 0)); q2 = dict(q, fm=fs[c == k]); q2['main'] = mats[np.bincount(q2['fm']).argmax()]
                if e[2] < .055 or (e[2] < .10 and e[1] < .03): tiny.append((q2, a, b))
                else: q2['fine'] = (a, b); jobs.append((a, b, L * (1.6 if wheel else 2.2 if 'fins' in p['name'] else 1.5 if p['group'] == 'radiator' else 1), 75 if wheel and 'tire' in p['name'].lower() else 35)); meta.append(q2)
    print(len(jobs), 'shells,', len(tiny), 'small rigid pieces', flush=True)
    with ProcessPoolExecutor(12) as ex: res = list(ex.map(remesh, jobs, chunksize=1))
    V, F, vp, tp = [], [], [], []; n = 0; info = []; rng = np.random.default_rng(3); todo = []
    for (v, f), q in zip(res, meta):
        ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); f = f[ar > 1e-8]; v, f = compact(v, f); glass = (q['mat'] if isinstance(q['mat'], str) else q['main']) in ('headlamp', 'lamp_clear', 'lamp_amber')
        if not glass: todo.append((v, f, q)); continue
        c = v[f].mean(1); seeds = c[rng.permutation(len(c))[:max(3, int(ar.sum() / 2 / .020 ** 2 / 1.6))]]; cell = cKDTree(seeds).query(c)[1]      # lamp glass is cracked beforehand, the pieces hold together until they are strained
        for k in np.unique(cell):
            a, b = compact(v, f[cell == k]); cc = comps(len(a), b)[b[:, 0]]
            for j in np.unique(cc):
                if (cc == j).sum() > 1: todo.append((*compact(a, b[cc == j]), dict(q, kind='sheet', mat=q['mat'] if isinstance(q['mat'], str) else q['main'], thick=.0028, name=f"shard_{q['name']}", glass=True, fine=None, fm=None)))
    for i, (v, f, q) in enumerate(todo):
        if q['kind'] == 'sheet': q['th'] = min(q['thick'], .0055); v = v - normals(v, f) * q['th'] / 2      # the solver mesh lies in the middle of the metal
        V.append(v); F.append(f + n); vp += [i] * len(v); tp += [i] * len(f); n += len(v); q['g'] = .003 if q.get('glass') else gauge(q); info.append(q)
    V, F, vp, tp = np.vstack(V), np.vstack(F), np.array(vp), np.array(tp); print('solver mesh', V.shape, F.shape, f'{time.time() - t0:.0f} s', flush=True)
    np.savez(f'{H}/sim_{name}.npz', V=V, F=F, vp=vp, tp=tp); pickle.dump(dict(info=info, tiny=tiny), open(f'{H}/sim_{name}.pkl', 'wb'))
    import collections; c = collections.Counter(); [c.update({q['group'] + '/' + q['name']: int((vp == i).sum())}) for i, q in enumerate(info)]; print(c.most_common(12)); print('small pieces', collections.Counter(q['group'] for q, _, _ in tiny))
