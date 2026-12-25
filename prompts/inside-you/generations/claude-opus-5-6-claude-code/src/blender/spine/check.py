"""Numbers for a part. check.py <folder of npz> <layer,layer,...> <pairs a:b,...> : closed, outward, wall thickness, self-crossings, volume shared by two layers. Lengths in nm."""
import sys, json, time, numpy as np; D, LL, PP = sys.argv[1:4]; sys.argv = ['x', 'web', 'none']; sys.path.insert(0, '/root/work/insideyou/spine')
from cellmesh import *; import manifold3d as m3; from scipy.spatial import cKDTree
def load(l): d = np.load(f'{D}/{l}.npz'); return d['v'].astype(float), d['t'].astype(np.int64), d['n'].astype(float)
def body(v, t): a, b = weld(v, t); b = b[(b[:, 0] != b[:, 1]) & (b[:, 1] != b[:, 2]) & (b[:, 0] != b[:, 2])]; return a, b, m3.Manifold(m3.Mesh(vert_properties=a.astype(np.float32), tri_verts=b.astype(np.uint32)))
@nb.njit(inline='always')
def pierce(a, b, p, q, r):
    """Does the edge a-b go through the triangle p q r?"""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; ux, uy, uz = q[0] - p[0], q[1] - p[1], q[2] - p[2]; wx, wy, wz = r[0] - p[0], r[1] - p[1], r[2] - p[2]
    hx, hy, hz = dy * wz - dz * wy, dz * wx - dx * wz, dx * wy - dy * wx; det = ux * hx + uy * hy + uz * hz
    if abs(det) < 1e-14: return False
    sx, sy, sz = a[0] - p[0], a[1] - p[1], a[2] - p[2]; x = (sx * hx + sy * hy + sz * hz) / det
    if x < 0 or x > 1: return False
    kx, ky, kz = sy * uz - sz * uy, sz * ux - sx * uz, sx * uy - sy * ux; y = (dx * kx + dy * ky + dz * kz) / det
    if y < 0 or x + y > 1: return False
    z = (wx * kx + wy * ky + wz * kz) / det
    return 0 <= z <= 1
@nb.njit(parallel=True)
def crossings(v, t, start, near):
    """Triangles with an edge that pierces another triangle that shares no corner with it."""
    hit = np.zeros(len(t), np.int64)
    for i in nb.prange(len(t)):
        a, b, c = t[i, 0], t[i, 1], t[i, 2]
        for n in range(start[i], start[i + 1]):
            j = near[n]; p, q, r = t[j, 0], t[j, 1], t[j, 2]
            if a == p or a == q or a == r or b == p or b == q or b == r or c == p or c == q or c == r: continue
            if pierce(v[a], v[b], v[p], v[q], v[r]) or pierce(v[b], v[c], v[p], v[q], v[r]) or pierce(v[c], v[a], v[p], v[q], v[r]): hit[i] = 1; break
    return hit
def self_cross(v, t):
    T = v[t]; c = T.mean(1); r = np.linalg.norm(T - c[:, None], axis=2).max(1); tr = cKDTree(c); big = np.percentile(r, 99); L = tr.query_ball_point(c, r + big); n = np.array([len(x) for x in L]); return int(crossings(v, t, np.r_[0, np.cumsum(n)], np.concatenate([np.array(x, np.int64) for x in L])).sum())
out = dict(layers=[], shared=[]); B = {}
for l in LL.split(','):
    v, t, n = load(l); a, b, M = body(v, t); B[l] = M; fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); agree = float(((fn * n[t].mean(1)).sum(1) > 0).mean()); r = dict(layer=l, triangles=len(t), closed='No' in str(M.status()), volume_units3=round(M.volume(), 2), outward=bool(M.volume() > 0), normals_agree=round(agree, 4), wrong_way_share=round(float(np.linalg.norm(fn, axis=1)[(fn * n[t].mean(1)).sum(1) < 0].sum() / np.linalg.norm(fn, axis=1).sum()), 5), self_crossing_triangles=self_cross(a, b))
    k = len(v) // 2
    if (l.endswith('membrane') or l in ('mito_outer', 'mito_inner')) and len(v) % 2 == 0 and l != 'mito_x':
        o, q = v[:k], v[k:]; s = t[(t < k).all(1)]; g = np.random.default_rng(0); i = g.integers(0, len(s), 60000); x = g.random((60000, 2)); m = x.sum(1) > 1; x[m] = 1 - x[m]; S = o[s[i, 0]] + x[:, :1] * (o[s[i, 1]] - o[s[i, 0]]) + x[:, 1:] * (o[s[i, 2]] - o[s[i, 0]]); T = np.vstack([o, S]); d, _ = cKDTree(T).query(q[g.choice(k, min(k, 20000), replace=False)]); r['wall_nm'] = dict(median=round(float(np.median(d)) * 100, 2), low1=round(float(np.percentile(d, 1)) * 100, 2), high99=round(float(np.percentile(d, 99)) * 100, 2))
    out['layers'].append(r); print(r, flush=True)
for p in PP.split(','):
    if ':' in p: a, b = p.split(':'); w = (B[a] ^ B[b]).volume(); out['shared'].append([a, b, round(w * 1e6, 1)]); print('shared volume nm3', a, b, round(w * 1e6, 1), flush=True)
json.dump(out, open(f'{D}/../check_{LL.split(",")[0]}.json', 'w'), indent=1)
