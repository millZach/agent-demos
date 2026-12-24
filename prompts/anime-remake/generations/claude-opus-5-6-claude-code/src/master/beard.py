"""beard.py - braid, loose locks, moustache, beads, belt knot and tassels: everything that swings on bone chains"""
from kit import *
from canvas import *
from robe import lock, rope, fix, ell, BELT


class Chains:
    def __init__(self):
        self.c = {}          # name -> (joints, parent bone)
        self.dyn = {}

    def add(self, name, joints, parent, **dyn):
        self.c[name] = (np.asarray(joints), parent)
        g = name.rsplit('_', 1)[0]
        self.dyn.setdefault(g, dyn)

    def bones(self, rig):
        bpy.context.view_layer.objects.active = rig
        rig.hide_viewport = False
        bpy.ops.object.mode_set(mode='EDIT')
        eb = rig.data.edit_bones
        for n, (J, par) in self.c.items():
            p = eb[par]
            for k in range(len(J) - 1):
                b = eb.new(f'{n}_{k}')
                b.head, b.tail = Vector(J[k]), Vector(J[k + 1])
                b.parent = p
                b.use_connect = False
                p = b
        bpy.ops.object.mode_set(mode='OBJECT')
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        import json
        rig['dyn'] = json.dumps(self.dyn)

    def weigh(self, name, t, sharp=1.):
        """weights of points at share t (0 root .. 1 tip)"""
        n = len(self.c[name][0]) - 1
        x = np.clip(np.asarray(t) * n - .5, 0, n - 1)
        a = np.floor(x).astype(int)
        f = np.clip((x - a - .5) * sharp + .5, 0, 1)
        W = {}
        for k in range(n):
            w = np.where(a == k, 1 - f, 0) + np.where((a == k - 1) & (k > 0), f, 0)
            W[f'{name}_{k}'] = w
        return W


class Soup:
    """many small pieces in one mesh"""
    def __init__(self):
        self.v, self.f, self.w, self.uv, self.m, self.n = [], [], [], [], [], 0

    def add(self, v, f, w, uv=None, mat=0):
        self.v.append(v)
        self.f += [tuple(i + self.n for i in q) for q in f]
        self.m += [mat] * len(f)
        self.w.append((self.n, len(v), w))
        self.uv.append(np.zeros((len(v), 2)) if uv is None else uv)
        self.n += len(v)

    def make(self, name, col, mats):
        ob = mesh(name, np.vstack(self.v), self.f, col, mats)
        ob.data.polygons.foreach_set('material_index', self.m)
        fix(ob)
        set_uv(ob, np.vstack(self.uv))
        W = {}
        for o, n, w in self.w:
            for k, q in w.items():
                W.setdefault(k, np.zeros(self.n))[o:o + n] = q
        for k, q in W.items():
            group(ob, k, q)
        return ob


def lock_art():
    """six columns of pen lines for locks: long, tapering, following the lock"""
    cv = Canvas((0, 0, 6, 4), 2048)
    r = np.random.default_rng(6)
    for c in range(6):
        for k in range(4 + c % 2):
            x = .16 + .68 * (k + .5) / (4 + c % 2) + r.uniform(-.04, .04)
            a, b = r.uniform(.0, .9), r.uniform(1.9, 3.7)
            if k % 2:
                a, b = r.uniform(.9, 1.8), r.uniform(3., 3.95)
            cv.stroke([(c + x, a), (c + x + r.uniform(-.03, .03), (a + b) / 2), (c + .5 + (x - .5) * .55, b)], r.uniform(.030, .055), taper=(0, 0), peak=r.uniform(.2, .5))
        for k in range(3):
            x = r.uniform(.2, .8)
            a = r.uniform(.3, 2.6)
            cv.stroke([(c + x, a), (c + x + .01, a + .35), (c + .5 + (x - .5) * .85, a + r.uniform(.6, 1.1))], .020, taper=(0, 0))
    return cv


def white():
    cv = lock_art()
    im = cv.image('lock_art')
    m = look.toon('M_beard', P['beard'], '#bbb4de', '#8d86c4', edge=.0, soft=.02, deep_edge=-.55, rim=1, rim_w=.34, cast_len=.5, bounce=.16,
                  tex=art(im, ('#8f86b8', '#5e5590'), line_a=.95))
    return m, cv


