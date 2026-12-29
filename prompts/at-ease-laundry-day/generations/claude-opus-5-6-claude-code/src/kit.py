"""Shared kit for At Ease: hard-surface parts, joints and weathered materials (Blender 5.2).

Geometry is collected in numpy in WORLD REST coordinates and written once per part, so ten thousand
bolts cost seconds, not minutes. Every part keeps its rest position and rest normal as attributes
('rest', 'restn'); all materials read those, so rust, streaks and moss stay on the steel when it moves.

    K = Kit(seed=1, prefix='HER')
    K.joint('elbow_L', (-27, 0, 18), axis=(0, 1, 0), parent='shoulder_L')
    p = K.part('forearm_L')
    p.box((0, 0, 0), (2, 1, 1), chamfer=.04, mat='paint')
    p.bolts((0, 0, 0), (1, 0, 0), (0, 0, 1), 8)
    p.done('elbow_L')
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

V = lambda *a: np.array(a[0] if len(a) == 1 else a, float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def frame(z, x=None):
    """Right-handed 3x3 (columns x, y, z) with z along the given direction."""
    z = unit(z)
    if x is None:
        x = (0, 0, 1) if abs(z[2]) < .9 else (1, 0, 0)
    x = np.asarray(x, float)
    x = unit(x - z * (x @ z))
    return np.stack([x, np.cross(z, x), z], 1)


def euler(rx=0, ry=0, rz=0):
    """Rotation matrix from degrees, applied x, then y, then z."""
    a, b, c = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


class Part:
    def __init__(self, kit, name):
        self.kit, self.name = kit, name
        self.P, self.F, self.M, self.S = [], [], [], []
        self.n = 0
        self.slots = []

    # ---- raw -------------------------------------------------------------------------------
    def add(self, P, F, mat='paint', smooth=False):
        """P: (n,3) points, F: list of index tuples, wound outwards."""
        P = np.asarray(P, float).reshape(-1, 3)
        if mat not in self.slots:
            self.slots.append(mat)
        m, n = self.slots.index(mat), self.n
        self.P.append(P)
        self.F.extend(tuple(int(i) + n for i in f) for f in F)
        self.M.extend([m] * len(F))
        self.S.extend([smooth] * len(F))
        self.n += len(P)
        return self

    # ---- solids ----------------------------------------------------------------------------
    def box(self, c, size, R=None, chamfer=.03, mat='paint'):
        """Box with cut edges. size = full lengths. R = 3x3 rotation."""
        h = np.asarray(size, float) / 2
        k = min(chamfer, h.min() * .49)
        P, idx = [], {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    s = np.array([sx, sy, sz])
                    for a in range(3):          # the corner point lying on the face of axis a
                        q = s * (h - k)
                        q[a] = s[a] * h[a]
                        idx[sx, sy, sz, a] = len(P)
                        P.append(q)
        F = []

        def face(ids):
            q = np.array([P[i] for i in ids])
            nrm = np.cross(q[1] - q[0], q[2] - q[0])
            F.append(ids if nrm @ q.mean(0) > 0 else ids[::-1])
        for a in range(3):
            b, d = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                ids = []
                for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    t = [0, 0, 0]
                    t[a], t[b], t[d] = s, sb, sd
                    ids.append(idx[t[0], t[1], t[2], a])
                face(ids)
            for sb in (-1, 1):                  # the cut along each edge parallel to a
                for sd in (-1, 1):
                    ids = []
                    for s, ax in ((-1, b), (1, b), (1, d), (-1, d)):
                        t = [0, 0, 0]
                        t[a], t[b], t[d] = s, sb, sd
                        ids.append(idx[t[0], t[1], t[2], ax])
                    face(ids)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    face([idx[sx, sy, sz, a] for a in range(3)])
        P = np.array(P)
        if R is not None:
            P = P @ np.asarray(R).T
        return self.add(P + np.asarray(c, float), F, mat)

    def beam(self, a, b, w, h, up=(0, 0, 1), chamfer=.02, mat='paint'):
        """Box from a to b, w wide, h high, 'up' says which way h points."""
        a, b = V(a), V(b)
        d = b - a
        if abs(unit(d) @ unit(up)) > .98:
            up = (1, 0, 0)
        R = frame(d, up)                        # columns: up, side, along
        return self.box((a + b) / 2, (h, w, np.linalg.norm(d)), R, chamfer, mat)

    def lathe(self, p, axis, prof, seg=32, mat='steel', smooth=True, arc=None, x=None):
        """Turned part. prof = [(distance along axis, radius), ...] from start to end, outside seen
        from the axis. Repeat a point to keep an edge sharp. arc=(deg0, deg1) for a part of a ring."""
        R, p = frame(axis, x), V(p)
        prof = np.asarray(prof, float)
        full = arc is None
        a = np.linspace(0, 2 * math.pi, seg, False) if full else np.radians(np.linspace(arc[0], arc[1], seg + 1))
        c, s = np.cos(a), np.sin(a)
        n = len(a)
        P = np.concatenate([np.stack([r * c, r * s, np.full(n, z)], 1) for z, r in prof]) @ R.T + p
        F = []
        for i in range(len(prof) - 1):
            if np.allclose(prof[i], prof[i + 1]):
                continue
            for j in range(n if full else n - 1):
                k = (j + 1) % n
                q = (i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)
                if prof[i][1] < 1e-6:
                    q = (q[0], q[2], q[3])
                elif prof[i + 1][1] < 1e-6:
                    q = (q[0], q[1], q[2])
                F.append(q)
        return self.add(P, F, mat, smooth)

    def cyl(self, a, b, r, seg=24, chamfer=.02, mat='steel', r2=None):
        """Solid cylinder (or cone, r2) from a to b with cut rims."""
        a, b = V(a), V(b)
        L, r2 = np.linalg.norm(b - a), r if r2 is None else r2
        k = min(chamfer, r * .4, r2 * .4, L * .3)
        pr = [(0, 0), (0, r - k), (0, r - k), (k, r), (k, r), (L - k, r2), (L - k, r2), (L, r2 - k), (L, r2 - k), (L, 0)]
        return self.lathe(a, b - a, pr, seg, mat)

    def tube(self, a, b, r, rin, seg=32, chamfer=.02, mat='steel', inner='dark'):
        """Hollow cylinder, open at both ends."""
        a, b = V(a), V(b)
        L, k = np.linalg.norm(b - a), min(chamfer, (r - rin) * .4)
        self.lathe(a, b - a, [(0, rin + k), (0, r - k), (0, r - k), (k, r), (k, r), (L - k, r), (L - k, r), (L, r - k), (L, r - k), (L, rin + k)], seg, mat)
        return self.lathe(a, b - a, [(L, rin + k), (L - k, rin), (L - k, rin), (k, rin), (k, rin), (0, rin + k)], seg, inner)

    def ring(self, c, axis, r, rin, h, seg=48, chamfer=.02, mat='steel', arc=None, x=None):
        """Flat ring (or arc of one), centred on c."""
        ax = unit(axis)
        k = min(chamfer, (r - rin) * .4, h * .4)
        pr = [(0, rin + k), (0, r - k), (0, r - k), (k, r), (k, r), (h - k, r), (h - k, r), (h, r - k), (h, r - k),
              (h, rin + k), (h, rin + k), (h - k, rin), (h - k, rin), (k, rin), (k, rin), (0, rin + k)]
        self.lathe(V(c) - ax * h / 2, ax, pr, seg, mat, arc=arc, x=x)
        if arc is not None:                     # close the two ends
            R = frame(ax, x)
            for t, flip in ((arc[0], True), (arc[1], False)):
                q = np.radians(t)
                d = R @ np.array([math.cos(q), math.sin(q), 0])
                o = V(c) - ax * h / 2
                pts = [o + d * r_ + ax * z for z, r_ in ((0, rin + k), (0, r - k), (k, r), (h - k, r), (h, r - k), (h, rin + k), (h - k, rin), (k, rin))]
                f = tuple(range(8))
                self.add(pts, [f if flip else f[::-1]], mat)
        return self

    def plate(self, outline, thick, chamfer=.02, mat='paint', holes=0):
        """Flat plate from an outline of 3D points (one plane, counter-clockwise seen from outside).
        The outline is the OUTER face, the thickness goes inwards."""
        Q = np.asarray(outline, float)
        n = len(Q)
        N = unit(sum(np.cross(Q[i] - Q[0], Q[(i + 1) % n] - Q[0]) for i in range(1, n)))
        c = Q.mean(0)
        k = min(chamfer, thick * .45)
        inset = np.empty_like(Q)
        for i in range(n):                      # move each side inwards by k
            e0, e1 = unit(Q[i] - Q[i - 1]), unit(Q[(i + 1) % n] - Q[i])
            m0, m1 = np.cross(N, e0), np.cross(N, e1)
            m = unit(m0 + m1)
            inset[i] = Q[i] + m * k / max(.3, m @ m0)
        P = np.concatenate([inset, Q - N * k, Q - N * thick])
        F = [tuple(range(n)), tuple(range(3 * n - 1, 2 * n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            F += [(n + i, n + j, j, i), (2 * n + i, 2 * n + j, n + j, n + i)]
        return self.add(P, F, mat)

    def sheet(self, S, u0, u1, v0, v1, thick, sub=(4, 4), chamfer=.03, mat='paint', smooth=True):
        """One armor plate that follows a curved surface S(u, v) -> 3D point. Outer face on S (dS/du x
        dS/dv points outwards), thickness inwards, cut rim."""
        nu, nv = sub
        us, vs = np.linspace(u0, u1, nu + 1), np.linspace(v0, v1, nv + 1)
        G = np.array([[S(u, v) for v in vs] for u in us], float)
        du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
        N = np.cross(du, dv)
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        k = min(chamfer, thick * .45)
        top = G.copy()
        lu, lv = np.linalg.norm(du, axis=2, keepdims=True), np.linalg.norm(dv, axis=2, keepdims=True)
        top[0] += (du / lu)[0] * k
        top[-1] -= (du / lu)[-1] * k
        top[:, 0] += (dv / lv)[:, 0] * k
        top[:, -1] -= (dv / lv)[:, -1] * k
        w = nv + 1
        id_ = lambda i, j: i * w + j
        F = [(id_(i, j), id_(i + 1, j), id_(i + 1, j + 1), id_(i, j + 1)) for i in range(nu) for j in range(nv)]
        self.add(top.reshape(-1, 3), F, mat, smooth)
        self.add((G - N * thick).reshape(-1, 3), [f[::-1] for f in F], mat, smooth)
        rim = [(i, 0) for i in range(nu + 1)] + [(nu, j) for j in range(1, nv + 1)] + [(i, nv) for i in range(nu - 1, -1, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]
        a = np.array([top[i, j] for i, j in rim])
        b = np.array([G[i, j] - N[i, j] * k for i, j in rim])
        d = np.array([G[i, j] - N[i, j] * thick for i, j in rim])
        n = len(rim)
        F = []
        for i in range(n):
            j = (i + 1) % n
            F += [(n + i, n + j, j, i), (2 * n + i, 2 * n + j, n + j, n + i)]
        return self.add(np.concatenate([a, b, d]), F, mat)

    def shell(self, S, us, vs, thick, gap=.03, sub=(4, 4), chamfer=.03, mat='paint', skip=None, lift=0., bolts=None):
        """Many plates side by side on S. us, vs = lists of the seams. gap in metres. lift = random
        extra height per plate, so light catches the edges. skip(i, j) leaves plates out.
        bolts = (spacing, radius) puts a row along every plate rim."""
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                if skip and skip(i, j):
                    continue
                um, vm = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
                e = 1e-3
                su = np.linalg.norm(V(S(um + e, vm)) - V(S(um - e, vm))) / (2 * e)
                sv = np.linalg.norm(V(S(um, vm + e)) - V(S(um, vm - e))) / (2 * e)
                gu, gv = gap / 2 / max(su, 1e-6), gap / 2 / max(sv, 1e-6)
                h = self.kit.rng.uniform(0, lift) if lift else 0.

                def T(u, v, h=h):
                    if not h:
                        return V(S(u, v))
                    q = V(S(u, v))
                    return q + unit(np.cross(V(S(u + e, v)) - V(S(u - e, v)), V(S(u, v + e)) - V(S(u, v - e)))) * h
                a, b, c, d = us[i] + gu, us[i + 1] - gu, vs[j] + gv, vs[j + 1] - gv
                self.sheet(T, a, b, c, d, thick, sub, chamfer, mat)
                if bolts:
                    sp, r = bolts
                    m = max(2.6 * r, chamfer + 1.8 * r)
                    mu, mv = m / max(su, 1e-6), m / max(sv, 1e-6)
                    nu, nv = max(2, int((b - a) * su / sp)), max(2, int((d - c) * sv / sp))
                    spots = [(u, w) for u in np.linspace(a + mu, b - mu, nu) for w in (c + mv, d - mv)]
                    spots += [(w, v) for v in np.linspace(c + mv, d - mv, nv)[1:-1] for w in (a + mu, b - mu)]
                    for u, v in spots:
                        o = T(u, v)
                        N = np.cross(T(u + e, v) - T(u - e, v), T(u, v + e) - T(u, v - e))
                        self.bolt(o, N, r)
        return self

    # ---- small things ----------------------------------------------------------------------
    def bolt(self, p, n, r=.03, mat='steel'):
        """Hexagon head with washer."""
        R = frame(n)
        t = self.kit.rng.uniform(0, 1)
        P, F = [], []
        for z, q, seg in ((0, 1.45, 6), (.25, 1.45, 6), (.25, 1., 6), (.95, 1., 6), (1.1, .8, 6)):
            a = (np.arange(seg) + t) * 2 * math.pi / seg
            P.append(np.stack([q * r * np.cos(a), q * r * np.sin(a), np.full(seg, z * r)], 1))
        for k in range(4):
            F += [(k * 6 + i, k * 6 + (i + 1) % 6, k * 6 + 6 + (i + 1) % 6, k * 6 + 6 + i) for i in range(6)]
        F.append(tuple(range(24, 30)))
        return self.add(np.concatenate(P) @ R.T + V(p), F, mat)

    def bolts(self, a, b, n, count, r=.03, mat='steel'):
        """Row of bolts from a to b, heads pointing along n."""
        for t in np.linspace(0, 1, count):
            self.bolt(V(a) * (1 - t) + V(b) * t, n, r, mat)
        return self

    def bolt_ring(self, c, axis, radius, count, r=.03, mat='steel', start=0.):
        R = frame(axis)
        for i in range(count):
            a = 2 * math.pi * (i + start) / count
            self.bolt(V(c) + R @ (radius * np.array([math.cos(a), math.sin(a), 0])), axis, r, mat)
        return self

    def cable(self, pts, r=.04, seg=8, mat='rubber', per=6):
        """Round hose or cable through the points (smooth curve)."""
        Q = np.asarray(pts, float)
        if len(Q) > 2:                          # Catmull-Rom
            E = np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]])
            out = []
            for i in range(1, len(E) - 2):
                for t in np.linspace(0, 1, per, False):
                    a, b, c, d = E[i - 1:i + 3]
                    out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            Q = np.array(out + [Q[-1]])
        T = np.gradient(Q, axis=0)
        X = frame(T[0])[:, 0]
        P = []
        a = np.arange(seg) * 2 * math.pi / seg
        for i in range(len(Q)):
            z = unit(T[i])
            X = unit(X - z * (X @ z))
            P.append(Q[i] + r * (np.outer(np.cos(a), X) + np.outer(np.sin(a), np.cross(z, X))))
        F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(Q) - 1) for j in range(seg)]
        F += [tuple(range(seg - 1, -1, -1)), tuple(range((len(Q) - 1) * seg, len(Q) * seg))]
        return self.add(np.concatenate(P), F, mat, True)

    def sag(self, a, b, drop, r=.04, mat='rubber', n=9):
        """Cable hanging between two points."""
        a, b = V(a), V(b)
        t = np.linspace(0, 1, n)[:, None]
        Q = a * (1 - t) + b * t
        Q[:, 2] -= drop * 4 * (t * (1 - t))[:, 0]
        return self.cable(Q, r, mat=mat, per=3)

    def ladder(self, a, b, out, w=.45, step=.3, r=.018, mat='steel'):
        """Ladder from a to b standing off its wall along 'out'. Real rung spacing: it shows the size."""
        a, b, out = V(a), V(b), unit(out)
        side = unit(np.cross(b - a, out)) * w / 2
        o = out * .16
        for s in (-1, 1):
            self.beam(a + o + s * side, b + o + s * side, .012, .05, out, .003, mat)
        L = np.linalg.norm(b - a)
        for i in range(1, int(L / step)):
            q = a + (b - a) * i * step / L + o
            self.cyl(q - side, q + side, r, 8, .003, mat)
        for i in range(max(2, int(L / 2.4)) + 1):
            q = a + (b - a) * min(.98, max(.02, i / max(2, int(L / 2.4))))
            for s in (-1, 1):
                self.beam(q + s * side, q + o + s * side, .05, .01, b - a, .002, mat)
        return self

    def grille(self, c, w, h, n, R, depth=.12, mat='paint'):
        """Slatted vent, w along local x, h along local y, facing local z."""
        R = np.asarray(R, float)
        c = V(c)
        fr = .06 * min(w, h) + .02
        self.box(c - R[:, 2] * depth * .9, (w, h, .02), R, .004, 'dark')
        for s in (-1, 1):
            self.box(c + R[:, 1] * s * (h / 2), (w + fr, fr, depth * 1.2), R, .01, mat)
            self.box(c + R[:, 0] * s * (w / 2), (fr, h + fr, depth * 1.2), R, .01, mat)
        t = euler(38, 0, 0)
        for i in range(n):
            self.box(c + R[:, 1] * ((i + .5) / n - .5) * h - R[:, 2] * depth * .3, (w, h / n * 1.05, .018), R @ t, .004, mat)
        return self

    def done(self, joint=None, smooth_angle=35):
        """Write the mesh, bake rest attributes, hang it on its joint. Returns the object."""
        me = bpy.data.meshes.new(self.name)
        P = np.concatenate(self.P)
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.astype('f').ravel())
        ln = np.fromiter((len(f) for f in self.F), int, len(self.F))
        me.loops.add(int(ln.sum()))
        me.loops.foreach_set('vertex_index', np.fromiter((i for f in self.F for i in f), int, int(ln.sum())))
        me.polygons.add(len(ln))
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(ln)[:-1]]))
        me.polygons.foreach_set('material_index', np.array(self.M))
        me.polygons.foreach_set('use_smooth', np.array(self.S, bool))
        me.update(calc_edges=True)
        me.validate()
        for m in self.slots:
            me.materials.append(material(m))
        if any(self.S):
            me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        bake_rest(me)
        name = f'{self.kit.prefix}_{self.name}' if self.kit.prefix else self.name
        ob = bpy.data.objects.new(name, me)
        self.kit.col.objects.link(ob)
        if joint:
            self.kit.hang(ob, joint)
        self.kit.parts[self.name] = ob
        return ob


class Kit:
    def __init__(self, seed=0, prefix=''):
        self.rng, self.prefix = np.random.default_rng(seed), prefix
        self.joints, self.parts, self.at = {}, {}, {}
        self.col = bpy.data.collections.new(prefix or 'kit')
        bpy.context.scene.collection.children.link(self.col)
        self.root = bpy.data.objects.new((prefix or 'kit') + '_root', None)     # move the whole machine with this
        self.col.objects.link(self.root)

    def part(self, name):
        return Part(self, name)

    def joint(self, name, at, axis=None, parent=None, x=None):
        """Empty at 'at' whose local Z is the axle. Turn it with rotation_euler.z (see turn())."""
        e = bpy.data.objects.new(f'{self.prefix}_{name}' if self.prefix else name, None)
        e.empty_display_size = .5
        self.col.objects.link(e)
        R = frame(axis, x) if axis is not None else np.eye(3)
        M = Matrix([list(R[i]) + [float(at[i])] for i in range(3)] + [[0, 0, 0, 1]])
        self.at[name] = M
        e.parent = self.joints[parent] if parent else self.root
        if parent:
            M = self.at[parent].inverted() @ M
        e.matrix_parent_inverse = M             # rest pose sits here, so loc = rot = 0 means rest
        e.rotation_mode = 'XYZ'
        self.joints[name] = e
        return e

    def hang(self, ob, joint):
        ob.parent = self.joints[joint]
        ob.matrix_parent_inverse = self.at[joint].inverted()

    def turn(self, name, z=0., x=0., y=0., slide=(0, 0, 0)):
        """Pose a joint, degrees from rest; slide in metres along its own axes."""
        e = self.joints[name]
        e.rotation_euler = np.radians([x, y, z])
        e.location = slide

    def piston(self, name, a, ja, b, jb, r=.12, rod=.6, mat='paint'):
        """Hydraulic ram between point a on joint ja and point b on joint jb. Both ends aim at each other."""
        a, b = V(a), V(b)
        d = unit(b - a)
        L = np.linalg.norm(b - a)
        ends = []
        for q, j, w in ((a, ja, d), (b, jb, -d)):
            nm = f'{name}_{"ab"[len(ends)]}'
            self.joint(nm + '_pin', q, parent=j)            # stands still, the other end aims at it
            self.joint(nm, q, axis=w, parent=j)
            ends.append(nm)
        for me_, other in ((ends[0], ends[1]), (ends[1], ends[0])):
            c = self.joints[me_].constraints.new('DAMPED_TRACK')
            c.target, c.track_axis = self.joints[other + '_pin'], 'TRACK_Z'
        p = self.part(name + '_barrel')
        p.cyl(a + d * r * .9, a + d * L * rod, r, 24, .02, mat)
        p.ring(a + d * L * rod, d, r * 1.18, r * .5, r * .5, 24, .01, 'steel')
        p.ring(a + d * r * 1.2, d, r * 1.12, r * .6, r * .35, 24, .01, 'steel')
        side = frame(d)[:, 0]
        p.cyl(a - side * r * .9, a + side * r * .9, r * .75, 16, .01, 'steel')
        p.cable([a + d * r * 2 + side * r * 1.05, a + d * L * rod * .5 + side * r * 1.35, a + d * L * rod * .93 + side * r * 1.05], r * .16)
        p.done(ends[0])
        p = self.part(name + '_rod')
        p.cyl(b - d * r * .6, a + d * L * (rod * .35), r * .55, 24, .005, 'chrome')
        p.cyl(b - side * r * .8, b + side * r * .8, r * .7, 16, .01, 'steel')
        p.done(ends[1])


def bake_rest(me):
    n = len(me.vertices)
    co = np.empty(n * 3, 'f')
    me.vertices.foreach_get('co', co)
    a = me.attributes.get('rest') or me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', co)
    no = np.empty(len(me.polygons) * 3, 'f')
    me.polygons.foreach_get('normal', no)
    a = me.attributes.get('restn') or me.attributes.new('restn', 'FLOAT_VECTOR', 'FACE')
    a.data.foreach_set('vector', no)


# ---- materials -------------------------------------------------------------------------------
def srgb(r, g, b):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return (f(r / 255), f(g / 255), f(b / 255), 1.)


class Nodes:
    """Small helper so node trees read like formulas."""
    def __init__(self, mat):
        self.t = mat.node_tree
        self.t.nodes.clear()

    def new(self, kind, **kw):
        n = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0., c=None, clamp=False):
        n = self.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        if len(n.inputs) > 1:
            self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def step(self, x, a, b, lo=0., hi=1.):
        """Smooth step of x from a to b, output lo to hi."""
        n = self.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, lo, hi)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, f, a, b):
        n = self.new('ShaderNodeMix', data_type='RGBA')
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def noise(self, vec, scale, detail=6., rough=.55, stretch=None):
        if stretch:
            m = self.new('ShaderNodeVectorMath', operation='MULTIPLY')
            self.put(m.inputs[0], vec)
            m.inputs[1].default_value = stretch
            vec = m.outputs[0]
        n = self.new('ShaderNodeTexNoise')
        self.put(n.inputs['Vector'], vec)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        return n.outputs[0]

    def attr(self, name):
        n = self.new('ShaderNodeAttribute', attribute_name=name)
        return n.outputs['Vector']

    def xyz(self, v):
        n = self.new('ShaderNodeSeparateXYZ')
        self.put(n.inputs[0], v)
        return n.outputs

    def bump(self, h, dist, strength=1., normal=None):
        n = self.new('ShaderNodeBump')
        n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = dist
        self.put(n.inputs['Height'], h)
        if normal is not None:
            self.put(n.inputs['Normal'], normal)
        return n.outputs[0]

    def bsdf(self, color, rough, metal=0., normal=None, **kw):
        n = self.new('ShaderNodeBsdfPrincipled')
        self.put(n.inputs['Base Color'], color)
        self.put(n.inputs['Roughness'], rough)
        self.put(n.inputs['Metallic'], metal)
        if normal is not None:
            self.put(n.inputs['Normal'], normal)
        for k, v in kw.items():
            self.put(n.inputs[k.replace('_', ' ')], v)
        return n

    def out(self, shader):
        o = self.new('ShaderNodeOutputMaterial')
        self.t.links.new(shader.outputs[0] if hasattr(shader, 'outputs') else shader, o.inputs[0])


def edge_wear(N, radius, vec, scale=3.):
    """0..1, high on outward and inward edges, broken up by noise."""
    b = N.new('ShaderNodeBevel', samples=4)
    b.inputs['Radius'].default_value = radius
    g = N.new('ShaderNodeNewGeometry')
    d = N.new('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    N.put(d.inputs[0], b.outputs[0])
    N.put(d.inputs[1], g.outputs['Normal'])
    e = N.step(d.outputs['Value'], .995, .90)
    n = N.noise(vec, scale, 8, .7)
    return N.step(N.math('ADD', e, N.math('MULTIPLY_ADD', n, 1.6, -.95)), .35, .75)


def weathered(name, paint, paint2, wear=1., rust=1., moss=1., cast=0., rough=.62):
    """Painted steel after forty years outside: faded, chipped at the edges, rust running down, moss on top."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    P, up = N.attr('rest'), N.xyz(N.attr('restn'))[2]
    big, mid, fine = N.noise(P, .22, 5), N.noise(P, 1.7, 8, .62), N.noise(P, 14., 6, .6)
    streak = N.noise(P, 1.9, 7, .6, stretch=(1., 1., .07))
    base = N.mix(N.step(big, .35, .68), paint, paint2)
    base = N.mix(N.math('MULTIPLY', N.step(streak, .48, .72), .45), base, tuple(c * .45 for c in paint[:3]) + (1,))
    base = N.mix(N.math('MULTIPLY', N.step(mid, .5, .8), .25), base, srgb(166, 163, 154))
    chip = N.math('MULTIPLY', edge_wear(N, .05, P), wear, clamp=True)
    patch = N.math('MULTIPLY', N.step(N.math('MULTIPLY_ADD', streak, .55, N.math('MULTIPLY', mid, .55)), .60, .68), rust, clamp=True)
    bare = N.math('MAXIMUM', chip, patch)
    rcol = N.mix(N.step(fine, .3, .7), srgb(52, 33, 24), srgb(90, 63, 46))
    halo = N.math('MULTIPLY', N.step(N.math('MULTIPLY_ADD', streak, .55, N.math('MULTIPLY', mid, .55)), .52, .62), .6 * rust, clamp=True)
    col = N.mix(halo, base, srgb(94, 79, 64))
    col = N.mix(bare, col, rcol)
    mo = N.math('MULTIPLY', N.step(up, .35, .9), N.step(N.math('MULTIPLY_ADD', big, .5, N.math('MULTIPLY', mid, .5)), .40, .56))
    mo = N.math('MULTIPLY', mo, moss, clamp=True)
    mcol = N.mix(N.step(fine, .3, .72), srgb(38, 44, 20), srgb(98, 104, 48))
    col = N.mix(mo, col, mcol)
    ro = N.math('MULTIPLY_ADD', fine, .22, rough - .1)
    ro = N.math('MAXIMUM', ro, N.math('MULTIPLY', N.math('MAXIMUM', bare, mo), .88))
    h = N.math('MULTIPLY', N.math('SUBTRACT', 1., bare), .5)
    nrm = N.bump(h, .004, .7)
    if cast:
        nrm = N.bump(N.noise(P, 9., 5, .6), .012 * cast, .8, nrm)
        nrm = N.bump(N.noise(P, 45., 3, .5), .003 * cast, .8, nrm)
    nrm = N.bump(N.math('MULTIPLY', mo, N.math('MULTIPLY_ADD', fine, .8, .2)), .045, 1., nrm)
    N.out(N.bsdf(col, ro, 0., nrm, Specular_IOR_Level=.4))
    return m


