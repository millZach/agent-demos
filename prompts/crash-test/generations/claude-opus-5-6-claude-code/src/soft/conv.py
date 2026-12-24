"""gpu py/bin/python soft/conv.py raw|proxy [edge mm] [particle spacing mm]
Cuts the rear end at x 3.92 and 4.75, thickens the sheets inwards and refines everything into two closed render meshes (cache/butter|rubber/mesh.npz);
fills the volume with particles (cache/soft_raw/part.npz)."""
import numpy as np, pickle, sys, os, warp as wp
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from soft import edges_apart, vnormals
sys.path.insert(0, '/work/crash/src'); from clock import ZONE
C = '/work/crash/cache'; RAW = os.environ.get('SOFT', C + '/soft_raw'); os.makedirs(RAW, exist_ok=True); XB, XR = ZONE['butter'][1:3]
src = sys.argv[1]; EDGE = float(sys.argv[2]) * 1.15e-3 if len(sys.argv) > 2 else .009; SP = float(sys.argv[3]) / 1e3 if len(sys.argv) > 3 else .004
VERSION = dict(outer=('paint_red', 'paint_white', 'chrome', 'stainless'))
def edges(f): e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); return np.unique(e, axis=0, return_inverse=True, return_counts=True)
def fnorm(v, f): n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n
def vnorm(v, f):
    a = fnorm(v, f); n = np.stack([np.bincount(f.ravel(), np.repeat(a[:, k], 3), len(v)) for k in range(3)], 1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
def compact(v, f, m, *more): u, g = np.unique(f, return_inverse=True); return (v[u], g.reshape(-1, 3), m) + tuple(k[u] for k in more)
def weld(v, f, m):
    _, i, j = np.unique(np.round(v * 2e5).astype(np.int64), axis=0, return_index=True, return_inverse=True); f = j.ravel()[f]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); return compact(v[i], f[ok], m[ok])
def split(v, f, m, mark_new, x=None):
    """split marked unique edges at given new points, conforming. mark_new(e) -> (mask, points)"""
    e, inv, _ = edges(f); inv = inv.reshape(3, -1).T; mk, pt = mark_new(e); idx = np.full(len(e), -1); idx[mk] = len(v) + np.arange(mk.sum()); V = np.concatenate([v, pt]); h = idx[inv]; k = (h >= 0).sum(1); F, M = [f[k == 0]], [m[k == 0]]
    for r in range(3):
        a, b, c = f[:, r], f[:, (r + 1) % 3], f[:, (r + 2) % 3]; ab, bc, ca = h[:, r], h[:, (r + 1) % 3], h[:, (r + 2) % 3]
        s = (k == 1) & (ab >= 0); F += [np.stack([a[s], ab[s], c[s]], 1), np.stack([ab[s], b[s], c[s]], 1)]; M += [m[s]] * 2
        s = (k == 2) & (ca < 0); F += [np.stack([ab[s], b[s], bc[s]], 1), np.stack([a[s], ab[s], bc[s]], 1), np.stack([a[s], bc[s], c[s]], 1)]; M += [m[s]] * 3
    s = k == 3; a, b, c = f[s].T; ab, bc, ca = h[s].T; F += [np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]; M += [m[s]] * 4
    return V, np.concatenate(F), np.concatenate(M)
def cut(v, f, m, x0):
    v = v.copy(); near = np.abs(v[:, 0] - x0) < 2e-4; v[near, 0] = x0
    def mk(e): a, b = v[e[:, 0], 0] - x0, v[e[:, 1], 0] - x0; k = a * b < 0; t = (a / np.where(a == b, 1, a - b))[k, None]; p = v[e[k, 0]] * (1 - t) + v[e[k, 1]] * t; p[:, 0] = x0; return k, p
    return split(v, f, m, mk)
