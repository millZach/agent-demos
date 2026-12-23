"""Mesh building blocks in plain numpy. Works in Blender and in the system Python; only to_blender() needs bpy.

M        a triangle mesh: v (n,3), t (m,3), uv per corner (m,3,2), mat (m,), a = {name: (n,) floats}
tube     sweep a cross-section along a curve
sheet    turn a grid of points into a thin solid: front, back and rounded rim, cut along any field (bites, tears, holes)
nets     surface of a 3D field (burls, stones, crowns)
noise    gradient noise in 3D, fbm, and 1D helpers"""
import numpy as np

U = np.uint32
def _hash(x, y, z, seed):
    with np.errstate(over="ignore"):
        h = (x.astype(np.int64) & 0xffffffff).astype(U) * U(0x8da6b343) ^ (y.astype(np.int64) & 0xffffffff).astype(U) * U(0xd8163841) ^ (z.astype(np.int64) & 0xffffffff).astype(U) * U(0xcb1ab31f) ^ U((int(seed) * 0x9E3779B1) & 0xffffffff)
        h ^= h >> U(15); h *= U(0x2c1b3c6d); h ^= h >> U(12); h *= U(0x297a2d39); h ^= h >> U(15)
    return h

def noise(p, seed=0):
    """Gradient noise, about -1..1, at points p (...,3)."""
    p = np.asarray(p, np.float64); f = np.floor(p); d = p - f; w = d * d * d * (d * (d * 6 - 15) + 10); out = np.zeros(p.shape[:-1])
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                h = _hash(f[..., 0] + i, f[..., 1] + j, f[..., 2] + k, seed); g = (((h[..., None] >> np.array([0, 10, 20], U)) & U(1023)).astype(np.float64) / 511.5 - 1)
                e = d - np.array([i, j, k]); s = (g * e).sum(-1)
                out += s * (w[..., 0] if i else 1 - w[..., 0]) * (w[..., 1] if j else 1 - w[..., 1]) * (w[..., 2] if k else 1 - w[..., 2])
    return out * 1.5

def fbm(p, seed=0, octaves=4, gain=.5, lac=2.03):
    p = np.asarray(p, np.float64); s, a, n = 0, 1, 0
    for o in range(octaves): s = s + a * noise(p, seed + 17 * o); n += a; a *= gain; p = p * lac + 11.7
    return s / n

def around(a, z, seed=0, octaves=3, k=1.5):
    """Noise on a tube: a (nu,) angles, z (n,1) distance along in units of one feature. Returns (n,nu) without a seam."""
    return fbm(np.stack(np.broadcast_arrays(np.cos(a)[None] * k, np.sin(a)[None] * k, z), -1), seed, octaves)

def n1(t, seed=0, octaves=1):
    t = np.asarray(t, float); return fbm(np.stack([t, t * 0 + .37 + seed * 1.71, t * 0 + .81], -1), seed, octaves)

def ss(a, b, x): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def rot(axis, ang):
    a = unit(axis); c, s = np.cos(ang), np.sin(ang); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) * c + s * K + (1 - c) * np.outer(a, a)

def spline(P, n, closed=False):
    """Smooth curve through control points P (k,d), n points evenly spaced along its length."""
    P = np.asarray(P, float); k = len(P)
    if closed: Q = np.concatenate([P[-1:], P, P[:2]]); seg = k
    else: Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); seg = k - 1
    m = 40; t = np.linspace(0, 1, m, endpoint=False)[:, None]; out = []
    for i in range(seg):
        a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    C = np.concatenate(out + [P[:1] if closed else P[-1:]]); return resample(C, n)

def resample(C, n, at=None):
    C = np.asarray(C, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); q = np.linspace(0, s[-1], n) if at is None else at * s[-1]
    return np.stack([np.interp(q, s, C[:, i]) for i in range(C.shape[1])], -1)

class M:
    def __init__(s, v, t, uv=None, mat=0, a=None):
        s.v = np.asarray(v, float).reshape(-1, 3); s.t = np.asarray(t, np.int64).reshape(-1, 3); s.uv = np.zeros((len(s.t), 3, 2)) if uv is None else np.asarray(uv, float); s.mat = np.full(len(s.t), mat, int) if np.isscalar(mat) else np.asarray(mat, int); s.a = {k: np.broadcast_to(np.asarray(x, float), (len(s.v),)).copy() for k, x in (a or {}).items()}
    def at(s, R=None, T=(0, 0, 0), k=1.0):
        """A moved copy: v -> R (k v) + T"""
        v = s.v * k; v = v if R is None else v @ np.asarray(R).T; return M(v + np.asarray(T, float), s.t, s.uv, s.mat, s.a)
    def put(s, **a):
        for k, x in a.items(): s.a[k] = np.broadcast_to(np.asarray(x, float), (len(s.v),)).copy()
        return s
    def drop(s, thin=False):
        """Throw away points no triangle uses. thin: also triangles with no area (not for meshes that need the same points in several poses)."""
        if thin: c = np.cross(s.v[s.t[:, 1]] - s.v[s.t[:, 0]], s.v[s.t[:, 2]] - s.v[s.t[:, 0]]); ok = (c * c).sum(1) > 1e-22; s.t, s.uv, s.mat = s.t[ok], s.uv[ok], s.mat[ok]
        used = np.zeros(len(s.v), bool); used[s.t] = True; new = np.cumsum(used) - 1; s.v = s.v[used]; s.t = new[s.t]; s.a = {k: x[used] for k, x in s.a.items()}; return s
    @property
    def size(s): lo, hi = s.v.min(0), s.v.max(0); return lo, hi

