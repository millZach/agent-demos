"""kit.py - small mesh kit for the hero's clothes: every piece is points + faces + skin weights in numpy,
modelled for the left side and mirrored, turned into Blender objects at the very end."""
import bpy, sys, os, json, math
sys.path.insert(0, '/root/work/anime/src')
import look, mh
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

A = lambda *x: np.array(x, dtype=float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def sm(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

BONES = []      # names, filled by body()
BI = {}
REST = {}       # head, tail

class M:
    """a mesh: V points, F faces, W weights (dense), C material number per face, a: point values, L: line edges (i,j)"""
    def __init__(s, V, F, W=None, C=0, a=None, L=None):
        s.V = np.asarray(V, float).reshape(-1, 3); s.F = [tuple(f) for f in F]
        s.W = np.zeros((len(s.V), len(BONES)), np.float32) if W is None else np.asarray(W, np.float32)
        s.C = [C] * len(s.F) if isinstance(C, int) else list(C)
        s.a = dict(a or {}); s.L = list(L or [])
    def copy(s): return M(s.V.copy(), s.F, s.W.copy(), s.C, {k: v.copy() for k, v in s.a.items()}, s.L)
    def rigid(s, bone):
        s.W = np.zeros((len(s.V), len(BONES)), np.float32); s.W[:, BI[bone]] = 1; return s
    def skin(s, src, blur=0):
        """weights from the nearest place on another mesh"""
        s.W = src.sample(s.V); 
        if blur: s.W = smooth_vals(s, s.W, blur)
        return s
    def bvh(s):
        if not hasattr(s, '_b'):
            tri = [(f[0], f[i], f[i + 1]) for f in s.F for i in range(1, len(f) - 1)]
            s._t = np.array(tri); s._b = BVHTree.FromPolygons([tuple(v) for v in s.V], tri)
        return s._b
    def sample(s, P):
        b = s.bvh(); out = np.zeros((len(P), s.W.shape[1]), np.float32)
        for i, p in enumerate(P):
            q, n, k, d = b.find_nearest(Vector(p)); t = s._t[k]
            bc = bary(np.array(q), *s.V[t]); out[i] = bc @ s.W[t]
        return out
    def normals(s):
        N = np.zeros_like(s.V)
        for n in set(len(f) for f in s.F):
            f = np.array([x for x in s.F if len(x) == n])
            c = np.zeros((len(f), 3))
            for i in range(1, n - 1): c += np.cross(s.V[f[:, i]] - s.V[f[:, 0]], s.V[f[:, i + 1]] - s.V[f[:, 0]])
            for i in range(n): np.add.at(N, f[:, i], c)
        return unit(N)
    def edges(s):
        d = {}
        for k, f in enumerate(s.F):
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]; d.setdefault((min(a, b), max(a, b)), []).append(k)
        return d
    def flip(s): s.F = [f[::-1] for f in s.F]; return s
    def color(s, c): s.C = [c] * len(s.F); return s
    def set(s, k, v): s.a[k] = np.full(len(s.V), v, float) if np.isscalar(v) else np.asarray(v, float); return s

def bary(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    q = d00 * d11 - d01 * d01
    if q < 1e-20: return A(1, 0, 0)
    v = (d11 * d20 - d01 * d21) / q; w = (d00 * d21 - d01 * d20) / q
    r = np.clip(A(1 - v - w, v, w), 0, 1); return r / r.sum()

DEF = dict(lw=1.0, nb=1.0, ln=0.0, u=0.0, v=0.0)
def join(ms):
    ms = [m for m in ms if m is not None and len(m.V)]
    keys = set(k for m in ms for k in m.a); off = 0; F = []; L = []; C = []
    for m in ms:
        F += [tuple(i + off for i in f) for f in m.F]; L += [(a + off, b + off) for a, b in m.L]; C += m.C; off += len(m.V)
    a = {k: np.concatenate([m.a.get(k, np.full(len(m.V), DEF.get(k, 0.0))) for m in ms]) for k in keys}
    return M(np.concatenate([m.V for m in ms]), F, np.concatenate([m.W for m in ms]), C, a, L)

def swap(n): return n[:-2] + ('_r' if n.endswith('_l') else '_l') if n[-2:] in ('_l', '_r') else n
def mirror(m):
    r = m.copy(); r.V[:, 0] *= -1; r.F = [f[::-1] for f in r.F]
    idx = [BI[swap(b)] for b in BONES]; r.W = r.W[:, idx]; return r
def both(m): return join([m, mirror(m)])

def nbr(m):
    e = np.array(list(m.edges().keys())); return e
def smooth_vals(m, X, it, lam=.5, keep=None):
    e = nbr(m); X = X.astype(float).copy(); deg = np.zeros(len(m.V)); np.add.at(deg, e[:, 0], 1); np.add.at(deg, e[:, 1], 1)
    for _ in range(it):
        S = np.zeros_like(X); np.add.at(S, e[:, 0], X[e[:, 1]]); np.add.at(S, e[:, 1], X[e[:, 0]])
        D = S / np.maximum(deg, 1).reshape(-1, *[1] * (X.ndim - 1)) - X
        if keep is not None: D = D * (1 - keep.reshape(-1, *[1] * (X.ndim - 1)))
        X += lam * D
    return X
def smooth(m, it, lam=.5, keep=None): m.V = smooth_vals(m, m.V, it, lam, keep); return m

def subdiv(m, linear=False):
    """Catmull-Clark; weights, values and line edges come along"""
    ed = m.edges(); ek = list(ed); ei = {e: i for i, e in enumerate(ek)}
    nv, ne, nf = len(m.V), len(ek), len(m.F)
    vals = [m.V, m.W.astype(float)] + [m.a[k].reshape(-1, 1) for k in m.a]
    sp = np.cumsum([0] + [v.shape[1] for v in vals]); X = np.concatenate(vals, 1)
    FP = np.array([X[list(f)].mean(0) for f in m.F])
    ea = np.array(ek); mid = (X[ea[:, 0]] + X[ea[:, 1]]) / 2
    EP = mid.copy(); fs = np.array([ed[e][0] for e in ek]); ft = np.array([ed[e][1] if len(ed[e]) > 1 else -1 for e in ek]); inn = ft >= 0
    if not linear: EP[inn] = (mid[inn] * 2 + FP[fs[inn]] + FP[ft[inn]]) / 4
    VP = X.copy()
    if not linear:
        Q = np.zeros_like(X); n = np.zeros(nv)
        for k, f in enumerate(m.F):
            for i in f: Q[i] += FP[k]; n[i] += 1
        R = np.zeros_like(X); c = np.zeros(nv); np.add.at(R, ea[:, 0], mid); np.add.at(R, ea[:, 1], mid); np.add.at(c, ea[:, 0], 1); np.add.at(c, ea[:, 1], 1)
        n_ = np.maximum(n, 1)[:, None]; VP = (Q / n_ + 2 * R / np.maximum(c, 1)[:, None] + (n_ - 3) * X) / n_
        bd = np.zeros(nv, bool); bd[ea[~inn].ravel()] = True
        B = np.zeros_like(X); be = ea[~inn]; np.add.at(B, be[:, 0], X[be[:, 1]]); np.add.at(B, be[:, 1], X[be[:, 0]])
        VP[bd] = X[bd] * .75 + B[bd] * .125; VP[n == 0] = X[n == 0]
    Y = np.concatenate([VP, EP, FP]); F = []; C = []
    for k, f in enumerate(m.F):
        for i in range(len(f)):
            p, a, b = f[i - 1], f[i], f[(i + 1) % len(f)]
            F.append((a, nv + ei[(min(a, b), max(a, b))], nv + ne + k, nv + ei[(min(p, a), max(p, a))])); C.append(m.C[k])
    L = []
    for a, b in m.L:
        e = ei.get((min(a, b), max(a, b)))
        L += [(a, b)] if e is None else [(a, nv + e), (nv + e, b)]
    out = [Y[:, sp[i]:sp[i + 1]] for i in range(len(vals))]
    return M(out[0], F, out[1], C, {k: out[2 + i][:, 0] for i, k in enumerate(m.a)}, L)

def isocut(m, f):
    """keep the part where f > 0; the cut runs smoothly through the faces. f: value per point"""
    f = np.where(np.abs(f) < 1e-9, 1e-9, f); V = list(m.V); W = list(m.W); ak = list(m.a); a = {k: list(m.a[k]) for k in ak}; new = {}; F = []; C = []
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in new:
            i, j = k; t = f[i] / (f[i] - f[j]); new[k] = len(V)
            V.append(m.V[i] * (1 - t) + m.V[j] * t); W.append(m.W[i] * (1 - t) + m.W[j] * t)
            for q in ak: a[q].append(m.a[q][i] * (1 - t) + m.a[q][j] * t)
        return new[k]
    for k, face in enumerate(m.F):
        s = [f[i] > 0 for i in face]
        if all(s): F.append(face); C.append(m.C[k]); continue
        if not any(s): continue
        o = []
        for n in range(len(face)):
            i, j = face[n], face[(n + 1) % len(face)]
            if f[i] > 0: o.append(i)
            if (f[i] > 0) != (f[j] > 0): o.append(cut(i, j))
        if len(o) > 2: F.append(tuple(o)); C.append(m.C[k])
    return clean(M(V, F, np.array(W), C, {k: np.array(v) for k, v in a.items()}))

def clean(m):
    used = np.zeros(len(m.V), bool)
    for f in m.F: used[list(f)] = True
    for l in m.L: used[list(l)] = True
    ix = np.cumsum(used) - 1
    return M(m.V[used], [tuple(ix[i] for i in f) for f in m.F], m.W[used], m.C, {k: v[used] for k, v in m.a.items()}, [(ix[a], ix[b]) for a, b in m.L])

def weld(m, tol=1e-5):
    key = {}; ix = np.zeros(len(m.V), int); keep = []
    for i, v in enumerate(np.round(m.V / tol).astype(np.int64)):
        k = tuple(v)
        if k not in key: key[k] = len(keep); keep.append(i)
        ix[i] = key[k]
    F = []; C = []
    for f, c in zip(m.F, m.C):
        g = [ix[i] for i in f]; g = [x for i, x in enumerate(g) if x != g[i - 1]]
        if len(set(g)) > 2: F.append(tuple(g)); C.append(c)
    return M(m.V[keep], F, m.W[keep], C, {k: v[keep] for k, v in m.a.items()}, [(ix[a], ix[b]) for a, b in m.L if ix[a] != ix[b]])

def loops(m):
    """border loops as lists of point numbers, in face order"""
    nx = {}; ed = m.edges()
    for (a, b), fs in ed.items():
        if len(fs) == 1:
            f = m.F[fs[0]]; i = f.index(a)
            if f[(i + 1) % len(f)] == b: nx[a] = b
            else: nx[b] = a
    out = []
    while nx:
        s = next(iter(nx)); L = [s]; c = nx.pop(s)
        while c != s and c in nx: L.append(c); c = nx.pop(c)
        out.append((L, c == s))
    return sorted(out, key=lambda x: -len(x[0]))

def solid(m, t, rim=None):
    """give a sheet thickness inwards"""
    N = m.normals(); n = len(m.V); inn = m.copy(); inn.V = m.V - N * (t if np.isscalar(t) else t[:, None]); inn.flip()
    F = []; 
    for L, cl in loops(m):
        for i in range(len(L) - (0 if cl else 1)):
            a, b = L[i], L[(i + 1) % len(L)]; F.append((b, a, a + n, b + n))
    j = join([m, inn]); j.F += F; j.C += [m.C[0] if rim is None else rim] * len(F); return j

def frames(P, up=None, closed=False):
    """tangents and two cross directions along a line of points, without twist; up: preferred side (one or per point)"""
    P = np.asarray(P, float); n = len(P)
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    if up is not None:
        U = np.broadcast_to(np.asarray(up, float), (n, 3)); X = unit(U - (U * T).sum(1, keepdims=True) * T)
    else:
        X = np.zeros((n, 3)); a = A(0, 0, 1) if abs(T[0, 2]) < .9 else A(1, 0, 0); X[0] = unit(a - (a @ T[0]) * T[0])
        for i in range(1, n): X[i] = unit(X[i - 1] - (X[i - 1] @ T[i]) * T[i])
    return T, X, np.cross(T, X)

def grid(P, cu=False, cv=False, C=0):
    """faces over a (nu, nv, 3) array of points"""
    P = np.asarray(P, float); nu, nv = P.shape[:2]; F = []
    for i in range(nu if cu else nu - 1):
        for j in range(nv if cv else nv - 1):
            a, b = (i + 1) % nu, (j + 1) % nv; F.append((i * nv + j, a * nv + j, a * nv + b, i * nv + b))
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
    return M(P.reshape(-1, 3), F, None, C, dict(u=u.ravel(), v=v.ravel()))

def tube(P, prof, up=None, closed=False, scale=None, cap=True, C=0):
    """sweep a closed profile [(x,y)..] (x along `up`, y along T x up) along P. scale: per point (or per point x2)"""
    P = np.asarray(P, float); T, X, Y = frames(P, up, closed); pr = np.asarray(prof, float); n = len(P)
    s = np.ones((n, 2)) if scale is None else np.asarray(scale, float).reshape(n, -1) * np.ones((1, 2))
    Q = P[:, None] + X[:, None] * (pr[None, :, :1] * s[:, None, :1]) + Y[:, None] * (pr[None, :, 1:] * s[:, None, 1:])
    m = grid(Q, closed, True, C); k = len(pr)
    if (m.normals() * (Q - P[:, None]).reshape(-1, 3)).sum() < 0: m.flip()
    if cap and not closed:
        for f, d in ((tuple(range(k)), -T[0]), (tuple(range((n - 1) * k, n * k)), T[-1])):
            m.F.append(f if np.cross(m.V[f[1]] - m.V[f[0]], m.V[f[k // 2]] - m.V[f[0]]) @ d > 0 else f[::-1]); m.C.append(C)
    return m
def orient(m):
    """faces outwards (judged by enclosed volume)"""
    v = 0; V = m.V - m.V.mean(0)
    for f in m.F:
        for i in range(1, len(f) - 1): v += np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]]))
    return m.flip() if v < 0 else m
circ = lambda r, n=8, ry=None: np.stack([r * np.cos(np.arange(n) * 2 * np.pi / n), (ry or r) * np.sin(np.arange(n) * 2 * np.pi / n)], 1)
def rrect(w, h, r, n=2):
    """rounded rectangle profile, w along x, h along y"""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1): a = math.radians(a0 + 90 * k / n); out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(out)

def panel(S, u0, u1, v0, v1, h, b, nu=8, nv=8, shape=None, C=0, bm=None, base=-.002, drop=None):
    """armour plate over a surface S(u,v,h): bevelled edge b (in metres, bm: size of u and v in metres), h thick.
    shape(s,t): moves the border, s,t in 0..1 -> s,t"""
    su, sv = bm if bm else (1., 1.); bu, bv = b / max(su * (u1 - u0), 1e-9), b / max(sv * (v1 - v0), 1e-9)
    def line(n, q): return np.concatenate([[0], [q], np.linspace(q, 1 - q, n + 1)[1:-1], [1 - q], [1]])
    s, t = np.meshgrid(line(nu, bu), line(nv, bv), indexing='ij')
    if shape: s2, t2 = shape(s, t)
    else: s2, t2 = s, t
    H = np.full(s.shape, float(h)) if drop is None else h * drop(s, t)
    H[0], H[-1], H[:, 0], H[:, -1] = [x - b * .8 for x in (H[0], H[-1], H[:, 0], H[:, -1])]
    U, Vv = u0 + (u1 - u0) * s2, v0 + (v1 - v0) * t2
    P = S(U, Vv, H); m = grid(P, C=C); m.a['u'], m.a['v'] = s.ravel(), t.ravel(); nu_, nv_ = s.shape
    # skirt down to the base
    I = np.arange(nu_ * nv_).reshape(nu_, nv_); ring = np.concatenate([I[:-1, 0], I[-1, :-1], I[:0:-1, -1], I[0, :0:-1]])
    lo = S(U.ravel()[ring], Vv.ravel()[ring], np.full(len(ring), base)); n0 = len(m.V); k = len(ring)
    m.V = np.concatenate([m.V, lo]); m.W = np.zeros((len(m.V), len(BONES)), np.float32)
    for q in ('u', 'v'): m.a[q] = np.concatenate([m.a[q], m.a[q][ring]])
    sk = [(ring[i], n0 + i, n0 + (i + 1) % k, ring[(i + 1) % k]) for i in range(k)]
    m.F += sk; m.C += [C] * k
    up = (S(U, Vv, H) - S(U, Vv, np.full(s.shape, float(base)))).reshape(-1, 3); g_ = M(m.V[:n0], m.F[:-k])
    if (g_.normals() * up).sum() < 0: m.flip()
    m.border = ring; return m

def crease_lines(m, deg=34, w=1.0, minlen=.006, conv=True):
    """mark edges sharper than deg as drawn lines, thinner towards the ends of each run"""
    fn = []
    for f in m.F:
        c = np.zeros(3)
        for i in range(1, len(f) - 1): c += np.cross(m.V[f[i]] - m.V[f[0]], m.V[f[i + 1]] - m.V[f[0]])
        fn.append(c / (np.linalg.norm(c) + 1e-15))
    cs = math.cos(math.radians(deg)); adj = {}
    for (a, b), fs in m.edges().items():
        if len(fs) == 2 and fn[fs[0]] @ fn[fs[1]] < cs: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    ln = m.a.get('ln', np.zeros(len(m.V))); done = set(); L = []
    ends = [k for k in adj if len(adj[k]) != 2] + list(adj)
    for s in ends:
        for n in adj[s]:
            if (s, n) in done: continue
            run = [s, n]; done |= {(s, n), (n, s)}
            while len(adj[run[-1]]) == 2:
                q = [x for x in adj[run[-1]] if (run[-1], x) not in done]
                if not q: break
                done |= {(run[-1], q[0]), (q[0], run[-1])}; run.append(q[0])
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(m.V[run], axis=0), axis=1))])
            if d[-1] < minlen: continue
            cl = run[0] == run[-1]; t = d / d[-1]
            ww = np.ones(len(run)) if cl else np.clip(np.minimum(t, 1 - t) * 5, .25, 1)
            for i, k in enumerate(run): ln[k] = max(ln[k], ww[i] * w)
            L += list(zip(run[:-1], run[1:]))
    m.a['ln'] = ln; m.L += L; return m

