"""Small modelling library for the lamps: numpy sheets, lathes, tubes, painted attributes, flames, lights."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, noise as mnoise
from mathutils.bvhtree import BVHTree

TAU = math.tau


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ profiles
def prof(pts, n=4, sup=True):
    """Polyline (r,z[,fillet]) to a rounded polyline, with holding points beside every fillet."""
    P = [np.array(p[:2], float) for p in pts]
    F = [p[2] if len(p) > 2 else 0.0 for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, p, b = P[i - 1], P[i], P[i + 1]
        la, lb = np.linalg.norm(a - p), np.linalg.norm(b - p)
        if F[i] <= 0 or la < 1e-9 or lb < 1e-9:
            out.append(p); continue
        d = min(F[i], la * .45, lb * .45)
        ua, ub = (a - p) / la, (b - p) / lb
        if sup and la > 3 * d: out.append(p + ua * d * 1.35)
        for k in range(n + 1):
            t = k / n
            out.append((1 - t) ** 2 * (p + ua * d) + 2 * t * (1 - t) * p + t * t * (p + ub * d))
        if sup and lb > 3 * d: out.append(p + ub * d * 1.35)
    out.append(P[-1])
    q = [out[0]]
    for p in out[1:]:
        if np.linalg.norm(p - q[-1]) > 1e-6: q.append(p)
    return np.array(q)


def curve(pts, n=8):
    """Catmull-Rom through points, any dimension."""
    P = np.array(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def join(*a):
    r = [np.asarray(a[0])]
    for b in a[1:]:
        b = np.asarray(b)
        r.append(b[1:] if np.linalg.norm(b[0] - r[-1][-1]) < 1e-6 else b)
    return np.vstack(r)


# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(s):
        s.v = []; s.f = []; s.m = []; s.n = 0; s.mats = []; s.soot = []; s.tag = []

    def mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)

    def add(s, V, F, mat, soot=0.0):
        V = np.asarray(V, float).reshape(-1, 3)
        k = s.mat(mat)
        s.v.append(V)
        s.f += [tuple(int(i) + s.n for i in f) for f in F]
        s.m += [k] * len(F)
        so = np.broadcast_to(np.asarray(soot, float), (len(V),)) if np.ndim(soot) < 2 else np.asarray(soot).reshape(-1)
        s.soot.append(so.copy())
        s.n += len(V)

    def grid(s, P, mat, cu=False, cv=False, soot=0.0):
        P = np.asarray(P, float); nu, nv = P.shape[:2]
        F = []
        for i in range(nu if cu else nu - 1):
            i2 = (i + 1) % nu
            for j in range(nv if cv else nv - 1):
                j2 = (j + 1) % nv
                F.append((i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2))
        so = soot if np.ndim(soot) < 2 else np.asarray(soot).reshape(-1)
        s.add(P.reshape(-1, 3), F, mat, so)

    def lathe(s, pr, mat, seg=72, c=(0, 0, 0), mod=None, soot=None, axis='z', closed=False):
        """pr (r,z). mod(theta grid, r, z)->(r,z) for flutes, milling and the like. soot(r,z)->0..1"""
        pr = np.asarray(pr, float)
        th = np.linspace(0, TAU, seg, endpoint=False)
        T, R = np.meshgrid(th, pr[:, 0], indexing='ij'); _, Z = np.meshgrid(th, pr[:, 1], indexing='ij')
        R = R.copy(); Z = Z.copy()
        if mod: R, Z = mod(T, R, Z)
        X, Y = R * np.cos(T), R * np.sin(T)
        if axis == 'x': Q = np.stack([Z, X, Y], -1)
        elif axis == 'y': Q = np.stack([X, -Z, Y], -1)
        else: Q = np.stack([X, Y, Z], -1)
        so = soot(R, Z) if soot else 0.0
        s.grid(Q + np.array(c), mat, cu=True, cv=closed, soot=so)

    def tube(s, path, r, mat, seg=10, closed=False, squash=1.0, cap=True, up=(0, 0, 1), twist=0.0, square=False, soot=0.0):
        """r may be a number or one value per path point. squash flattens along the binormal."""
        P = np.asarray(path, float); n = len(P)
        r = np.broadcast_to(np.asarray(r, float), (n,))
        if closed: Tn = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        else:
            Tn = np.gradient(P, axis=0)
        Tn /= np.linalg.norm(Tn, axis=1)[:, None] + 1e-12
        N = np.zeros_like(P); u = np.array(up, float)
        if abs(np.dot(u, Tn[0])) > .95: u = np.array([1., 0, 0])
        u = u - Tn[0] * np.dot(u, Tn[0]); u /= np.linalg.norm(u); N[0] = u
        for i in range(1, n):
            u = N[i - 1] - Tn[i] * np.dot(N[i - 1], Tn[i]); N[i] = u / np.linalg.norm(u)
        if closed:  # take out the leftover turn
            a = N[-1] - Tn[0] * np.dot(N[-1], Tn[0]); a /= np.linalg.norm(a)
            ang = math.atan2(np.dot(np.cross(a, N[0]), Tn[0]), np.dot(a, N[0]))
            for i in range(n):
                t = ang * i / n; B = np.cross(Tn[i], N[i]); N[i] = N[i] * math.cos(t) + B * math.sin(t)
        B = np.cross(Tn, N)
        if square:
            q = .26
            base = np.array([(1, -1 + q), (1, 1 - q), (1 - q, 1), (-1 + q, 1), (-1, 1 - q), (-1, -1 + q), (-1 + q, -1), (1 - q, -1)], float)
            seg = 8
        else:
            t = np.linspace(0, TAU, seg, endpoint=False); base = np.stack([np.cos(t), np.sin(t)], -1)
        Q = np.zeros((seg, n, 3))
        for i in range(n):
            t = twist * i / max(1, n - 1); c, sn = math.cos(t), math.sin(t)
            for j in range(seg):
                a, b = base[j]; b *= squash
                a, b = a * c - b * sn, a * sn + b * c
                Q[j, i] = P[i] + r[i] * (N[i] * a + B[i] * b)
        if cap and not closed:
            e0 = P[0] - Tn[0] * r[0] * .25; e1 = P[-1] + Tn[-1] * r[-1] * .25
            A = Q[:, :1] * .75 + P[0] * .25 - Tn[0] * r[0] * .18; Z = Q[:, -1:] * .75 + P[-1] * .25 + Tn[-1] * r[-1] * .18
            Q = np.concatenate([np.broadcast_to(e0, (seg, 1, 3)), A, Q, Z, np.broadcast_to(e1, (seg, 1, 3))], 1)
        s.grid(Q, mat, cu=True, cv=closed, soot=soot)

    def sheet(s, P, t, mat, soot=0.0):
        """Thin plate of thickness t from a grid of points (nu,nv,3), edges closed and softened."""
        P = np.asarray(P, float)
        du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1)
        N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-12
        a = P + N * t / 2; b = P - N * t / 2
        def ring(G, k):
            return np.vstack([G[k, k:G.shape[1] - k], G[k:G.shape[0] - k, -1 - k][1:], G[-1 - k, k:G.shape[1] - k][::-1][1:], G[k:G.shape[0] - k, k][::-1][1:-1]])
        s.grid(a, mat, soot=soot); s.grid(b, mat, soot=soot)
        s.grid(np.stack([ring(a, 0), ring(b, 0)], 1), mat, cu=True, soot=soot if np.ndim(soot) == 0 else 0.0)

    def box(s, c, size, mat, b=.0015, rot=0.0, soot=0.0):
        """Bevelled box (three chamfer steps) round centre c, turned about z."""
        x, y, z = [d / 2 for d in size]; b = min(b, x * .9, y * .9, z * .9)
        def loop(ix, iz):
            X, Y = x - ix, y - ix; q = max(b - ix * 0, 1e-5)
            L = []
            for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for k in range(4):
                    a = math.radians(a0 + 30 * k)
                    L.append((sx * (X - q) + q * math.cos(a), sy * (Y - q) + q * math.sin(a), iz))
            return L
        rows = [[(0, 0, -z)] * 16, loop(b, -z)]
        for k in range(1, 4):
            a = math.radians(30 * k); rows.append(loop(b * (1 - math.sin(a)), -z + b * (1 - math.cos(a))))
        for k in range(3, 0, -1):
            a = math.radians(30 * k); rows.append(loop(b * (1 - math.sin(a)), z - b * (1 - math.cos(a))))
        rows += [loop(b, z), [(0, 0, z)] * 16]
        Q = np.array(rows).transpose(1, 0, 2)
        cr, sr = math.cos(rot), math.sin(rot)
        Q = np.stack([Q[..., 0] * cr - Q[..., 1] * sr, Q[..., 0] * sr + Q[..., 1] * cr, Q[..., 2]], -1)
        s.grid(Q + np.array(c), mat, cu=True, soot=soot)

    def pierced(s, rz0, rz1, nu, nv, mat, hole=.62, t=.0006, seg=10, stagger=True, soot=0.0):
        """Band of sheet metal between two (r,z) rings, pierced with round holes, with real thickness."""
        r0, z0 = rz0; r1, z1 = rz1
        V = []; F = []
        sl = np.array([r1 - r0, z1 - z0]); L = np.linalg.norm(sl); nr = np.array([sl[1], -sl[0]]) / L
        def pt(u, v, o):
            r = r0 + (r1 - r0) * v + nr[0] * o; z = z0 + (z1 - z0) * v + nr[1] * o
            a = u * TAU; return (r * math.cos(a), r * math.sin(a), z)
        rm = (r0 + r1) / 2; cu = TAU * rm / nu; cv = L / nv; h = min(cu, cv) * hole / 2
        for j in range(nv):
            for i in range(nu):
                off = .5 if (stagger and j % 2) else 0
                b = len(V)
                for k in range(seg):
                    a = TAU * (k + .5) / seg; ca, sa = math.cos(a), math.sin(a); m = max(abs(ca), abs(sa))
                    for (du, dv, o) in ((ca / m * .5, sa / m * .5, 0), (ca * h * 1.12 / cu, sa * h * 1.12 / cv, 0), (ca * h / cu, sa * h / cv, -t * .3),
                                        (ca * h / cu, sa * h / cv, -t), (ca / m * .5, sa / m * .5, -t)):
                        V.append(pt((i + off + .5 + du) / nu, (j + .5 + dv) / nv, o))
                for k in range(seg):
                    k2 = (k + 1) % seg
                    for q in range(4):
                        F.append((b + k * 5 + q, b + k2 * 5 + q, b + k2 * 5 + q + 1, b + k * 5 + q + 1))
        s.add(V, F, mat, soot)

    # -------- finish
    def build(s, name, col, wob=0.0, wobscale=14.0, dents=(), attrs=True, seed=0, extra_bvh=None):
        V = np.vstack(s.v); so = np.concatenate(s.soot)
        if wob or dents:
            V = V.copy()
            for i in range(len(V)):
                p = Vector(V[i])
                if wob:
                    d = mnoise.noise_vector(p * wobscale + Vector((seed * 7.1, 3.3, seed)))
                    V[i] += np.array(d) * wob
                for (c, rad, dep) in dents:  # push along dep vector, gaussian
                    q = ((V[i] - np.array(c)) ** 2).sum() / (rad * rad)
                    if q < 6: V[i] += np.array(dep) * math.exp(-q * 1.4)
        me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.m)
        a = me.attributes.new('sootraw', 'FLOAT', 'POINT'); a.data.foreach_set('value', so)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.update()
        if attrs: paint(me, seed)
        o = bpy.data.objects.new(name, me); col.objects.link(o)
        return o


def paint(me, seed=0):
    """LMPa colour attribute: R openness (1 open, 0 deep recess), G rubbed convex edge, B dust on tops, A soot."""
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(n * 3); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    d = co[E[:, 1]] - co[E[:, 0]]; L = np.linalg.norm(d, axis=1) + 1e-9
    c = np.zeros(n); w = np.zeros(n)
    np.add.at(c, E[:, 0], -(no[E[:, 0]] * d).sum(1) / L); np.add.at(w, E[:, 0], 1)
    np.add.at(c, E[:, 1], (no[E[:, 1]] * d).sum(1) / L); np.add.at(w, E[:, 1], 1)
    c /= np.maximum(w, 1)
    bvh = BVHTree.FromPolygons([tuple(v) for v in co], [tuple(p.vertices) for p in me.polygons])
    rnd = random.Random(5 + seed); dirs = []
    while len(dirs) < 14:
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        if .1 < v.length < 1: dirs.append(v.normalized())
    ao = np.zeros(n)
    for i in range(n):
        N = Vector(no[i]); p = Vector(co[i]) + N * .0004; h = 0
        for q in dirs:
            r = (q + N * 1.02)
            r.normalize()
            hit = bvh.ray_cast(p, r, .03)
            if hit[0] is not None: h += 1 - hit[3] / .03
        ao[i] = 1 - h / len(dirs)
    for _ in range(2):
        a2 = ao.copy(); w = np.ones(n)
        np.add.at(a2, E[:, 0], ao[E[:, 1]]); np.add.at(a2, E[:, 1], ao[E[:, 0]]); np.add.at(w, E[:, 0], 1); np.add.at(w, E[:, 1], 1)
        ao = a2 / w
    so = np.empty(n); me.attributes['sootraw'].data.foreach_get('value', so)
    col = np.stack([ao, np.clip(c * 3.0, 0, 1), ss(.45, .95, no[:, 2]) * ss(.45, .9, ao), so], -1)
    a = me.attributes.new('LMPa', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', col.astype(np.float32).ravel())
    me.attributes.remove(me.attributes['sootraw'])


# ------------------------------------------------------------------ flame
def flame(asset, col, at, parent, mat, w=.019, d=.0085, h=.032, wick_w=.016, wick_d=.003, kind='flat', rot=0.0, lean=(0, 0), ballr=.007, seg=40, rows=44):
    """Closed tongue. Origin at the wick top. Attribute LMPf: R height 0..1, G -1..1 across."""
    tt = np.linspace(0, 1, rows + 1); tt = .5 - .5 * np.cos(math.pi * tt)   # dense at both ends
    th = np.linspace(0, TAU, seg, endpoint=False); ct, st = np.cos(th), np.sin(th)
    rnd = np.random.RandomState(abs(hash(asset)) % 9999 if False else sum(map(ord, asset)))

    def shape(H, W, D, bw, bd, peak=.34, tip=2.0, z0=-.0022, sway=(0, 0), wave=0.0, ph=0.0, torn=0.0, edge=0.0):
        P = np.zeros((seg, rows + 1, 3))
        for j, t in enumerate(tt):
            z = z0 + (H - z0) * t
            # half width: swells out of the wick to its fattest at `peak`, then closes to a round tip
            if t < peak: k = ss(0, 1, t / peak) ; hw = (bw + (W - bw) * k) ; hd = (bd + (D - bd) * k)
            else:
                q = (t - peak) / (1 - peak); k = max(0, 1 - q ** tip)
                hw, hd = W * k ** (.60 if kind == 'flat' else .82), D * k ** (.72 if kind == 'flat' else .82)
            if t < .06: s = math.sqrt(max(0, 1 - ((.06 - t) / .06) ** 2)); hw *= s; hd *= s
            if torn and t > .55:
                u = (t - .55) / .45
                hw *= 1 - torn * math.exp(-((u - .60) / .12) ** 2); hd *= 1 - torn * math.exp(-((u - .60) / .12) ** 2)
            sx = sway[0] * t ** 1.8 + wave * math.sin(t * 7 + ph) * t; sy = sway[1] * t ** 1.8 + wave * .5 * math.sin(t * 5 + ph * 2) * t
            n = 2.5 if kind == 'flat' else 2.0
            cx = np.sign(ct) * np.abs(ct) ** (2 / n); cy = np.sign(st) * np.abs(st) ** (2 / n)
            zz = z + (edge * H * t * ct * .5)    # a lopsided top, flames are never level
            P[:, j] = np.stack([hw / 2 * cx + sx, hd / 2 * cy + sy, np.broadcast_to(zz, ct.shape)], -1)
        return P

    keys = {}
    r = h / .032
    lx, ly = lean
    base = shape(h, w, d, wick_w, wick_d, sway=(lx + (.0009 if kind == 'flat' else 0), ly), wave=.00035, ph=.9, edge=.035, tip=2.05 if kind == 'flat' else 1.75, peak=.27 if kind == 'flat' else .30)
    keys['flicker_a'] = shape(h * 1.10, w * .92, d * .95, wick_w, wick_d, sway=(lx + .0042 * r, ly + .0015), wave=.0008, ph=.6, edge=-.045)
    keys['flicker_b'] = shape(h * .90, w * 1.05, d * 1.08, wick_w, wick_d, sway=(lx - .0036 * r, ly - .0020), wave=.0009, ph=2.4, edge=.06)
    keys['stretch'] = shape(h * 2.35, w * .56, d * .74, wick_w * .8, wick_d, peak=.16, tip=1.25, sway=(lx * .3 + .0012, ly * .3), wave=.0011, ph=1.1, torn=.74)
    keys['low'] = shape(h * .26, w * .62, d * .66, wick_w * .55, wick_d, peak=.45, sway=(0, 0), edge=.05)
    B = np.zeros_like(base)
    for j, t in enumerate(tt):
        a = math.pi * t; B[:, j] = np.stack([ballr * math.sin(a) * ct, ballr * math.sin(a) * st, np.broadcast_to(ballr * .62 - ballr * math.cos(a), ct.shape)], -1)
    keys['ball'] = B
    # poles are single vertices
    def flat(P): return np.vstack([P[:, 0].mean(0)[None], P[:, 1:-1].transpose(1, 0, 2).reshape(-1, 3), P[:, -1].mean(0)[None]])
    F = []
    nr = rows - 1
    for i in range(seg):
        i2 = (i + 1) % seg
        F.append((0, 1 + i2, 1 + i)); F.append((1 + (nr - 1) * seg + i, 1 + (nr - 1) * seg + i2, 1 + nr * seg))
        for j in range(nr - 1): F.append((1 + j * seg + i, 1 + j * seg + i2, 1 + (j + 1) * seg + i2, 1 + (j + 1) * seg + i))
    me = bpy.data.meshes.new(asset + '__flame'); V = flat(base); me.from_pydata(V.tolist(), [], F)
    H = np.concatenate([[0], np.repeat(tt[1:-1], seg), [1]]); G = np.concatenate([[0], np.tile(ct, nr), [0]])
    c = np.stack([H, G, 0 * H, 0 * H + 1], -1).astype(np.float32)
    a = me.attributes.new('LMPf', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(F)); me.materials.append(mat); me.update()
    o = bpy.data.objects.new(asset + '__flame', me); col.objects.link(o)
    o.shape_key_add(name='Basis', from_mix=False)
    for k in ('flicker_a', 'flicker_b', 'stretch', 'ball', 'low'):
        kb = o.shape_key_add(name=k, from_mix=False); kb.data.foreach_set('co', flat(keys[k]).ravel()); kb.value = 0; kb.slider_min = 0; kb.slider_max = 1
    o.location = at; o.rotation_euler = (0, 0, rot); o.parent = parent
    for k in ('weightless', 'power'):
        o[k] = 0.0 if k == 'weightless' else 1.0
        o.id_properties_ui(k).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0)
    o.visible_diffuse = False; o.visible_shadow = False
    return o


LIGHT_COL = (1.0, 0.54, 0.205)   # 2000 K seen by a camera balanced for about 3200 K


def light(asset, col, fl, energy, dz=.013, radius=.012, smooth=.008, near=(.042, .064), floor=.004):
    """Point light at the flame. Closer than `near` it fades out: otherwise the bare light shows as a white disc in the
    chimney and burns out the burner and globe. Beyond that it is an ordinary lamp."""
    L = bpy.data.lights.new(asset + '__light', 'POINT'); L.energy = energy; L.color = LIGHT_COL; L.shadow_soft_size = radius
    L.use_nodes = True; nt = L.node_tree; N = nt.nodes
    em = [n for n in N if n.type == 'EMISSION'][0]
    lf = N.new('ShaderNodeLightFalloff'); lf.inputs['Strength'].default_value = 1.0; lf.inputs['Smooth'].default_value = smooth
    s = lf.outputs['Quadratic']
    if near:
        lp = N.new('ShaderNodeLightPath'); mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        nt.links.new(lp.outputs['Ray Length'], mr.inputs['Value'])
        for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), near + (floor, 1.0)): mr.inputs[k].default_value = v
        m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; nt.links.new(s, m2.inputs[0]); nt.links.new(mr.outputs['Result'], m2.inputs[1]); s = m2.outputs[0]
    nt.links.new(s, em.inputs['Strength'])
    o = bpy.data.objects.new(asset + '__light', L); col.objects.link(o); o.parent = fl; o.location = (0, 0, dz)
    o.visible_camera = False
    return o
