"""Small geometry kit for the mechanical parts (numpy + manifold3d, runs in py/bin/python, no Blender). Everything ends up as closed solids or single-layer sheets in car space."""
import numpy as np, manifold3d as m3
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
pi = np.pi; A = lambda *v: np.array(v, float)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
class G:
    """points and faces. T triangles, Q quads, mt/mq material numbers"""
    def __init__(s, V, T=(), Q=(), mt=None, mq=None):
        s.V = np.asarray(V, float).reshape(-1, 3); s.T = np.asarray(T, np.int64).reshape(-1, 3); s.Q = np.asarray(Q, np.int64).reshape(-1, 4)
        s.mt = np.zeros(len(s.T), int) if mt is None else np.asarray(mt, int); s.mq = np.zeros(len(s.Q), int) if mq is None else np.asarray(mq, int)
    def tris(s): return np.concatenate([s.T, s.Q[:, [0, 1, 2]], s.Q[:, [0, 2, 3]]])
    def vol(s): t = s.V[s.tris()]; return float(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6)
    def flip(s): return G(s.V, s.T[:, ::-1], s.Q[:, ::-1], s.mt, s.mq)
    def fix(s): return s.flip() if s.vol() < 0 else s
    def move(s, M):
        M = np.asarray(M, float); g = G(s.V @ M[:3, :3].T + M[:3, 3], s.T, s.Q, s.mt, s.mq); return g.flip() if np.linalg.det(M[:3, :3]) < 0 else g
    def paint(s, i): return G(s.V, s.T, s.Q, np.full(len(s.T), i), np.full(len(s.Q), i))
    def man(s):
        m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(s.V), np.ascontiguousarray(s.tris().astype(np.uint64)))) ; assert m.status() == m3.Error.NoError, m.status(); return m
G.__sub__ = lambda a, b: asm(a) - asm(b); G.__add__ = lambda a, b: asm(a) + asm(b); G.__xor__ = lambda a, b: asm(a) ^ asm(b)
def mg(m):
    e = m.to_mesh64(); return G(e.vert_properties[:, :3], np.asarray(e.tri_verts, np.int64))
def asm(x): return x.man() if isinstance(x, G) else x
def asg(x): return x if isinstance(x, G) else mg(x)
def flat(xs):
    for x in xs:
        if isinstance(x, (list, tuple)): yield from flat(x)
        elif x is not None: yield x
def U(*xs): return m3.Manifold.batch_boolean([asm(x) for x in flat(xs)], m3.OpType.Add)
def cut(a, *bs): return asm(a) - U(*bs)
def cat(*xs):
    gs = [asg(x) for x in flat(xs)]; k = 0; V, T, Q = [], [], []
    for g in gs: V.append(g.V); T.append(g.T + k); Q.append(g.Q + k); k += len(g.V)
    return G(np.concatenate(V), np.concatenate(T), np.concatenate(Q), np.concatenate([g.mt for g in gs]), np.concatenate([g.mq for g in gs]))
def mv(x, M):
    if isinstance(x, (list, tuple)): return [mv(k, M) for k in x]
    return x.move(M) if isinstance(x, G) else x.transform(np.asarray(M, float)[:3])
