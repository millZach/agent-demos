"""robe.py - robe, sleeves, mantle, hood, under-robe, sash, rope belt, wraps, sandals, collision body"""
from kit import *
from canvas import *
BELT = 1.335
HEM = .17


class Body:
    """measures of the naked body, and skin weights for anything that lies on it"""
    def __init__(self, ob, rig):
        self.ob, self.rig = ob, rig
        self.v = co(ob)
        self.f = [tuple(p.vertices) for p in ob.data.polygons]
        self.names = [g.name for g in ob.vertex_groups]
        W = np.zeros((len(self.v), len(self.names)))
        for i, x in enumerate(ob.data.vertices):
            for g in x.groups:
                W[i, g.group] = g.weight
        self.W = W
        arm = [k for k, n in enumerate(self.names) if any(q in n for q in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))]
        self.arm = W[:, arm].sum(1)
        self.tree = bvh(self.v, self.f)
        from mathutils.kdtree import KDTree
        self.kd = {}
        self.KD = KDTree
        self.bone = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
        z = np.linspace(1.0, 2.0, 41)
        q = []
        for h in z:
            m = (np.abs(self.v[:, 2] - h) < .02) & (self.arm < .35)
            p = self.v[m]
            q.append((p[:, 0].max(), p[:, 1].min(), p[:, 1].max()))
        self.pz, self.pq = z, np.array(q)

    def torso(self, z):
        return [np.interp(z, self.pz, self.pq[:, k]) for k in range(3)]

    def near(self, only, key):
        if key not in self.kd:
            ix = np.nonzero(only)[0]
            k = self.KD(len(ix))
            for i in ix:
                k.insert(self.v[i], int(i))
            k.balance()
            self.kd[key] = k
        return self.kd[key]

    def skin(self, ob, pts=None, only=None, key='all', drop=(), k=6):
        """copy weights from the k nearest body points; drop: bones that may not pull here"""
        pts = co(ob) if pts is None else pts
        t = self.near(np.ones(len(self.v), bool) if only is None else only, key)
        keep = np.array([not any(d in n for d in drop) for n in self.names])
        R = np.zeros((len(pts), len(self.names)))
        for i, p in enumerate(pts):
            for c, j, d in t.find_n(Vector(p), k):
                R[i] += self.W[j] * keep / (d + .01)
        R /= R.sum(1)[:, None] + 1e-9
        return R

    def put(self, ob, R):
        for k, n in enumerate(self.names):
            if R[:, k].max() > 1e-3:
                group(ob, n, R[:, k])
        self.bind(ob)

    def bind(self, ob):
        m = ob.modifiers.new('rig', 'ARMATURE')
        m.object = self.rig
        ob.parent = self.rig


def grid_faces(nr, nc, closed=False):
    f = []
    for j in range(nr - 1):
        for i in range(nc if closed else nc - 1):
            k = (i + 1) % nc
            f.append((j * nc + i, j * nc + k, (j + 1) * nc + k, (j + 1) * nc + i))
    return f


def ell(phi, rx, fy, by, p=2.25):
    """point on a rounded box: phi 0 = front (-Y), + towards his left (+X)"""
    s, c = np.sin(phi), np.cos(phi)
    r = (np.abs(s) ** p + np.abs(c) ** p) ** (-1 / p)
    x = rx * s * r
    y = np.where(c > 0, fy, by) * c * r * -1
    return x, y


FOLDS = None


def folds(phi, t, seed, n, w=.16, amp=1.):
    """few long heavy folds: phi round the body, t 0 (belt) .. 1 (hem). Rounded crests, sharp valleys."""
    r = np.random.default_rng(seed)
    out = np.zeros(np.broadcast(phi, t).shape)
    lines = []
    ph0 = np.linspace(-np.pi, np.pi, n, endpoint=False) + r.uniform(-.35, .35, n) * 2 * np.pi / n
    for i, p in enumerate(ph0):
        s = r.uniform(0, .12)
        ww = w * r.uniform(.75, 1.35)
        lean = r.uniform(-.10, .10)
        a = r.uniform(.55, 1.15)
        d = (phi - p - lean * t + np.pi) % (2 * np.pi) - np.pi
        k = smooth(s - .02, .95, t) ** .62
        q = np.abs(d) / (ww * (.55 + .45 * t))
        out += a * k * np.maximum(0, 1 - q) ** 1.35 * (1 + .55 * np.minimum(q, 1))
        lines.append((p, lean, s, ww))
    return out * amp, lines