class Skin:
    """how far forward cloth and chest reach, so hair can lie on them"""
    def __init__(self, obs):
        V, F, o = [], [], 0
        for ob in obs:
            c = co(ob)
            V.append(c)
            F += [tuple(i + o for i in p.vertices) for p in ob.data.polygons]
            o += len(c)
        self.t = bvh(np.vstack(V), F)

    def front(self, c, gap):
        c = c.copy()
        for i, p in enumerate(c):
            h = self.t.ray_cast(Vector((p[0], -1.2, p[2])), Vector((0, 1, 0)))
            if h[0] is not None:
                g = gap[i] if hasattr(gap, '__len__') else gap
                c[i, 1] = min(p[1], h[0].y - g)
        # no kinks
        for _ in range(3):
            c[1:-1, 1] = np.minimum(c[1:-1, 1], (c[:-2, 1] + 2 * c[1:-1, 1] + c[2:, 1]) / 4)
        return c


def beard(ch, sk, col, mat, cv, cord, face):
    r = np.random.default_rng(21)
    so, mo = Soup(), Soup()

    def uvs(tt, u, k):
        c = k % 6
        x = np.where(u <= .5, u * 2, 2 - u * 2)            # both faces of the lock show the same lines
        return cv.uv(np.stack([c + .02 + .96 * x, tt * 4], 1))

    # ---- the braid
    J = sk.front(catmull([(0, -.238, 1.945), (0, -.295, 1.868), (.004, -.33, 1.75), (.006, -.33, 1.58), (.010, -.33, 1.42), (.012, -.33, 1.26), (.014, -.33, 1.115)], 60), .052)
    J = resample(J, 11)
    ch.add('dyn_beard_00', J, 'head', stiffness=.35, damping=.45, gravity=.9, radius=.06)
    n = 260
    C = catmull(J, n)
    t = np.linspace(0, 1, n)
    T, S, N = frames(C, (0, -1, 0))
    L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
    amp = np.interp(t, [0, .06, .2, .8, .93, 1], [.030, .040, .043, .031, .020, .012])
    turns = 5.6
    for q in range(3):
        ph = 2 * np.pi * (turns * (t * .92 + .08 * t ** 2)) + q * 2 * np.pi / 3
        c = C + S * (np.sin(ph) * amp)[:, None] + N * (np.sin(2 * ph) * amp * .46)[:, None]
        T2 = np.gradient(c, axis=0)
        up = N + S * (np.sin(ph) * .55)[:, None]
        th = 2 * np.pi * np.arange(14) / 14
        pr = np.stack([np.cos(th) * (1 + .03 * np.cos(4 * th)), np.sin(th) * .95 + .05 * np.sin(3 * th)], 1)
        w = np.interp(t, [0, .05, .2, .8, .95, 1], [.020, .031, .036, .027, .017, .010])
        bul = 1 + .13 * np.cos(2 * ph)                   # strands swell where they are free
        v, f, tt, u = sweep(c, w * bul, w * .70 * bul, prof=pr, up=up)
        vv = (np.repeat(ph / np.pi, 14) + .5) % 2
        vv = np.where(vv > 1, 2 - vv, vv)
        so.add(v, f, ch.weigh('dyn_beard_00', tt), uvs(vv, u, q * 2))
    # brush of hair below the cord
    e = J[-1]
    d = J[-1] - J[-2]
    d /= np.linalg.norm(d)
    for k in range(13):
        a = k * 2.4
        o = np.array([math.cos(a), math.sin(a) * .7, 0]) * (.004 + .0012 * k)
        s = np.linspace(0, 1, 9)
        l = r.uniform(.10, .16)
        c = e - d * .035 + o * .5 + np.outer(s * l, d) + np.outer(np.sin(s * 2.6) * 1.5, o)
        v, f, tt, u = lock(c, .013, .007, (0, -1, 0) if math.sin(a) < 0 else (0, 1, 0))
        so.add(v, f, ch.weigh('dyn_beard_00', np.ones(len(v))), uvs(tt, u, k))
    # red cord wound round the end
    m = 90
    aa = np.linspace(0, 5 * 2 * np.pi, m)
    c = e - d * .040 + np.outer(np.linspace(-.016, .016, m), d) + np.outer(np.cos(aa) * .0225, [1, 0, 0]) + np.outer(np.sin(aa) * .019, np.cross(d, [1, 0, 0]))
    v, f, _, _ = sweep(c, .0046, .0046, k=8, up=d)
    so.add(v, f, ch.weigh('dyn_beard_00', np.ones(len(v))), None, 1)
    for s_ in (1, -1):
        s = np.linspace(0, 1, 14)
        c = e - d * .036 + np.stack([.012 * s_ + s_ * .030 * np.sin(s * 2.2), -.024 - .012 * np.sin(s * 3), -.085 * s ** 1.3 - .0], 1)
        v, f, _, _ = sweep(c, .0042, .0042, k=8, up=(0, -1, 0))
        so.add(v, f, ch.weigh('dyn_beard_00', np.ones(len(v))), None, 1)
    # ---- hair gathering from cheeks and chin into the braid
    roots = [(.093, 2.022), (.088, 2.006), (.080, 1.994), (.069, 1.986), (.057, 1.981), (.044, 1.980), (.031, 1.982), (.018, 1.985), (.006, 1.986)]
    for k, (x, z) in enumerate(roots):
        for sg in (1, -1):
            h = face.t.ray_cast(Vector((sg * x, -.6, z)), Vector((0, 1, 0)))
            y = h[0].y if h[0] is not None else -.10
            a = np.array([sg * x, y + .004, z])
            q_ = x / .093
            b = np.array([sg * (.058 * q_ ** .8 + .002), J[1][1] - .022 + .020 * q_ - .0015 * (k % 3), J[1][2] - .015 - .05 * q_ + r.uniform(-.012, .012)])
            e_ = np.array([sg * (.030 * q_ + .002), J[2][1] - .038 + .012 * q_, J[2][2] - .010 + r.uniform(-.02, .02)])
            c = catmull([a, a + (b - a) * [.45, .62, .38] + [0, -.004, 0], b, e_], 30)
            for _ in range(5):
                c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
            v, f, tt, u = lock(c, .0155 * r.uniform(.85, 1.2), .0080, (sg * x * 4, -1, .15), wp=lambda q: np.clip(np.sin(np.pi * (q * .74 + .24)), .05, 1) ** .7)
            so.add(v, f, ch.weigh('dyn_beard_00', tt * .20), uvs(tt, u, k + (sg > 0)))
    # ---- loose locks on both sides
    side = [([(.066, -.150, 1.995), (.100, -.235, 1.930), (.128, -.30, 1.83), (.138, -.33, 1.70), (.120, -.33, 1.575)], .0300),
            ([(.048, -.180, 1.975), (.068, -.255, 1.905), (.082, -.31, 1.80), (.088, -.34, 1.62), (.072, -.34, 1.44)], .0310),
            ([(.078, -.120, 2.015), (.128, -.200, 1.960), (.170, -.27, 1.87), (.196, -.30, 1.76), (.190, -.30, 1.67)], .0270),
            ([(.058, -.165, 1.985), (.085, -.250, 1.915), (.106, -.31, 1.80), (.112, -.34, 1.66), (.128, -.34, 1.53)], .0250)]
    i = 1
    for sg in (1, -1):
        for k, (pts, w) in enumerate(side):
            p = np.array(pts) * [sg, 1, 1]
            p[1:, 0] += sg * r.uniform(-.008, .008)
            p[-1, 2] += r.uniform(-.05, .03)
            q = sk.front(catmull(p, 40), np.interp(np.linspace(0, 1, 40), [0, .3, 1], [.012, .026 + .006 * k, .016]))
            j = resample(q, 7)
            nm = f'dyn_beard_{i:02d}'
            ch.add(nm, j, 'head', stiffness=.35, damping=.45, gravity=.9, radius=.06)
            i += 1
            for a, ww, dz, yo in ((0, w, 1., 0), (.9, w * .62, .86, .008), (-.8, w * .55, .74, -.006)):       # one main lock, two thin companions
                m = 30
                s = np.linspace(0, dz, m)
                c = np.stack([np.interp(s, np.linspace(0, 1, 40), q[:, x]) for x in range(3)], 1)
                c = c + np.outer(np.sin(s * np.pi * .9) * a * w * .9, [1, 0, 0]) + np.array([0, yo, 0])
                v, f, tt, u = lock(c, ww, ww * .36, (sg * .25, -1, .1), wp=lambda q_: np.clip((.55 + .45 * np.sin(np.pi * np.clip(q_ * 1.5, 0, 1))) * (1 - q_ ** 2.6) * smooth(-.02, .16, q_), .02, 1))
                so.add(v, f, ch.weigh(nm, tt * dz), uvs(tt, u, k + int(a * 3) + 3))
    # ---- moustache, an object of its own so it can hide behind the mask
    for sg in (1, -1):
        for k, (pts, w) in enumerate([([(.012, -.224, 2.0225), (.034, -.222, 2.0225), (.060, -.206, 2.011), (.092, -.215, 1.985), (.122, -.245, 1.960), (.150, -.275, 1.955)], .0100),
                                      ([(.030, -.220, 2.0205), (.052, -.208, 2.012), (.070, -.205, 1.985), (.084, -.225, 1.940), (.094, -.265, 1.895)], .0100)]):
            q = sk.front(catmull(np.array(pts) * [sg, 1, 1], 30), .010)
            nm = f'dyn_beard_{i:02d}'
            i += 1
            ch.add(nm, resample(q, 5), 'head', stiffness=.6, damping=.5, gravity=.5, radius=.03)
            for a, ww, dz in ((0, w, 1.), (.7, w * .62, .85), (-.8, w * .6, .78)):
                s = np.linspace(0, dz, 26)
                c = np.stack([np.interp(s, np.linspace(0, 1, 30), q[:, x]) for x in range(3)], 1)
                c = c + np.outer(np.sin(s * np.pi * .85) * a * w * .85, [0, -.25, 1]) + np.array([0, -.002 * (a != 0), 0])
                v, f, tt, u = lock(c, ww, ww * .52, (sg * .35, -1, .35), wp=lambda q_: np.clip(np.sin(np.pi * np.clip(q_ * .78 + .17, 0, 1)) ** .8 * (1 - q_ ** 5), .03, 1))
                mo.add(v, f, ch.weigh(nm, tt * dz), uvs(tt, u, k * 2 + int(a * 2) + 2))
    mo = mo.make('moustache', col, [mat])
    # a smile lifts the moustache
    mo.shape_key_add(name='Basis', from_mix=False)
    c = co(mo)
    ax = np.abs(c[:, 0])
    for nm, am in (('kind', 1.), ('smile', .5)):
        q = c.copy()
        w = smooth(.012, .055, ax)
        q[:, 2] += am * (.0085 * w + .022 * smooth(.07, .16, ax))
        q[:, 0] += am * np.sign(c[:, 0]) * .006 * w
        q[:, 1] -= am * .004 * w
        k = mo.shape_key_add(name=nm, from_mix=False)
        k.data.foreach_set('co', q.ravel())
        k.value = 0
    return so.make('beard', col, [mat, cord]), mo


