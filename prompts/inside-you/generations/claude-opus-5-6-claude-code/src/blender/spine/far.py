"""Coarse twins for the distance. far.py <part> <mesh:triangles ...> ; triangles 0 = tmp/mol/<mesh>_far.npz is there already.
Same volume as the near mesh, shading taken from it. Writes _far.npz and tmp/mol/far.json: from which distance (units) the outline differs by less than one picture line at 1440 lines and 34 degrees."""
import sys, os, json, numpy as np; A = sys.argv[1:]; sys.path.insert(0, '/root/work/insideyou/spine'); sys.argv = ['x', 'web', 'none']
from cellmesh import *; import manifold3d as m3; from scipy.spatial import cKDTree
O = f'/root/work/insideyou/{A[0]}/tmp/mol'; J = f'{O}/far.json'; out = json.load(open(J)) if os.path.exists(J) else {}; g = np.random.default_rng(1); line = 2 * np.tan(np.radians(17)) / 1440
def ok(v, t):
    if len(t) < 8: return False
    e = np.sort(np.vstack([t[:, :2], t[:, 1:], t[:, [2, 0]]]), 1); c = np.unique(e, axis=0, return_counts=True)[1]
    return (c == 2).all() and 'No' in str(m3.Manifold(m3.Mesh(vert_properties=v.astype(np.float32), tri_verts=t.astype(np.uint32))).status())
def points(v, t, n=30000):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); a = np.linalg.norm(f, axis=1); i = g.choice(len(t), n, p=a / a.sum()); x = g.random((n, 2)); m = x.sum(1) > 1; x[m] = 1 - x[m]; T = v[t[i]]; return T[:, 0] + x[:, :1] * (T[:, 1] - T[:, 0]) + x[:, 1:] * (T[:, 2] - T[:, 0])
for a in A[1:]:
    m, n = a.split(':'); n = int(n); d = np.load(f'{O}/{m}_web.npz'); v, t, N = d['v'].astype(float), d['t'].astype(np.int64), d['n'].astype(float); s = 1 / np.abs(v).max(); P = points(v, t)
    if n:
        best = None; q = np.load(f'{O}/{m}_fine.npz'); fv, ft, fn = q['v'].astype(float) * s, q['t'], q['n'].astype(float); fv, ft = weld(fv, ft); near = cKDTree(points(v, t))
        for agg in (1, 2, 3, 4, 5, 6, 7, 8):
            for more in (1, .9, 1.12, 1.25):
                b, c = fv, ft
                for _ in range(6):
                    if len(c) <= n * more: break
                    b, c = fs.simplify(b.astype(np.float32), c.astype(np.int32), target_reduction=1 - n * more / len(c), agg=agg); b, c = clean(b.astype(float), c.astype(np.int64))
                if len(c) > n * 1.3 or not ok(b, c): continue
                o = b.mean(0); b = o + (b - o) * (vol(v, t) * s ** 3 / vol(b, c)) ** (1 / 3); w = b / s; e = np.r_[near.query(points(w, c, 6000))[0], cKDTree(points(w, c, 12000)).query(P[:6000])[0]]; e = np.sqrt((e ** 2).mean())
                if best is None or e < best[0]: best = (e, w, c)
        if best is None: print('no closed result for', m); continue
        e, w, c = best; fn = fn[cKDTree(q['v']).query(w)[1]] if len(q['v']) else None; k = np.zeros(w.shape); f = np.cross(w[c[:, 1]] - w[c[:, 0]], w[c[:, 2]] - w[c[:, 0]]); [np.add.at(k, c[:, i], f) for i in range(3)]; k = unit(k); k = unit(.5 * k + .5 * fn); np.savez_compressed(f'{O}/{m}_far.npz', v=w.astype(np.float32), t=c.astype(np.int32), n=k.astype(np.float32))
    else: q = np.load(f'{O}/{m}_far.npz'); w, c = q['v'].astype(float), q['t'].astype(np.int64)
    e = np.r_[cKDTree(points(v, t, 200000)).query(points(w, c, 20000))[0], cKDTree(points(w, c, 200000)).query(P[:20000])[0]]; p = float(np.percentile(e, 90)); out[m] = dict(triangles=len(c), near=len(t), differs_nm=round(p * 100, 3), far_beyond_units=float(f'{p / line:.2g}')); print(m, out[m], 'closed', ok(w, c), 'volume', round(vol(w, c) / vol(v, t), 3), flush=True)
json.dump(out, open(J, 'w'), indent=1)