def robe(B, col, mats):
    """one sheet from his right front edge round the back to his left front edge"""
    nz_up, nz_dn = 26, 48
    zs = np.r_[np.linspace(1.945, BELT, nz_up, endpoint=False), np.linspace(BELT, HEM, nz_dn)]
    NC, dt = 118, .026
    rows, uvs = [], []
    ln = None
    for z in zs:
        t = np.clip((BELT - z) / (BELT - HEM), 0, 1)
        if z > BELT:
            w, fy, by = B.torso(z)
            w = min(w, np.interp(z, [1.34, 1.5, 1.70, 1.80, 1.86, 1.945], [.30, .33, .335, .285, .205, .125]))
            k_ = .03 * smooth(1.8, 1.6, z)
            rx, f, b = w + .035 + k_, -fy + .040 + k_ * .5, by + .040 + k_ * .5
            if z > 1.8:
                q = (z - 1.8) / .145
                f, b = f * (1 - q) + .125 * q, b * (1 - q) + .105 * q
        else:
            w, fy, by = B.torso(BELT)
            e = t ** .82
            rx = (w + .065) * (1 - e) + .52 * e
            f = (-fy + .055) * (1 - e) + .40 * e
            b = (by + .055) * (1 - e) + .48 * e
        oa = math.radians(np.interp(z, [HEM, .5, .9, 1.2, BELT, 1.5, 1.7, 1.83, 1.945], [24, 18, 9.5, 1.5, -5, 7, 24, 42, 66]))
        ob = math.radians(np.interp(z, [HEM, .5, .9, 1.2, BELT, 1.5, 1.7, 1.83, 1.945], [19, 14, 7, .5, -5, 7, 24, 42, 66]))
        ph = np.linspace(ob, 2 * np.pi - oa, 900)
        fo, ln = folds(ph, np.full(900, t), 11, 14, w=.21)
        # upper part: a few pulls towards the belt
        up = np.zeros(900)
        if z > BELT:
            tt = np.clip((z - BELT) / .36, 0, 1)
            for p0, a in ((.5, .012), (.9, .016), (1.5, .012), (2.3, .014), (3.1, .010), (3.9, .015), (4.8, .012), (5.4, .017), (5.8, .012)):
                d = np.abs(ph - p0 - .25 * tt * np.sign(p0 - np.pi)) / .20
                up += a * np.maximum(0, 1 - d) ** 1.2 * smooth(1, .15, tt) * smooth(0, .12, tt + .04)
        g = .074 * fo + up * 1.5
        x, y = ell(ph, 1, 1, 1)
        x, y = ell(ph, rx, f, b)
        nx, ny = np.sin(ph), -np.cos(ph)
        # the side lying on top at the belt: his left over his right
        lay = .012 * smooth(.6, 0, ph) + .0 * smooth(5.7, 6.3, ph)
        x, y = x + nx * (g + lay), y + ny * (g + lay)
        zz = np.full(900, z) - (.018 * np.sin(ph * 3 + 1) + .012 * np.cos(ph * 5)) * t
        c = np.stack([x, y + .012, zz], 1)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        L = d[-1]
        s = np.r_[np.arange(3) * dt, np.linspace(3 * dt, L - 3 * dt, NC - 6), L - np.arange(2, -1, -1) * dt]
        rows.append(np.stack([np.interp(s, d, c[:, k]) for k in range(3)], 1))
        uvs.append((s, L))
    V = np.array(rows)
    nr, nc = V.shape[:2]
    F = [q[::-1] for q in grid_faces(nr, nc)]
    # picture space: across = column (constant steps), down = height
    U = np.stack(np.broadcast_arrays(np.linspace(0, 3.0, nc)[None], zs[:, None]), -1)
    ob = mesh('robe_body', V.reshape(-1, 3), F, col, mats)
    mi = []
    for j in range(nr - 1):
        for i in range(nc - 1):
            mi.append(1 if i < 3 or i >= nc - 4 or j >= nr - 4 else 0)
    ob.data.polygons.foreach_set('material_index', mi)
    set_uv(ob, U.reshape(-1, 2))
    tor = B.arm < .3
    R = B.skin(ob, only=tor, key='torso', drop=('thigh', 'calf', 'foot', 'ball', 'upperarm', 'lowerarm', 'hand'))
    v = V.reshape(-1, 3)
    n = {k: i for i, k in enumerate(B.names)}
    t = smooth(BELT - .02, .75, v[:, 2])
    side = smooth(-.12, .12, v[:, 0])
    Q = np.zeros_like(R)
    Q[:, n['pelvis']] = 1 - .62 * t
    Q[:, n['thigh_l']], Q[:, n['thigh_r']] = .62 * t * side, .62 * t * (1 - side)
    m = smooth(BELT + .10, BELT - .03, v[:, 2])[:, None]
    R = R * (1 - m) + Q * m
    # calm the weights along the sheet
    G = R.reshape(nr, nc, -1)
    for _ in range(6):
        G[1:-1] = (G[:-2] + G[1:-1] * 2 + G[2:]) / 4
        G[:, 1:-1] = (G[:, :-2] + G[:, 1:-1] * 2 + G[:, 2:]) / 4
    pin = smooth(BELT - .11, BELT - .03, v[:, 2])
    return ob, G.reshape(len(v), -1), pin, ln, (nr, nc)