def side(v, f, m, lo, hi): c = v[f][:, :, 0].mean(1); k = (c > lo) & (c < hi); return compact(v, f[k], m[k]) if k.any() else None
def refine(v, f, m, L):
    for _ in range(9):
        n = vnorm(v, f); fn = fnorm(v, f); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20); d = (n[f] * fn[:, None]).sum(2); sharp = np.zeros(len(v), bool); sharp[f[d < .82]] = True
        def mk(e):
            a, b = v[e[:, 0]], v[e[:, 1]]; k = np.linalg.norm(a - b, axis=1) > L; a, b, na, nb = a[k], b[k], n[e[k, 0]], n[e[k, 1]]; s = ((nb - na) * (b - a)).sum(1) / 8 * ~(sharp[e[k, 0]] | sharp[e[k, 1]]); lk = np.linalg.norm(a - b, axis=1); s = np.where((na * nb).sum(1) > .85, np.clip(s, -.07 * lk, .07 * lk), 0); q = na + nb; q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
            p = (a + b) / 2 + q * s[:, None]
            for c in (XB, XR): on = (a[:, 0] == c) & (b[:, 0] == c); p[on, 0] = c
            return k, p
        n0 = len(v); v, f, m = split(v, f, m, mk)
        if len(v) == n0: break
    return v, f, m
def lap(f, n, bnd=None):
    e, _, _ = edges(f); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
def shell(v, f, m, t):
    """closed body from an outer skin: the outside stays, an inner layer t deeper, walls along the rims"""
    n = vnorm(v, f); A = lap(f, len(v)); s = n.copy()
    for _ in range(int(.35 * t / EDGE * 8) + 2): s = .4 * s + .6 * (A @ s)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9); s = np.where((s * n).sum(1, keepdims=True) < .2, n, s)
    e, inv, cnt = edges(f); b = np.sort(f[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); dirs = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); rim = dirs[cnt[inv.ravel()] == 1]
    T = np.full(len(v), t)
    if len(rim):
        own = ~np.isin(v[rim].mean(1)[:, 0], (XB, XR)) & ~((np.abs(v[rim][:, :, 0] - XB) < 1e-6).all(1) | (np.abs(v[rim][:, :, 0] - XR) < 1e-6).all(1))
        if own.any(): d = cKDTree(v[rim[own]].mean(1)).query(v)[0]; T = np.minimum(t, .005 + d * .9)
    q = np.minimum(space(v, -s), space(v, -n)); T = np.minimum(T, np.maximum(q * .44, .0012)); g = T.copy()
    for _ in range(4): g = np.minimum(T, .5 * g + .5 * (A @ g))
    T = g; w = v - s * T[:, None]
    for c in (XB, XR): on = v[:, 0] == c; w[on, 0] = c
    for _ in range(3):
        g = w + .5 * (A @ w - w); hold = np.zeros(len(v), bool); hold[rim.ravel()] = True; w = np.where(hold[:, None], w, g)
    lo, hi = v[:, 0].min(), v[:, 0].max(); w[:, 0] = np.clip(w[:, 0], lo, hi)
    for _ in range(3):      # last word: from every outer point to its inner point nothing may lie in between, seen a little to all sides too
        d = w - v; L = np.linalg.norm(d, axis=1); u = d / np.maximum(L, 1e-9)[:, None]; h = near_hit(v, u); t = np.where(h < L * 1.6, np.maximum(h * .40, .0002), L)
        t = np.where((u * n).sum(1) > -.15, .0002, t); w = v + np.where(((u * n).sum(1) > -.15)[:, None], -n, u) * t[:, None]; c_ = closest(w); w = np.where((c_ < .0006)[:, None] & (t > .0008)[:, None], v + (w - v) * .35, w)
        for c in (XB, XR): on = v[:, 0] == c; w[on, 0] = c
    N = len(v); a, b = rim[:, 0], rim[:, 1] if len(rim) else rim[:, 0]
    mr = m[np.concatenate([np.arange(len(f))] * 3)[cnt[inv.ravel()] == 1]] if len(rim) else np.zeros(0, int)
    return np.concatenate([v, w]), np.concatenate([f, f[:, ::-1] + N, np.stack([b, a, a + N], 1), np.stack([b, a + N, b + N], 1)]), np.concatenate([m, m, mr, mr])