def polyline(P, w=1.0, taper=.25, W=None, src=None, bone=None):
    """a drawn line of its own (loose edges)"""
    P = np.asarray(P, float); n = len(P); t = np.linspace(0, 1, n)
    ww = w * np.clip(np.minimum(t, 1 - t) / max(taper, 1e-3), .12, 1)
    m = M(P, [], None, 0, dict(ln=ww), [(i, i + 1) for i in range(n - 1)])
    if src is not None: m.W = src.sample(P)
    elif bone: m.rigid(bone)
    elif W is not None: m.W = np.asarray(W, np.float32)
    return m
def catmull(P, n=8, closed=False):
    P = np.asarray(P, float); k = len(P); out = []
    g = (lambda i: P[i % k]) if closed else (lambda i: P[min(max(i, 0), k - 1)] if 0 <= i < k else (2 * P[0] - P[1] if i < 0 else 2 * P[-1] - P[-2]))
    for i in range(k if closed else k - 1):
        p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in np.arange(n) / n: out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P[-1])
    return np.array(out)
def interp(x, xs, ys):
    ys = np.asarray(ys, float); xs = np.asarray(xs, float); x = np.asarray(x, float)
    if ys.ndim == 1: return np.interp(x, xs, ys)
    return np.stack([np.interp(x, xs, ys[:, i]) for i in range(ys.shape[1])], -1)

