"""Numpy geometry. Everything in the maloca is made of grids: (N pieces, L along, W across, 3).
Every vertex carries two attributes that the shaders read:
  st   (across, along, id)   metres or -1..1, see each builder; id is a random 0..1 per piece
  mk   (a, b, c)             free marks: soot, wear, edge ... per material"""
import numpy as np


def rng(*k):
    return np.random.default_rng([91] + [int(x) for x in k])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Geo:
    def __init__(s):
        s.v, s.q, s.st, s.mk, s.mi, s.fa, s.n = [], [], [], [], [], [], 0

    def grid(s, V, st=None, mk=None, mat=0, closed=False, flip=False, keep=None, face=None):
        """V (N, L, W, 3). closed joins the last column to the first. keep: (N, L-1, W') mask of faces. face: one number per face, not blended ("dye")."""
        V = np.asarray(V, float)
        if V.ndim == 3:
            V = V[None]
            st = None if st is None else np.asarray(st)[None]; mk = None if mk is None else np.asarray(mk)[None]
        N, L, W = V.shape[:3]
        def fit(a):
            if a is None:
                return np.zeros((N * L * W, 3))
            a = np.asarray(a, float)
            return np.broadcast_to(a, (N, L, W, 3)).reshape(-1, 3)
        i = (np.arange(N * L * W) + s.n).reshape(N, L, W); r = np.roll(i, -1, 2) if closed else i[:, :, 1:]; c = i if closed else i[:, :, :-1]
        q = np.stack([c[:, :-1], r[:, :-1], r[:, 1:], c[:, 1:]], -1)
        if keep is not None:
            q = q[keep]
        s.fa.append(np.zeros(q.size // 4) if face is None else np.broadcast_to(face, q.shape[:-1]).ravel()); q = q.reshape(-1, 4)
        if flip:
            q = q[:, ::-1]
        s.v.append(V.reshape(-1, 3)); s.q.append(q); s.st.append(fit(st)); s.mk.append(fit(mk)); s.mi.append(np.full(len(q), mat)); s.n += N * L * W
        return s

    def tube(s, P, R, sides=8, st_id=None, mk=None, mat=0, caps=True, bump=None, ref=None, twist=0.0):
        """P (N, L, 3) or (L, 3) centre lines, R radius broadcastable to (N, L). bump: function (angle, along, n) -> factor, or array (N, L, sides)."""
        P = np.asarray(P, float)
        if P.ndim == 2:
            P = P[None]
        N, L = P.shape[:2]; R = np.broadcast_to(np.asarray(R, float), (N, L)); a, b, t = frames(P, ref)
        w = np.arange(sides) / sides * 2 * np.pi; d = np.linalg.norm(np.diff(P, axis=1), axis=-1); al = np.concatenate([np.zeros((N, 1)), np.cumsum(d, 1)], 1)
        ang = w[None, None] + twist * al[..., None]
        F = 1.0 if bump is None else (bump(np.broadcast_to(w, (N, L, sides)), al[..., None], np.arange(N)[:, None, None]) if callable(bump) else bump)
        rr = R[..., None] * F
        V = P[:, :, None] + (np.cos(ang) * rr)[..., None] * a[:, :, None] + (np.sin(ang) * rr)[..., None] * b[:, :, None]
        ids = (rng(s.n).random(N) if st_id is None else np.broadcast_to(st_id, (N,)))
        st = np.stack([np.broadcast_to(w / (2 * np.pi), V.shape[:3]), np.broadcast_to(al[..., None], V.shape[:3]), np.broadcast_to(ids[:, None, None], V.shape[:3])], -1)
        if mk is not None:
            mk = np.asarray(mk, float)
            mk = mk[:, :, None] if mk.ndim == 3 else mk
        if caps:                                                        # close both ends with a small dome
            def cap(j, sgn):
                c = P[:, j] + sgn * t[:, j] * R[:, j, None] * .25
                return np.broadcast_to(c[:, None, None], (N, 1, sides, 3)), P[:, None, None, j] + (V[:, j:j + 1] if j == 0 else V[:, -1:]) * 0 + ((V[:, j:j + 1] if j == 0 else V[:, -1:]) - P[:, None, None, j]) * .72 + sgn * (t[:, j] * R[:, j, None] * .17)[:, None, None]
            c0, r0 = cap(0, -1); c1, r1 = cap(-1, 1)
            V = np.concatenate([c0, r0, V, r1, c1], 1)
            pad = lambda x: np.concatenate([x[:, :1], x[:, :1], x, x[:, -1:], x[:, -1:]], 1)
            st = pad(st)
            if mk is not None:
                mk = np.broadcast_to(mk, (N, L, sides, 3)) if mk.ndim == 4 else mk
                mk = pad(mk) if mk.ndim == 4 else mk
        return s.grid(V, st, mk, mat, closed=True)

    def lathe(s, prof, at=(0, 0, 0), sides=48, mat=0, mk=None, id=.5, wob=None):
        """prof (L, 2): radius, height."""
        prof = np.asarray(prof, float); w = np.arange(sides) / sides * 2 * np.pi; r = prof[:, 0, None] * np.ones(sides)
        if wob is not None:
            r = r * wob(w[None], prof[:, 1, None])
        V = np.stack([r * np.cos(w), r * np.sin(w), prof[:, 1, None] * np.ones(sides)], -1) + np.asarray(at)
        al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        st = np.stack([np.broadcast_to(w / (2 * np.pi), r.shape), np.broadcast_to(al[:, None], r.shape), np.full(r.shape, id)], -1)
        return s.grid(V, st, mk, mat, closed=True)

    def move(s, M, since=0):
        """Applies a 4x4 matrix to everything added since list position `since`."""
        M = np.asarray(M, float)
        for k in range(since, len(s.v)):
            s.v[k] = s.v[k] @ M[:3, :3].T + M[:3, 3]
        return s

    def add(s, o, M=None):
        """Merges another Geo in."""
        for v, q, st, mk, mi, fa in zip(o.v, o.q, o.st, o.mk, o.mi, o.fa):
            v = v if M is None else v @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
            s.v.append(v); s.st.append(st); s.mk.append(mk); s.mi.append(mi); s.q.append(q + s.n); s.fa.append(fa)
        s.n += o.n
        return s

    def arrays(s):
        return np.concatenate(s.v), np.concatenate(s.q), np.concatenate(s.st), np.concatenate(s.mk), np.concatenate(s.mi)

    def mesh(s, name, mats, smooth=True, keys=None):
        """Blender mesh. keys: dict name -> function(V) giving the moved points (shape keys, needs an object; see obj)."""
        import bpy
        V, Q, st, mk, mi = s.arrays(); me = bpy.data.meshes.new(name); m = len(Q)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(4 * m); me.loops.foreach_set("vertex_index", Q.astype(np.int32).ravel())
        me.polygons.add(m); me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32)); me.polygons.foreach_set("material_index", mi.astype(np.int32))
        for x in mats:
            me.materials.append(x)
        me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.full(m, smooth))
        for n, a in (("st", st), ("mk", mk)):
            at = me.attributes.new(n, "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", a.astype(np.float32).ravel())
        fa = np.concatenate(s.fa)
        if fa.any():
            me.attributes.new("dye", "FLOAT", "FACE").data.foreach_set("value", fa.astype(np.float32))
        me.validate(); return me

    def obj(s, name, mats, coll, smooth=True, keys=None):
        import bpy
        o = bpy.data.objects.new(name, s.mesh(name, mats, smooth)); coll.objects.link(o)
        if keys:
            V = np.concatenate(s.v); o.shape_key_add(name="Basis", from_mix=False)
            for k, fn in keys.items():
                b = o.shape_key_add(name=k, from_mix=False); b.data.foreach_set("co", fn(V).astype(np.float32).ravel()); b.slider_min, b.slider_max = -10, 10; b.value = 0
        return o