def solidcut(v, f, m, lo, hi):
    import manifold3d as mf
    if v[:, 0].min() >= lo and v[:, 0].max() <= hi: return v, f, m
    if v[:, 0].max() <= lo or v[:, 0].min() >= hi: return None
    M = mf.Manifold(mf.Mesh(v.astype(np.float32), f.astype(np.uint32)))
    if M.status() != mf.Error.NoError or M.is_empty():
        k = cut(v, f, m, lo); k = cut(*k, hi); return side(*k, lo, hi)
    M = M.trim_by_plane((1, 0, 0), lo).trim_by_plane((-1, 0, 0), -hi); q = M.to_mesh(); V, F = np.asarray(q.vert_properties)[:, :3].astype(np.float64), np.asarray(q.tri_verts).astype(np.int64)
    if len(F) == 0: return None
    for c in (lo, hi): V[np.abs(V[:, 0] - c) < 1e-5, 0] = c
    m2 = m[cKDTree(v[f].mean(1)).query(V[F].mean(1))[1]] if m.any() else np.zeros(len(F), int); return V, F, m2

wp.init(); wp.config.quiet = True
@wp.kernel
def room(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), d: wp.array(dtype=wp.vec3), out: wp.array(dtype=float)):
    i = wp.tid(); r = wp.mesh_query_ray(mesh, p[i] + d[i] * 0.0015, d[i], 0.12)
    if r.result: out[i] = r.t + 0.0015
@wp.kernel
def room0(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), d: wp.array(dtype=wp.vec3), out: wp.array(dtype=float)):
    i = wp.tid(); r = wp.mesh_query_ray(mesh, p[i] + d[i] * 0.00025, d[i], 0.12)
    if r.result: out[i] = r.t + 0.00025
@wp.kernel
def q_dist(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), out: wp.array(dtype=float)):
    i = wp.tid(); r = wp.mesh_query_point_no_sign(mesh, p[i], 0.01)
    if r.result: out[i] = wp.length(wp.mesh_eval_position(mesh, r.face, r.u, r.v) - p[i])
@wp.kernel
def q_sheet(allm: wp.uint64, mesh: wp.uint64, p: wp.array(dtype=wp.vec3), th: float, out: wp.array(dtype=wp.int32)):
    i = wp.tid(); r = wp.mesh_query_point_no_sign(mesh, p[i], th)
    if r.result:
        c = wp.mesh_eval_position(mesh, r.face, r.u, r.v); n = wp.mesh_eval_face_normal(mesh, r.face); d = c - p[i]; l = wp.length(d)
        if l < 1.0e-6: out[i] = 1
        elif wp.dot(d, n) > 0.75 * l:
            h = wp.mesh_query_ray(allm, p[i], d / l, l + 0.02)
            if not h.result or h.t > l - 0.0008: out[i] = 1
@wp.kernel
def q_solid(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), deep: float, out: wp.array(dtype=wp.int32)):
    i = wp.tid(); r = wp.mesh_query_point_sign_winding_number(mesh, p[i], deep)
    if r.result and r.sign < 0.0: out[i] = 1
raw = pickle.load(open(f'{C}/soft_raw/{src}.pkl', 'rb')); AV, AF, off = [], [], 0
for p in raw:
    if p['kind'] == 'sheet': AV.append(p['v']); AF.append(p['f'] + off); off += len(p['v'])
