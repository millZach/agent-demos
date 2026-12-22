"""numpy tools of the terrain part: threaded noise, broken-rock relief, crack-free ground mesh, fitted stones. No Blender except put()."""
import math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
POOL = ThreadPoolExecutor(8)
def par(fn, *A, chunk=30000):
    """fn over slices of the arrays on several threads. fn returns one array or a tuple of arrays."""
    A = [np.asarray(a) for a in A]; n = len(A[0])
    if n <= chunk: return fn(*A)
    R = list(POOL.map(lambda i: fn(*(a[i:i + chunk] for a in A)), range(0, n, chunk))); return tuple(np.concatenate(q) for q in zip(*R)) if isinstance(R[0], tuple) else np.concatenate(R)
def _eye(W):
    if not hasattr(W, '_eye'): n = len(W.cams); i = np.arange(n) if W.shot == 'free' else np.unique(np.linspace(0, n - 1, min(n, 11)).astype(int)); W._eye = (W.cams[i].astype('f4'), None if W.targets is None else W.targets[i].astype('f4'))
    return W._eye
def near(W, P):
    """Smallest distance from each point to the camera in this shot. Same as W.near, but quick for many points."""
    C, _ = _eye(W); P = np.atleast_2d(np.asarray(P, 'f4')); return np.sqrt(par(lambda q: np.min([((q - c) ** 2).sum(1) for c in C], axis=0), P))
def seen(W, P, rad=0.0, margin=1.25):
    """True where a ball round each point can come into the picture. Same as W.seen, but quick."""
    C, G = _eye(W); P = np.atleast_2d(np.asarray(P, 'f4')); R = np.broadcast_to(np.asarray(rad, 'f4'), len(P))
    if G is None: return np.ones(len(P), bool)
    hx = 18 / W.lens * margin; hy = hx * 9 / 16 * 1.1; B = []
    for c, t in zip(C, G): f = (t - c) / np.linalg.norm(t - c); r = np.cross(f, [0, 0, 1]); r = (r / np.linalg.norm(r)).astype('f4'); B.append((c, f, r, np.cross(r, f)))
    def one(q, rr):
        out = np.zeros(len(q), bool)
        for c, f, r, u in B: v = q - c; z = v @ f; zz = np.maximum(z, 0); out |= (z > -rr) & (np.abs(v @ r) < zz * hx + rr * 1.5) & (np.abs(v @ u) < zz * hy + rr * 1.5)
        return out
    return par(one, P, R)
def facing(W, P, O, slack=.45):
    """True where a surface at P that looks along O can be turned towards the camera at some time in the shot."""
    C, _ = _eye(W); P = np.atleast_2d(np.asarray(P, 'f4')); out = np.zeros(len(P), bool)
    for c in C: v = c - P; out |= (v * O).sum(1) > -slack * np.linalg.norm(v, axis=1)
    return out
def buried(W, P):
    """True where the island itself always stands between the camera and a point below its rim."""
    import layout as L
    C, _ = _eye(W); P = np.atleast_2d(np.asarray(P, 'f4')); out = P[:, 2] < 4
    for c in C:
        if c[2] < 12 or not out.any(): return np.zeros(len(P), bool)
        t = (6 - P[:, 2]) / (c[2] - P[:, 2]); q = P + (c - P) * t[:, None]; out &= L.edge(q[:, 0], q[:, 1]) > 7
    return out
def around(W, cx, cy, z, R, m, least=18, back=2.6):
    """Angles round a pillar: steps of m where it faces the camera, wider behind."""
    a = np.linspace(0, 2 * np.pi, 360, endpoint=False); O = np.c_[np.cos(a), np.sin(a), np.zeros(360)]; f = facing(W, np.array([cx, cy, z]) + O * R, O); q = np.where(f, m, m * back); q = np.minimum(q, 2 * np.pi * R / least); c = np.r_[0, np.cumsum(2 * np.pi * R / 360 / q)]; n = max(int(np.ceil(c[-1])), least)
    return np.interp(np.arange(n) / n * c[-1], c, np.linspace(0, 2 * np.pi, 361))
def ss(a, b, x): y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)