def sleeve(B, col, mats, s):
    sd = 'l' if s > 0 else 'r'
    a, b = B.bone[f'upperarm_{sd}']
    c, d = B.bone[f'lowerarm_{sd}']
    dirn = (d - c) / np.linalg.norm(d - c)
    pts = [a - (b - a) * .18 + np.array([0, 0, .015]), a + (b - a) * .35, b + np.array([s * .01, .015, -.01]), c + (d - c) * .55, d + dirn * .035]
    n, k = 40, 52
    C = catmull(pts, n)
    t = np.linspace(0, 1, n)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    dn = np.array([0, 0, -1.]) - T * (-T[:, 2:3])
    dn /= np.linalg.norm(dn, axis=1)[:, None]
    sidev = np.cross(T, dn)
    an = np.linspace(0, 2 * np.pi, k, endpoint=False)      # 0 = underside
    up = np.interp(t, [0, .2, .5, .8, 1], [.125, .135, .120, .090, .082])          # above the arm
    lo = np.interp(t, [0, .2, .45, .7, 1], [.135, .150, .185, .265, .360])          # hanging below
    wd = np.interp(t, [0, .2, .5, .8, 1], [.130, .145, .148, .152, .168])
    ca, sa = np.cos(an), np.sin(an)
    V = []
    r = np.random.default_rng(5)
    for i in range(n):
        h = np.where(ca > 0, lo[i], up[i])
        # drop shape: narrow at the top, full at the bottom
        wv = wd[i] * (1 + .10 * ca * t[i])
        g = np.zeros(k)
        for p0, q0, w0, am in ((.9, .15, .34, .032), (-.75, .1, .30, .028), (2.0, .2, .30, .022), (-2.1, .25, .36, .026), (.2, .45, .26, .034), (-1.5, .5, .26, .028), (1.5, .55, .24, .030)):
            dd = np.abs((an - p0 + np.pi) % (2 * np.pi) - np.pi) / w0
            g += am * np.maximum(0, 1 - dd) ** 1.2 * smooth(q0, 1.0, t[i])
        # three gathers at the elbow
        for tt, am, tw in ((.40, .016, .8), (.47, .020, -.5), (.545, .015, .4)):
            g += am * np.exp(-((t[i] - tt - .03 * np.sin(an + tw)) / .020) ** 2) * (.35 + .65 * np.clip(-np.sin(an) * s * .6 - ca * .3 + .3, 0, 1))
        V.append(C[i] + np.outer(ca * (h + g), dn[i]) + np.outer(sa * (wv + g), sidev[i]))
    V = np.array(V)
    # the mouth of the sleeve hangs plumb
    lean = np.clip((V - C[:, None]) @ np.array([0, 0, -1.]), 0, 1)
    V += (dirn * -.22)[None, None] * (lean * smooth(.55, 1, t)[:, None])[..., None]
    F = grid_faces(n, k, True)
    ob = mesh('sleeve', V.reshape(-1, 3), F, col, mats)
    ob.data.polygons.foreach_set('material_index', [1 if j >= n - 4 else 0 for j in range(n - 1) for i in range(k)])
    uv = []
    for j in range(n - 1):
        for i in range(k):
            q = [(3.1 + i * .02, 1.9 - j * .02), (3.1 + (i + 1) * .02, 1.9 - j * .02), (3.1 + (i + 1) * .02, 1.9 - (j + 1) * .02), (3.1 + i * .02, 1.9 - (j + 1) * .02)]
            uv += q
    me = ob.data
    l = me.uv_layers.new(name='art')
    l.data.foreach_set('uv', np.array(uv).ravel())
    v = V.reshape(-1, 3)
    nm = {q: i for i, q in enumerate(B.names)}
    R = np.zeros((len(v), len(B.names)))
    tr = np.repeat(t, k)
    e = smooth(.40, .56, tr)
    sh = smooth(.22, .02, tr)
    R[:, nm[f'lowerarm_{sd}']] = e
    R[:, nm[f'upperarm_{sd}']] = (1 - e) * (1 - .75 * sh)
    R[:, nm[f'clavicle_{sd}']] = (1 - e) * .75 * sh
    hang = np.tile((ca + 1) / 2, n)
    pin = np.maximum(smooth(.34, .14, tr), .0)
    # the upper line of the forearm carries the cloth
    return ob, R, pin