def join(ms):
    ms = [m for m in ms if m is not None and len(m.t)]; names = sorted({k for m in ms for k in m.a}); off = np.cumsum([0] + [len(m.v) for m in ms])
    return M(np.concatenate([m.v for m in ms]), np.concatenate([m.t + o for m, o in zip(ms, off)]), np.concatenate([m.uv for m in ms]), np.concatenate([m.mat for m in ms]), {k: np.concatenate([m.a.get(k, np.zeros(len(m.v))) for m in ms]) for k in names})

def frames(C, up=(0, 1, 0)):
    """Tangent and two side vectors along a curve, turned as little as possible. The first side vector starts as close to up as it can."""
    C = np.asarray(C, float); T = unit(np.gradient(C, axis=0)); A = np.zeros_like(C); a = np.asarray(up, float); a = a - (a @ T[0]) * T[0]
    if np.linalg.norm(a) < 1e-6: a = np.cross(T[0], (1, 0, 0))
    A[0] = a / np.linalg.norm(a)
    for i in range(1, len(C)):
        a = A[i - 1] - (A[i - 1] @ T[i]) * T[i]; A[i] = a / max(np.linalg.norm(a), 1e-12)
    return T, A, np.cross(T, A)

def grid_tris(nv, nu, wrap=False, P=None):
    """Two triangles per cell, cut along the shorter diagonal when the points P are given."""
    j, i = np.meshgrid(np.arange(nv - 1), np.arange(nu if wrap else nu - 1), indexing="ij"); a = (j * nu + i).ravel(); b = (j * nu + (i + 1) % nu).ravel(); c = b + nu; d = a + nu
    if P is None: return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    Q = P.reshape(-1, 3); f = ((Q[a] - Q[c]) ** 2).sum(1) <= ((Q[b] - Q[d]) ** 2).sum(1)
    return np.concatenate([np.where(f[:, None], np.stack([a, b, c], 1), np.stack([a, b, d], 1)), np.where(f[:, None], np.stack([a, c, d], 1), np.stack([b, c, d], 1))])

def corner_uv(t, u, v, wrap):
    a = np.stack([u[t], v[t]], -1)
    if wrap: x = a[..., 0]; far = (x.max(1) - x.min(1)) > .5; x[far] = np.where(x[far] < .5, x[far] + 1, x[far])
    return a

def tube(C, r, nu=12, up=(0, 1, 0), mat=0, a=None, caps=(False, True), flat=1.0, frame=None, th=None):
    """Sweep along C (n,3). r is (n,) or (n,nu) metres, measured from the curve; column 0 points along up. uv = (around, metres along). th: the angles of the columns if they are not even."""
    C = np.asarray(C, float); n = len(C); r = np.asarray(r, float); r = np.repeat(r[:, None], nu, 1) if r.ndim == 1 else r; T, A, B = frame or frames(C, up); th = np.arange(nu) * 2 * np.pi / nu if th is None else np.asarray(th, float)
    P = C[:, None] + r[..., None] * (np.cos(th)[None, :, None] * A[:, None] + flat * np.sin(th)[None, :, None] * B[:, None]); t = grid_tris(n, nu, True)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); u = np.tile(th / (2 * np.pi), n); v = np.repeat(s, nu); V = P.reshape(-1, 3); uv = corner_uv(t, u, v, True); at = {k: np.repeat(np.broadcast_to(np.asarray(x, float), (n,)), nu) if np.ndim(x) < 2 else np.asarray(x).reshape(-1) for k, x in (a or {}).items()}
    for end, on in ((0, caps[0]), (n - 1, caps[1])):
        if not on: continue
        k = len(V); ring = end * nu + np.arange(nu); V = np.concatenate([V, C[end:end + 1]]); nx = np.roll(ring, -1); tt = np.stack([np.full(nu, k), nx, ring], 1) if end == 0 else np.stack([np.full(nu, k), ring, nx], 1)
        t = np.concatenate([t, tt]); uv = np.concatenate([uv, np.zeros((nu, 3, 2)) + [.5, s[end]]]); at = {q: np.append(x, x[ring].mean()) for q, x in at.items()}
    return M(V, t, uv, mat, at)

