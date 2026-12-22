"""Fast numpy geometry for the landmark buildings. Every vertex carries 'gr' = (grain x along the piece, y, z in metres, tint 0..1), read by the materials."""
import math
import numpy as np

def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rotz(a):
    a = np.atleast_1d(np.asarray(a, float)); c, s, o = np.cos(a), np.sin(a), np.zeros_like(a); return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, o + 1], -1)], -2)
def frame(x, up=(0, 0, 1)):
    """Rotation matrices (n,3,3) whose columns are x (given direction), y (left), z (as near to up as possible)."""
    x = unit(np.atleast_2d(x)); up = np.broadcast_to(np.asarray(up, float), x.shape); y = np.cross(up, x); bad = np.linalg.norm(y, axis=-1) < 1e-6
    if bad.any(): y[bad] = np.cross(np.broadcast_to([1.0, 0, 0], x.shape)[bad], x[bad])
    y = unit(y); return np.stack([x, y, np.cross(x, y)], -1)

def _chamfer_box():
    """Template of a box with cut edges: 24 corners as (sign, which axis lies on the face), quads and triangles, all facing out."""
    S = np.array([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float); vid = lambda i, ax: i * 3 + ax; V = np.repeat(S, 3, 0); A = np.tile(np.eye(3), (8, 1)); Q, T = [], []; P = V * (1 - .2 * (1 - A)); idx = {tuple(s): i for i, s in enumerate(S)}
    def fix(f): p = P[list(f)]; n = np.cross(p[1] - p[0], p[2] - p[1]); return f if n @ p.mean(0) > 0 else f[::-1]
    for ax in range(3):
        u, v = [k for k in range(3) if k != ax]
        for sg in (-1, 1):
            f = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q = [0, 0, 0]; q[ax], q[u], q[v] = sg, a, b; f.append(vid(idx[tuple(q)], ax))
            Q.append(fix(f))
        for a in (-1, 1):
            for b in (-1, 1): q = [0, 0, 0]; q[u], q[v] = a, b; q[ax] = -1; i = idx[tuple(q)]; q[ax] = 1; j = idx[tuple(q)]; Q.append(fix([vid(i, u), vid(j, u), vid(j, v), vid(i, v)]))
    for i in range(8): T.append(fix([vid(i, 0), vid(i, 1), vid(i, 2)]))
    return V, A, np.array(Q), np.array(T)
_CB = _chamfer_box()
_BV = np.array([(a, b, c) for c in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float); _BQ = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
def strip_faces(k, n, m, closed=False):
    """Quads of k separate n x m grids of points (n along, m around)."""
    mm = m if closed else m - 1; i, j = np.meshgrid(np.arange(n - 1), np.arange(mm), indexing='ij'); a = i * m + j; b = i * m + (j + 1) % m; q = np.stack([a, b, b + m, a + m], -1).reshape(-1, 4); return (q[None] + (np.arange(k) * n * m)[:, None, None]).reshape(-1, 4)

class Acc:
    """Collects pieces into one mesh. mats: list of names, in the order the materials are handed to emit()."""
    def __init__(s, seed=0): s.V, s.G, s.Q, s.T, s.N, s.n, s.mats, s.rg = [], [], [], [], [], 0, [], np.random.default_rng(seed)
    def mid(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, V, F, mat, gr=None, tint=None, smooth=False):
        """V (n,3); F (m,4), (m,3) or a list of index lists; gr (n,3) or (n,4)."""
        V = np.asarray(V, float).reshape(-1, 3); n = len(V)
        if n == 0: return s
        G = np.zeros((n, 4), 'f4'); G[:, :3] = V if gr is None else np.asarray(gr)[:, :3]; G[:, 3] = (s.rg.random() if tint is None else tint) if gr is None or np.shape(gr)[1] < 4 else np.asarray(gr)[:, 3]
        s.V.append(V.astype('f4')); s.G.append(G); m = s.mid(mat)
        if isinstance(F, np.ndarray): (s.Q if F.shape[1] == 4 else s.T).append((F.astype('i4') + s.n, np.full(len(F), m, 'i4'), np.full(len(F), smooth)))
        else: s.N += [(np.asarray(f, 'i4') + s.n, m, smooth) for f in F]
        s.n += n; return s
    # ---- boxes and beams
    def boxes(s, c, size, R=None, mat='wood', ch=0.0, tint=None):
        """Many boxes. c (n,3) centres, size (n,3) or (3,) full sizes along the local axes, R (n,3,3) or None. ch = width of the cut edges."""
        c = np.atleast_2d(np.asarray(c, float)); n = len(c); h = np.broadcast_to(np.asarray(size, float), (n, 3)) / 2; ti = s.rg.random(n) if tint is None else np.broadcast_to(np.asarray(tint, float), (n,))
        if ch > 0: V, A, Q, T = _CB; L = V[None] * (h[:, None] - np.minimum(ch, h.min(1) * .45)[:, None, None] * (1 - A[None]))
        else: V, Q, T = _BV, _BQ, None; L = V[None] * h[:, None]
        k = L.shape[1]; ax = np.argmax(h, 1); o = np.stack([ax, (ax + 1) % 3, (ax + 2) % 3], -1); g = np.take_along_axis(L, np.broadcast_to(o[:, None], L.shape), 2) + s.rg.uniform(0, 40, (n, 1, 3)); P = (L if R is None else np.einsum('nij,nkj->nki', np.broadcast_to(R, (n, 3, 3)), L)) + c[:, None]
        G = np.concatenate([g, np.broadcast_to(ti[:, None, None], (n, k, 1))], 2).reshape(-1, 4); off = (np.arange(n) * k)[:, None, None]; b = s.n; s.add(P, (Q[None] + off).reshape(-1, 4), mat, G)
        if T is not None: s.T.append(((T[None] + off).reshape(-1, 3).astype('i4') + b, np.full(n * len(T), s.mid(mat), 'i4'), np.zeros(n * len(T), bool)))
        return s
    def box(s, x0, x1, y0, y1, z0, z1, mat='wood', ch=0.0, tint=None): return s.boxes([((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)], (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), None, mat, ch, tint)
    def beams(s, p0, p1, w, h, mat='wood', up=(0, 0, 1), ch=0.0, tint=None):
        """Boxes from p0 to p1 (n,3), w wide and h high."""
        p0, p1 = np.atleast_2d(np.asarray(p0, float)), np.atleast_2d(np.asarray(p1, float)); p0, p1 = np.broadcast_arrays(p0, p1); d = p1 - p0; ln = np.linalg.norm(d, axis=1); n = len(ln); return s.boxes((p0 + p1) / 2, np.stack([ln, np.broadcast_to(w, n), np.broadcast_to(h, n)], -1), frame(d, up), mat, ch, tint)
    # ---- sweeps
    def sweeps(s, P, prof, mat='wood', up=(0, 0, 1), closed=True, caps=True, scale=1.0, vert=False, smooth=False, tint=None, capmat=None, flip=False):
        """k paths of n points, P (k,n,3) or (n,3); prof (m,2) = (left, up) offsets, or (n,m,2) to change along the way. vert keeps the profile's up exactly vertical."""
        P = np.asarray(P, float); P = P[None] if P.ndim == 2 else P; k, n, _ = P.shape; T = np.empty_like(P); T[:, 1:-1] = P[:, 2:] - P[:, :-2]; T[:, 0], T[:, -1] = P[:, 1] - P[:, 0], P[:, -1] - P[:, -2]; F = frame(T.reshape(-1, 3), up).reshape(k, n, 3, 3)
        B, U = F[..., 1], (np.broadcast_to([0, 0, 1.0], P.shape) if vert else F[..., 2]); pr = np.asarray(prof, float); pr = np.broadcast_to(pr, (n, *pr.shape[-2:])) if pr.ndim == 2 else pr; m = pr.shape[1]; sc = np.broadcast_to(np.asarray(scale, float), (k, n)) if np.ndim(scale) != 1 else np.broadcast_to(np.asarray(scale, float)[None], (k, n))
        V = P[:, :, None] + (pr[None, ..., 0] * sc[..., None])[..., None] * B[:, :, None] + (pr[None, ..., 1] * sc[..., None])[..., None] * U[:, :, None]
        ln = np.concatenate([np.zeros((k, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); g = np.empty((k, n, m, 4)); off = s.rg.uniform(0, 40, (k, 1, 1, 3)); g[..., 0] = ln[..., None]; g[..., 1:3] = pr[None]; g[..., :3] += off; g[..., 3] = (s.rg.random(k) if tint is None else np.broadcast_to(np.asarray(tint, float), (k,)))[:, None, None]
        f = strip_faces(k, n, m, closed); b = s.n; s.add(V, f[:, ::-1] if flip else f, mat, g.reshape(-1, 4), smooth=smooth)
        if caps and closed:
            cm = capmat or mat; base = (np.arange(k) * n * m)[:, None]; ring = np.arange(m)[None]; a0, a1 = base + ring[:, ::-1], base + (n - 1) * m + ring
            for r in (a0, a1):
                r = r[:, ::-1] if flip else r; r = V.reshape(-1, 3)[r]; gg = np.concatenate([np.broadcast_to(off[:, :, 0], (k, m, 3)), np.broadcast_to(g[:, :1, 0, 3:], (k, m, 1))], 2)
                if m == 4: s.add(r, np.arange(k * m).reshape(k, m), cm, gg.reshape(-1, 4))
                else: s.add(r, [list(range(i * m, i * m + m)) for i in range(k)], cm, gg.reshape(-1, 4))
        return s
    def tubes(s, P, r, mat='wood', seg=8, scale=1.0, **k): a = np.linspace(0, 2 * np.pi, seg, endpoint=False); return s.sweeps(P, np.c_[np.cos(a), np.sin(a)] * r, mat, scale=scale, smooth=True, **k)
    # ---- turned shapes, plates, copies
    def lathe(s, at, prof, mat='bronze', seg=16, axis=(0, 0, 1), smooth=True, tint=None, lobes=0, amp=0.0):
        """prof (m,2) = radius, height along the axis. lobes/amp give petals."""
        pr = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); R = frame(axis)[0]; R = np.stack([R[:, 1], R[:, 2], R[:, 0]], -1); r = pr[:, :1] * (1 + amp * np.cos(lobes * a)[None]) if lobes else np.repeat(pr[:, :1], seg, 1)
        V = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(pr[:, 1:], seg, 1)], -1); return s.add(V.reshape(-1, 3) @ R.T + np.asarray(at, float), strip_faces(1, len(pr), seg, True), mat, np.c_[V.reshape(-1, 3), np.zeros(V.size // 3)][:, :3], tint, smooth)
    def plate(s, outline, t, at, X, Y, mat='wood', tint=None, bevel=0.0):
        """Flat shape cut from a board: outline (m,2) in the X, Y directions, thickness t centred on `at`. bevel rounds the front edge."""
        o = np.asarray(outline, float); X, Y = np.asarray(X, float), np.asarray(Y, float); N = np.cross(X, Y); m = len(o); ar = np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]); o = o if ar > 0 else o[::-1]
        if bevel: d = unit(np.roll(o, -1, 0) - np.roll(o, 1, 0)); inn = o + np.c_[-d[:, 1], d[:, 0]] * bevel; rings = [(o, -t / 2), (o, t / 2 - bevel), (inn, t / 2)]
        else: rings = [(o, -t / 2), (o, t / 2)]
        L = np.vstack([np.c_[r, np.full(m, z)] for r, z in rings]); V = np.asarray(at, float) + L[:, :1] * X + L[:, 1:2] * Y + L[:, 2:] * N; e = len(rings) - 1; ti = s.rg.random() if tint is None else tint
        s.add(V, strip_faces(1, len(rings), m, True), mat, L + s.rg.uniform(0, 20, 3), ti); s.add(V[:m], [list(range(m))[::-1]], mat, L[:m], ti); s.add(V[e * m:], [list(range(m))], mat, L[e * m:], ti); return s
    def stamp(s, o, pos, R=None, scale=1.0, mirror=None):
        """Bake n copies of another Acc: pos (n,3), R (n,3,3), scale number, (n,) or (n,3)."""
        pos = np.atleast_2d(np.asarray(pos, float)); n = len(pos); V, G = np.vstack(o.V), np.vstack(o.G); sc = np.asarray(scale, float); sc = np.full((n, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else sc; R = np.broadcast_to(np.eye(3) if R is None else R, (n, 3, 3)); P = np.einsum('nij,nkj->nki', R, V[None] * sc[:, None]) + pos[:, None]; k = len(V)
        g = np.repeat(G[None], n, 0); g[..., 3] = (g[..., 3] + s.rg.random((n, 1)) * .7) % 1; g[..., :3] += s.rg.uniform(0, 30, (n, 1, 3)); b = s.n; s.V.append(P.reshape(-1, 3).astype('f4')); s.G.append(g.reshape(-1, 4).astype('f4')); mp = np.array([s.mid(m) for m in o.mats], 'i4'); off = (np.arange(n) * k + b)[:, None, None]
        for src, dst in ((o.Q, s.Q), (o.T, s.T)):
            for F, m, sm in src: dst.append(((F[None] + off).reshape(-1, F.shape[1]).astype('i4'), np.tile(mp[m], n), np.tile(sm, n)))
        for i in range(n): s.N += [(f + int(off[i, 0, 0]), int(mp[m]), sm) for f, m, sm in o.N]
        s.n += n * k; return s
    # ---- out
    def count(s): return sum(len(q[0]) for q in s.Q) * 2 + sum(len(q[0]) for q in s.T) + sum(len(q[0]) - 2 for q in s.N)
    def emit(s, W, name, mats, proto=False, at=(0, 0, 0), yaw=0.0):
        """Make the Blender mesh. mats(name) -> material."""
        import bpy
        if not s.V: return None
        V, G = np.vstack(s.V), np.vstack(s.G); lp, ln, mi, sm = [], [], [], []
        for src in (s.Q, s.T):
            for F, m, f in src: lp.append(F.ravel()); ln.append(np.full(len(F), F.shape[1], 'i4')); mi.append(m); sm.append(f)
        if s.N: lp.append(np.concatenate([f for f, _, _ in s.N])); ln.append(np.array([len(f) for f, _, _ in s.N], 'i4')); mi.append(np.array([m for _, m, _ in s.N], 'i4')); sm.append(np.array([f for _, _, f in s.N]))
        lp, ln, mi, sm = map(np.concatenate, (lp, ln, mi, sm)); me = bpy.data.meshes.new(f'{W.part}_{name}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(lp)); me.loops.foreach_set('vertex_index', lp.astype('i4')); me.polygons.add(len(ln))
        me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', mi.astype('i4')); me.attributes.new('gr', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', G.astype('f4').ravel()); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', sm.astype(bool))
        for m in s.mats: me.materials.append(mats(m))
        ob = bpy.data.objects.new(me.name, me); ob.location = at; ob.rotation_euler = (0, 0, yaw)
        if proto: W.lib.objects.link(ob); return ob
        return W.link(ob)

# ---------------------------------------------------------------- small shapes
def rect(w, h, y=0.0): return np.array([(-w / 2, y - h / 2), (w / 2, y - h / 2), (w / 2, y + h / 2), (-w / 2, y + h / 2)])      # cross-section of a beam, centred
def cham(w, h, c, y=0.0): a, b = w / 2, h / 2; return np.array([(-a, y - b + c), (-a + c, y - b), (a - c, y - b), (a, y - b + c), (a, y + b - c), (a - c, y + b), (-a + c, y + b), (-a, y + b - c)])      # same with cut edges
def ring(r, n, a0=0.0): a = a0 + np.linspace(0, 2 * np.pi, n, endpoint=False); return np.c_[np.cos(a), np.sin(a)] * r
def smooth_curve(K, n):
    """Catmull-Rom curve through the keys (any dimension), n points."""
    K = np.asarray(K, float); m = len(K) - 1; K = np.vstack([2 * K[0] - K[1], K, 2 * K[-1] - K[-2]]); u = np.linspace(0, m, n); i = np.minimum(u.astype(int), m - 1); t = (u - i)[:, None]; a, b, c, d = K[i], K[i + 1], K[i + 2], K[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