# ---------- the body ----------
def body(rig):
    BONES[:] = [b.name for b in rig.data.bones]; BI.clear(); BI.update({b: i for i, b in enumerate(BONES)})
    for b in rig.data.bones: REST[b.name] = (np.array(b.head_local), np.array(b.tail_local), np.array(b.matrix_local.to_3x3()))
    W = json.load(open(os.path.join(mh.ROOT, 'rigs/standard/weights.game_engine.json')))['weights']
    P, s = mh.points(mh.HERO, 1.76); w = np.zeros((mh.NBODY, len(BONES)), np.float32)
    for b, l in W.items():
        for i, x in l:
            if i < mh.NBODY: w[i, BI[b]] = x
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    return M(P[:mh.NBODY], mh._obj()['faces'], w)
H = lambda b: REST[b][0]
T_ = lambda b: REST[b][1]
def wsum(m, *names):
    r = np.zeros(len(m.V))
    for b in BONES:
        if any(b.startswith(n) for n in names): r += m.W[:, BI[b]]
    return r

# ---------- to Blender ----------
def lines_group():
    """drawn lines: edges marked `le` become thin round strips, width in thousandths of the picture height x `ln`"""
    g = bpy.data.node_groups.get('LINES')
    if g: return g
    g = look._gn('LINES')
    for n, k, d in (('Width', 'NodeSocketFloat', 1.1), ('Max', 'NodeSocketFloat', .012), ('Material', 'NodeSocketMaterial', None)):
        s = g.interface.new_socket(n, in_out='INPUT', socket_type=k)
        if d is not None: s.default_value = d
    L = g.links
    def n(k, **kw):
        x = g.nodes.new(k)
        for a, b in kw.items(): setattr(x, a, b)
        return x
    def mth(op, a, b):
        x = n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        return x.outputs[0]
    gi, go = n('NodeGroupInput'), n('NodeGroupOutput')
    le = n('GeometryNodeInputNamedAttribute', data_type='BOOLEAN'); le.inputs[0].default_value = 'le'
    mc = n('GeometryNodeMeshToCurve'); L.new(gi.outputs[0], mc.inputs[0]); L.new(le.outputs[0], mc.inputs['Selection'])
    cam = n('GeometryNodeInputActiveCamera'); ob = n('GeometryNodeObjectInfo', transform_space='RELATIVE'); L.new(cam.outputs[0], ob.inputs[0])
    ci = n('GeometryNodeCameraInfo'); L.new(cam.outputs[0], ci.inputs[0]); pos = n('GeometryNodeInputPosition')
    ds = n('ShaderNodeVectorMath', operation='DISTANCE'); L.new(pos.outputs[0], ds.inputs[0]); L.new(ob.outputs['Location'], ds.inputs[1])
    fl = mth('DIVIDE', 36 * 9 / 16, [o for o in ci.outputs if 'Focal' in o.name][0])
    w = mth('MINIMUM', mth('MULTIPLY', mth('MULTIPLY', ds.outputs['Value'], fl), mth('MULTIPLY', gi.outputs['Width'], .001)), gi.outputs['Max'])
    ln = n('GeometryNodeInputNamedAttribute', data_type='FLOAT'); ln.inputs[0].default_value = 'ln'
    r = mth('MULTIPLY', w, mth('MULTIPLY', ln.outputs[0], .5))
    pc = n('GeometryNodeCurvePrimitiveCircle'); pc.inputs['Resolution'].default_value = 5; pc.inputs['Radius'].default_value = 1
    cm = n('GeometryNodeCurveToMesh'); L.new(mc.outputs[0], cm.inputs[0]); L.new(pc.outputs[0], cm.inputs[1])
    if 'Scale' in cm.inputs: L.new(r, cm.inputs['Scale'])
    else:
        sr = n('GeometryNodeSetCurveRadius'); L.new(mc.outputs[0], sr.inputs[0]); L.new(r, sr.inputs['Radius']); L.new(sr.outputs[0], cm.inputs[0])
    st = n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT'); st.inputs['Name'].default_value = 'lw'; L.new(cm.outputs[0], st.inputs[0]); st.inputs['Value'].default_value = 0
    mt = n('GeometryNodeSetMaterial'); L.new(st.outputs[0], mt.inputs[0]); L.new(gi.outputs['Material'], mt.inputs['Material'])
    jn = n('GeometryNodeJoinGeometry'); L.new(gi.outputs[0], jn.inputs[0]); L.new(mt.outputs[0], jn.inputs[0]); L.new(jn.outputs[0], go.inputs[0])
    return g

