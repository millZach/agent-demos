"""World 7 helper: mesh building in plain numpy (no Blender needed, so shapes can be checked on their own).
A shape is (V, [face arrays]). Geo collects shapes with a material key, a per-face random number and three per-vertex masks ('av')."""
import math
import numpy as np
TAU = 2 * math.pi; PI = math.pi

def ss(a, b, x): y = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rot_about(u, a):
    u = unit(u); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def facing(d, up=(0, 0, 1)):
    """Rotation taking +z to d, with +y as close to 'up' as it can be."""
    z = unit(d); x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6: x = np.array([1.0, 0, 0])
    x = unit(x); return np.c_[x, np.cross(z, x), z]
def fwd_up(f, up=(0, 0, 1)):
    """Rotation taking +y to f and +z as close to 'up' as it can be (the frame every bee is built in)."""
    y = unit(f); x = unit(np.cross(y, up)); return np.c_[x, y, np.cross(x, y)]
def euler(M):
    """(n,3,3) rotations to xyz euler angles, as Blender's instancer wants them."""
    M = np.asarray(M, float).reshape(-1, 3, 3); sy = np.hypot(M[:, 0, 0], M[:, 1, 0]); return np.c_[np.arctan2(M[:, 2, 1], M[:, 2, 2]), np.arctan2(-M[:, 2, 0], sy), np.arctan2(M[:, 1, 0], M[:, 0, 0])]

# ---------------------------------------------------------------- noise: sums of sines, smooth, seeded, the same in every process
class Wob:
    def __init__(s, seed, n=10, oct=1, gain=.5):
        r = np.random.default_rng(seed); s.k = np.concatenate([unit(r.normal(size=(n, 3))) * r.uniform(.6, 1.4, (n, 1)) * 2.0 ** o for o in range(oct)]); s.p = r.uniform(0, TAU, len(s.k)); s.w = np.concatenate([np.full(n, gain ** o) for o in range(oct)]); s.w /= math.sqrt((s.w ** 2).sum() / 2)
    def __call__(s, P, f=1.0): return (np.sin(np.asarray(P, float) @ (s.k.T * f * TAU / 2) + s.p) * s.w).sum(-1)      # about -2..2, spread 1
def wob3(P, amp, f, seed): return np.stack([Wob(seed + i)(P, f) for i in range(3)], -1) * amp

