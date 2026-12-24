"""geo.py : meshes of the world (numpy + openvdb inside Blender). Every function returns a Blender object."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise as mn
S = '/root/work/anime/tmp/env/sdf'


def obj(name, v, f, mat=None, smooth=False, col=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32)
    if isinstance(f, np.ndarray):
        k = f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
        me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32))
        me.update(calc_edges=True); me.validate()
    else:
        me.from_pydata(v.tolist(), [], f); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o)
    return o


def sdf(name, adapt=0.0):
    import openvdb
    z = np.load(f'{S}/{name}.npz'); d = np.nan_to_num(z['d'].astype(np.float32), nan=1.0); h = float(z['h'])
    e = 1; d[:e] = d[-e:] = .1; d[:, :e] = .1; d[:, -e:] = .1; d[:, :, :e] = .1; d[:, :, -e:] = .1
    g = openvdb.FloatGrid(background=.1); g.copyFromArray(np.clip(d, -.1, .1))
    p, q = g.convertToQuads(isovalue=0.0)
    return p * h + z['lo'], q.astype(np.int32).copy()


def decimate(o, ratio):
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    return o


def spline(P, n):
    """Catmull-Rom through P, n even samples"""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for t in np.linspace(0, 1, 60, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1]); out = np.array(out); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, out[:, k]) for k in range(out.shape[1])], 1)


def sweep(P, wid, thk, side, nside=14, twist=None, bump=None, jag=0, seed=0, shape=2.4):
    """tube with a flat oval section along P. side: preferred wide direction. jag: broken end, metres"""
    P = np.asarray(P, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    rs = np.random.RandomState(seed); V = []; a = np.arange(nside) / nside * 2 * math.pi
    ja = jag * (rs.rand(nside) ** 1.5)
    for i in range(n):
        s = np.asarray(side, float); s = s - T[i] * (s @ T[i]); s /= np.linalg.norm(s); u = np.cross(T[i], s)
        tw = twist[i] if twist is not None else 0
        c, d = np.cos(a), np.sin(a)
        ex = 2 / shape; x = np.sign(c) * np.abs(c) ** ex * wid[i]; y = np.sign(d) * np.abs(d) ** ex * thk[i]
        x, y = x * math.cos(tw) - y * math.sin(tw), x * math.sin(tw) + y * math.cos(tw)
        k = 1.0 if bump is None else bump(i / (n - 1), a)
        r = P[i] + np.outer(x * k, s) + np.outer(y * k, u)
        if jag and i == n - 1: r = r + np.outer(ja, T[i])
        if jag and i == n - 2: r = r + np.outer(ja * .5, T[i])
        V.append(r)
    V = np.vstack(V); F = []
    for i in range(n - 1):
        for j in range(nside): F.append((i * nside + j, i * nside + (j + 1) % nside, (i + 1) * nside + (j + 1) % nside, (i + 1) * nside + j))
    c0, c1 = len(V), len(V) + 1
    V = np.vstack([V, P[0], P[-1] - T[-1] * jag * .3]); F = [tuple(f) for f in F]
    for j in range(nside): F += [(c0, (j + 1) % nside, j), (c1, (n - 1) * nside + j, (n - 1) * nside + (j + 1) % nside)]
    return V, F


def join(parts):
    V, F, n = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v, float)); F += [tuple(int(i) + n for i in q) for q in f]; n += len(v)
    return np.vstack(V), F


# ------------------------------------------------------------------ skeleton
SPINE = [(-172, 236, -6), (-158, 222, 12), (-136, 201, 34), (-111, 177, 49), (-88, 158, 54), (-68, 145, 50), (-53, 136.5, 39), (-43, 131, 26.5), (-35.5, 127, 15), (-28.5, 123.5, 8.2)]
HEAD = Matrix.Translation((-18.6, 119.5, .15)) @ Matrix.Rotation(math.radians(-13), 4, 'Z') @ Matrix.Rotation(math.radians(3), 4, 'Y') @ Matrix.Rotation(math.radians(4), 4, 'X') @ Matrix.Scale(1.12, 4)


def bump(seed, amp, f=5):
    def b(t, a): return np.array([1 + amp * mn.noise(Vector((math.cos(x) * 1.2 + seed, math.sin(x) * 1.2, t * f))) + amp * .5 * mn.noise(Vector((math.cos(x) * 3, math.sin(x) * 3 + seed, t * f * 4))) for x in a])
    return b


def skeleton(bone, horn, moss, col):
    rs = np.random.RandomState(5); obs = []
    C = spline(SPINE, 700); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    tot = L[-1]
    def size(u):                       # length of a back bone along the body, tail 0 .. head 1
        return np.interp(u, [0, .15, .35, .55, .72, .88, 1], [2.6, 3.6, 5.0, 5.2, 4.2, 3.2, 2.7])
    shapes = [sdf(f'vert_{k}') for k in range(3)]
    s = 1.0; parts = []; stations = []
    small = []
    for k, (v, f) in enumerate(shapes):
        o = decimate(obj(f'_v{k}', v, f), .30); vv = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', vv)
        small.append((vv.reshape(-1, 3), [tuple(p.vertices) for p in o.data.polygons])); bpy.data.objects.remove(o)
    i = 0
    while s < tot - 1:
        u = s / tot; z = size(u); k = 0 if .16 < u < .70 else (1 if u >= .70 else 2)
        c = np.array([np.interp(s, L, C[:, a]) for a in range(3)]); t = Vector([np.interp(s, L, T[:, a]) for a in range(3)]).normalized()
        up = Vector((0, 0, 1)); lat = up.cross(t).normalized(); u2 = t.cross(lat)
        M = Matrix((t, lat, u2)).transposed(); M = M @ Matrix.Rotation(rs.normal(0, .05), 3, 'X') @ Matrix.Rotation(rs.normal(0, .035), 3, 'Y')
        v, f = small[k]; hv = np.interp(u, [0, .2, .4, .6, .8, 1], [.7, 1, 1.15, 1.1, .9, .8]) * rs.uniform(.9, 1.1)
        w = v * np.array([z * .90, z * .92, z * .92]); w[:, 2] = np.where(w[:, 2] > 0, w[:, 2] * hv, w[:, 2])
        parts.append((w @ np.array(M).T + c, f)); stations.append((u, c, t, lat, z)); s += z * 1.02; i += 1
    V, F = join(parts); obs.append(obj('sk_spine', V, F, bone, True, col))
    # ribs
    st = [q for q in stations if .22 < q[0] < .665]; parts = []; hang = []
    for i, (u, c, t, lat, z) in enumerate(st):
        t = np.array(t); lat = np.array(lat); q = i / (len(st) - 1); wd = 21.5 * math.sin(math.pi * (.20 + .62 * q)) ** .8
        for sd in (1, -1):
            zs = c[2] - 1.0; b = -t * np.array([1, 1, .15])
            K = [(1.0, 0, 0), (5.2, 1.1, 1.2), (11.5, -1.8, 3.0), (17.0, -9.5, 5.2), (20.3, -.42 * zs, 6.6), (20.0, -.70 * zs, 6.2), (17.6, -1.0 * zs - 2.5, 4.4)]
            k = wd / 20.3; jt = rs.normal(0, .75, 3)
            pts = [c + lat * sd * (x * k) + np.array([0, 0, 1]) * (-1.0 + h) + b * (e + jt[0] * (j / 3)) for j, (x, h, e) in enumerate(K)]
            P = spline(pts, 72); n = len(P); g = np.linspace(0, 1, n)
            cut = {(3, -1): .55, (8, -1): .70, (11, 1): .46, (6, 1): .82, (13, -1): .60, (15, 1): .5}.get((i, sd))
            jag = 0
            if cut: m = int(n * cut); P = P[:m]; g = g[:m]; jag = 2.6
            w = .98 + .30 * np.exp(-(g / .06) ** 2) - .22 * np.sin(g * math.pi) + .55 * np.clip((g - .72) / .28, 0, 1) ** 1.6; th = .56 + .22 * np.exp(-(g / .06) ** 2) - .10 * np.sin(g * math.pi)
            sz = np.interp(q, [0, .2, .8, 1], [.80, 1.1, 1.1, .82]) * rs.uniform(.78, 1.28); bm = bump(i * 3.1 + sd, .20, 7)
            def groove(tt, a, bm=bm): return bm(tt, a) * (1 - .22 * np.exp(-((np.cos(a - 1.57 * sd)) - 1) ** 2 / .05))
            parts.append(sweep(P, w * sz, th * sz, t, 14, twist=g * .9 * sd, bump=groove, jag=jag, seed=i * 2 + (sd > 0)))
            hang += [(P[j], t) for j in range(6, len(P) - 14, 3)]
    # two that fell into the lake
    for a, b_, h in (((-80, 128, -1), (-61, 119, 13), 5), ((-52, 118, -1.5), (-40, 113, 6.5), 3)):
        a, b_ = np.array(a, float), np.array(b_, float); m = (a + b_) / 2 + np.array([0, 0, h]); P = spline([a, m, b_], 40)
        parts.append(sweep(P, np.linspace(1.3, .8, 40), np.linspace(.7, .5, 40), (0, 1, .3), 14, bump=bump(9 + h, .2), jag=1.6, seed=31))
    V, F = join(parts); obs.append(obj('sk_ribs', V, F, bone, True, col))
    # skull
    v, f = sdf('skull'); o = obj('sk_skull', v, f, bone, True, col); decimate(o, .45); o.data.transform(HEAD); obs.append(o)
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    # horns with rings
    def hornm(K, r0, r1, n=120, rings=22, jag=0, cut=None):
        P = spline(K, n); g = np.linspace(0, 1, n)
        if cut: P = P[:int(n * cut)]; g = g[:int(n * cut)]
        saw = 1 + .10 * (1 - (g * rings) % 1) * (g < .86); r = (r0 * (1 - g) ** .8 + r1) * saw
        return sweep(P, r, r * .82, (1, .2, 0), 16, bump=bump(3, .08, 6), jag=jag, seed=3, shape=2.1)
    H = [hornm([(-4.2, -1.9, 4.9), (-6.4, -3.1, 7.2), (-7.4, -4.2, 11.2), (-6.0, -4.9, 16.0), (-2.6, -4.7, 20.2)], .98, .05),
         hornm([(-4.2, 1.9, 4.9), (-6.4, 3.1, 7.2), (-7.4, 4.2, 11.2), (-6.0, 4.9, 16.0), (-2.6, 4.7, 20.2)], .98, .05, jag=1.1, cut=.34),
         hornm([(8.3, 0, 3.0), (8.5, 0, 4.0), (8.0, 0, 5.4)], .42, .03, 40, 7)]
    for sd in (1, -1):
        H += [hornm([(-5.8, 2.5 * sd, 4.3), (-8.4, 3.6 * sd, 5.4), (-11.4, 4.3 * sd, 7.4)], .60, .04, 60, 10), hornm([(-6.0, 2.9 * sd, 2.7), (-8.6, 4.1 * sd, 2.9), (-10.8, 4.9 * sd, 4.0)], .46, .04, 50, 8)]
    V, F = join(H); o = obj('sk_horns', V, F, horn, True, col); o.data.transform(HEAD); obs.append(o)
    # growth that hangs down in tatters
    parts = []
    spots = [hang[i] for i in rs.permutation(len(hang))[:95]] + [(q[1] - np.array([0, 0, q[4] * .35]), np.array(q[2])) for q in stations if q[1][2] > 9 for _ in range(2)]
    for p, t in spots:
        n = rs.randint(3, 9); w = rs.uniform(.5, 1.6)
        for k in range(n):
            a = p + t * rs.uniform(-w, w) + rs.normal(0, .25, 3); ln = min(rs.uniform(.5, 3.6) * (1 if k else 1.5), max(1, a[2] - 1)); b = rs.uniform(.22, .60)
            sw = rs.normal(0, .35, 3); s3 = t * b
            m = a - np.array([0, 0, ln * .5]) + sw * .5; e = a - np.array([0, 0, ln]) + sw
            parts.append((np.array([a - s3, a + s3, m + s3 * .8, m - s3 * .7, e]), [(0, 1, 2, 3), (3, 2, 4)]))
        parts.append((np.array([p + t * w * x + np.array([0, 0, h]) + rs.normal(0, .1, 3) for x, h in ((-1.2, .3), (-.5, .75), (.4, .7), (1.2, .25), (.6, -.7), (-.5, -.6))]), [(0, 1, 2, 3, 4, 5)]))
    V, F = join(parts); obs.append(obj('sk_moss', V, F, moss, False, col))
    return obs


# ------------------------------------------------------------------ basalt islands
def prism(r, h0, h1, rs, ang, segs=None):
    """standing six-sided column with joints, bevelled broken top"""
    n = segs or max(1, int((h1 - h0) / rs.uniform(2.2, 4.2))); zs = np.linspace(h0, h1, n + 1); zs[1:-1] += rs.uniform(-.5, .5, n - 1)
    a = np.arange(6) * math.pi / 3 + ang; ir = 1 + rs.uniform(-.10, .10, 6); V = []; F = []; m = 0
    for i in range(n):
        k = r * (1 + rs.uniform(-.045, .035)); o = rs.normal(0, .022 * r, 2)
        ring = np.stack([np.cos(a) * k * ir + o[0], np.sin(a) * k * ir + o[1]], 1); z0, z1 = zs[i], zs[i + 1]; g = min(.10, r * .07)
        last = i == n - 1; tl = rs.normal(0, .10, 2) if last else (0, 0)
        for z, sc in ((z0, .955), (z0 + g, 1), ((z0 + z1) / 2, 1), (z1 - g * (1.6 if last else 1), 1), (z1, .90 if last else .955)):
            V.append(np.column_stack([ring * sc, np.full(6, z) + (ring @ np.array(tl) if last and z > z0 + g * 2 else 0)]))
        for q in range(4):
            for j in range(6): F.append((m + q * 6 + j, m + q * 6 + (j + 1) % 6, m + q * 6 + 6 + (j + 1) % 6, m + q * 6 + 6 + j))
        if last: F.append(tuple(m + 24 + j for j in range(6)))
        m += 30
    return np.vstack(V), F


def blades(p, n, L, rs, down=.5, wid=.09, spread=1.0):
    out = []
    for _ in range(n):
        a = rs.uniform(0, 6.283); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]) * wid * L; q = p + d * spread * rs.uniform(.2, 1); l = L * rs.uniform(.6, 1.3)
        wind = np.array([.45, -.1, 0]) * l * .5
        m = q + (d * .35 + np.array([0, 0, .55])) * l * .6 + wind * .3; e = q + (d * .75 + np.array([0, 0, .55 - down])) * l + wind
        out.append((np.array([q - s, q + s, m + s * .7, m - s * .7, e]), [(0, 1, 2, 3), (3, 2, 4)]))
    return out


def blob(c, r, rs, n=10, m=14, spike=.25):
    """leaf cushion: flattened ball with a ragged edge"""
    V = []; F = []; sd = rs.uniform(0, 99)
    for i in range(n + 1):
        th = math.pi * i / n
        for j in range(m):
            ph = 2 * math.pi * j / m; d = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
            k = 1 + spike * mn.noise(d * 2.2 + Vector((sd, 0, 0))) * 1.6 + spike * ((i + j) % 2) * .55 * math.sin(th)
            V.append((c[0] + d.x * r[0] * k, c[1] + d.y * r[1] * k, c[2] + (d.z * r[2] * k if d.z > 0 else d.z * r[2] * .45 * k)))
    for i in range(n):
        for j in range(m): F.append((i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m))
    return np.array(V), F


def pine(p, H, rs, wind=(1, -.15)):
    """bent by the wind: trunk leans, all cushions stream to one side"""
    w = np.array([*wind, 0]); w /= np.linalg.norm(w); P = spline([p - np.array([0, 0, .4]), p + np.array([0, 0, H * .35]) - w * H * .06, p + np.array([0, 0, H * .68]) + w * H * .10, p + np.array([0, 0, H]) + w * H * .38], 18)
    g = np.linspace(0, 1, 18); tr = [sweep(P, H * .040 * (1 - .75 * g), H * .040 * (1 - .75 * g), (1, .2, 0), 7, shape=2)]; le = []
    for k in range(rs.randint(5, 8)):
        t = .42 + .58 * (k + rs.uniform(-.3, .3)) / 7; t = min(max(t, .3), 1); b = np.array([np.interp(t, g, P[:, a]) for a in range(3)]); L = H * (.46 * (1.1 - t) + .13) * rs.uniform(.8, 1.2); sd = rs.uniform(-.8, .8)
        e = b + w * L * rs.uniform(.6, 1.1) + np.array([-w[1], w[0], 0]) * L * sd + np.array([0, 0, H * .05])
        tr.append(sweep(spline([b, (b + e) / 2 + np.array([0, 0, -H * .02]), e], 6), np.linspace(H * .016, H * .006, 6), np.linspace(H * .016, H * .006, 6), (0, 0, 1), 5, shape=2))
        for q in range(3): le.append(blob(b * (1 - (.45 + .3 * q)) + e * (.45 + .3 * q) + rs.normal(0, H * .02, 3) + np.array([0, 0, H * .03]), np.array([L * .52, L * .42, H * .055]) * rs.uniform(.8, 1.15), rs, 7, 13, .30))
    return tr, le


def island(name, c, R, H, seed, mats, col, r=1.35, peaks=None, pines=4, trees=6.0, detail=1):
    """bundle of basalt columns. peaks: list of (x, y, height share, radius share)"""
    rs = np.random.RandomState(seed); c = np.array([c[0], c[1], 0.0])
    peaks = peaks or [(0, 0, 1, .75), (.42, .1, .62, .5), (-.45, -.1, .48, .5), (.1, -.5, .35, .5), (-.15, .5, .55, .5)]
    # groups of columns that broke together
    G = rs.uniform(-1, 1, (int(10 + R * .8), 2)) * R; gh = rs.uniform(-.16, .10, len(G)); gt = [(rs.uniform(0, 6.28), rs.uniform(.05, .20) if rs.rand() < .20 else 0) for _ in G]
    ang = rs.uniform(0, 1); dx = r * math.sqrt(3) * 1.005; dy = r * 1.5 * 1.005; rock = []; grass = []; trunk = []; leaf = []; tops = []
    n = int(R / dy) + 2
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            x = (i + .5 * (j % 2)) * dx; y = j * dy; d = math.hypot(x, y) / R
            if d > 1.02 + .12 * mn.noise(Vector((x * .15, y * .15, seed))): continue
            h = 0
            for px, py, ph, pr in peaks:
                q = math.hypot(x / R - px, y / R - py) / pr
                if q < 1: h = max(h, ph * (1 - q ** 1.7))
            k = int(np.argmin((G[:, 0] - x) ** 2 + (G[:, 1] - y) ** 2)); step = .085
            hh = h * (1 + gh[k]); hh = (math.floor(hh / step) + (.25 if rs.rand() < .3 else 0)) * step + rs.uniform(-.012, .03)
            foot = d > .74 or hh < .05
            hh = max(hh * H, rs.uniform(.12, 1.0) ** 1.4 * (3.4 if d < .9 else 1.7)) if foot else hh * H
            if d > .84 and rs.rand() < .20 + (d - .84) * 2.2: continue
            v, f = prism(r * rs.uniform(.95, .995), -1.2, hh, rs, ang * 0 + math.pi / 6, None if hh > 3 else 1)
            ta, tl = gt[k]
            if tl and hh > 4:
                M = np.array(Matrix.Rotation(tl, 3, Vector((math.cos(ta), math.sin(ta), 0)))); g = np.array([G[k][0] - x, G[k][1] - y, 0]); v = (v - g) @ M.T + g
            v = v + np.array([x, y, 0]); rock.append((v, f)); t = v[-6:].mean(0); tops.append((t, hh, d, foot))
            pg = .75 if foot and hh > .7 else (.34 if hh < H * .75 else .16)
            if mn.noise(Vector((x * .22, y * .22, seed + 7))) + rs.uniform(-.25, .25) > .20 - pg * .45:
                grass.append(blob(t + np.array([0, 0, .02]), (r * 1.0, r * 1.0, r * rs.uniform(.35, .8)), rs, 8, 17, .34)); grass += blades(t + np.array([0, 0, r * .12]), int(20 * detail), r * 1.05, rs, .95, .17, r * .85)
    # fallen columns at the foot
    for _ in range(int(R * 1.1)):
        a = rs.uniform(0, 6.283); q = R * rs.uniform(.80, 1.18); L = rs.uniform(2, 6.5) * r * .75; v, f = prism(r * rs.uniform(.75, .95), 0, L, rs, .5)
        M = np.array(Matrix.Rotation(rs.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rs.uniform(1.38, 1.62), 3, 'X') @ Matrix.Rotation(rs.uniform(0, 1), 3, 'Z'))
        rock.append((v @ M.T + np.array([math.cos(a) * q, math.sin(a) * q, rs.uniform(-.1, .6) * r]), f))
    cand = [t for t in tops if 1.2 < t[1] < H * .8]; rs.shuffle(cand)
    for t in cand[:pines]:
        tr, le = pine(t[0], trees * rs.uniform(.6, 1.15), rs); trunk += tr; leaf += le
    out = []
    for nm, p, m, sm in (('rock', rock, mats[0], False), ('grass', grass, mats[1], True), ('trunk', trunk, mats[2], True), ('leaf', leaf, mats[1], True)):
        if p: V, F = join(p); out.append(obj(f'{name}_{nm}', V + c, F, m, sm, col))
    return out


ISL = [  # name, azimuth from the sun (right +), distance, radius, height, column radius, pines
    ('is_cath', 35, 152, 27, 71, 1.75, 9), ('is_02', 21, 285, 21, 33, 1.7, 5), ('is_03', 11.5, 430, 26, 46, 2.4, 4), ('is_04', 62, 98, 12, 19, 1.2, 6), ('is_05', 90, 150, 21, 46, 1.6, 6),
    ('is_06', 117, 82, 10, 14, 1.1, 5), ('is_07', 143, 185, 24, 55, 1.8, 6), ('is_08', 171, 118, 14, 25, 1.3, 6), ('is_09', -162, 165, 21, 43, 1.7, 6), ('is_10', -134, 92, 11, 16, 1.15, 5),
    ('is_11', -106, 172, 23, 50, 1.7, 6), ('is_12', -73, 112, 13, 23, 1.25, 6), ('is_13', -13.5, 390, 20, 30, 2.2, 3), ('is_14', 5.5, 640, 24, 34, 3.0, 0)]


def islands(mats, col, part=0, parts=1):
    out = []
    for i, (n, az, d, R, H, r, p) in enumerate(ISL):
        if i % parts != part: continue
        a = math.radians(az); pk = None
        if n == 'is_cath': pk = [(-.08, .05, 1, .42), (.22, -.06, .78, .36), (-.34, .12, .66, .34), (.44, .10, .50, .34), (-.50, -.16, .40, .34), (.02, -.38, .36, .40), (.12, .46, .60, .4), (.62, -.2, .26, .3)]
        elif i % 3 == 1: pk = [(-.25, 0, 1, .55), (.35, .1, .7, .5), (.05, -.4, .42, .5), (-.6, .1, .4, .35)]
        elif i % 3 == 2: pk = [(.15, 0, 1, .5), (-.3, .15, .85, .42), (.5, -.1, .45, .4), (-.1, -.45, .3, .45), (-.65, -.1, .28, .3)]
        out += island(n, (math.sin(a) * d, math.cos(a) * d), R, H, 100 + i, mats, col, r, pk, p, 6.5 if n != 'is_cath' else 8.0, 1 if d < 200 else .4)
    rs = np.random.RandomState(77)
    for i in range(20):
        az = -180 + 18 * i + rs.uniform(-5, 5); d = rs.uniform(620, 1050); a = math.radians(az)
        a0 = rs.uniform(16, 38), rs.uniform(14, 48)
        if abs(az) < 4 or i % parts != part: continue
        out += island(f'is_far{i:02d}', (math.sin(a) * d, math.cos(a) * d), a0[0], a0[1], 300 + i, mats, col, 4.2, None if i % 2 else [(-.2, 0, 1, .4), (.3, .1, .75, .38), (0, 0, .4, .9)], 0, 6, 0)
    return out


# ------------------------------------------------------------------ moon
def moon(mat, col):
    """unit moon in pieces, seen from -Y; parent empty places it"""
    e = bpy.data.objects.new('MOON', None); col.objects.link(e); out = []
    mv = [None, (.24, -.05, -.10, -7), (.38, .05, .08, 3), (.33, .0, .28, -4), (.17, .04, .38, 5), (-.02, -.03, .27, -8)]
    for i in range(6):
        v, f = sdf(f'moon_{i}'); o = obj(f'moon_{i}', v, f, mat, True, col); decimate(o, .8 if i == 0 else .45); o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); o.parent = e
        if i:
            c = v.mean(0); x, y, z, r = mv[i]; o.data.transform(Matrix.Translation(-Vector(c))); o.location = Vector(c) + Vector((x, y, z)); o.rotation_euler = (0, math.radians(r), 0)
        out.append(o)
    rs = np.random.RandomState(8); rub = [sdf(f'rub_{i}') for i in range(6)]
    for i in range(64):
        th = math.radians(rs.uniform(-22, 118)); q = rs.uniform(.42, 1.52); s = .010 + .045 * rs.rand() ** 3; v, f = rub[i % 6]; o = obj(f'moon_r{i:02d}', v, f, mat, False, col)
        o.location = (.12 + math.cos(th) * q, rs.uniform(-.5, .1), .06 + math.sin(th) * q); o.scale = (s, s, s * rs.uniform(1, 1.9)); o.rotation_euler = rs.uniform(0, 6, 3); o.parent = e; out.append(o)
    return e, out