ALL = wp.Mesh(wp.array(np.concatenate(AV).astype(np.float32), dtype=wp.vec3), wp.array(np.concatenate(AF).astype(np.int32).ravel(), dtype=wp.int32))
def space(v, d): o = wp.full(len(v), 1.0, dtype=float); wp.launch(room, len(v), [ALL.id, wp.array(v.astype(np.float32), dtype=wp.vec3), wp.array(d.astype(np.float32), dtype=wp.vec3), o]); return o.numpy()
def near_hit(v, d): o = wp.full(len(v), 1.0, dtype=float); wp.launch(room0, len(v), [ALL.id, wp.array(v.astype(np.float32), dtype=wp.vec3), wp.array(d.astype(np.float32), dtype=wp.vec3), o]); return o.numpy()
def closest(v): o = wp.full(len(v), 1.0, dtype=float); wp.launch(q_dist, len(v), [ALL.id, wp.array(v.astype(np.float32), dtype=wp.vec3), o]); return o.numpy()
zones = dict(butter=[], rubber=[]); fill = dict(butter=[], rubber=[])
for p in raw:
    v, f, m = weld(p['v'].astype(np.float64), p['f'].astype(np.int64), p['m'].astype(np.int64))
    if len(f) == 0: continue
    wheel = p['mover'] in ('wheel_RL', 'wheel_RR'); inner = p['src'] in ('mech', 'cabin') and not wheel; ED = .04 if inner else .03 if wheel else EDGE if any(k.startswith('paint') for k in p['mats']) else EDGE * 1.25 if p['kind'] == 'sheet' else .013
    if inner and p['group'] in ('exhaust',) and 'bolt' in p['name']: continue
    for z, lo, hi in (('butter', XB, XR), ('rubber', XR, 9.)):
        if wheel: lo, hi = (0, 9.) if z == 'butter' else (8., 9.)
        outer = any(k in VERSION['outer'] for k in p['mats']) and p['src'] != 'mech'
        if p['kind'] == 'sheet':
            q = cut(*cut(v, f, m, lo), hi); q = side(*q, lo, hi)
            if q is None: continue
            th = (.033 if outer else .016) if z == 'butter' else (.026 if outer else .014); q = refine(*q, ED); fill[z].append((q[0], q[1], 'sheet', th)); q = (*q, th)
        else:
            q = solidcut(v, f, m, lo, hi)
            if q is None: continue
            q = refine(*q, ED); fill[z].append((q[0], q[1], 'solid' if z == 'rubber' and p['src'] != 'mech' else 'tire', .042 if wheel else .022))
        zones[z].append((p, q))
AV, AF, off = [], [], 0                     # from here on 'the outer skin' means the finished fine one
for z in zones:
    for p, q in zones[z]:
        if len(q) == 4: AV.append(q[0]); AF.append(q[1] + off); off += len(q[0])
ALL = wp.Mesh(wp.array(np.concatenate(AV).astype(np.float32), dtype=wp.vec3), wp.array(np.concatenate(AF).astype(np.int32).ravel(), dtype=wp.int32))
for z in zones: zones[z] = [(p, shell(*q) if len(q) == 4 else q) for p, q in zones[z]]
@wp.kernel
def q_near(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), face: wp.array(dtype=wp.int32), uv: wp.array(dtype=wp.vec2)):
    i = wp.tid(); r = wp.mesh_query_point_no_sign(mesh, p[i], 0.0035)
    if r.result: face[i] = r.face; uv[i] = wp.vec2(r.u, r.v)
def original_normals(v, f, src, f2, pt):
    """the car's own normals (as Blender shades the part) carried over to our finer points; points without an original surface keep their own"""
    x = v[src]; g = vnormals(x, f2); out = g.copy(); cen = x[f2].mean(1); q = x.copy(); s = np.zeros_like(x); n = np.zeros(len(x))
    for k in range(3): n += np.bincount(f2[:, k], minlength=len(x)); s += np.stack([np.bincount(f2[:, k], cen[:, j], len(x)) for j in range(3)], 1)
    d = s / n[:, None] - x; q += d * np.minimum(.0004 / np.maximum(np.linalg.norm(d, axis=1), 1e-9), .3)[:, None]; own = np.zeros(len(x), np.int64); own[f2.ravel()] = np.repeat(pt, 3); hit = 0
    for i, (p, _) in enumerate(zones[z]):
        k = np.nonzero(own == i)[0]
        if len(k) == 0: continue
        m = wp.Mesh(wp.array(p['v'], dtype=wp.vec3), wp.array(p['f'].ravel(), dtype=wp.int32)); fa = wp.full(len(k), -1, dtype=wp.int32); uv = wp.zeros(len(k), dtype=wp.vec2); wp.launch(q_near, len(k), [m.id, wp.array(q[k].astype(np.float32), dtype=wp.vec3), fa, uv]); fa, uv = fa.numpy(), uv.numpy()
        ok = fa >= 0; w = np.stack([uv[:, 0], uv[:, 1], 1 - uv[:, 0] - uv[:, 1]], 1)[ok]; N = (p['cn'][fa[ok]] * w[:, :, None]).sum(1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); j = k[ok]; good = (N * g[j]).sum(1) > .6; out[j[good]] = N[good]; hit += good.sum()
    print('original normals on', int(hit), 'of', len(x), 'points'); return out.astype(np.float32)