class Geo:
    def __init__(s, seed=0): s.V, s.A, s.c, s.n, s.rng, s._p = [], [], [], 0, np.random.default_rng(seed), None
    def add(s, shape, mat, M=None, t=None, rnd=None, a=0.0):
        """a: masks per vertex, scalar, (n,), (n,3) or a 3-tuple. rnd: None one number for the part, 'f' one per face, or a number."""
        V, Fs = shape; V = np.asarray(V, float).reshape(-1, 3); Fs = Fs if isinstance(Fs, list) else [Fs]
        if M is not None: V = V @ np.asarray(M, float).T
        if t is not None: V = V + np.asarray(t, float)
        flip = M is not None and np.linalg.det(M) < 0
        a = np.asarray(a, float); A = np.zeros((len(V), 3))
        if a.ndim == 1 and len(a) == len(V) and len(V) != 3: A[:, 0] = a
        elif a.ndim == 0: A[:, 0] = a
        else: A[:] = a
        r = s.rng.random() if rnd is None else rnd
        for F in Fs:
            F = np.atleast_2d(np.asarray(F, np.int32))
            if not F.size: continue
            if flip: F = F[:, ::-1]
            rr = s.rng.random(len(F)) if isinstance(r, str) else np.broadcast_to(np.asarray(r, float), (len(F),))
            s.c.append((F + s.n, mat, rr))
        s.V.append(V); s.A.append(A); s.n += len(V); s._p = None; return s
    def pack(s):
        if s._p is None:
            V = np.concatenate(s.V).astype('f4') if s.V else np.zeros((0, 3), 'f4'); A = np.concatenate(s.A).astype('f4') if s.A else np.zeros((0, 3), 'f4'); d = {}
            for F, m, r in s.c: d.setdefault((F.shape[1], m), []).append((F, r))
            s._p = V, A, {k: (np.concatenate([a for a, _ in v]).astype(np.int32), np.concatenate([b for _, b in v]).astype('f4')) for k, v in d.items()}
            s.V, s.A, s.c = [V], [A], [(F, k[1], r) for k, (F, r) in s._p[2].items()]
        return s._p
    def many(s, g, pos, rot=None, scale=1.0, rnd=None, remap=None, da=None):
        """Copies of another Geo: pos (k,3), rot (k,) about z, (3,3) or (k,3,3), scale scalar/(k,)/(k,3), rnd (k,) replaces the face number, da (k,3) is added to the masks."""
        pos = np.atleast_2d(np.asarray(pos, float)); k = len(pos)
        if not k: return s
        V, A, d = g.pack(); sc = np.asarray(scale, float); sc = np.full((k, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else np.broadcast_to(sc, (k, 3))
        if rot is None: M = np.repeat(np.eye(3)[None], k, 0)
        elif np.ndim(rot) == 1:
            c, q = np.cos(rot), np.sin(rot); M = np.zeros((k, 3, 3)); M[:, 0, 0] = c; M[:, 0, 1] = -q; M[:, 1, 0] = q; M[:, 1, 1] = c; M[:, 2, 2] = 1
        else: M = np.broadcast_to(np.asarray(rot, float), (k, 3, 3))
        P = np.einsum('kij,kj,vj->kvi', M, sc, V) + pos[:, None]; n = len(V); sh = s.rng.random(k)
        for (q, m), (F, r) in d.items():
            rr = np.repeat(np.asarray(rnd, float), len(F)) if rnd is not None else ((r[None] + sh[:, None]) % 1).ravel()
            s.c.append(((F[None] + (np.arange(k, dtype=np.int32) * n)[:, None, None]).reshape(-1, q) + s.n, (remap or {}).get(m, m), rr))
        AA = np.broadcast_to(A[None], (k, n, 3)); AA = AA if da is None else AA + np.asarray(da, float)[:, None, :]
        s.V.append(P.reshape(-1, 3)); s.A.append(AA.reshape(-1, 3)); s.n += n * k; s._p = None; return s
    def put(s, g, M=None, t=(0, 0, 0), scale=1.0, remap=None): return s.many(g, [t], None if M is None else np.asarray(M)[None], scale, remap=remap)
    def warp(s, fn): V, A, d = s.pack(); s.V = [np.asarray(fn(V.astype(float)), float)]; s.A = [A]; s.c = [(F, k[1], r) for k, (F, r) in d.items()]; s._p = None; return s
    def verts(s): return s.pack()[0]
    def tris(s): return sum(len(F) * (F.shape[1] - 2) for F, _, _ in s.c)

# ---------------------------------------------------------------- shapes
def grid(P, wrap_u=False, wrap_v=False):
    """P (a,b,3) -> quads. Normal = d/db x d/da."""
    a, b = P.shape[:2]; i, j = np.meshgrid(np.arange(a if wrap_u else a - 1), np.arange(b if wrap_v else b - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); i1, j1 = (i + 1) % a, (j + 1) % b
    return P.reshape(-1, 3), [np.c_[i * b + j, i * b + j1, i1 * b + j1, i1 * b + j]]
def lathe(prof, n=16, ph=0.0, sq=(1, 1)):
    """Profile [(r,z)...] listed upwards gives outward normals. n=6 makes hexagonal work."""
    p = np.asarray(prof, float); a = ph + TAU * np.arange(n) / n; return grid(np.stack([p[:, :1] * np.cos(a) * sq[0], p[:, :1] * np.sin(a) * sq[1], np.repeat(p[:, 1:], n, 1)], -1), wrap_v=True)
def ball(r, nu=12, nv=8, sq=(1, 1, 1)):
    t = np.linspace(-PI / 2, PI / 2, nv + 1); V, F = lathe(np.c_[np.maximum(np.cos(t), 1e-4) * r, np.sin(t) * r], nu); return V * np.asarray(sq, float), F
def tube(P, r, n=6, caps=False, flat=None, up=None):
    """Sweep a circle along P (k,3); r scalar or (k,). flat (k,) squashes it across the second axis."""
    P = np.asarray(P, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), (k,)); t = unit(np.gradient(P, axis=0)); fl = np.ones(k) if flat is None else np.broadcast_to(flat, (k,))
    u = np.cross(t[0], ([0, 0, 1] if abs(t[0][2]) < .9 else [1, 0, 0]) if up is None else up); u = unit(u); a = np.arange(n) * TAU / n; R_ = []
    for i in range(k):
        u = unit(u - t[i] * (u @ t[i])); w = np.cross(t[i], u); R_.append(P[i] + r[i] * (np.cos(a)[:, None] * u + fl[i] * np.sin(a)[:, None] * w))
    V, F = grid(np.array(R_), wrap_v=True)
    if caps: F = F + [np.arange(n)[None, ::-1], (np.arange(n) + (k - 1) * n)[None]]
    return V, F
def curve(pts, n):
    """Smooth path through a few points (Catmull-Rom)."""
    p = np.asarray(pts, float); p = np.r_[[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]; m = len(p) - 3; x = np.linspace(0, m, n); i = np.minimum(x.astype(int), m - 1); t = (x - i)[:, None]; a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
def ngon(n, r, ph=0.0): a = np.arange(n) * TAU / n + ph; return np.c_[r * np.cos(a), r * np.sin(a)]
def offset(P, d):
    """Outline (n,2), counter-clockwise, moved inwards by d."""
    e = unit(np.roll(P, -1, 0) - P); nr = np.c_[-e[:, 1], e[:, 0]]; pr = np.roll(nr, 1, 0); m = nr + pr; m /= np.maximum((m * nr).sum(1), .35)[:, None]; return P + m * d
def slab(P, prof, cap=True):
    """Outline with a side profile [(inset, z)...] from the bottom up, closed on top with a fan-free n-gon."""
    n = len(P); V, F = grid(np.array([np.c_[offset(P, o), np.full(n, z)] for o, z in prof]), wrap_v=True)
    if cap: F = F + [(np.arange(n) + (len(prof) - 1) * n)[None]]
    return V, F
def fan_top(P, z, rings=3, bow=0.0):
    """A star-shaped outline filled with rings towards its middle, so it can be bowed."""
    c = P.mean(0); R_ = []
    for k in range(rings + 1): q = 1 - k / rings; R_.append(np.c_[c + (P - c) * max(q, 1e-3), np.full(len(P), z + bow * (1 - q * q))])
    return grid(np.array(R_), wrap_v=True)
def hexgrid(a, rad, ph=0.0):
    """Centres of hexagons with circumradius a whose centres lie within rad. The points of the hexagons face +x when ph=0."""
    n = int(rad / a) + 2; i, j = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing='ij'); p = np.c_[(1.5 * a * i).ravel(), (math.sqrt(3) * a * (j + .5 * (i % 2))).ravel()]
    p = p[np.hypot(*p.T) <= rad]; c, s = math.cos(ph), math.sin(ph); return p @ np.array([[c, s], [-s, c]])
def in_hex(p, r, ph=0.0):
    """Inside a hexagon of circumradius r with its points facing +x (ph=0)?"""
    q = np.zeros(len(p), bool) | True
    for k in range(6): a = ph + PI / 6 + k * PI / 3; q &= p[:, 0] * math.cos(a) + p[:, 1] * math.sin(a) <= r * math.cos(PI / 6) + 1e-9
    return q

# ---------------------------------------------------------------- smooth solids from distance fields
def ell(P, c, r, M=None):
    q = P - np.asarray(c, 'f4')
    if M is not None: q = q @ np.asarray(M, 'f4')
    r = np.asarray(r, 'f4'); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / (k1 + 1e-6)
def capsule(P, a, b, ra, rb):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def nets(f, lo, hi, h):
    """Surface nets: a quad mesh of f = 0, pulled onto the surface. f takes (...,3) points."""
    ax = [np.arange(l, u + h, h, dtype='f4') for l, u in zip(lo, hi)]; N = [len(a) for a in ax]; D = np.empty(N, 'f4')
    for i in range(0, N[0], 24): D[i:i + 24] = f(np.stack(np.meshgrid(ax[0][i:i + 24], ax[1], ax[2], indexing='ij'), -1))
    S = D < 0; cnt = np.zeros([n - 1 for n in N], 'i1'); cnr = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; sl = lambda c: tuple(slice(c[q], N[q] - 1 + c[q]) for q in range(3))
    for c in cnr: cnt += S[sl(c)]
    act = np.argwhere((cnt > 0) & (cnt < 8)); ix = np.full(cnt.shape, -1, 'i4'); ix[tuple(act.T)] = np.arange(len(act)); acc = np.zeros((len(act), 3)); w = np.zeros(len(act))
    for i, a in enumerate(cnr):
        for b in cnr[i + 1:]:
            if sum(abs(x - y) for x, y in zip(a, b)) != 1: continue
            da, db = D[tuple((act + a).T)], D[tuple((act + b).T)]; m = (da < 0) != (db < 0); t = da[m] / (da[m] - db[m]); acc[m] += np.asarray(a) + t[:, None] * (np.asarray(b) - np.asarray(a)); w[m] += 1
    V = np.array([a[0] for a in ax]) + (act + acc / w[:, None]) * h; Q = []
    for d in range(3):
        e = [0, 0, 0]; e[d] = 1; a, b = [(1, 2), (2, 0), (0, 1)][d]; A_ = S[tuple(slice(0, N[q] - e[q]) for q in range(3))]; B_ = S[tuple(slice(e[q], N[q]) for q in range(3))]
        for flip in (0, 1):
            p = np.argwhere((A_ & ~B_) if not flip else (~A_ & B_)); p = p[(p[:, a] > 0) & (p[:, b] > 0) & (p[:, a] < N[a] - 1) & (p[:, b] < N[b] - 1)]; u = np.zeros(3, int); v = np.zeros(3, int); u[a] = 1; v[b] = 1
            c = [p - u - v, p - v, p, p - u]; q = np.stack([ix[tuple(x.T)] for x in c], 1); Q.append(q if not flip else q[:, ::-1])
    Q = np.concatenate(Q); V = V.astype('f4')
    for _ in range(2): g = grad(f, V, h * .5); d = f(V); V = V - (d / np.maximum((g * g).sum(-1), .05))[:, None] * g
    return V, [Q[(Q >= 0).all(1)]]
def grad(f, V, e): return np.stack([(f(V + np.eye(3, dtype='f4')[i] * e) - f(V - np.eye(3, dtype='f4')[i] * e)) / (2 * e) for i in range(3)], -1)

def sample(V, Fs, n, rng, w=None):
    """n random points on a mesh: positions, face normals, and (face id, barycentrics) folded into a lookup for vertex values."""
    T = np.concatenate([F if F.shape[1] == 3 else np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]] for F in Fs]); A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; N = np.cross(B - A, C - A); ar = np.linalg.norm(N, axis=1) / 2
    if w is not None: ar = ar * w[T].mean(1)
    cdf = np.cumsum(ar); i = np.searchsorted(cdf, rng.random(n) * cdf[-1]).clip(0, len(T) - 1); u, v = rng.random(n), rng.random(n); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]; b = np.c_[1 - u - v, u, v]
    return np.einsum('ni,nij->nj', b, V[T[i]]), unit(N[i]), (T[i], b)