# ---------------------------------------------------------------- noise
_r = np.random.default_rng(77); _P = np.tile(_r.permutation(256), 3).astype('i4'); _G = _r.normal(size=(256, 3)); _G = (_G / np.linalg.norm(_G, axis=1)[:, None]).astype('f4'); _U = _r.random((256, 4)).astype('f4')
def n3(x, y, z, s=0):
    """Gradient noise, about -1..1."""
    x, y, z = np.asarray(x, 'f4') + s * 3.717, np.asarray(y, 'f4') + s * 7.31, np.asarray(z, 'f4') - s * 5.13; x, y, z = np.broadcast_arrays(x, y, z); ix, iy, iz = np.floor(x), np.floor(y), np.floor(z); x, y, z = x - ix, y - iy, z - iz
    X, Y, Z = (ix.astype('i4') + 31 * s) & 255, iy.astype('i4') & 255, iz.astype('i4') & 255; u, v, w = (t * t * t * (t * (t * 6 - 15) + 10) for t in (x, y, z)); out = 0
    for a in (0, 1):
        pa = _P[X + a]; wa = u if a else 1 - u
        for b in (0, 1):
            pb = _P[pa + Y + b]; wb = wa * (v if b else 1 - v)
            for c in (0, 1): g = _G[_P[pb + Z + c]]; out = out + wb * (w if c else 1 - w) * (g[..., 0] * (x - a) + g[..., 1] * (y - b) + g[..., 2] * (z - c))
    return out * 1.55
def f3(x, y, z, s=0, o=4, g=.5):
    a, t, f = 1.0, 0, 1.0
    for k in range(o): t = t + a * n3(x * f, y * f, z * f, s + k); a *= g; f *= 2.07
    return t
def cells(x, y, z, s=0, jit=.75):
    """Broken blocks: random value of the nearest cell, distance to the crack (0 at it), and a tilt value inside the block."""
    x, y, z = (np.asarray(t, 'f4') + o for t, o in ((x, s * 1.37), (y, s * 2.91), (z, s * 4.33))); bx, by, bz = (np.floor(t - .5).astype('i4') for t in (x, y, z)); d1 = np.full(x.shape, 9e9, 'f4'); d2 = d1.copy(); hid = np.zeros(x.shape, 'i4'); T = np.zeros(x.shape, 'f4')
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = _P[_P[_P[(bx + a + 17 * s) & 255] + ((by + b) & 255)] + ((bz + c) & 255)]; q = _U[h]; dx, dy, dz = x - (bx + a + .5 + jit * (q[..., 0] - .5)), y - (by + b + .5 + jit * (q[..., 1] - .5)), z - (bz + c + .5 + jit * (q[..., 2] - .5)); d = dx * dx + dy * dy + dz * dz
                m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); hid = np.where(m, h, hid); g = _G[h]; T = np.where(m, g[..., 0] * dx + g[..., 1] * dy + g[..., 2] * dz, T)
    return _U[hid, 3], np.sqrt(d2) - np.sqrt(d1), T

# ---------------------------------------------------------------- layered rock
def _strata():
    """Hardness of the rock by height: thick beds, thin beds, and a colour that changes from bed to bed."""
    rg = np.random.default_rng(5); z = np.arange(-300, 200, .05); hard, thin, col = (np.zeros(len(z), 'f4') for _ in range(3))
    for out, lo, hi, p in ((hard, 1.1, 11, 1.7), (thin, .28, 1.5, 1.2)):
        t, k = -300.0, 0
        while t < 200:
            h = lo + (hi - lo) * rg.random() ** p * (1 if rg.random() < .7 else .3); m = (z >= t) & (z < t + h); f = (z[m] - t) / h; v = (rg.uniform(.35, 1) if k % 2 else -rg.uniform(.2, 1)); out[m] = v + (.35 * (1 - (2 * f - 1) ** 4) if k % 2 else -.15 * np.sin(np.pi * f))
            if out is hard: col[m] = rg.random()
            else: col[m] += rg.uniform(-.22, .22)
            t += h; k += 1
    k = np.hanning(9); k /= k.sum(); return z, np.convolve(hard, k, 'same').astype('f4'), np.convolve(thin, k[2:7] / k[2:7].sum(), 'same').astype('f4'), np.clip(col, 0, 1).astype('f4')