def bare_metal(name, tone, rust, rough):
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    P = N.attr('rest')
    mid, fine = N.noise(P, 2.6, 8, .65), N.noise(P, 22., 5, .6)
    r = N.math('MULTIPLY', N.step(N.math('MULTIPLY_ADD', mid, .75, N.math('MULTIPLY', fine, .25)), .62 - .30 * rust, .74 - .26 * rust), 1., clamp=True)
    col = N.mix(r, tone, N.mix(N.step(fine, .3, .7), srgb(46, 31, 24), srgb(80, 59, 46)))
    N.out(N.bsdf(col, N.math('ADD', N.math('MULTIPLY', r, .45), N.math('MULTIPLY_ADD', fine, .2, rough)), N.math('SUBTRACT', 1., r), N.bump(N.math('ADD', r, fine), .002, .5)))
    return m


def plain(name, col, rough, metal=0., bump=0., scale=8., vary=.25):
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    n = N.noise(N.attr('rest'), scale, 6, .6)
    c = N.mix(N.step(n, .3, .7), tuple(x * (1 - vary) for x in col[:3]) + (1,), tuple(min(1, x * (1 + vary)) for x in col[:3]) + (1,))
    N.out(N.bsdf(c, rough, metal, N.bump(n, bump, 1.) if bump else None))
    return m