def refine(x, L): return asm(x).refine_to_length(L)
# ---- frames
def T(x=0, y=0, z=0): M = np.eye(4); M[:3, 3] = x, y, z; return M
def S(x, y, z): return np.diag([x, y, z, 1.])
def R(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); M = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; M[i, i] = M[j, j] = c; M[i, j] = -s; M[j, i] = s; return M
def frame(o, z, x=None):
    """local z axis along z, starting in o"""
    z = unit(z); x = (A(1, 0, 0) if abs(z[0]) < .9 else A(0, 1, 0)) if x is None else np.asarray(x, float); x = unit(x - z * (x @ z)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, o; return M
AX = frame((0, 0, 0), (1, 0, 0), (0, 1, 0))          # local (x,y,z) -> car (z, x, y): a yz drawing pushed along +x
AY = frame((0, 0, 0), (0, 1, 0), (0, 0, 1))
MIR = S(1, -1, 1)
# ---- flat drawings
def ccw(p): p = np.asarray(p, float); x, y = p.T; return p if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() > 0 else p[::-1]
def fillet(p, r, n=4):
    """round the corners. r: one radius or one per corner"""
    p = np.asarray(p, float); r = np.broadcast_to(r, len(p)); out = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; h = np.arccos(np.clip(u @ v, -1, 1)) / 2
        if r[i] <= 0 or h > pi / 2 - .03: out.append(b); continue
        d = min(r[i] / np.tan(h), lu * .49, lv * .49); q = d * np.tan(h); m = b + unit(u + v) * q / np.sin(h); s, e = b + u * d - m, b + v * d - m; w = np.arccos(np.clip(unit(s) @ unit(e), -1, 1)); k = max(1, int(np.ceil(n * w / (pi / 2))))
        for t in np.linspace(0, 1, k + 1): out.append(m + (np.sin((1 - t) * w) * s + np.sin(t * w) * e) / np.sin(w))
    return np.array(out)
def circ(r, n=24, c=(0, 0), ph=0): a = np.arange(n) * 2 * pi / n + ph; return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)
def rrect(w, h, r, n=4, c=(0, 0)): return fillet(A((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)) + c, r, n)
def hull(*ps):
    from scipy.spatial import ConvexHull; p = np.concatenate(ps); return p[ConvexHull(p).vertices]
def inset(p, d):
    """move a counter-clockwise outline inwards by d (same number of points)"""
    a, b, c = np.roll(p, 1, 0), p, np.roll(p, -1, 0); n1, n2 = unit(b - a), unit(c - b); n1, n2 = np.stack([-n1[:, 1], n1[:, 0]], 1), np.stack([-n2[:, 1], n2[:, 0]], 1); m = n1 + n2; return p + m * (d / np.maximum(1 + (n1 * n2).sum(1), .4))[:, None]
def prism(out, h, bevel=0, holes=(), z0=0, div=1, bev2=None, bn=2):
    """push a drawing up by h with rounded-off rims. bev2: bevel of the far end"""
    loops = [ccw(out)] + [ccw(k)[::-1] for k in holes]; b1 = bevel; b2 = bevel if bev2 is None else bev2
    q = np.arange(bn + 1) * pi / 2 / bn; arc = lambda b: [(b * (1 - np.sin(k)), b * (1 - np.cos(k))) for k in q]
    lv = (arc(b1) if b1 else [(0, 0)]) + [(0, b1 + (h - b1 - b2) * k / div) for k in range(1, div)] + ([(d, h - z) for d, z in arc(b2)[::-1]] if b2 else [(0, h)])
    V, Q = [], []; k = 0; first, last = [], []
    for lp in loops:
        n = len(lp)
        for d, z in lv: p = inset(lp, d) if d else lp; V.append(np.c_[p, np.full(n, z + z0)])
        i = np.arange(n); j = (i + 1) % n
        for l in range(len(lv) - 1): a = k + l * n; Q.append(np.stack([a + i, a + j, a + n + j, a + n + i], 1))
        first.append(k + i); last.append(k + (len(lv) - 1) * n + i); k += n * len(lv)
    V = np.concatenate(V); f, l = np.concatenate(first), np.concatenate(last); c = 0; polys = []
    for i in first: polys.append(V[i, :2])
    t0 = m3.triangulate(polys, allow_convex=False); t1 = m3.triangulate([V[i, :2] for i in last], allow_convex=False)
    return G(V, np.concatenate([f[t0][:, ::-1], l[t1]]), np.concatenate(Q))
def box(lo, hi, r=.003, bevel=.0015, axis='z', n=3, div=1):
    """block with rounded edges"""
    lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); c, s = (lo + hi) / 2, hi - lo; i = 'xyz'.index(axis); a, b = (i + 1) % 3, (i + 2) % 3
    g = prism(rrect(s[a], s[b], min(r, s[a] * .49, s[b] * .49), n) if r else rrect(s[a], s[b], 0), s[i], bevel, z0=-s[i] / 2, div=div); M = np.eye(4); M[:3, :3] = 0; M[a, 0] = M[b, 1] = M[i, 2] = 1; M[:3, 3] = c; return g.move(M)
