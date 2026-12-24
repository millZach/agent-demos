"""Shapes for the cabin and the dummy: closed meshes from distance functions (surface nets), rounded boxes, tubes and lathes. Numpy only, plus kit for output."""
import sys; sys.path.insert(0, '/work/crash/src')
from kit import *
V3 = lambda *a: np.array(a, float)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def frame(z, x=(0, 0, 1)):
    """3x3, columns = local x, y, z axes. z along the given direction, x as near as possible to the hint"""
    z = unit(z); x = np.asarray(x, float); x = x - z * (x @ z); x = unit(x); return np.stack([x, np.cross(z, x), z], 1)
class M:
    """mesh: v, quads q, triangles t, optional material number per face (quads first)"""
    def __init__(s, v, q=None, t=None, m=None): s.v = np.asarray(v, float); s.q = np.zeros((0, 4), int) if q is None else np.asarray(q, int).reshape(-1, 4); s.t = np.zeros((0, 3), int) if t is None else np.asarray(t, int).reshape(-1, 3); s.m = m
    def tris(s): return np.concatenate([s.q[:, [0, 1, 2]], s.q[:, [0, 2, 3]], s.t])
    def vol(s): t = s.v[s.tris()]; return np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6
    def fix(s):
        s.v -= (c := s.v.mean(0))
        if s.vol() < 0: s.q, s.t = s.q[:, ::-1], s.t[:, ::-1]
        s.v += c; return s
    def at(s, o=(0, 0, 0), R=None, k=1): s.v = (s.v * k) @ (np.eye(3) if R is None else np.asarray(R, float)).T + np.asarray(o, float); return s.fix() if R is not None and np.linalg.det(R) < 0 else s
    def warp(s, f): s.v = np.stack(f(*s.v.T), 1); return s
    def copy(s): return M(s.v.copy(), s.q.copy(), s.t.copy(), None if s.m is None else s.m.copy())
    def flip(s, axis=1): s.v = s.v.copy(); s.v[:, axis] *= -1; s.q, s.t = s.q[:, ::-1], s.t[:, ::-1]; return s
    def __add__(a, b): n = len(a.v); return M(np.concatenate([a.v, b.v]), np.concatenate([a.q, b.q + n]), np.concatenate([a.t, b.t + n]))
def join(l):
    r = l[0]
    for x in l[1:]: r = r + x
    return r
def put(c, name, m, material, group, mover='body'):
    f = [tuple(x) for x in m.q] + [tuple(x) for x in m.t]; o = part(c, name, mesh(name, m.v, f), material, 'solid', mover=mover, group=group)
    if m.m is not None: o.data.polygons.foreach_set('material_index', np.asarray(m.m, np.int32))
    return o

# ---------------------------------------------------------------- distance functions, P = (n,3)
def ell(P, c, r): r = np.asarray(r, float); q = P - np.asarray(c, float); k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def sph(P, c, r): return np.linalg.norm(P - np.asarray(c, float), axis=1) - r
def cap(P, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; h = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - h[:, None] * d, axis=1) - (ra + h * ((ra if rb is None else rb) - ra))
def chain(P, pts, rs, k=0):
    d = None
    for i in range(len(pts) - 1): e = cap(P, pts[i], pts[i + 1], rs[i], rs[i + 1]); d = e if d is None else smin(d, e, k)
    return d
def box(P, c, h, r): q = np.abs(P - np.asarray(c, float)) - (np.asarray(h, float) - r); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def cyl(P, a, b, r, rd=.003):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; z = (P - a) @ u; rad = np.linalg.norm(P - a - z[:, None] * u, axis=1); q = np.stack([rad - r + rd, np.abs(z - L / 2) - L / 2 + rd], 1); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rd
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
CN = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
CE = [(CN.index(a), CN.index(tuple(a[e] + (e == d) for e in range(3))), d) for d in range(3) for a in CN if not a[d]]; EIX = {(d, CN[a]): i for i, (a, b, d) in enumerate(CE)}
def _tables():
    """which of a cell's 12 edges belong to which piece of surface: a cell with two sheets gets two points, so thin walls stay clean"""
    L = np.full((256, 12), -1); N = np.zeros(256, int); near = lambda a, b, k: sum(x != y for x, y in zip(CN[a], CN[b])) <= k
    for c in range(1, 255):
        ins = [(c >> i) & 1 for i in range(8)]; lab = list(range(8)); ch = True
        while ch:
            ch = False
            for a in range(8):
                for b in range(8):
                    if ins[a] == ins[b] and lab[b] < lab[a] and near(a, b, 1 if ins[a] else 2): lab[a] = lab[b]; ch = True
        P = {}
        for e, (a, b, d) in enumerate(CE):
            if ins[a] != ins[b]: k = (lab[a], lab[b]) if ins[a] else (lab[b], lab[a]); L[c, e] = P.setdefault(k, len(P))
        N[c] = len(P)
    return L, N