def glass(name):
    """Thick old lens glass: dark, slightly green, dust at the rim comes from geometry."""
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    P = N.attr('rest')
    N.out(N.bsdf(srgb(214, 224, 218), N.math('MULTIPLY_ADD', N.step(N.noise(P, 2.2, 8, .7), .5, .8), .16, .015), 0., None, Transmission_Weight=1., IOR=1.52, Coat_Weight=.5, Coat_Roughness=.03))
    return m


MAKERS = {
    # painted armor. 'paint' is an alias: set Kit-wide with kit.PAINT = 'heron' or 'ox'
    'heron': lambda: weathered('heron', srgb(110, 122, 129), srgb(134, 141, 142), 1., 1., .8),
    'heron_dark': lambda: weathered('heron_dark', srgb(74, 84, 92), srgb(92, 100, 104), 1., 1.1, .7),
    'ox': lambda: weathered('ox', srgb(62, 72, 50), srgb(82, 88, 62), .9, .9, 1.1, cast=1., rough=.7),
    'ox_dark': lambda: weathered('ox_dark', srgb(40, 46, 36), srgb(54, 58, 44), .9, 1.1, .9, cast=.7, rough=.72),
    'steel': lambda: bare_metal('steel', srgb(120, 118, 114), .75, .38),
    'chrome': lambda: bare_metal('chrome', srgb(186, 186, 184), .12, .14),
    'brass': lambda: bare_metal('brass', srgb(150, 124, 74), .25, .34),
    'dark': lambda: plain('dark', srgb(26, 25, 24), .85),
    'rubber': lambda: plain('rubber', srgb(34, 33, 32), .72, bump=.002),
    'wood': lambda: plain('wood', srgb(118, 106, 90), .85, bump=.004, scale=14.),
    'glass': lambda: glass('glass'),
}
PAINT = 'heron'