SZ, S_HARD, S_THIN, S_COL = _strata()
def bed(x, y, z): return z + 4.5 * n3(x / 90, y / 90, z / 200, 1) + .9 * n3(x / 19, y / 19, z / 40, 2) + .07 * x - .045 * y
def rock(x, y, z, big=1.0, blk=1.0, fine=True):
    """Relief of a cliff in metres outwards, bed colour 0..1, and dirt 0..1 (cracks and hollows). big scales ribs and gullies, blk the broken blocks."""
    zs = bed(x, y, z); i = np.clip(((zs + 300) * 20).astype('i4'), 0, len(SZ) - 1); m = ss(-.45, .5, n3(x / 34, y / 34, z / 55, 3)); m2 = ss(-.3, .6, n3(x / 23, y / 23, z / 23, 4))
    rib = 1 - 2 * np.abs(n3(x / 23, y / 23, z / 120, 5)); rib2 = 1 - 2 * np.abs(n3(x / 8.5, y / 8.5, z / 45, 6)); h1, e1, t1 = cells(x / 7.5, y / 7.5, z / 10, 1); h2, e2, t2 = cells(x / 2.7, y / 2.7, z / 3.6, 2)
    d = big * (5.2 * rib + 1.7 * rib2 * (.4 + m2)) + min(blk, 1) * (.55 + 1.75 * m) * S_HARD[i] + min(blk, 1) * (.15 + .4 * m2) * S_THIN[i] + blk * (3.0 * (h1 - .5) + 1.5 * t1 + .95 * (h2 - .5) + .75 * t2 - .9 * ss(.05, 0, e1) - .3 * ss(.06, 0, e2))
    dirt = np.maximum(.55 * ss(.06, 0, e1), .5 * ss(.08, 0, e2)) + .5 * ss(.1, -.8, S_HARD[i] * m) + .45 * ss(.1, -.9, rib2)
    if fine: h3, e3, t3 = cells(x / .95, y / .95, z / 1.15, 3); d = d + .32 * (h3 - .5) + .3 * t3 - .1 * ss(.1, 0, e3) + .16 * f3(x / 1.6, y / 1.6, z / 1.6, 8, 3); dirt = np.maximum(dirt, .5 * ss(.12, 0, e3))
    return d.astype('f4'), S_COL[i], np.clip(dirt, 0, 1).astype('f4')

def crag(x, y, z):
    """Relief of a granite crag: tall broken pillars, tilted joints, few ledges. Same three values as rock()."""
    zs = bed(x, y, z) + .42 * x - .30 * y; i = np.clip(((zs + 300) * 20).astype('i4'), 0, len(SZ) - 1); m2 = ss(-.3, .6, n3(x / 23, y / 23, z / 23, 4)); lean = 2.2 * n3(x / 40, y / 40, z / 30, 14); X, Y = x + lean, y + .16 * z; rib = 1 - 2 * np.abs(n3(X / 21, Y / 21, z / 95, 15)); rib2 = 1 - 2 * np.abs(n3(X / 8, Y / 8, z / 38, 16))
    h0, e0, t0 = cells(X / 7.5, Y / 7.5, z / 30, 11); h1, e1, t1 = cells(X / 3.6, Y / 3.6, z / 10, 12); h2, e2, t2 = cells(x / 1.5, y / 1.5, z / 2.6, 13); d = 4.6 * rib + 1.6 * rib2 + 4.6 * (h0 - .5) + 2.0 * t0 + 2.0 * (h1 - .5) + 1.2 * t1 + .7 * (h2 - .5) + .5 * t2 - 1.3 * ss(.10, 0, e0) - .5 * ss(.10, 0, e1) - .14 * ss(.1, 0, e2) + .55 * m2 * S_HARD[i] + .22 * f3(x / 1.6, y / 1.6, z / 1.6, 8, 3)
    dirt = np.maximum(ss(.16, 0, e0), .8 * ss(.13, 0, e1)) + .5 * ss(.1, -.9, rib2) + .3 * ss(.12, 0, e2); return d.astype('f4'), np.clip(.55 * S_COL[i] + .45 * h1, 0, 1).astype('f4'), np.clip(dirt, 0, 1).astype('f4')