LOOP, NLOOP = _tables()
def nets(f, lo, hi, step, relax=2, retry=0):
    """surface nets of f(P)<0. step: number or three arrays of grid lines"""
    ax = [np.arange(l, h + s, s) if np.isscalar(s) else np.asarray(s) for l, h, s in zip(lo, hi, (step,) * 3 if np.isscalar(step) else step)]
    n = [len(a) for a in ax]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); F = np.empty(len(G))
    for i in range(0, len(G), 400000): F[i:i + 400000] = f(G[i:i + 400000])
    F = F.reshape(n); F[F == 0] = 1e-9; S = F < 0
    if S[0].any() or S[-1].any() or S[:, 0].any() or S[:, -1].any() or S[:, :, 0].any() or S[:, :, -1].any(): print('!! shape touches its grid box', lo, hi)
    cn = CN; sl = lambda o, m: slice(o, m - 1 + o); cc = np.stack([S[sl(i, n[0]), sl(j, n[1]), sl(k, n[2])] for i, j, k in cn]); act = cc.any(0) & ~cc.all(0); I = np.stack(np.nonzero(act), 1); cid = np.full(act.shape, -1); cid[act] = np.arange(len(I)); code = (cc[:, act] * (1 << np.arange(8))[:, None]).sum(0); nl = NLOOP[code]; base = np.concatenate([[0], np.cumsum(nl)]); nv = base[-1]
    acc = np.zeros((nv, 3)); w = np.zeros(nv)
    for ei, (a, b, d) in enumerate(CE):
        a, b = cn[a], cn[b]; m = LOOP[code, ei] >= 0; J = I[m]; p, q = J + a, J + b; fa, fb = F[tuple(p.T)], F[tuple(q.T)]; t = fa / (fa - fb); A = np.stack([ax[e][p[:, e]] for e in range(3)], 1); B = np.stack([ax[e][q[:, e]] for e in range(3)], 1); vi = base[:-1][m] + LOOP[code[m], ei]; np.add.at(acc, vi, A + t[:, None] * (B - A)); np.add.at(w, vi, 1)
    v = acc / w[:, None]; Q = []
    for d in range(3):
        e, g = (d + 1) % 3, (d + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[d], s1[d] = slice(0, -1), slice(1, None)
        for s in (s0, s1): s[e] = slice(1, -1); s[g] = slice(1, -1)
        A, B = S[tuple(s0)], S[tuple(s1)]; K = np.stack(np.nonzero(A != B), 1); inside = A[tuple(K.T)]; K[:, e] += 1; K[:, g] += 1; c = []
        for (x, y) in ((1, 1), (0, 1), (0, 0), (1, 0)): J = K.copy(); J[:, e] -= x; J[:, g] -= y; ce = cid[tuple(J.T)]; o_ = [0, 0, 0]; o_[e] = x; o_[g] = y; c.append(base[ce] + LOOP[code[ce], EIX[(d, tuple(o_))]])
        q = np.stack(c, 1); q[~inside] = q[~inside][:, ::-1]; Q.append(q)
    q = np.concatenate(Q); m = M(v, q); E = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]); deg = np.bincount(E.ravel(), minlength=len(v)).astype(float); cell = min(np.diff(a).min() for a in ax)
    for it in range(relax + 2):
        g = grad(f, v)
        if it < relax:
            L = np.zeros_like(v); np.add.at(L, E[:, 0], v[E[:, 1]]); np.add.at(L, E[:, 1], v[E[:, 0]]); L = L / deg[:, None] - v; L -= g * np.einsum('ij,ij->i', L, g)[:, None]; v = v + .5 * L
        d = np.clip(f(v), -cell, cell); v = v - grad(f, v) * d[:, None]
    m.v = v; _, ct = np.unique(np.sort(E, 1), axis=0, return_counts=True); bad = (ct > 2).sum()
    if bad and retry < 6: return nets(f, np.asarray(lo) - .37 * cell, hi, step * .985 if np.isscalar(step) else [a + .23 * cell * (1 + retry) for a in ax], relax, retry + 1)
    if bad: print('!! non-manifold edges left', bad)
    return m.fix()