def material(name):
    if name == 'paint':
        name = PAINT
    if name == 'paint_dark':
        name = PAINT + '_dark'
    return bpy.data.materials.get(name) or MAKERS[name]()


# ---- quick look ------------------------------------------------------------------------------
def use_gpu(sc):
    import os
    if not os.environ.get('CPU'):                                        # CPU=1 never touches the shared card
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == 'OPTIX'
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU' if os.environ.get('CPU') else 'GPU'   # CPU=1: a small look on the processors


def daylight(sc, elevation=24., azimuth=200., sun=4.5, sky=.9, soft=.6):
    """Test light: one sun, clear sky. azimuth in degrees from +X towards +Y = where the sun stands."""
    w = sc.world or bpy.data.worlds.new('w')
    sc.world = w
    N = Nodes(w)
    s = N.new('ShaderNodeTexSky')
    s.sun_disc = False
    s.sun_elevation = math.radians(elevation)
    s.sun_rotation = math.radians(90 - azimuth)
    b = N.new('ShaderNodeBackground')
    N.put(b.inputs[0], s.outputs[0])
    b.inputs[1].default_value = sky * .12
    o = N.new('ShaderNodeOutputWorld')
    N.t.links.new(b.outputs[0], o.inputs[0])
    d = bpy.data.lights.new('sun', 'SUN')
    d.energy, d.angle, d.color = sun, math.radians(soft), (1., .90, .76)
    ob = bpy.data.objects.new('sun', d)
    sc.collection.objects.link(ob)
    e, a = math.radians(elevation), math.radians(azimuth)
    ob.rotation_euler = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))).to_track_quat('Z', 'Y').to_euler()
    return ob


def shoot(path, pos, target, lens=35, size=(1280, 720), samples=64, exposure=0.):
    sc = bpy.context.scene
    c = bpy.data.cameras.get('cam') or bpy.data.cameras.new('cam')
    o = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', c)
    if o.name not in sc.collection.objects:
        sc.collection.objects.link(o)
    c.lens, c.clip_start, c.clip_end = lens, .05, 20000
    o.location = pos
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.cycles.samples, sc.cycles.use_adaptive_sampling = samples, True
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    use_gpu(sc)
    return sc