def folds_group():
    """how hollow the posed cloth is at each point (millimetres), stored as `occ`: the materials draw folds from it"""
    g = bpy.data.node_groups.get('FOLDS')
    if g: return g
    g = look._gn('FOLDS'); s = g.interface.new_socket('Reach', in_out='INPUT', socket_type='NodeSocketInt'); s.default_value = 4
    L = g.links; n = g.nodes.new; gi, go = n('NodeGroupInput'), n('NodeGroupOutput')
    pos, nor = n('GeometryNodeInputPosition'), n('GeometryNodeInputNormal'); bl = n('GeometryNodeBlurAttribute'); bl.data_type = 'FLOAT_VECTOR'; L.new(pos.outputs[0], bl.inputs['Value']); L.new(gi.outputs['Reach'], bl.inputs['Iterations'])
    sb = n('ShaderNodeVectorMath'); sb.operation = 'SUBTRACT'; L.new(bl.outputs[0], sb.inputs[0]); L.new(pos.outputs[0], sb.inputs[1])
    dt = n('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(sb.outputs[0], dt.inputs[0]); L.new(nor.outputs[0], dt.inputs[1])
    mu = n('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1000; L.new(dt.outputs['Value'], mu.inputs[0]); b2 = n('GeometryNodeBlurAttribute'); b2.data_type = 'FLOAT'; b2.inputs['Iterations'].default_value = 3; L.new(mu.outputs[0], b2.inputs['Value'])
    st = n('GeometryNodeStoreNamedAttribute'); st.data_type = 'FLOAT'; st.domain = 'POINT'; st.inputs['Name'].default_value = 'occ'; L.new(gi.outputs[0], st.inputs[0]); L.new(b2.outputs[0], st.inputs['Value']); L.new(st.outputs[0], go.inputs[0]); return g
def folds(ob, reach=4):
    md = ob.modifiers.new('folds', 'NODES'); md.node_group = folds_group(); look._set(md, 'Reach', int(reach)); return md

def make(name, m, rig, mats, col, width=2.0, blur=0, face=0, lines=1.1, smooth_shade=True, extra=None, arm=True, fold=0, sharp=0):
    me = bpy.data.meshes.new(name); me.from_pydata(m.V.tolist(), [(int(x), int(y)) for x, y in {tuple(sorted(l)) for l in m.L}], m.F)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    for x in mats: me.materials.append(x)
    me.polygons.foreach_set('material_index', m.C); me.polygons.foreach_set('use_smooth', [smooth_shade] * len(me.polygons))
    for k, v in m.a.items():
        me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32))
    if m.L:
        S = {tuple(sorted(l)) for l in m.L}; me.attributes.new('le', 'BOOLEAN', 'EDGE').data.foreach_set('value', [tuple(sorted(e.vertices)) in S for e in me.edges])
    W = m.W / np.maximum(m.W.sum(1, keepdims=True), 1e-6)
    for i, b in enumerate(BONES):
        ix = np.nonzero(W[:, i] > .002)[0]
        if len(ix):
            g = ob.vertex_groups.new(name=b)
            for k in ix: g.add([int(k)], float(W[k, i]), 'REPLACE')
    if arm:
        md = ob.modifiers.new('rig', 'ARMATURE'); md.object = rig; ob.parent = rig
    if sharp: me.update(); me.set_sharp_from_angle(angle=math.radians(sharp))
    if extra: extra(ob)
    if fold: folds(ob, fold)
    if m.L and lines:
        md = ob.modifiers.new('lines', 'NODES'); md.node_group = lines_group(); look._set(md, 'Width', float(lines)); look._set(md, 'Material', look.ink())
    if width: look.outline(ob, width, blur=blur, face=face, cap=.012)
    me.update(); return ob