def grad(f, v, e=2e-4): g = np.stack([f(v + np.eye(3)[i] * e) - f(v - np.eye(3)[i] * e) for i in range(3)], 1); return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]

# ---------------------------------------------------------------- direct meshes
def axis_lines(h, r, step, seg):
    r = min(r, h * .98); a = [r * math.tan(math.pi / 4 * k / seg) for k in range(1, seg + 1)]; i = h - r; n = max(1, int(round(2 * i / step))); mid = np.linspace(-i, i, n + 1); return np.concatenate([[-i - x for x in a[::-1]], mid, [i + x for x in a]]), i
def rbox(c, size, r=.006, step=.02, seg=2):
    """rounded box; step: number or one per axis"""
    st = (step,) * 3 if np.isscalar(step) else step; h = np.asarray(size, float) / 2; r = min(r, h.min() * .98); L = [axis_lines(h[i], r, st[i], seg) for i in range(3)]; ax = [l[0] for l in L]; inn = h - r; n = [len(a) for a in ax]; vs, qs = [], []
    for d in range(3):
        e, g = (d + 1) % 3, (d + 2) % 3
        for side in (0, n[d] - 1):
            A, B = np.meshgrid(np.arange(n[e]), np.arange(n[g]), indexing='ij'); K = np.zeros(A.shape + (3,), int); K[..., d] = side; K[..., e] = A; K[..., g] = B; id_ = K[..., 0] * n[1] * n[2] + K[..., 1] * n[2] + K[..., 2]; q = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4); qs.append(q if side else q[:, ::-1])
    q = np.concatenate(qs); u, inv = np.unique(q, return_inverse=True); q = inv.reshape(q.shape); i = u // (n[1] * n[2]); j = u // n[2] % n[1]; k = u % n[2]; p = np.stack([ax[0][i], ax[1][j], ax[2][k]], 1); b = np.clip(p, -inn, inn); d = p - b; v = b + r * d / np.linalg.norm(d, axis=1)[:, None]; return M(v + np.asarray(c, float), q).fix()
def smooth_path(pts, step=.015, closed=False):
    """Catmull-Rom through the points, even spacing"""
    p = np.asarray(pts, float); n = len(p); out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + k) % n] for k in (-1, 0, 1, 2)) if closed else (p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n - 1)]); t = np.linspace(0, 1, 24, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.concatenate(out + ([p[:1]] if closed else [p[-1:]])); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); m = max(2, int(round(s[-1] / step))); u = np.linspace(0, s[-1], m + 1)
    r = np.stack([np.interp(u, s, q[:, k]) for k in range(3)], 1); return r[:-1] if closed else r
def tube(path, r, n=10, closed=False, up=None, flat=1.0, sq=1.0):
    """solid tube. r: number or array. up: hint for the section's first axis (else carried along). flat: second radius / first. sq < 1: squarer section"""
    p = np.asarray(path, float); m = len(p); t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; r = np.broadcast_to(r, (m,)); a = np.arange(n) * 2 * np.pi / n; x = unit(np.cross(t[0], [.3, .5, .8])) if up is None else None; R = []
    for i in range(m):
        if up is not None: x = np.asarray(up[i] if np.ndim(up) == 2 else up, float)
        x = unit(x - t[i] * (x @ t[i])); y = np.cross(t[i], x); c, s = np.cos(a), np.sin(a); c, s = np.sign(c) * np.abs(c) ** sq, np.sign(s) * np.abs(s) ** sq; R.append(p[i] + r[i] * (c[:, None] * x + flat * s[:, None] * y))
    v = np.concatenate(R); i = np.arange(m if closed else m - 1)[:, None]; j = np.arange(n)[None]; i1 = (i + 1) % m; j1 = (j + 1) % n; q = np.stack([i * n + j, i * n + j1, i1 * n + j1, i1 * n + j], -1).reshape(-1, 4)
    if closed: return M(v, q).fix()
    N = len(v); v = np.concatenate([v, p[:1] - t[0] * r[0] * .25, p[-1:] + t[-1] * r[-1] * .25]); j = np.arange(n); return M(v, q, np.concatenate([np.stack([np.full(n, N), (j + 1) % n, j], 1), np.stack([np.full(n, N + 1), (m - 1) * n + j, (m - 1) * n + (j + 1) % n], 1)])).fix()