def normals(P, wrap=False):
    """Unit normals of a grid (nv,nu,3): d/du x d/dv."""
    du = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if wrap else np.gradient(P, axis=1); return unit(np.cross(du, np.gradient(P, axis=0)))

def clip(t, keep, arrays):
    """Cut triangles along keep = 0, keeping the positive side. arrays are per point; returns the new triangles and arrays."""
    k = keep[t]; ins = k > 0; n = ins.sum(1); n0 = len(keep); out, E = [t[n == 3]], []
    def rolled(sel, first): i = np.arange(3)[None] + first[:, None]; return np.take_along_axis(t[sel], i % 3, 1)
    s = n == 1; q = rolled(s, np.argmax(ins[s], 1)); s2 = n == 2; w = rolled(s2, np.argmin(ins[s2], 1))
    edges = np.concatenate([q[:, [0, 1]], q[:, [0, 2]], w[:, [0, 1]], w[:, [0, 2]]])
    if len(edges):
        e, inv = np.unique(np.sort(edges, 1), axis=0, return_inverse=True); inv = inv.reshape(-1) + n0; a, b = len(q), len(w); f = keep[e[:, 0]] / (keep[e[:, 0]] - keep[e[:, 1]])
        ab, ac, ob, oc = inv[:a], inv[a:2 * a], inv[2 * a:2 * a + b], inv[2 * a + b:]
        out += [np.stack([q[:, 0], ab, ac], 1), np.stack([ob, w[:, 1], w[:, 2]], 1), np.stack([ob, w[:, 2], oc], 1)]
        arrays = [np.concatenate([x, x[e[:, 0]] * (1 - f.reshape((-1,) + (1,) * (x.ndim - 1))) + x[e[:, 1]] * f.reshape((-1,) + (1,) * (x.ndim - 1))]) for x in arrays]
    return np.concatenate(out), arrays