def beads(ch, sk, col, wood, pale, silk):
    # out of the nape, over the shoulders, down on the chest
    half = [(0, .150, 1.955), (.110, .125, 1.965), (.190, .030, 1.955), (.222, -.080, 1.905), (.222, -.200, 1.800), (.192, -.290, 1.670), (.120, -.345, 1.545), (0, -.36, 1.475)]
    pts = half + [(-x, y, z) for x, y, z in half[-2:0:-1]]
    c = catmull(pts + [pts[0]], 400)
    # press it onto the cloth from outside
    ctr = np.array([0, -.03, 0])
    for i, p in enumerate(c):
        if p[1] < -.12:
            h = sk.t.ray_cast(Vector((p[0], -1.2, p[2])), Vector((0, 1, 0)))
            if h[0] is not None:
                c[i, 1] = h[0].y - .026
        else:
            h = sk.t.ray_cast(Vector((p[0], p[1], 2.6)), Vector((0, 0, -1)))
            h = sk.t.find_nearest(Vector(p))
            n = Vector(p) - h[0]
            sgn = 1 if n.dot(h[1]) > 0 else -1
            nn = np.array(h[1])
            if nn @ (p - np.array([0, 0, 1.6])) < 0:
                nn = -nn
            c[i] = np.array(h[0]) + nn * .027
    for _ in range(14):
        c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    N = 44
    L = np.linalg.norm(np.diff(c, axis=0), axis=1).sum()
    cc = resample(c, N + 1)
    rad = L / N / 2
    print('beads r', rad, 'length', L)
    M = 22
    J = resample(c, M + 1)
    ch.add('dyn_beads_00', J, 'spine_03', stiffness=.25, damping=.5, gravity=1., radius=float(rad))
    so = Soup()
    a = np.linspace(0, np.pi, 11)
    prof = np.stack([np.sin(a), np.cos(a)], 1)
    prof[0, 0] = prof[-1, 0] = .16
    for i in range(N):
        p = cc[i]
        T = cc[(i + 1) % N] - cc[(i - 1) % N]
        T /= np.linalg.norm(T)
        e1 = np.cross(T, [0, 0, 1.])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(T, e1)
        big = i in (5, 16, 28, 39)
        rr = rad * (1.22 if big else 1.02)
        k = 18
        an = np.linspace(0, 2 * np.pi, k, endpoint=False)
        v = np.concatenate([p + (np.outer(np.cos(an), e1) + np.outer(np.sin(an), e2)) * s * rr + T * q * rr * .96 for s, q in prof])
        f = [(j * k + x, j * k + (x + 1) % k, (j + 1) * k + (x + 1) % k, (j + 1) * k + x) for j in range(10) for x in range(k)]
        b = int(np.clip(i / N * M, 0, M - 1))
        so.add(v, f, {f'dyn_beads_00_{b}': np.ones(len(v))}, None, 1 if big else 0)
    # tassel at the lowest bead
    tassel(so, ch, cc[N // 2] + np.array([0, -.004, -rad]), f'dyn_beads_00_{M // 2}', 'dyn_beadtassel_00', .05, .15, .017, 2, 3)
    return so.make('beads', col, [wood, pale, silk, silk])


def tassel(so, ch, p, parent, name, cord, length, r0, mcord, mhair, front=(0, -1, 0)):
    """cord, bound head, skirt of flat strands"""
    p = np.asarray(p, float)
    J = np.array([p, p + [0, 0, -cord * .5], p + [0, 0, -cord], p + [0, 0, -cord - length * .5], p + [0, 0, -cord - length]])
    ch.add(name, J, parent, stiffness=.15, damping=.4, gravity=1., radius=float(r0 * 1.5))
    tot = cord + length
    W = lambda v: ch.weigh(name, np.clip((p[2] - v[:, 2]) / tot, 0, 1) * 1.)
    c = np.stack([np.full(12, p[0]), np.full(12, p[1]), np.linspace(p[2] + .01, p[2] - cord, 12)], 1)
    v, f = rope(c, .0065, max(2, cord / .03), k=7)
    so.add(v, f, W(v), None, mcord)
    q = p - [0, 0, cord]
    z = np.array([.012, .008, -.004, -.018, -.026, -.030, -.034, -.038, -.046])
    rr = np.array([.004, .75, 1.05, .95, .70, .82, .82, .70, .85]) * r0
    k = 16
    an = np.linspace(0, 2 * np.pi, k, endpoint=False)
    v = np.concatenate([q + np.stack([np.cos(an) * a, np.sin(an) * a, np.full(k, h)], 1) for a, h in zip(rr, z)])
    f = [(j * k + x, j * k + (x + 1) % k, (j + 1) * k + (x + 1) % k, (j + 1) * k + x) for j in range(len(z) - 1) for x in range(k)]
    so.add(v, f, W(v), None, mhair)
    for i in range(15):
        a = i / 15 * 2 * np.pi
        o = np.array([math.cos(a), math.sin(a), 0])
        s = np.linspace(0, 1, 9)
        l = (length - .036) * (1 + .07 * math.sin(i * 2.7))
        c = q + [0, 0, -.036] + np.outer(-s * l, [0, 0, 1]) + np.outer(r0 * (.60 + .55 * np.sin(s * 1.9)), o)
        v, f, tt, u = lock(c, r0 * .42, r0 * .20, o, wp=lambda q_: np.clip(.55 + .6 * q_, 0, 1) * np.where(q_ > .97, .7, 1))
        so.add(v, f, W(v), None, mhair)


def belt(B, ch, col, ropem, silk):
    """thick twisted rope twice round the waist, great knot, two tassels. weights: pelvis/spine_01"""
    so = Soup()
    w, fy, by = B.torso(BELT)
    n = 420
    WW = lambda v: {'pelvis': np.full(len(v), .5), 'spine_01': np.full(len(v), .5)}
    for z0, off, ph in ((BELT + .028, .072, 0), (BELT - .020, .076, 1.1)):
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        x, y = ell(th, w + off + .028, -fy + off + .014, by + off + .014)
        c = np.stack([x, y + .012, z0 + .012 * np.cos(th) + .006 * np.sin(2 * th + ph)], 1)
        v, f = rope(c, .0205, 34, k=9, closed=True, phase=ph)
        so.add(v, f, WW(v), None, 0)
    k0 = np.array([.052, fy - .092, BELT + .004])
    # the knot: three fat loops crossing each other
    s = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    for (ax, az, rot, yo) in ((.046, .030, .5, -.010), (.044, .028, -.65, -.026), (.026, .040, .1, -.040)):
        x, z = np.cos(s) * ax, np.sin(s) * az
        c = np.stack([x * math.cos(rot) - z * math.sin(rot), yo - .014 * np.cos(2 * s), x * math.sin(rot) + z * math.cos(rot)], 1) + k0
        v, f = rope(c, .0195, 9, k=9, closed=True)
        so.add(v, f, WW(v), None, 0)
    # two ends, falling in front
    for i, (dx, l, tl) in enumerate(((-.020, .205, .19), (.034, .290, .20))):
        p = k0 + [dx, -.030, -.020]
        a = p + np.array([[0, 0, .012], [dx * .5, -.012, -.05], [dx * .8, -.010, -l * .6], [dx, -.006, -l]])
        nm = f'dyn_tassel_{i:02d}'
        tot = l + tl
        J = np.array([p, p + [dx * .5, -.010, -l * .33], p + [dx * .8, -.008, -l * .66], p + [dx, -.006, -l], p + [dx, -.006, -l - tl * .5], p + [dx, -.006, -l - tl]])
        ch.add(nm, J, 'pelvis', stiffness=.2, damping=.4, gravity=1., radius=.035)
        z = lambda v: ch.weigh(nm, np.interp(p[2] - v[:, 2], [0, l * .33, l * .66, l, l + tl * .5, l + tl], np.arange(6) / 5))
        c = catmull(a, 60)
        v, f = rope(c, .0150, l / .034, k=8)
        so.add(v, f, z(v), None, 0)
        q = a[-1]
        zz = np.array([.016, .012, 0, -.018, -.032, -.038, -.050, -.055, -.064])
        rr = np.array([.05, .75, 1.08, 1.05, .74, .92, .92, .74, .90]) * .026
        k = 20
        an = np.linspace(0, 2 * np.pi, k, endpoint=False)
        v = np.concatenate([q + np.stack([np.cos(an) * r_, np.sin(an) * r_, np.full(k, h)], 1) for r_, h in zip(rr, zz)])
        f = [(j * k + x, j * k + (x + 1) % k, (j + 1) * k + (x + 1) % k, (j + 1) * k + x) for j in range(len(zz) - 1) for x in range(k)]
        so.add(v, f, z(v), None, 0)
        for m in range(19):
            g = m / 19 * 2 * np.pi
            o = np.array([math.cos(g), math.sin(g), 0])
            s = np.linspace(0, 1, 10)
            ll = (tl - .05) * (1 + .06 * math.sin(m * 2.1))
            c = q + [0, 0, -.052] + np.outer(-s * ll, [0, 0, 1]) + np.outer(.026 * (.62 + .60 * np.sin(s * 1.8)), o)
            v, f, tt, u = lock(c, .0105, .0048, o, wp=lambda q_: np.clip(.55 + .6 * q_, 0, 1) * np.where(q_ > .97, .7, 1))
            so.add(v, f, z(v), None, 0)
    return so.make('belt_rope', col, [ropem])