P, K = [], []
for zi, z in enumerate(('butter', 'rubber')):
    keys = []
    lo = np.array([XB - .1 if z == 'butter' else XR, -1.05, 0.0]); dim = np.array([1100, 2110, 1400])
    for v, f, kind, th in fill[z]:
        a = np.floor((v.min(0) - th * (kind == 'sheet') - lo) / SP).astype(int); b = np.ceil((v.max(0) + th * (kind == 'sheet') - lo) / SP).astype(int) + 1; a = np.maximum(a, 0); mesh = wp.Mesh(wp.array(v.astype(np.float32), dtype=wp.vec3), wp.array(f.astype(np.int32).ravel(), dtype=wp.int32), support_winding_number=kind != 'sheet')
        for x in range(a[0], b[0], 40):
            g = np.stack(np.meshgrid(np.arange(x, min(x + 40, b[0])), np.arange(a[1], b[1]), np.arange(a[2], b[2]), indexing='ij'), -1).reshape(-1, 3); q = (lo + (g + .5) * SP).astype(np.float32)
            if len(g) == 0: continue
            o = wp.zeros(len(q), dtype=wp.int32); wp.launch(q_sheet if kind == 'sheet' else q_solid, len(q), ([ALL.id] if kind == 'sheet' else []) + [mesh.id, wp.array(q, dtype=wp.vec3), th if kind == 'sheet' else (th if kind == 'tire' else 9.), o]); g = g[o.numpy() == 1].astype(np.int64); keys.append(g[:, 0] << 40 | g[:, 1] << 20 | g[:, 2])
    k = np.unique(np.concatenate(keys)); g = np.stack([k >> 40, k >> 20 & 0xfffff, k & 0xfffff], 1); q = lo + (g + .5) * SP
    q = q[q[:, 0] < XR] if z == 'butter' else q
    # render mesh
    V, F, M, PT, names, mats, off = [], [], [], [], [], [], 0
    for i, (p, (v, f, m)) in enumerate(zones[z]):
        names.append(p['name']); ids = [mats.index(k) if k in mats else (mats.append(k), len(mats) - 1)[1] for k in p['mats']]; V.append(v); F.append(f + off); M.append(np.array(ids)[m]); PT.append(np.full(len(f), i)); off += len(v)
    V = np.concatenate(V); F = np.concatenate(F); M = np.concatenate(M); PT = np.concatenate(PT)
    far = cKDTree(q).query(V, distance_upper_bound=.006)[0]; x = V[~np.isfinite(far)]; x = x[np.unique(np.floor(x / SP).astype(int), axis=0, return_index=True)[1]]
    src, f2 = edges_apart(V.astype(np.float32), F); nrm0 = original_normals(V.astype(np.float32), F, src, f2, PT)
    np.savez(f'{RAW}/{z}_mesh.npz', src=src.astype(np.int32), tris2=f2, nrm0=nrm0, rest=V.astype(np.float32), tris=F.astype(np.int32), mat=M.astype(np.int32), mats=np.array(mats), part=PT.astype(np.int32), parts=np.array(names))
    e, _, c = edges(F); print(z, len(names), 'parts', len(V), 'vertices', len(F), 'triangles, open edges', int((c != 2).sum()), 'particles', len(q), 'volume %.4f' % (len(q) * SP ** 3), 'extra for thin parts', len(x), 'lo', V.min(0).round(3), 'hi', V.max(0).round(3), flush=True)
    q = np.concatenate([q, x]); P.append(q); K.append(np.full(len(q), zi))
P = np.concatenate(P); K = np.concatenate(K); P += np.random.default_rng(1).uniform(-.15, .15, P.shape) * SP; o = np.argsort(np.floor(P[:, 0] / SP).astype(np.int64), kind='stable'); np.savez(f'{RAW}/part.npz', x0=P[o].astype(np.float32), kind=K[o].astype(np.int32), sp=SP)
