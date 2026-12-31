"""Mesh builder: collects boxes, tubes, turned and swept forms with numpy and turns them into one Blender mesh.
UV are metres on the surface (u along the wall, v = height), so that brick and stains keep their size."""
import math

import bpy
import numpy as np
from mathutils import Matrix

BOXF = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]])   # -y, +x, +y, -x, top, bottom


def frame(origin, inward):
    """matrix of a facade: local x along the wall, local y into the house, z up. Outside is -y."""
    y = np.array([inward[0], inward[1], 0.0])
    y /= np.linalg.norm(y)
    x = np.cross(y, [0, 0, 1])
    o = (list(origin) + [0.0])[:3]
    return Matrix(((x[0], y[0], 0, o[0]), (x[1], y[1], 0, o[1]), (0, 0, 1, o[2]), (0, 0, 0, 1)))


class Mesh:
    def __init__(s):
        s.v, s.f, s.m, s.uv, s.c, s.sm, s.mats, s.nv = [], [], [], [], [], [], [], 0

    def mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def add(s, v, f, m, uv=None, col=None, smooth=False):
        """v (n,3), f (k,4) quads (repeat the last corner for a triangle), m material, col (3,) or (k,3) or (k,4,3)"""
        v, f = np.asarray(v, float), np.asarray(f, int)
        if len(f) == 0:
            return
        k = len(f)
        if uv is None:
            p = v[f]
            n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            flat = np.abs(n[:, 2]) > .7
            t = np.stack([-n[:, 1], n[:, 0]], 1)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
            u = np.where(flat[:, None], p[:, :, 0], p[:, :, 0] * t[:, 0:1] + p[:, :, 1] * t[:, 1:2])
            w = np.where(flat[:, None], p[:, :, 1], p[:, :, 2])
            uv = np.stack([u, w], -1)
        c = np.ones((k, 4, 3))
        if col is not None:
            col = np.asarray(col, float)
            c[:] = col if col.ndim in (1, 3) else col[:, None, :]
        s.v.append(v)
        s.f.append(f + s.nv)
        s.m.append(np.full(k, s.mi(m)))
        s.uv.append(np.asarray(uv, float))
        s.c.append(c)
        s.sm.append(np.full(k, smooth))
        s.nv += len(v)

    def boxes(s, B, m, col=None, skip=()):
        """B (n,6): x0 x1 y0 y1 z0 z1. skip: faces to leave out (0 front, 1 right, 2 back, 3 left, 4 top, 5 bottom)"""
        B = np.asarray(B, float).reshape(-1, 6)
        if not len(B):
            return
        x0, x1, y0, y1, z0, z1 = B.T
        V = np.stack([np.stack(q, -1) for q in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))], 1)
        F = BOXF[[i for i in range(6) if i not in skip]]
        f = (np.arange(len(B))[:, None, None] * 8 + F[None]).reshape(-1, 4)
        if col is not None:
            col = np.asarray(col, float)
            if col.ndim == 2:
                col = np.repeat(col, len(F), 0)
        s.add(V.reshape(-1, 3), f, m, col=col)

    def box(s, x0, x1, y0, y1, z0, z1, m, col=None, ch=0.0, skip=()):
        if ch <= 0:
            return s.boxes([[x0, x1, y0, y1, z0, z1]], m, col, skip)
        # box with small chamfers on all edges
        lo, hi = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float)
        ch = min(ch, .45 * float((hi - lo).min()))
        V, idx = [], {}
        for i in range(8):
            c = np.array([(i >> a) & 1 for a in range(3)])
            p = np.where(c, hi, lo)
            d = np.where(c, -1, 1) * ch
            for a in range(3):                      # corner point lying on the face normal to axis a
                q = p + d
                q[a] = p[a]
                idx[i, a] = len(V)
                V.append(q)
        F = []
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for sd in (0, 1):
                ring = [(0, 0), (1, 0), (1, 1), (0, 1)]
                q = [idx[(sd << a) | (r[0] << b) | (r[1] << c), a] for r in ring]
                F.append(q if sd else q[::-1])
            for u in (0, 1):                        # edges along axis a
                for w in (0, 1):
                    i0 = (u << b) | (w << c)
                    i1 = i0 | (1 << a)
                    q = [idx[i0, b], idx[i1, b], idx[i1, c], idx[i0, c]]
                    F.append(q if (u ^ w) else q[::-1])
        V = np.array(V)
        for i in range(8):
            q = [idx[i, 0], idx[i, 1], idx[i, 2]]
            F.append(q + [q[2]])
        F = np.array(F)
        cen = (lo + hi) / 2                         # turn every face outwards
        p = V[F]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        bad = ((p.mean(1) - cen) * n).sum(1) < 0
        F[bad] = F[bad][:, [2, 1, 0, 3]]
        tri = F[:, 2] == F[:, 3]
        F[bad & (V[F][:, 2] == V[F][:, 3]).all(1)] = F[bad & (V[F][:, 2] == V[F][:, 3]).all(1)]
        for j in np.where(bad)[0]:
            if len(set(F[j])) == 3:
                a = list(dict.fromkeys(F[j]))
                F[j] = a + [a[2]]
        s.add(V, F, m, col=col)

    def quad(s, a, b, c, d, m, uv=((0, 0), (1, 0), (1, 1), (0, 1)), col=None):
        s.add([a, b, c, d], [[0, 1, 2, 3]], m, uv=None if uv is None else [uv], col=col)

    def tube(s, P, r, m, n=8, col=None, cap=True, closed=False):
        """round bar along the points P, r one number or one per point"""
        P = np.asarray(P, float)
        k = len(P)
        r = np.broadcast_to(np.asarray(r, float), (k,))
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        a = np.array([0, 0, 1.0]) if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0])
        N = np.zeros_like(P)
        u = np.cross(T[0], a)
        for i in range(k):
            u = u - T[i] * (u @ T[i])
            u /= max(np.linalg.norm(u), 1e-9)
            N[i] = u
        B = np.cross(T, N)
        an = np.arange(n) / n * 2 * np.pi
        V = (P[:, None] + r[:, None, None] * (np.cos(an)[None, :, None] * N[:, None] + np.sin(an)[None, :, None] * B[:, None])).reshape(-1, 3)
        j = np.arange(n)
        jj = (j + 1) % n
        F, U = [], []
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for i in range(k if closed else k - 1):
            q = (i + 1) % k
            F.append(np.stack([i * n + j, i * n + jj, q * n + jj, q * n + j], 1))
            w = 2 * np.pi * r[i] / n
            l1 = L[q] if q else L[-1] + .1
            U.append(np.stack([np.stack([j * w, np.full(n, L[i])], 1), np.stack([(j + 1) * w, np.full(n, L[i])], 1),
                               np.stack([(j + 1) * w, np.full(n, l1)], 1), np.stack([j * w, np.full(n, l1)], 1)], 1))
        s.add(V, np.concatenate(F), m, uv=np.concatenate(U), col=col, smooth=True)
        if cap and not closed:
            for i, sg in ((0, -1), (k - 1, 1)):
                V2 = np.concatenate([V[i * n:i * n + n], P[i:i + 1]])
                f = np.stack([j, jj, np.full(n, n), np.full(n, n)], 1)
                s.add(V2, f if sg > 0 else f[:, [1, 0, 2, 3]], m, col=col)

    def lathe(s, prof, at, m, n=16, col=None, smooth=True, sharp=False):
        """turned form: prof = [(radius, z), ...] from bottom to top"""
        prof = np.asarray(prof, float)
        if sharp:                                     # doubles every ring so that the edges stay crisp
            for a, b in zip(prof[:-1], prof[1:]):
                s.lathe([a, b], at, m, n, col, smooth)
            return
        k, an = len(prof), np.arange(n) / n * 2 * np.pi
        V = np.stack([prof[:, 0:1] * np.cos(an), prof[:, 0:1] * np.sin(an), np.repeat(prof[:, 1:2], n, 1)], -1).reshape(-1, 3) + np.asarray(at, float)
        j = np.arange(n)
        jj = (j + 1) % n
        F = np.concatenate([np.stack([i * n + j, i * n + jj, (i + 1) * n + jj, (i + 1) * n + j], 1) for i in range(k - 1)])
        s.add(V, F, m, col=col, smooth=smooth)

    def sweep(s, prof, x0, x1, m, col=None, ends=True):
        """profile [(y, z), ...] pushed along x (cornices, kerbs, awnings). Walk the profile from top to bottom on the outside (-y)."""
        prof = np.asarray(prof, float)
        k = len(prof)
        V = np.concatenate([np.column_stack([np.full(k, x), prof]) for x in (x0, x1)])
        i = np.arange(k - 1)
        s.add(V, np.stack([i + 1, i + 1 + k, i + k, i], 1), m, col=col)
        if ends:
            c = prof.mean(0)
            for sd, x in ((0, x0), (1, x1)):
                V2 = np.concatenate([V[sd * k:sd * k + k], [[x, *c]]])
                f = np.stack([i, i + 1, np.full(k - 1, k), np.full(k - 1, k)], 1)
                s.add(V2, f[:, [1, 0, 2, 3]] if sd == 0 else f, m, col=col)

    def join(s, o, M=None):
        """takes over another Mesh, moved by a matrix"""
        if not o.v:
            return
        base = s.nv
        for v in o.v:
            if M is not None:
                A = np.array(M)
                v = v @ A[:3, :3].T + A[:3, 3]
            s.v.append(v)
        mp = np.array([s.mi(m) for m in o.mats])
        s.f += [f + base for f in o.f]
        s.m += [mp[m] for m in o.m]
        s.uv += o.uv
        s.c += o.c
        s.sm += o.sm
        s.nv += o.nv

    def mesh(s, name, color=False):
        me = bpy.data.meshes.new(name)
        if not s.v:
            return me
        V, F, MI, U, C, SM = (np.concatenate(q) for q in (s.v, s.f, s.m, s.uv, s.c, s.sm))
        tri = F[:, 2] == F[:, 3]
        size = np.where(tri, 3, 4)
        start = np.concatenate([[0], np.cumsum(size)[:-1]])
        keep = np.ones((len(F), 4), bool)
        keep[tri, 3] = False
        loops = F[keep]
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops.astype(np.int32))
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", start.astype(np.int32))
        me.polygons.foreach_set("material_index", MI.astype(np.int32))
        me.polygons.foreach_set("use_smooth", SM)
        me.uv_layers.new(name="UVMap").uv.foreach_set("vector", U[keep].astype(np.float32).ravel())
        if color:
            a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
            a.data.foreach_set("color", np.concatenate([C[keep], np.ones((len(loops), 1))], 1).astype(np.float32).ravel())
        for m in s.mats:
            me.materials.append(m)
        me.update(calc_edges=True)
        return me

    def obj(s, name, sc, M=None, color=False):
        ob = bpy.data.objects.new(name, s.mesh(name, color))
        if M is not None:
            ob.matrix_world = M
        sc.collection.objects.link(ob)
        return ob


def inst(sc, me, M, color=None, name=None):
    ob = bpy.data.objects.new(name or me.name, me)
    ob.matrix_world = M
    if color is not None:
        ob.color = color
    sc.collection.objects.link(ob)
    return ob


def T(x=0, y=0, z=0, rz=0.0, s=1.0, rx=0.0, ry=0.0):
    M = Matrix.Translation((x, y, z))
    if rz:
        M = M @ Matrix.Rotation(rz, 4, "Z")
    if rx:
        M = M @ Matrix.Rotation(rx, 4, "X")
    if ry:
        M = M @ Matrix.Rotation(ry, 4, "Y")
    if s != 1.0:
        M = M @ (Matrix.Diagonal((*s, 1)) if isinstance(s, tuple) else Matrix.Scale(s, 4))
    return M


def catenary(a, b, sag, n=16):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, n)[:, None]
    P = a * (1 - t) + b * t
    P[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]
    return P


def deg(a): return math.radians(a)