_r = np.random.default_rng(31)
MFOLD = [((i + _r.uniform(-.28, .28)) / 14 * 2 * np.pi, _r.uniform(.024, .046), _r.uniform(.17, .27)) for i in range(14)]


def mantle(B, col, mats):
    nt, nr = 120, 20
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    s = np.linspace(0, 1, nr)
    V = []
    for q in s:
        x0, y0 = ell(th, .118, .118, .098)
        x1, y1 = ell(th, .478, .318, .315, 2.25)
        h = np.sin(q * np.pi / 2) ** .84
        z1 = 1.625 + .055 * np.sin(th) ** 2 - .055 * np.exp(-(((th + np.pi) % (2 * np.pi) - np.pi) / .7) ** 2) - .02 * np.exp(-((th - np.pi) / .8) ** 2)
        g = 0
        for p, am, wd in MFOLD:
            d = np.abs((th - p + np.pi) % (2 * np.pi) - np.pi) / wd
            g = g + am * np.maximum(0, 1 - d) ** 1.35 * (1 + .6 * np.minimum(d, 1))
        g = g * smooth(.12, 1, q)
        x, y = x0 + (x1 - x0) * h + np.sin(th) * g, y0 + (y1 - y0) * h - np.cos(th) * g
        zn = 1.985 - .060 * np.exp(-(((th + np.pi) % (2 * np.pi) - np.pi) / .9) ** 2)
        z = zn - (zn - z1) * (1 - np.cos(q * np.pi / 2)) ** 1.22 + .012 * np.sin(q * np.pi)
        V.append(np.stack([x, y + .006, z], 1))
    V = np.array(V)
    v = V.reshape(-1, 3)
    for i, p in enumerate(v):       # stay off the shoulders
        c, nn, j, d = B.tree.find_nearest(Vector(p))
        sg = (Vector(p) - c).dot(nn)
        if sg < .034 and d < .2:
            v[i] = np.array(c + nn * .034) if sg < 0 else p + np.array(nn) * (.034 - sg)
    V = v.reshape(nr, nt, 3)
    for _ in range(2):
        V[1:-1] = (V[:-2] + V[1:-1] * 2 + V[2:]) / 4
        V[1:] = (np.roll(V, 1, 1)[1:] + V[1:] * 6 + np.roll(V, -1, 1)[1:]) / 8
    v = V.reshape(-1, 3)
    F = [q[::-1] for q in grid_faces(nr, nt, True)]
    ob = mesh('mantle', v, F, col, mats)
    uv = []
    for j in range(nr - 1):
        for i in range(nt):
            q = [(i * .0125, 2.4 + j * .02), ((i + 1) * .0125, 2.4 + j * .02), ((i + 1) * .0125, 2.4 + (j + 1) * .02), (i * .0125, 2.4 + (j + 1) * .02)]
            uv += q[::-1]
    ob.data.uv_layers.new(name='art').data.foreach_set('uv', np.array(uv).ravel())
    R = B.skin(ob, k=14, drop=('head', 'thigh', 'lowerarm', 'hand'))
    for sd in 'lr':
        a_, c_ = B.names.index('upperarm_' + sd), B.names.index('clavicle_' + sd)
        R[:, c_] += R[:, a_] * .55
        R[:, a_] *= .45
    G = R.reshape(nr, nt, -1)
    for _ in range(10):
        G = (np.roll(G, 1, 1) + 2 * G + np.roll(G, -1, 1)) / 4
        G[1:-1] = (G[:-2] + 2 * G[1:-1] + G[2:]) / 4
    return ob, G.reshape(len(v), -1), V, G