def lathe(prof, n=48, M=None, closed=None):
    """turn a drawing (r, h) around the local z axis. The ends on the axis close it; otherwise the drawing itself must be a loop"""
    p = np.asarray(prof, float); a = np.arange(n) * 2 * pi / n; loop = (not (p[0, 0] < 1e-9 and p[-1, 0] < 1e-9)) if closed is None else closed; V, T_, Q = [], [], []; idx = []; k = 0
    for r, h in p:
        if r < 1e-9: V.append([[0, 0, h]]); idx.append(np.full(n, k)); k += 1
        else: V.append(np.stack([r * np.cos(a), r * np.sin(a), np.full(n, h)], 1)); idx.append(k + np.arange(n)); k += n
    for l in range(len(p) if loop else len(p) - 1):
        i, j = idx[l], idx[(l + 1) % len(p)]; i2, j2 = np.roll(i, -1), np.roll(j, -1)
        if i[0] == i[1] and j[0] == j[1]: continue
        if i[0] == i[1]: T_.append(np.stack([i, j2, j], 1))
        elif j[0] == j[1]: T_.append(np.stack([i, i2, j], 1))
        else: Q.append(np.stack([i, i2, j2, j], 1))
    g = G(np.concatenate(V), np.concatenate(T_) if T_ else (), np.concatenate(Q) if Q else ()).fix(); return g if M is None else g.move(M)
def round_prof(p, r=.002, n=2, closed=False):
    """round the corners of a lathe drawing"""
    p = np.asarray(p, float)
    if closed: return fillet(p, r, n)
    q = fillet(p, [0] + [r] * (len(p) - 2) + [0], n); return q
def cyl(r, a, b, n=24, bevel=0, r2=None):
    """rod from point a to point b"""
    a, b = np.asarray(a, float), np.asarray(b, float); h = np.linalg.norm(b - a); r2 = r if r2 is None else r2; e = bevel
    p = [(0, 0), (r - e, 0), (r, e), (r2, h - e), (r2 - e, h), (0, h)] if e else [(0, 0), (r, 0), (r2, h), (0, h)]; return lathe(p, n, frame(a, b - a))
def ring(ro, ri, a, b, n=32, bevel=0):
    a, b = np.asarray(a, float), np.asarray(b, float); h = np.linalg.norm(b - a); e = bevel; p = [(ri, 0), (ro - e, 0), (ro, e), (ro, h - e), (ro - e, h), (ri, h)] if e else [(ri, 0), (ro, 0), (ro, h), (ri, h)]; return lathe(p, n, frame(a, b - a), True)
def spline(P, step=.02):
    """smooth curve through the points (centripetal Catmull-Rom), even steps"""
    P = np.asarray(P, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]; t0 = 0; t1 = t0 + np.linalg.norm(b - a) ** .5; t2 = t1 + np.linalg.norm(c - b) ** .5; t3 = t2 + np.linalg.norm(d - c) ** .5; t = np.linspace(t1, t2, 24, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return even(np.concatenate(out + [P[-2:-1]]), step)
def even(p, step): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(1, int(round(s[-1] / step))); q = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(q, s, p[:, i]) for i in range(3)], 1)
def bend(P, r=.03, step=None, n=5):
    """straight runs with round bends (pipe work)"""
    P = np.asarray(P, float); out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1:i + 2]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; h = np.arccos(np.clip(u @ v, -1, 1)) / 2
        if h > pi / 2 - .02: out.append(b); continue
        d = min((np.broadcast_to(r, len(P))[i]) / np.tan(h), lu * .48, lv * .48)
        for t in np.linspace(0, 1, n + 1): out.append((1 - t) ** 2 * (b + u * d) + 2 * t * (1 - t) * b + t * t * (b + v * d))
    out = np.array(out + [P[-1]]); return even(out, step) if step else out
def frames(p, up=None):
    t = unit(np.gradient(p, axis=0)); n = len(p); N = np.empty((n, 3))
    if up is not None: N[:] = unit(np.asarray(up, float) - t * (t @ np.asarray(up, float))[:, None])
    else:
        k = A(0, 0, 1) if abs(t[0, 2]) < .9 else A(1, 0, 0); N[0] = unit(k - t[0] * (k @ t[0]))
        for i in range(1, n): v = N[i - 1] - t[i] * (N[i - 1] @ t[i]); N[i] = unit(v)
    return t, N, np.cross(t, N)
