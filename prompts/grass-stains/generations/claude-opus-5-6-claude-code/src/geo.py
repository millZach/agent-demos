"""Grass Stains: small numpy mesh kit for Blender. Everything in metres. Each vertex carries `wc`, a coordinate in metres whose z runs along the grain."""
import numpy as np

_rng = np.random.default_rng(3)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def spline(pts, n):
    """Smooth curve through the points (Catmull-Rom, chord length), n samples evenly spaced in length. Works for any number of columns."""
    p = np.asarray(pts, float)
    if len(p) == 2: return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1) + 1e-9)]
    m = np.gradient(p, d, axis=0)
    t = np.linspace(0, d[-1], n * 4); i = np.clip(np.searchsorted(d, t, "right") - 1, 0, len(p) - 2)
    h = (d[i + 1] - d[i])[:, None]; u = ((t - d[i])[:, None]) / h
    q = (2*u**3 - 3*u**2 + 1) * p[i] + (u**3 - 2*u**2 + u) * h * m[i] + (-2*u**3 + 3*u**2) * p[i + 1] + (u**3 - u**2) * h * m[i + 1]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1))]
    return np.column_stack([np.interp(np.linspace(0, s[-1], n), s, q[:, k]) for k in range(q.shape[1])])

def frames(path, ref):
    """Tangent, side (closest to ref) and up vectors along a path."""
    t = unit(np.gradient(path, axis=0)); ref = np.broadcast_to(np.asarray(ref, float), t.shape)
    s = unit(ref - (ref * t).sum(-1, keepdims=True) * t); return t, s, np.cross(t, s)