def lock(c, w, d, up, k=8, wp=None):
    """flat tapered lock with a crest. c: centre line, w/d: half width/thickness at the widest, up: outward direction"""
    n = len(c)
    t = np.linspace(0, 1, n)
    q = wp(t) if wp else np.sin(np.pi * np.clip(t * .86 + .14, 0, 1)) ** .75 * (1 - t ** 3) ** .8
    q = np.maximum(q, .02)
    pr = np.array([(1, 0), (.62, .50), (0, .92), (-.62, .50), (-1, 0), (-.6, -.42), (0, -.6), (.6, -.42)])
    v, f, tt, u = sweep(c, w * q, d * np.maximum(q, .1), prof=pr, up=up)
    return v, f, tt, u


def fur(B, col, mat, V, G, rollmat=None):
    """worn fur along the rim of the mantle: long overlapping tufts, their roots under a padded roll"""
    r = np.random.default_rng(8)
    nr, nt = V.shape[:2]
    VV, FF, RR, MI, o = [], [], [], [], 0
    J0 = nr - 4
    UV, BI = [], []                # BI: rim point each strand hangs on
    for row, (j, n, L, lift) in enumerate(((J0 + 1, 46, .150, .02), (J0 + 1, 50, .118, .13), (J0, 54, .086, .25))):
        for q in range(n):
            i = (q + .33 * row + r.uniform(-.3, .3)) / n * nt
            a = int(i) % nt
            f1 = i % 1
            p = V[j, a] * (1 - f1) + V[j, (a + 1) % nt] * f1
            dn = V[-1, a] - V[j - 2, a]
            dn /= np.linalg.norm(dn)
            tg = V[j, (a + 1) % nt] - V[j, a - 1]
            tg /= np.linalg.norm(tg)
            nn = np.cross(dn, tg)
            if nn @ (V[j, a] - np.array([0, 0, 1.6])) < 0:
                nn = -nn
            l0 = L * r.uniform(.8, 1.25)
            sw0 = r.uniform(-.30, .30)
            k = int(r.integers(5, 8))
            for m in range(k):                      # strands start side by side and lean together towards the tip
                e = (m - (k - 1) / 2) / k
                l = l0 * (1 - .55 * abs(e) - r.uniform(0, .22))
                s = np.linspace(0, 1, 8)
                sw = sw0 - e * .25 + r.uniform(-.10, .10)
                c = p + tg * e * .044 + np.outer(s * l, dn * (1 - .3 * lift) + nn * lift) + np.outer(s ** 2 * l * sw, tg) \
                    + np.outer(np.sin(s * np.pi * .75) * .012 - s ** 2 * l * .10, nn) + nn * (.004 + .008 * row + .003 * (m % 2))
                v, f, tt, u = lock(c, .0092 * r.uniform(.8, 1.25), .0052, nn, wp=lambda q_: np.clip((1 - q_ ** 1.8) * (.8 + .35 * np.sin(np.pi * np.clip(q_ * 1.6, 0, 1))), .02, 1.2))
                VV.append(v)
                FF += [tuple(x + o for x in g) for g in f]
                MI += [0] * len(f)
                o += len(v)
                UV.append(np.stack([m % 6 + .03 + .94 * np.where(u <= .5, u * 2, 2 - u * 2), tt * 4], 1))
                RR.append(np.repeat(G[j, a][None], len(v), 0))
                BI.append(np.full(len(v), j * nt + a))
    # the roll
    c = V[J0]
    n_ = np.cross(np.roll(c, -1, 0) - np.roll(c, 1, 0), V[J0 + 1] - V[J0 - 1])
    n_ /= np.linalg.norm(n_, axis=1)[:, None]
    n_ *= np.sign((n_ * (c - np.array([0, 0, 1.6]))).sum(1))[:, None]
    q = np.arange(nt) / nt * 2 * np.pi
    rr = .021 + .0035 * np.abs(np.sin(q * 15))
    v, f, tt, u = sweep(c + n_ * .010, rr, rr * .9, k=12, up=n_, closed=True)
    VV.append(v)
    FF += [tuple(x + o for x in g) for g in f]
    MI += [1] * len(f)
    RR.append(np.repeat(G[J0], 12, 0))
    BI.append(np.repeat(J0 * nt + np.arange(nt), 12))
    UV.append(np.full((len(v), 2), [-1., -1.]))
    ob = mesh("mantle_fur", np.vstack(VV), FF, col, [mat, rollmat or mat])
    ob.data.polygons.foreach_set('material_index', MI)
    a_ = ob.data.attributes.new('hang', 'INT', 'POINT')
    a_.data.foreach_set('value', np.concatenate(BI).astype(np.int32))
    fix(ob)
    return ob, np.vstack(RR), np.vstack(UV)