def sweep(p, sec, up=None, scale=None, wall=None, loop=False):
    """carry a closed drawing sec (a across, b up) along the path p. wall: hollow with this inner drawing"""
    p = np.asarray(p, float); t, N, B = frames(p, up); n = len(p); sec = ccw(sec); k = len(sec); sc = np.ones((n, 2)) if scale is None else (np.asarray(scale, float).reshape(n, -1) * np.ones((1, 2)))
    if loop: t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); N = unit(np.asarray(up, float) - t * (t @ np.asarray(up, float))[:, None]); B = np.cross(t, N)
    def skin(s): return (p[:, None] - B[:, None] * (s[None, :, :1] * sc[:, None, :1]) + N[:, None] * (s[None, :, 1:] * sc[:, None, 1:])).reshape(-1, 3)
    def grid(o, k): i = np.arange(k); j = (i + 1) % k; r = np.arange(n if loop else n - 1)[:, None]; r2 = (r + 1) % n; return np.stack([o + r * k + i, o + r * k + j, o + r2 * k + j, o + r2 * k + i], -1).reshape(-1, 4)
    if loop: return G(skin(sec), (), grid(0, k)).fix()
    if wall is None:
        c = m3.triangulate([sec], allow_convex=False); return G(skin(sec), np.concatenate([c[:, ::-1], c + (n - 1) * k]), grid(0, k)).fix()
    w = ccw(wall); assert len(w) == k; i = np.arange(k); j = (i + 1) % k; o = n * k; e = (n - 1) * k
    return G(np.concatenate([skin(sec), skin(w)]), (), np.concatenate([grid(0, k), grid(o, k)[:, ::-1], np.stack([j, i, o + i, o + j], 1), np.stack([e + i, e + j, o + e + j, o + e + i], 1)])).fix()
def tube(p, r, n=12, ri=None, scale=None): return sweep(p, circ(r, n), scale=scale, wall=None if ri is None else circ(ri, n))
def coil(c, z0, z1, R_, r, turns, n=8, seg=20, flat_ends=True):
    """coil spring standing on the local z axis"""
    m = int(turns * seg); t = np.linspace(0, 1, m + 1); a = t * turns * 2 * pi; e = .9 / turns; h = np.where(t < e, t * t / (2 * e), t - e / 2) if flat_ends else t
    if flat_ends: h = np.where(t > 1 - e, h[-1] * 0 + (1 - e / 2 - e / 2) + e / 2 - (1 - t) ** 2 / (2 * e), h); h = h / h[-1]
    p = np.stack([c[0] + R_ * np.cos(a), c[1] + R_ * np.sin(a), z0 + (z1 - z0) * h], 1); t_ = unit(np.gradient(p, axis=0)); out = np.stack([np.cos(a), np.sin(a), 0 * a], 1); B = np.cross(t_, out); s = circ(r, n)
    V = (p[:, None] + out[:, None] * s[None, :, :1] + B[:, None] * s[None, :, 1:]).reshape(-1, 3); i = np.arange(n); j = (i + 1) % n; q = np.arange(m)[:, None]; Q = np.stack([q * n + i, q * n + j, q * n + n + j, q * n + n + i], -1).reshape(-1, 4); c_ = m3.triangulate([s])
    return G(V, np.concatenate([c_[:, ::-1], c_ + m * n]), Q).fix()
def hexb(o, d, s=.013, h=.008, w=True, stud=0, x=None):
    """bolt head (width across flats s) with washer, looking along d"""
    r = s / 3 ** .5; a = prism(circ(r, 6), h, h * .16); g = [a]
    if w: g = [lathe([(0, -.001), (r * 1.25, -.001), (r * 1.25, h * .16), (r * 1.1, h * .24), (0, h * .24)], 16), a.move(T(0, 0, h * .2))]
    if stud: g.append(cyl(s * .28, (0, 0, h), (0, 0, h + stud), 10, .0008))
    return mv(U(*g), frame(o, d, x))