def rims(t):
    """Edges with a triangle on one side only, in that triangle's own direction."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); _, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True); return e[cnt[inv.reshape(-1)] == 1]

def sheet(P, thick, keep=None, a=None, wrap=False, mats=(0, 1, 2), N=None, back=None, uv=None, solid=True, rnd=.45, ref=None):
    """P (nv,nu,3) is the middle of the sheet; its front looks along d/du x d/dv. thick (nv,nu) or a number, metres.
    keep (nv,nu): the sheet ends where it falls to 0. ref: flat pattern (nv,nu,3) that decides the cutting, so every pose gets the same points. back: extra height of the back face, metres (ribs). a: {name: (nv,nu)}."""
    nv, nu = P.shape[:2]; N = normals(P, wrap) if N is None else N; th = np.broadcast_to(np.asarray(thick, float), (nv, nu)).reshape(-1); bk = np.zeros(nv * nu) if back is None else np.asarray(back, float).reshape(-1)
    if uv is None: v, u = np.meshgrid(np.linspace(0, 1, nv), np.arange(nu) / (nu if wrap else nu - 1), indexing="ij")
    else: u, v = uv
    names = list(a or {}); arr = [P.reshape(-1, 3), N.reshape(-1, 3), th, bk, np.stack([np.cos(2 * np.pi * u), np.sin(2 * np.pi * u)], -1).reshape(-1, 2) if wrap else u.reshape(-1), v.reshape(-1)] + [np.broadcast_to(np.asarray(a[k], float), (nv, nu)).reshape(-1) for k in names]; t = grid_tris(nv, nu, wrap, P if ref is None else ref)
    if keep is not None: t, arr = clip(t, np.where(np.abs(keep) < 1e-9, 1e-9, keep).reshape(-1), arr)
    P, N, th, bk, u, v = arr[:6]; at = dict(zip(names, arr[6:])); u = (np.arctan2(u[:, 1], u[:, 0]) / (2 * np.pi)) % 1 if wrap else u; N = unit(N); f = M(P + N * (th / 2)[:, None] if solid else P, t, corner_uv(t, u, v, wrap), mats[0], at)
    if not solid: return f.drop()
    b = M(P - N * (th / 2 + bk)[:, None], t[:, ::-1], corner_uv(t[:, ::-1], u, v, wrap), mats[1], at); e = rims(t); L = P[e[:, 1]] - P[e[:, 0]]; O = unit(np.cross(L, N[e[:, 0]])); k = len(e)
    # outward push per rim point, averaged over its two edges, so the rim has no gaps
    idx, inv = np.unique(e, return_inverse=True); inv = inv.reshape(-1, 2); acc = np.zeros((len(idx), 3)); np.add.at(acc, inv[:, 0], O); np.add.at(acc, inv[:, 1], O); acc = unit(acc); A, B, C = f.v[idx], P[idx] + acc * (th[idx] * rnd)[:, None] - N[idx] * (bk[idx] / 2)[:, None], b.v[idx]; n = len(idx)
    i, j = inv[:, 0], inv[:, 1]; rt = np.concatenate([np.stack([i, i + n, j + n], 1), np.stack([i, j + n, j], 1), np.stack([i + n, i + 2 * n, j + 2 * n], 1), np.stack([i + n, j + 2 * n, j + n], 1)]); r = M(np.concatenate([A, B, C]), rt, corner_uv(rt, np.tile(u[idx], 3), np.tile(v[idx], 3), wrap), mats[2], {q: np.tile(x[idx], 3) for q, x in at.items()})
    return join([f, b, r]).drop()

def nets(f, origin, h, mat=0):
    """Surface nets: the zero surface of f (nx,ny,nz), inside negative. h metres per cell."""
    s = f < 0; c = np.zeros(tuple(np.array(f.shape) - 1), int); acc = np.zeros(c.shape + (3,)); cnt = np.zeros(c.shape)
    corner = lambda A, i, j, k: A[i:A.shape[0] - 1 + i, j:A.shape[1] - 1 + j, k:A.shape[2] - 1 + k]
    for ax in range(3):
        o = [q for q in range(3) if q != ax]
        for p in (0, 1):
            for q in (0, 1):
                a = [0, 0, 0]; a[o[0]], a[o[1]] = p, q; b = list(a); b[ax] = 1; fa, fb = corner(f, *a), corner(f, *b); x = (fa < 0) != (fb < 0); w = np.where(x, fa / np.where(x, fa - fb, 1), 0)
                for d in range(3): acc[..., d] += np.where(x, w if d == ax else a[d], 0)
                cnt += x
    on = cnt > 0; ids = np.full(c.shape, -1); ids[on] = np.arange(on.sum()); I = np.argwhere(on); V = np.asarray(origin) + (I + acc[on] / cnt[on][:, None]) * h; tris = []
    for ax in range(3):
        o = [(ax + 1) % 3, (ax + 2) % 3]; sl0, sl1 = [slice(None)] * 3, [slice(None)] * 3; sl0[ax], sl1[ax] = slice(0, -1), slice(1, None); x = s[tuple(sl0)] != s[tuple(sl1)]; g = np.argwhere(x); g = g[(g[:, o[0]] > 0) & (g[:, o[1]] > 0) & (g[:, o[0]] < f.shape[o[0]] - 1) & (g[:, o[1]] < f.shape[o[1]] - 1)]
        def cell(d0, d1): q = g.copy(); q[:, o[0]] -= d0; q[:, o[1]] -= d1; return ids[tuple(q.T)]
        a, b, cc, d = cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0); fl = s[tuple(g.T)]; quad = np.stack([a, b, cc, d], 1); quad = np.where(fl[:, None], quad, quad[:, ::-1]); tris += [quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]]
    return M(V, np.concatenate(tris), None, mat)

def save(m, path): np.savez_compressed(path, v=m.v.astype(np.float32), t=m.t.astype(np.int32), uv=m.uv.astype(np.float32), mat=m.mat.astype(np.int16), names=np.array(list(m.a)), **{"a_" + k: x.astype(np.float32) for k, x in m.a.items()})
def read(path): z = np.load(path); return M(z["v"], z["t"], z["uv"], z["mat"], {str(k): z["a_" + str(k)] for k in z["names"]})

def to_blender(m, name, mats=(), keys=None, uv=True, attrs=None):
    """A Blender mesh. keys: {shape key name: (n,3) positions}. Returns the mesh, or an object holding it when keys are given."""
    import bpy
    n, k = len(m.v), len(m.t); me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set("co", m.v.astype(np.float32).ravel()); me.loops.add(3 * k); me.loops.foreach_set("vertex_index", m.t.astype(np.int32).ravel()); me.polygons.add(k); me.polygons.foreach_set("loop_start", np.arange(0, 3 * k, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", m.mat.astype(np.int32)); me.update(calc_edges=True); me.shade_smooth()
    if uv: me.uv_layers.new(name="uv").data.foreach_set("uv", m.uv.astype(np.float32).ravel())
    for q, x in m.a.items():
        if attrs is None or q in attrs: me.attributes.new(q, "FLOAT", "POINT").data.foreach_set("value", x.astype(np.float32))
    for x in mats: me.materials.append(x)
    if not keys: return me
    o = bpy.data.objects.new(name, me); o.shape_key_add(name="Basis")
    for q, x in keys.items(): o.shape_key_add(name=q, from_mix=False).data.foreach_set("co", np.asarray(x, np.float32).ravel())
    return o