def fix(ob):
    import bmesh
    b = bmesh.new()
    b.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(ob.data)
    b.free()


def hood(B, col, mats):
    na, nb = 64, 30
    al = np.linspace(-1, 1, na)
    V = []
    for j in range(nb):
        b = j / (nb - 1)
        # half width, top height and depth of this slice
        w = np.interp(b, [0, .15, .4, .65, .85, 1], [.119, .131, .143, .132, .088, .004])
        h = np.interp(b, [0, .15, .4, .65, .85, 1], [.156, .170, .184, .180, .140, .052])
        y = -.150 + b * .375 - .03 * b ** 3
        # along the arch: from his left shoulder, over the head, to his right shoulder
        ang = np.clip(np.abs(al) / .52, 0, 1) * np.pi / 2
        top = np.abs(al) < .52
        x = np.where(top, w * np.sin(ang) ** .92, 0)
        z = np.where(top, h * np.cos(ang) ** .80, 0)
        q = np.clip((np.abs(al) - .52) / .48, 0, 1)
        low = -.205 + .02 * b
        x = np.where(top, x, w - .012 * np.sin(q * np.pi) + (.055 * q ** 2.2) * (1 - .3 * b))
        z = np.where(top, z, low * q)
        yy = np.where(top, y - .030 * np.cos(ang) * (1 - b) ** 2, y + .040 * q * (1 - b) ** 2)
        # a soft peak at the back and folds running from the rim to the nape
        yy = yy + .05 * np.exp(-((b - .86) / .16) ** 2) * np.where(top, np.cos(ang), 0)
        g = 0
        for p0, am, sp in ((.18, .010, .3), (.42, .013, .5), (.66, .012, .2), (.86, .012, -.1), (-.25, .011, .4), (-.50, .012, .4), (-.72, .013, .1), (-.90, .010, -.1)):
            d = np.abs(al - p0 * (1 + sp * b * .4)) / .085
            g = g + am * np.maximum(0, 1 - d) ** 1.2 * smooth(.08, .6, b) * smooth(1.05, .8, b)
        nx, nz = np.sin(ang), np.cos(ang)
        V.append(np.stack([(x + g * nx) * np.sign(al), yy, 2.105 + z + g * nz * .8], 1))
    V = np.array(V)
    v = V.reshape(-1, 3)
    F = grid_faces(nb, na)
    ob = mesh('hood', v, F, col, mats)
    uv = np.stack(np.broadcast_arrays(np.linspace(1.6, 2.9, na)[None], np.linspace(2.42, 2.92, nb)[:, None]), -1).reshape(-1, 2)
    set_uv(ob, uv)
    n = {k: i for i, k in enumerate(B.names)}

    def wts(p):
        R = np.zeros((len(p), len(B.names)))
        t = smooth(1.93, 2.07, p[:, 2])
        R[:, n['head']] = t
        R[:, n['neck_01']] = (1 - t) * smooth(1.86, 1.96, p[:, 2])
        R[:, n['spine_03']] = (1 - t) * (1 - smooth(1.86, 1.96, p[:, 2]))
        return R
    # thick rolled rim
    c = resample(V[0], 90)
    out = c - np.array([0, 0, 2.10])
    out[:, 1] = 0
    out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9
    rr = .0125 + .0014 * np.sin(np.arange(90) * .9) * np.sin(np.arange(90) * .23)
    rv, rf, tt, u = sweep(c + np.array([0, .004, 0]), rr, rr * 1.25, k=12, up=out)
    ro = mesh('hood_rim', rv, rf, col, mats[0])
    fix(ro)
    set_uv(ro, np.stack([1.6 + tt * 1.3, 2.36 + .04 * np.abs(u - .5)], 1))
    return (ob, wts(v)), (ro, wts(rv))