# ---------------------------------------------------------------- the ground mesh: squares that halve in size where detail is wanted, joined without cracks
def quadtree(x0, y0, nx, ny, s0, levels, want):
    """want(x, y, s) -> cell size wanted anywhere in the cell of size s centred on x, y. Returns x, y of the vertices, quads, triangles."""
    M = 1 << 20; J, I = np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij'); E = [np.unique(I.ravel().astype('i8') * M + J.ravel())]
    for l in range(levels):
        i, j = E[-1] // M, E[-1] % M; s = s0 / 2 ** l; w = want(x0 + (i + .5) * s, y0 + (j + .5) * s, s)
        q = w < s * .75; i, j = i[q], j[q]; E.append(np.unique(np.concatenate([(2 * i + a) * M + 2 * j + b for a in (0, 1) for b in (0, 1)])) if q.any() else np.zeros(0, 'i8'))
    for l in range(levels, 0, -1):       # a cell and its neighbour never differ by more than one halving
        if not len(E[l]): continue
        i, j = E[l] // M // 2, E[l] % M // 2; P = np.unique(i * M + j); i, j = P // M, P % M; n = 2 ** (l - 1); N = [P]
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): k = (i + a >= 0) & (i + a < nx * n) & (j + b >= 0) & (j + b < ny * n); N.append((i[k] + a) * M + j[k] + b)
        N = np.unique(np.concatenate(N))
        if l > 1: i, j = N // M // 2 * 2, N % M // 2 * 2; N = np.concatenate([(i + a) * M + j + b for a in (0, 1) for b in (0, 1)])
        E[l - 1] = np.unique(np.concatenate([E[l - 1], N])); par_ = np.unique(P); E[l] = np.unique(np.concatenate([(2 * (par_ // M) + a) * M + 2 * (par_ % M) + b for a in (0, 1) for b in (0, 1)]))
    LI, LJ, LS = [], [], []
    for l in range(levels + 1):
        if not len(E[l]): continue
        k = E[l]; P = np.unique(E[l + 1] // M // 2 * M + E[l + 1] % M // 2) if l < levels and len(E[l + 1]) else np.zeros(0, 'i8'); k = k[~np.isin(k, P)]; f = 2 ** (levels - l); LI.append(k // M * f); LJ.append(k % M * f); LS.append(np.full(len(k), f))
    i, j, f = np.concatenate(LI), np.concatenate(LJ), np.concatenate(LS); key = lambda a, b: a * (M * 4) + b; corner = [key(i, j), key(i + f, j), key(i + f, j + f), key(i, j + f)]; K = np.unique(np.concatenate(corner)); idx = lambda q: np.searchsorted(K, q); h = f // 2; mids = [key(i + h, j), key(i + f, j + h), key(i + h, j + f), key(i, j + h)]
    has = [np.isin(m, K) & (f > 1) for m in mids]; hang = np.any(has, axis=0); C4 = np.stack([idx(c) for c in corner], 1); Q = C4[~hang]; nh = int(hang.sum()); c0 = len(K) + np.arange(nh); T = []
    for e in range(4):
        a, b, m, hm = C4[hang, e], C4[hang, (e + 1) % 4], idx(np.minimum(mids[e][hang], K[-1])), has[e][hang]; T += [np.stack([c0[hm], a[hm], m[hm]], 1), np.stack([c0[hm], m[hm], b[hm]], 1), np.stack([c0[~hm], a[~hm], b[~hm]], 1)]
    s = s0 / 2 ** levels; vx, vy = np.r_[K // (M * 4), i[hang] + f[hang] / 2] * s + x0, np.r_[K % (M * 4), j[hang] + f[hang] / 2] * s + y0; return vx, vy, Q, np.concatenate(T) if T else np.zeros((0, 3), int)
def tidy(V, FS, attrs=None):
    """Drop unused vertices. FS is a list of face arrays."""
    use = np.zeros(len(V), bool)
    for F in FS: use[F.ravel()] = True
    new = np.cumsum(use) - 1; return V[use], [new[F] for F in FS], {k: v[use] for k, v in (attrs or {}).items()}

def put(W, name, V, FS, mats, smooth=True, attrs=None, mi=None, proto=False):
    """Mesh from a list of face arrays (triangles and quads together). attrs: {name: per-vertex values}."""
    import bpy
    FS = [np.asarray(F, 'i4') for F in (FS if isinstance(FS, (list, tuple)) else [FS]) if len(F)]; me = bpy.data.meshes.new(f'{W.part}_{name}'); V = np.asarray(V, 'f4'); ln = np.concatenate([np.full(len(F), F.shape[1], 'i4') for F in FS]); fl = np.concatenate([F.ravel() for F in FS])
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4'))
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, 'i4'))
    for an, v in (attrs or {}).items():
        v = np.asarray(v, 'f4')
        if v.ndim == 1: me.attributes.new(an, 'FLOAT', 'POINT').data.foreach_set('value', v)
        else: me.attributes.new(an, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.ravel())
    me.update(calc_edges=True); (me.shade_smooth if smooth else me.shade_flat)()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me)
    if proto: W.lib.objects.link(ob); return ob
    return W.link(ob)
def sheet(nu, nv, wrap=False):
    """Quads of a (nv, nu) lattice, row by row. wrap joins the last column to the first."""
    i = np.arange(nu if wrap else nu - 1); j = np.arange(nv - 1)[:, None] * nu; k = (i + 1) % nu; return np.stack([(j + i).ravel(), (j + k).ravel(), (j + nu + k).ravel(), (j + nu + i).ravel()], 1)

# ---------------------------------------------------------------- fitted stones
class Stones:
    """Stones that share a flat face without overlapping, like a jigsaw. Each one is a set of straight cuts round a centre: c (n,2), nrm (n,k,2), d (n,k)."""
    def __init__(s, c, nrm, d, tint, seed): s.c, s.nrm, s.d, s.tint, s.seed = c, nrm, d, tint, seed
    def pick(s, k): return Stones(s.c[k], s.nrm[k], s.d[k], s.tint[k], s.seed[k])
    def cut(s, n, d):
        """Cut away everything past the line n.p = d. Stones whose centre is past it go."""
        n = np.asarray(n, float); dd = d - s.c @ n; k = dd > .05; q = s.pick(k); q.nrm = np.concatenate([q.nrm, np.broadcast_to(n, (len(q.c), 1, 2))], 1); q.d = np.c_[q.d, dd[k]]; return q
def fitted(seed, U, V, su, sv, wrap=False, jit=.26, small=.0, grow=0.0, brick=False, k=14):
    """Rough courses of stones about su wide and sv high filling the rectangle 0..U by 0..V. grow > 0 makes the lower ones bigger. wrap makes it repeat along u."""
    rg = np.random.default_rng(seed); h = []
    while sum(h) < V: h.append(sv * rg.uniform(.78, 1.28) * (1 + grow * (1 - 2 * min(sum(h) / V, 1))))
    h = np.array(h) * V / sum(h); v0 = np.r_[0, np.cumsum(h)[:-1]]; P = []; R = []
    for r, (a, b) in enumerate(zip(v0, h)):
        w = su * (b / sv) ** .8; n = max(int(round(U / w)), 2 if wrap else 1); x = np.cumsum(rg.uniform(.68, 1.4, n)); x = (x - x[0] / 2) / x[-1] * U + rg.uniform(0, U if wrap else 0); P.append(np.c_[x % U if wrap else x, a + b / 2 + rg.normal(0, jit * .35 if not brick else .01, n) * b]); R.append(np.full(n, r))
    P = np.vstack(P); w = np.zeros(len(P)); n = len(P)
    if small:      # little wedge stones between the big ones
        q = np.c_[rg.uniform(0, U, int(n * small)), rg.uniform(sv * .3, V - sv * .3, int(n * small))]; P = np.vstack([P, q]); w = np.r_[w, np.full(len(q), -.11 * su * su)]; n = len(P)
    asp = su / sv
    for last in (0, 1):      # stones squeezed out by their neighbours are taken away first, then the rest is fitted again without holes
        n = len(P); Q = P * (1, asp); A = np.vstack([Q, Q + (U, 0), Q - (U, 0)]) if wrap else Q; wa = np.tile(w, 3) if wrap else w; kk = min(k, len(A) - 1); nr, dd = np.zeros((n, kk, 2)), np.zeros((n, kk))
        o = np.argsort(Q[:, 0], kind='stable'); oa = np.argsort(A[:, 0], kind='stable'); ax = A[oa, 0]; reach = max(5 * su, 3 * sv * asp)
        for i in range(0, n, 150):
            me = o[i:i + 150]; a, b = np.searchsorted(ax, [Q[me[0], 0] - reach, Q[me[-1], 0] + reach]); c = oa[a:b]; D = ((Q[me, None] - A[None, c]) ** 2).sum(2); D[me[:, None] == c[None]] = 1e9; kj = min(kk, len(c) - 1); t = np.argpartition(D, kj - 1, 1)[:, :kj]; j = c[t]; v = A[j] - Q[me, None]; m = ((v ** 2).sum(2) + w[me, None] - wa[j]) / 2      # points p with v.p < m belong to this stone
            v = v * (1, asp); l = np.linalg.norm(v, axis=2); nr[me, :kj] = v / l[..., None]; dd[me, :kj] = m / l; nr[me, kj:] = nr[me, :1]; dd[me, kj:] = dd[me, :1]
        if not last: q = dd.min(1) > .055; P, w = P[q], w[q]
    s = Stones(P, nr, np.maximum(dd, .03), rg.random(n), rg.integers(0, 1 << 20, n)); s = s.cut((0, 1), V).cut((0, -1), 0.0); return s if wrap else s.cut((1, 0), U).cut((-1, 0), 0.0)
def coursed(seed, U, V, su, sv, wrap=False, skew=.03, vary=.3):
    """Straight rows of squared blocks, joints staggered: paving, dressed walls, kerbs."""
    rg = np.random.default_rng(seed); n = max(int(round(V / sv)), 1); h = rg.uniform(1 - vary * .6, 1 + vary * .6, n); e = np.r_[0, np.cumsum(h)] / h.sum() * V; C, N, D = [], [], []
    for a, b in zip(e[:-1], e[1:]):
        m = max(int(round(U / su)), 2 if wrap else 1); x = np.r_[0, np.cumsum(rg.uniform(1 - vary, 1 + vary, m))]; x = x / x[-1] * U + (rg.uniform(0, su) if wrap else 0); t = rg.normal(0, skew, m + 1); t[-1] = t[0]
        for i in range(m):
            c = np.array([(x[i] + x[i + 1]) / 2, (a + b) / 2]); C.append(c); q = []
            for px, tt, sg in ((x[i], t[i], -1), (x[i + 1], t[i + 1], 1)): k = np.array([1.0, tt]) * sg; k /= np.hypot(*k); q.append((k, float(k @ (np.array([px, c[1]]) - c))))
            q += [(np.array([0.0, 1.0]), b - c[1]), (np.array([0.0, -1.0]), c[1] - a)]; N.append([k for k, _ in q]); D.append([d for _, d in q])
    n = len(C); return Stones(np.array(C), np.array(N), np.array(D), rg.random(n), rg.integers(0, 1 << 20, n))
def carve(s, gap=.018, M=20, rings=(1, 1, .93, .7, .36), deep=.3, bulge=.018, rough=.02, step=.03, tilt=.05, corner=24, edge=.035, nscale=.35, split=.5):
    """Turn Stones into a mesh in (u, v, w): w outwards. Returns V, quads, tris, attributes tint and edge (1 on the arris)."""
    n = len(s.c); ph = np.linspace(0, 2 * np.pi, M, endpoint=False) + .13; d = np.maximum(s.d - gap / 2, .015)
    def reach(dr): q = np.maximum(np.einsum('nkj,nmj->nmk', s.nrm, dr), 0) / d[:, None, :]; return 1 / np.maximum((q ** corner).sum(2) ** (1 / corner), .05)
    e4 = reach(np.broadcast_to(np.array([(1, 0), (0, 1), (-1, 0), (0, -1)], float), (n, 4, 2))); dr = np.stack([np.cos(ph)[None] * (e4[:, :1] + e4[:, 2:3]), np.sin(ph)[None] * (e4[:, 1:2] + e4[:, 3:4])], 2); dr /= np.linalg.norm(dr, axis=2)[..., None]      # more corners' worth of points on long stones
    if M <= 12:      # few points: put them on the true corners of the stone, and spread what is left over
        K = 72; ph = np.linspace(0, 2 * np.pi, K, endpoint=False); q = np.stack([np.cos(ph)[None] * (e4[:, :1] + e4[:, 2:3]), np.sin(ph)[None] * (e4[:, 1:2] + e4[:, 3:4])], 2); q = (q / np.linalg.norm(q, axis=2)[..., None]).astype('f4'); even = np.where((np.arange(K) * M) % K < M, .5, 0) + np.linspace(.01, 0, K); pick = []
        for c in range(0, n, 3000): h = (np.einsum('nkj,nmj->nmk', s.nrm[c:c + 3000].astype('f4'), q[c:c + 3000]) / d[c:c + 3000, None, :].astype('f4')).argmax(2); g = np.take_along_axis(s.nrm[c:c + 3000], h[..., None], 1); turn = 1 - (g * np.roll(g, 1, 1)).sum(2); pick.append(np.sort(np.argsort(-(turn + .06 * even), 1)[:, :M], 1))
        dr = np.take_along_axis(q, np.concatenate(pick)[..., None], 1).astype(float); corner = max(corner, 48)
    r = reach(dr)
    rg = np.random.default_rng(int(s.seed.sum()) % (1 << 31)); H = rg.normal(0, step, n); TL = rg.normal(0, tilt, (n, 2)); R = np.array(rings); m = len(R); e = np.array([-deep, -edge] + [0] * (m - 2)); size = np.median(r, 1); V = np.zeros((n, m * M + 1, 3), 'f4')
    ins = np.minimum(edge * .8 / size, .2)      # rounded arris of about the same width on big and small stones
    for a in range(m):      # a ring value of 0 means: right behind the arris, which keeps the face flat and the edge crisp
        soft = a == 2 or R[a] == 0; f = 1 - ins[:, None] * (1.0 if a == 2 else 1.9) if soft else R[a]; off = r[..., None] * dr * (f[..., None] if soft else f); g = np.clip(1 - (.93 if soft else R[a]) ** 2, 0, 1); V[:, a * M:(a + 1) * M, :2] = s.c[:, None] + off; V[:, a * M:(a + 1) * M, 2] = e[a] + (0 if a == 0 else 1) * (H[:, None] + (off * TL[:, None]).sum(2) + bulge * g * np.minimum(size[:, None] / .3, 1.6))
    V[:, -1, :2] = s.c; V[:, -1, 2] = H + bulge * np.minimum(size / .3, 1.6)
    if split:      # one or two chisel facets across every face
        for q in range(2): a = rg.uniform(0, 6.28, n); o_ = V[..., :2] - s.c[:, None]; f = (o_[..., 0] * np.cos(a)[:, None] + o_[..., 1] * np.sin(a)[:, None]) / size[:, None] - rg.uniform(-.1, .7, n)[:, None]; g = rg.random(n)[:, None]; V[:, M:, 2] -= (np.maximum(f, 0) * split * .22 * size[:, None] * g)[:, M:]
    if rough:
        o = (s.seed % 997)[:, None] * 1.0; b = slice(M, None); p = V[:, b]; q = f3(p[..., 0] / nscale + o, p[..., 1] / nscale - o, o * .37, 9, 3); V[:, b, 2] += rough * q; V[:, M:2 * M, :2] += (off_n := (rough * .8 * n3(p[:, :M, 0] / nscale * 2 + o, p[:, :M, 1] / nscale * 2, o * .11 + 5, 10))[..., None] * dr)
    b = np.arange(n)[:, None] * (m * M + 1); i = np.arange(M); j = (i + 1) % M; F = [np.stack([b + a * M + i, b + a * M + j, b + (a + 1) * M + j, b + (a + 1) * M + i], 2).reshape(-1, 4) for a in range(m - 1)]; T = np.stack([b + (m - 1) * M + i, b + (m - 1) * M + j, np.broadcast_to(b + m * M, (n, M))], 2).reshape(-1, 3)
    ed = np.concatenate([np.repeat(([1.0, .9, .35] + [.12] * max(m - 3, 0))[:m], M), [0.05]]); return V.reshape(-1, 3), np.concatenate(F), T, dict(tint=np.repeat(s.tint, m * M + 1), edge=np.tile(ed, n))
class Pile:
    """Collects (V, quads, tris, attributes) pieces into one mesh."""
    def __init__(s): s.V, s.Q, s.T, s.A, s.n = [], [], [], [], 0
    def add(s, V, Q, T, A): s.V.append(V); s.Q.append(np.asarray(Q, int).reshape(-1, 4) + s.n); s.T.append(np.asarray(T, int).reshape(-1, 3) + s.n); s.A.append(A); s.n += len(V)
    def get(s): return np.concatenate(s.V), [np.concatenate(s.Q), np.concatenate(s.T)], {k: np.concatenate([a[k] for a in s.A]) for k in s.A[0]}
def slab(seed, L=1.0, D=.4, H=.18, wear=.03, nx=10, ny=5, rough=.012):
    """One worn block, centred on x and y, top at z = 0: a rounded box pressed into shape. Returns V, quads, tris, attributes."""
    rg = np.random.default_rng(seed); n = 8; P = []; F = []; c = 0
    def ax(k, l): t = np.linspace(-1, 1, k); return np.sign(t) * (1 - (1 - np.abs(t)) ** 1.7) * l / 2
    X, Y, Z = ax(nx, L), ax(ny, D), ax(4, H)
    for A, B, f in ((X, Y, lambda a, b: (a, b, H / 2)), (Y, X, lambda a, b: (b, a, -H / 2)), (X, Z, lambda a, b: (a, -D / 2, b)), (Z, X, lambda a, b: (b, D / 2, a)), (Y, Z, lambda a, b: (L / 2, a, b)), (Z, Y, lambda a, b: (-L / 2, b, a))):
        a, b = np.meshgrid(A, B); p = np.stack(np.broadcast_arrays(*f(a, b)), 2).reshape(-1, 3).astype(float); P.append(p); F.append(sheet(len(A), len(B)) + c); c += len(p)
    P = np.vstack(P); h = np.array([L, D, H]) / 2; rr = min(wear, H * .45); core = np.clip(P, -(h - rr), h - rr); d = P - core; l = np.linalg.norm(d, axis=1)[:, None]; ed = (np.sort(np.abs(d), 1)[:, 1] > rr * .3).astype(float); P = core + d / np.maximum(l, 1e-9) * np.minimum(l, rr); o = seed * 3.1
    P[:, 2] += rough * 1.6 * f3(P[:, 0] / .3 + o, P[:, 1] / .3, 0, 3, 2) - .5 * wear * np.exp(-(P[:, 0] / (L * .4)) ** 2) * ss(D * .1, -D * .5, P[:, 1]); P += rough * np.stack([n3(P[:, 0] / .12 + o, P[:, 1] / .12, P[:, 2] / .12, q) for q in (1, 2, 3)], 1); P[:, 2] -= H / 2
    return P.astype('f4'), np.concatenate(F), np.zeros((0, 3), int), dict(tint=np.full(len(P), rg.random()), edge=ed)
def boulder(seed, nu=20, nv=13, flat=.72, rough=1.0):
    """A field stone about 1 across, sitting on z = 0 with a third of it below."""
    rg = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(0, 2 * np.pi, nu, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, nv)); D = np.stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)], 2).reshape(-1, 3); r = np.full(len(D), .56)
    for _ in range(11): n = rg.normal(size=3); n /= np.linalg.norm(n); q = D @ n; r = np.minimum(r, np.where(q > .05, rg.uniform(.36, .53) / np.maximum(q, .05), 9))      # flat broken faces
    o = seed * 1.9; r = r * (1 + .10 * rough * f3(D[:, 0] * 1.6 + o, D[:, 1] * 1.6, D[:, 2] * 1.6, 2, 4)); V = D * r[:, None] * np.array([1.0, rg.uniform(.65, .95), flat * rg.uniform(.8, 1.15)]); V[:, 2] += .12
    return V.astype('f4'), sheet(nu, nv, True), np.zeros((0, 3), int), dict(tint=np.full(len(V), rg.random()), edge=np.zeros(len(V)))