def at(val, look): T, b = look; return np.einsum('ni,ni...->n...', b, np.asarray(val)[T])

class Hairs:
    """Curves: roots, directions, lengths. Each hair bends from its root direction towards 'lie'."""
    def __init__(s): s.P, s.R, s.r, s.n = [], [], [], []
    def add(s, root, dr, lie, L, rad, rng, k=5, curl=.12, bend=.8, tip=.25, shade=None):
        root, dr, lie = np.asarray(root, float), unit(dr), np.asarray(lie, float); n = len(root); L = np.broadcast_to(L, (n,)); rad = np.broadcast_to(rad, (n,)); c = rng.normal(size=(n, 3)) * curl; t = np.linspace(0, 1, k); p = np.empty((n, k, 3)); p[:, 0] = root; d = dr.copy()
        for i in range(1, k): d = unit(dr + (lie * bend + c) * t[i] * 1.2); p[:, i] = p[:, i - 1] + d * (L / (k - 1))[:, None]
        s.P.append(p.reshape(-1, 3)); s.R.append((rad[:, None] * (1 - (1 - tip) * t ** 1.5)).ravel()); s.n.append(np.full(n, k)); s.r.append(np.broadcast_to(rng.random(n) if shade is None else shade, (n,))); return p
    def raw(s, p, rad, shade): n, k = p.shape[:2]; s.P.append(p.reshape(-1, 3)); s.R.append(np.broadcast_to(rad, (n, k)).ravel()); s.n.append(np.full(n, k)); s.r.append(np.broadcast_to(shade, (n,))); return s
    def take(s, o, M=np.eye(3), t=(0, 0, 0), scale=1.0):
        """Add another set of hairs, moved. Batches stay apart because each has its own number of points."""
        s.P += [p @ np.asarray(M).T * scale + t for p in o.P]; s.R += [r * scale for r in o.R]; s.n += o.n; s.r += o.r; return s
    def pack(s): return np.concatenate(s.P).astype('f4'), np.concatenate(s.R).astype('f4'), np.concatenate(s.n).astype('i4'), np.concatenate(s.r).astype('f4')
    def count(s): return sum(len(q) for q in s.n)
    def thin(s, keep, wide, seed=0):
        """Drop some of the hairs and widen the rest, so the coat covers as much for fewer strands."""
        rng = np.random.default_rng(seed)
        for b in range(len(s.P)): m = len(s.n[b]); k = len(s.P[b]) // max(m, 1); ok = rng.random(m) < keep; s.P[b] = s.P[b].reshape(m, k, 3)[ok].reshape(-1, 3); s.R[b] = np.asarray(s.R[b]).reshape(m, k)[ok].ravel() * wide; s.n[b] = s.n[b][ok]; s.r[b] = np.asarray(s.r[b])[ok]
        return s
    def as_mesh(s, g, mat, wide=1.0):
        """The same hairs as thin three-sided blades, for small bees that are copied by the thousand."""
        P, R_, n, r = s.pack(); o = 0
        for p, rad, sh in zip(s.P, s.R, s.r):
            k = len(p) // len(sh); p = p.reshape(-1, k, 3); w = rad.reshape(-1, k)[:, :1] * wide; a, m, b = p[:, 0], p[:, k // 2], p[:, -1]; sd = unit(np.cross(b - a, np.random.default_rng(len(p)).normal(size=a.shape))) * w
            V = np.stack([a - sd, a + sd, m + sd * .8, b, m - sd * .8], 1).reshape(-1, 3); i = np.arange(len(a))[:, None] * 5; g.add((V, [i + np.array([0, 1, 2, 4]), i + np.array([4, 2, 3])]), mat, rnd=0.0, a=np.repeat(np.c_[sh, 0 * sh, 0 * sh], 5, 0))
        return g