def frames(P, ref=None):
    """Two side directions and the tangent along curves (N, L, 3), without twist jumps."""
    t = np.empty_like(P); t[:, 1:-1] = P[:, 2:] - P[:, :-2]; t[:, 0] = P[:, 1] - P[:, 0]; t[:, -1] = P[:, -1] - P[:, -2]; t = unit(t); N, L = P.shape[:2]
    if ref is None:
        r = np.where(np.abs(t[:, 0, 2:3]) > .9, [[1.0, 0, 0]], [[0, 0, 1.0]])
    else:
        r = np.broadcast_to(np.asarray(ref, float), (N, 3))
    a = np.empty_like(P); a[:, 0] = unit(r - (r * t[:, 0]).sum(-1, keepdims=True) * t[:, 0])
    for j in range(1, L):
        x = a[:, j - 1]; a[:, j] = unit(x - (x * t[:, j]).sum(-1, keepdims=True) * t[:, j])
    return a, np.cross(t, a), t


def spline(P, n):
    """Smooth curve (Catmull-Rom) through points (K, 3), n samples, evenly spaced in length."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(len(P) - 1):
        u = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, d = Q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3))
    out = np.vstack(out + [P[-1:]]); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]); g = np.linspace(0, l[-1], n)
    return np.stack([np.interp(g, l, out[:, k]) for k in range(3)], 1)


def hashnoise(x, seed=0):
    """Smooth 1D noise, any shape, about -1..1."""
    x = np.asarray(x, float); i = np.floor(x).astype(np.int64); u = x - i; u = u * u * (3 - 2 * u)
    def h(i):
        h = (i * 374761393 + seed * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; h ^= h >> 16; return (h & 0xFFFFFF) / 0x7FFFFF - 1
    return h(i) * (1 - u) + h(i + 1) * u


def rot(axis, a):
    """4x4 rotation about x, y or z (radians)."""
    c, s = np.cos(a), np.sin(a); M = np.eye(4); i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]; M[i, i] = M[j, j] = c; M[i, j], M[j, i] = -s, s; return M


def shift(x, y, z):
    M = np.eye(4); M[:3, 3] = x, y, z; return M