def grid(P, flip=False, wrap=False):
    """sheet from an (a, b, 3) array of points"""
    P = np.asarray(P, float); a, b = P.shape[:2]; i, j = np.meshgrid(np.arange(a - 1), np.arange(b if wrap else b - 1), indexing='ij'); k = lambda i, j: (i * b + j % b).ravel(); g = G(P.reshape(-1, 3), (), np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)], 1)); return g.flip() if flip else g
def slab(P, th):
    """thin closed plate from a sheet of points: thickness th against the normal"""
    P = np.asarray(P, float); a, b = P.shape[:2]; du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = unit(np.cross(du, dv)); K = P - N * th; n = a * b; g = grid(P); I = np.arange(n).reshape(a, b); rim = np.concatenate([I[:, 0], I[-1, 1:], I[:-1, -1][::-1], I[0, 1:-1][::-1]]); r2 = np.roll(rim, -1)
    return G(np.concatenate([P.reshape(-1, 3), K.reshape(-1, 3)]), (), np.concatenate([g.Q, g.Q[:, ::-1] + n, np.stack([r2, rim, rim + n, r2 + n], 1)])).fix()
def weld(g):
    """drop unused and doubled points and faces without area"""
    V, inv = np.unique(np.round(g.V, 7), axis=0, return_inverse=True); inv = inv.ravel(); return G(V, inv[g.T], inv[g.Q], g.mt, g.mq)
def faults(g, solid=True):
    t = g.tris(); e = np.concatenate([np.sort(t[:, [0, 1]], 1), np.sort(t[:, [1, 2]], 1), np.sort(t[:, [2, 0]], 1)]); _, c = np.unique(e, axis=0, return_counts=True); out = []
    if (c > 2).any(): out.append(f'{(c > 2).sum()} edges over')
    if solid:
        if (c < 2).any(): out.append(f'{(c < 2).sum()} edges open')
        n = len(g.V); k, lab = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False); q = g.V[t]; v = np.bincount(lab[t[:, 0]], np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])) / 6, k)
        if (v <= 0).any(): out.append(f'{(v <= 0).sum()} of {k} pieces inside out or voids')
    return out
def clean(g):
    """fill closed voids and drop crumbs"""
    t = g.tris(); n = len(g.V); k, lab = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False); q = g.V[t]; v = np.bincount(lab[t[:, 0]], np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])) / 6, k); ok = v > 2e-10
    if ok.all(): return g
    a, b = ok[lab[g.T[:, 0]]] if len(g.T) else np.zeros(0, bool), ok[lab[g.Q[:, 0]]] if len(g.Q) else np.zeros(0, bool); return G(g.V, g.T[a], g.Q[b], g.mt[a], g.mq[b])
class Parts:
    """the list of finished parts"""
    def __init__(s, dx=0): s.d = {}; s.dx = dx
    def add(s, name, g, finish, kind='solid', thick=.004, mover='body', group='', sharp=32):
        g = asg(g); g = clean(g) if kind == 'solid' else g; g = g.move(T(s.dx)) if s.dx else g; used = np.zeros(len(g.V), bool); used[g.T] = True; used[g.Q] = True
        if not used.all(): k = np.cumsum(used) - 1; g = G(g.V[used], k[g.T], k[g.Q], g.mt, g.mq)
        f = faults(g, kind == 'solid'); print(f'{"XX" if f else "  "} {name:28s} {len(g.V):7d}', *f, flush=True) if f else None
        assert name not in s.d, name; s.d[name] = dict(V=g.V.astype(np.float32), T=g.T.astype(np.int32), Q=g.Q.astype(np.int32), mt=g.mt.astype(np.int16), mq=g.mq.astype(np.int16), meta=dict(finish=[finish] if isinstance(finish, str) else list(finish), kind=kind, thick=thick, mover=mover, group=group, sharp=sharp))
    def save(s, path):
        import json; o = {}
        for n, p in s.d.items():
            for k in ('V', 'T', 'Q', 'mt', 'mq'): o[f'{n}/{k}'] = p[k]
        o['meta'] = json.dumps({n: p['meta'] for n, p in s.d.items()}); np.savez(path, **o); print(path, len(s.d), 'parts', sum(len(p['V']) for p in s.d.values()), 'vertices')