def band(B, col, mat, z0, z1, off, name, nz=9, bulge=.012, seed=0, wrinkle=.006):
    """closed cloth band round the waist"""
    n = 120
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    w, fy, by = B.torso(BELT)
    V = []
    for j in range(nz):
        t = j / (nz - 1)
        o = off + bulge * np.sin(np.pi * t) ** .6
        g = wrinkle * np.abs(np.sin(t * np.pi * 3 + .5 * np.sin(th * 2 + seed) + .3 * np.sin(th * 5))) * np.sin(np.pi * t)
        x, y = ell(th, w + o, -fy + o, by + o)
        V.append(np.stack([x + np.sin(th) * g, y + .012 - np.cos(th) * g, z0 + (z1 - z0) * t + .010 * np.sin(th + seed)], 1))
    v = np.array(V).reshape(-1, 3)
    ob = mesh(name, v, grid_faces(nz, n, True), col, mat)
    fix(ob)
    uv = []
    for p in ob.data.polygons:
        pass
    return ob


def rope(c, r, turns, k=10, closed=False, phase=0):
    """two strands twisted round a line"""
    n = len(c)
    T, S, N = frames(c, (0, 0, 1))
    P_ = []
    for a0 in (0, np.pi):
        a = np.linspace(0, turns * 2 * np.pi, n, endpoint=not closed) + a0 + phase
        cc = c + S * (np.cos(a) * r * .56)[:, None] + N * (np.sin(a) * r * .56)[:, None]
        v, f, _, _ = sweep(cc, r * .62, r * .62, k=k, up=N, closed=closed)
        P_.append((v, f))
    return join(P_)


def leg_rings(B, sd, zs, off):
    """rings round one lower leg, from rays towards the bone"""
    a, b = B.bone[f'calf_{sd}']
    out = []
    n = 36
    for z in zs:
        t = (a[2] - z) / (a[2] - b[2])
        c = a + (b - a) * t
        ring = []
        for q in np.linspace(0, 2 * np.pi, n, endpoint=False):
            d = Vector((math.sin(q), -math.cos(q), 0))
            h = B.tree.ray_cast(Vector(c) + d * .20, -d, .2)
            r = .2 - h[3] if h[0] is not None else .06
            ring.append(np.array(c) + np.array(d) * (r + off))
        out.append(ring)
    return np.array(out)


def wraps(B, col, mat):
    """cloth strips wound round shins and forearms: overlapping turns, each a little cone"""
    VV, FF, RR, o = [], [], [], 0
    n = {k: i for i, k in enumerate(B.names)}
    for sd in 'lr':
        # shin
        turns, k = 9, 36
        zz = np.linspace(.60, .085, turns * 5)
        R = leg_rings(B, sd, zz, .006)
        m = len(zz)
        fr = (np.arange(m)[:, None] / 5 + np.arange(k)[None] / k * (1 if sd == 'l' else -1)) % 1
        c = R.mean(1, keepdims=True)
        dr = R - c
        dr /= np.linalg.norm(dr, axis=2)[..., None]
        v = (R + dr * (.010 * (1 - fr))[..., None]).reshape(-1, 3)
        w = np.zeros((len(v), len(B.names)))
        t = np.repeat(smooth(.16, .07, zz), k) * .6
        w[:, n[f'calf_{sd}']], w[:, n[f'foot_{sd}']] = 1 - t, t
        VV.append(v)
        FF += [tuple(q + o for q in f) for f in grid_faces(m, k, True)]
        RR.append(w)
        o += len(v)
        # forearm down to the wrist and once round the palm root
        a, b = B.bone[f'lowerarm_{sd}']
        turns, k = 8, 32
        ts = np.linspace(.22, 1.03, turns * 5)
        d = (b - a) / np.linalg.norm(b - a)
        e1 = np.cross(d, [0, 0, 1.])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        rows = []
        for i, tt in enumerate(ts):
            c = a + (b - a) * tt
            row = []
            for j, q in enumerate(np.linspace(0, 2 * np.pi, k, endpoint=False)):
                dd = Vector(e1 * math.cos(q) + e2 * math.sin(q))
                h = B.tree.ray_cast(Vector(c) + dd * .14, -dd, .14)
                r = .14 - h[3] if h[0] is not None else .04
                r = min(r, .075)
                fq = (i / 5 + j / k) % 1
                row.append(c + np.array(dd) * (r + .006 + .009 * (1 - fq)))
            rows.append(row)
        v = np.array(rows)
        v[1:-1] = (v[:-2] + v[1:-1] * 2 + v[2:]) / 4 * .5 + v[1:-1] * .5
        v = v.reshape(-1, 3)
        w = np.zeros((len(v), len(B.names)))
        t = np.repeat(smooth(.92, 1.06, ts), k) * .7
        w[:, n[f'lowerarm_{sd}']], w[:, n[f'hand_{sd}']] = 1 - t, t
        VV.append(v)
        FF += [tuple(q + o for q in f) for f in grid_faces(len(ts), k, True)]
        RR.append(w)
        o += len(v)
    ob = mesh('wraps', np.vstack(VV), FF, col, mat)
    fix(ob)
    return ob, np.vstack(RR)