class MB:
    """Collects pieces into one mesh."""
    def __init__(s): s.v, s.c, s.q, s.t, s.qm, s.tm, s.n = [], [], [], [], [], [], 0
    def add(s, V, C, Q=None, T=None, mat=0, M=None):
        V = np.asarray(V, float).reshape(-1, 3)
        if M is not None: V = V @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
        s.v.append(V); s.c.append(np.asarray(C, float).reshape(-1, 3))
        if Q is not None and len(Q): s.q.append(np.asarray(Q) + s.n); s.qm.append(np.full(len(Q), mat))
        if T is not None and len(T): s.t.append(np.asarray(T) + s.n); s.tm.append(np.full(len(T), mat))
        s.n += len(V)
    def grid(s, P, mat, C=None, closed=(False, False), caps=(False, False), flip=False, M=None):
        """P (a, b, 3). closed = wraps in a, b. caps close the ends of a with a fan."""
        a, b = P.shape[:2]; I = np.arange(a * b).reshape(a, b)
        A = I if closed[0] else I[:-1]; A2 = np.roll(I, -1, 0) if closed[0] else I[1:]
        nx = lambda X: np.roll(X, -1, 1) if closed[1] else X[:, 1:]
        cu = lambda X: X if closed[1] else X[:, :-1]
        Q = np.stack([cu(A), nx(A), nx(A2), cu(A2)], -1).reshape(-1, 4)
        V = P.reshape(-1, 3); C = np.zeros_like(V) if C is None else np.asarray(C, float).reshape(-1, 3); T = []
        for e, on in zip((0, a - 1), caps):
            if on:
                k = len(V); V = np.vstack([V, P[e].mean(0)]); C = np.vstack([C, C.reshape(-1, 3)[I[e]].mean(0)]); r = I[e]; r2 = np.roll(r, -1)
                T.append(np.stack([np.full(b, k), r2, r] if e == 0 else [np.full(b, k), r, r2], -1))
        T = np.concatenate(T) if T else None
        if flip: Q = Q[:, ::-1]; T = None if T is None else T[:, ::-1]
        s.add(V, C, Q, T, mat, M)
    def loft(s, path, w, d, mat, ref=(1, 0, 0), e=2.0, n=28, k=24, r=None, M=None, twist=0.0, caps=True):
        """Sweep a superellipse of width w (along ref) and depth d along the path. r rounds both ends (metres)."""
        path = np.asarray(path, float); w = np.broadcast_to(np.asarray(w, float), len(path)); d = np.broadcast_to(np.asarray(d, float), len(path))
        q = spline(np.column_stack([path, w, d]), k); p, w, d = q[:, :3], q[:, 3], q[:, 4]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if r is None: r = 0.3 * min(w.min(), d.min())
        r = min(r, 0.49 * L[-1])
        a = np.linspace(0, np.pi / 2, 7); ins = r * (1 - np.sin(a)); off = r * (1 - np.cos(a))
        inner = (L > r * 1.02) & (L < L[-1] - r * 1.02)
        l = np.r_[off, L[inner], L[-1] - off[::-1]]; cut = np.r_[ins, np.zeros(inner.sum()), ins[::-1]]
        p, w, d = np.column_stack([np.interp(l, L, p[:, i]) for i in range(3)]), np.interp(l, L, w) - 2 * cut, np.interp(l, L, d) - 2 * cut
        w, d = np.maximum(w, 1e-5), np.maximum(d, 1e-5)
        t, sd, up = frames(p, ref)
        if twist: c, z = np.cos(twist * l / L[-1])[:, None], np.sin(twist * l / L[-1])[:, None]; sd, up = sd * c + up * z, up * c - sd * z
        th = np.linspace(0, 2 * np.pi, n, endpoint=False); co, si = np.cos(th), np.sin(th)
        cx, cy = np.sign(co) * np.abs(co) ** (2 / e), np.sign(si) * np.abs(si) ** (2 / e)
        X, Y = w[:, None] / 2 * cx, d[:, None] / 2 * cy
        P = p[:, None] + sd[:, None] * X[..., None] + up[:, None] * Y[..., None]
        o = _rng.uniform(0, 5, 3); C = np.stack([X + o[0], Y + o[1], np.broadcast_to(l[:, None], X.shape) + o[2]], -1)
        s.grid(P, mat, C, closed=(False, True), caps=(caps, caps), M=M)
    def lathe(s, prof, mat, at=(0, 0, 0), axis=(1, 0, 0), n=40, M=None, closed=False):
        """Revolve [(distance along axis, radius), ...] around an axis through `at`."""
        pr = np.asarray(prof, float); ax = unit(axis); h = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
        u = unit(np.cross(h, ax)); v = np.cross(ax, u); th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        P = np.asarray(at, float) + pr[:, None, :1] * ax + pr[:, None, 1:] * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
        C = np.stack([np.broadcast_to(pr[:, 1:] * np.cos(th), P.shape[:2]), np.broadcast_to(pr[:, 1:] * np.sin(th), P.shape[:2]), np.broadcast_to(pr[:, :1], P.shape[:2])], -1) + _rng.uniform(0, 5, 3)
        s.grid(P, mat, C, closed=(closed, True), caps=(not closed and pr[0, 1] > 1e-6, not closed and pr[-1, 1] > 1e-6), M=M)
    def tube(s, path, r, mat, n=10, k=None, closed=False, M=None):
        p = np.asarray(path, float) if k is None else spline(path, k)
        g = np.gradient(np.vstack([p[-1:], p, p[:1]]), axis=0)[1:-1] if closed else np.gradient(p, axis=0)
        t = unit(g); ref = np.array([0.3, 0.5, 0.81]); sd = unit(np.cross(t, ref)); up = np.cross(t, sd); th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        r = np.broadcast_to(r, len(p))[:, None, None]
        P = p[:, None] + r * (np.cos(th)[:, None] * sd[:, None] + np.sin(th)[:, None] * up[:, None])
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        C = np.stack(np.broadcast_arrays(th[None] / (2 * np.pi), np.zeros((1, 1)), l[:, None]), -1)
        s.grid(P, mat, C, closed=(closed, True), caps=(not closed, not closed), M=M)
    def ball(s, r, mat, at=(0, 0, 0), n=32, squash=(1, 1, 1), M=None):
        a = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1); P = np.stack([np.sin(a) * r, np.maximum(np.cos(a) * r, 1e-6)], -1)
        b = MB(); b.lathe(P, mat, axis=(0, 0, 1), n=n); s.add(b.v[0] * np.asarray(squash) + np.asarray(at), b.c[0], b.q[0], b.t[0] if b.t else None, mat, M)
    def bolt(s, at, axis, r, h, mat, dark):
        """Domed cap screw with a hex socket."""
        ax = unit(axis); s.lathe([(-h * .3, r * .999), (0, r), (h * .55, r), (h * .85, r * .93), (h, r * .72), (h, r * .52)], mat, at, axis, 32)
        s.lathe([(h * 1.0, r * .52), (h * .45, r * .50), (h * .42, 1e-6)], dark, at, axis, 6)
    def arrays(s):
        q = np.concatenate(s.q) if s.q else np.zeros((0, 4), int); t = np.concatenate(s.t) if s.t else np.zeros((0, 3), int)
        return np.concatenate(s.v), np.concatenate(s.c), q, t, np.concatenate(s.qm + s.tm) if (s.q or s.t) else np.zeros(0, int)
    def object(s, name, mats, sharp=38, collection=None):
        import bpy
        V, C, q, t, m = s.arrays(); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype("f4").ravel())
        me.loops.add(4 * len(q) + 3 * len(t)); me.loops.foreach_set("vertex_index", np.r_[q.ravel(), t.ravel()].astype("i4"))
        me.polygons.add(len(q) + len(t)); me.polygons.foreach_set("loop_start", np.r_[np.arange(len(q)) * 4, 4 * len(q) + np.arange(len(t)) * 3].astype("i4"))
        me.polygons.foreach_set("material_index", m.astype("i4"))
        a = me.attributes.new("wc", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", C.astype("f4").ravel())
        for x in mats: me.materials.append(x)
        me.update(calc_edges=True); me.validate(); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        if sharp: me.set_sharp_from_angle(angle=np.radians(sharp))
        o = bpy.data.objects.new(name, me); (collection or bpy.context.scene.collection).objects.link(o); return o