def lathe(prof, o=(0, 0, 0), z=(0, 0, 1), n=24, x=(0, 0, 1.0), sx=1.0):
    """solid of revolution. prof: (radius, height) from pole to pole; a missing pole is added"""
    p = [tuple(q) for q in prof]; h0, h1 = p[0][1], p[-1][1]; p = [q for q in p if q[0] > 1e-6]; a = np.arange(n) * 2 * np.pi / n; m = len(p); v = np.concatenate([np.stack([r * np.cos(a) * sx, r * np.sin(a), np.full(n, h)], 1) for r, h in p] + [[[0, 0, h0], [0, 0, h1]]]); i = np.arange(m - 1)[:, None]; j = np.arange(n)[None]; q = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4); j = j[0]; N = n * m
    k = np.asarray(z, float); hint = x if abs(unit(k) @ unit(x)) < .98 else (1, 0, 0); return M(v, q, np.concatenate([np.stack([np.full(n, N), (j + 1) % n, j], 1), np.stack([np.full(n, N + 1), N - n + j, N - n + (j + 1) % n], 1)])).fix().at(o, frame(k, hint)).fix()
def knob(r, h, b=.002): return [(r - b, 0), (r, b * .6), (r, h - b), (r - b * .3, h - b * .3), (r - b, h), (r * .5, h + b * .2)]
def loft(rings, close=False):
    """rings (m,n,3), each closed round, caps on both ends"""
    R = np.asarray(rings, float); m, n = R.shape[:2]; v = R.reshape(-1, 3); i = np.arange(m - 1)[:, None]; j = np.arange(n)[None]; q = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4); N = len(v); j = j[0]; v = np.concatenate([v, R[0].mean(0)[None], R[-1].mean(0)[None]]); return M(v, q, np.concatenate([np.stack([np.full(n, N), (j + 1) % n, j], 1), np.stack([np.full(n, N + 1), N - n + j, N - n + (j + 1) % n], 1)])).fix()
def disc(f, c, nrm, R, up=(0, 0, 1), n=48, rings=5, lift=.0011, sink=.002, turn=0.0, rim=.09):
    """quartered target sticker laid on the surface f = 0. materials: 0 yellow, 1 black"""
    F = frame(nrm, up); a = np.arange(n) * 2 * np.pi / n + turn; rr = np.concatenate([np.linspace(0, 1 - rim, rings)[1:], [1.0]]) * R; P = np.concatenate([[[0, 0]], np.concatenate([np.stack([r * np.cos(a), r * np.sin(a)], 1) for r in rr])]); w = np.asarray(c, float) + P @ F[:, :2].T + F[:, 2] * .05
    for _ in range(60): w = w - F[:, 2] * np.clip(f(w), -.02, .02)[:, None] * .8
    g = grad(f, w, 1e-3); top = w + g * lift; top[-n:] = w[-n:] + g[-n:] * lift * .4; bot = w - g * sink; N = len(w); m = len(rr); q, qm, t, tm = [], [], [], []
    for j in range(n):
        k = (j + 1) % n; quad = int(j // (n / 4)) % 2; t += [(0, 1 + j, 1 + k), (N, N + 1 + k, N + 1 + j)]; tm += [quad, quad]
        for i in range(m - 1): A, B, C, D_ = 1 + i * n + j, 1 + i * n + k, 1 + (i + 1) * n + k, 1 + (i + 1) * n + j; col = 1 if i == m - 2 else quad; q += [(A, D_, C, B), (N + A, N + B, N + C, N + D_)]; qm += [col, col]
        A, B = 1 + (m - 1) * n + j, 1 + (m - 1) * n + k; q.append((A, N + A, N + B, B)); qm.append(1)
    r = M(np.concatenate([top, bot]), q, t, np.array(qm + tm)); return r.fix()