def sandals(B, col, wood, strap):
    """wooden sandals: board, two teeth, thick strap"""
    VV, FF, RR, MI, o = [], [], [], [], 0
    n = {k: i for i, k in enumerate(B.names)}
    for sd in 'lr':
        s = 1 if sd == 'l' else -1
        ft = B.W[:, [n[f'foot_{sd}'], n[f'ball_{sd}']]].sum(1) > .5
        p = B.v[ft & (B.v[:, 2] < .07)]
        x0, y0, y1 = (p[:, 0].min() + p[:, 0].max()) / 2, p[:, 1].min() - .018, p[:, 1].max() + .022
        hw = (p[:, 0].max() - p[:, 0].min()) / 2 + .012
        m = 40
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        ox, oy = np.sin(a), np.cos(a)
        rr = (np.abs(ox) ** 5 + np.abs(oy) ** 5) ** (-1 / 5)
        ox, oy = x0 + ox * rr * hw * (1 - .06 * oy), (y0 + y1) / 2 + oy * rr * (y1 - y0) / 2
        prof = [(.94, -.030), (1, -.026), (1, -.004), (.965, .0)]
        v = np.concatenate([np.stack([x0 + (ox - x0) * q, (y0 + y1) / 2 + (oy - (y0 + y1) / 2) * (1 - (1 - q) * .4), np.full(m, zz)], 1) for q, zz in prof])
        f = grid_faces(4, m, True) + [tuple(range(m)), tuple(range(4 * m - 1, 3 * m - 1, -1))]
        w = np.zeros((len(v), len(B.names)))
        tt = smooth(B.bone[f'ball_{sd}'][0][1] + .02, B.bone[f'ball_{sd}'][0][1] - .02, v[:, 1]) * 0
        w[:, n[f'foot_{sd}']] = 1
        VV.append(v); RR.append(w); MI += [0] * len(f)
        FF += [tuple(q + o for q in g) for g in f]
        o += len(v)
        for yc in (y0 + .30 * (y1 - y0), y0 + .74 * (y1 - y0)):
            bx = np.array([(dx * hw * (.90 + .06 * (dz < -.04)), yc + dy * .018, dz) for dz in (-.028, -.066) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + np.array([x0, 0, 0])
            f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            VV.append(bx); RR.append(np.repeat(w[:1], 8, 0)); MI += [0] * 6
            FF += [tuple(q + o for q in g) for g in f]
            o += 8
        # V strap from between the toes to both sides
        toe = Vector((x0 - s * .022, B.bone[f'ball_{sd}'][0][1] - .030, .2))
        h = B.tree.ray_cast(toe, Vector((0, 0, -1)))
        zt = h[0].z if h[0] is not None else .03
        for e in (-1, 1):
            pts = []
            for q in np.linspace(0, 1, 9):
                x = (x0 - s * .022) * (1 - q) + (x0 + e * (hw - .008)) * q
                y = toe.y * (1 - q) + (toe.y + .125) * q
                h = B.tree.ray_cast(Vector((x, y, .25)), Vector((0, 0, -1)))
                zz = h[0].z + .009 if h[0] is not None and h[0].z < .14 else .0
                pts.append((x, y, zz * (1 - q ** 6) + .002))
            pts[0] = (pts[0][0], pts[0][1] - .004, zt + .004)
            c = catmull(pts, 26)
            v, f, _, _ = sweep(c, .0115, .0085, k=10, up=(0, 0, 1))
            VV.append(v); RR.append(np.repeat(w[:1], len(v), 0)); MI += [1] * len(f)
            FF += [tuple(q + o for q in g) for g in f]
            o += len(v)
    ob = mesh('sandals', np.vstack(VV), FF, col, [wood, strap])
    ob.data.polygons.foreach_set('material_index', MI)
    fix(ob)
    b = ob.modifiers.new('bev', 'BEVEL')
    b.width, b.segments, b.limit_method, b.angle_limit = .003, 2, 'ANGLE', .7
    return ob, np.vstack(RR)
