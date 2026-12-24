"""mask.py - the horned skull mask: relief of a real skull (CC0) unrolled on a cylinder, restyled by numbers, cut into shards"""
from kit import *
from canvas import *
import heapq
S = 1.56                               # skull units -> metres of the mask
OFF = np.array([0, -.103, 2.108])      # where the skull's origin sits
AX = .012                              # cylinder axis (y) in skull units
R0 = .085                              # unrolled width = R0 * angle
Z0, Z1 = -.056, .104
STEP = .00068
TH = math.radians(98)
rng = np.random.default_rng(7)


def gauss(a, s):
    k = int(3 * s) + 1
    w = np.exp(-.5 * (np.arange(-k, k + 1) / s) ** 2)
    w /= w.sum()
    a = np.apply_along_axis(lambda q: np.convolve(np.pad(q, k, 'edge'), w, 'valid'), 0, a)
    return np.apply_along_axis(lambda q: np.convolve(np.pad(q, k, 'edge'), w, 'valid'), 1, a)


def seg(A, Z, pts, wid=False):
    """distance to a polyline and how far along it"""
    p = np.asarray(pts, float)
    D = np.full(A.shape, 9.)
    T = np.zeros(A.shape)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]
    for i in range(len(p) - 1):
        a, b = p[i, :2], p[i + 1, :2]
        ab = b - a
        s = np.clip(((A - a[0]) * ab[0] + (Z - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(A - a[0] - s * ab[0], Z - a[1] - s * ab[1])
        m = d < D
        D = np.where(m, d, D)
        T = np.where(m, (L[i] + s * (L[i + 1] - L[i])) / L[-1], T)
    return D, T


def poly_sdf(A, Z, pts, n=60):
    """signed distance, negative inside a smooth closed shape"""
    c = spline(np.vstack([pts, pts[:1]]), n)
    D, _ = seg(A, Z, c)
    ins = np.zeros(A.shape, bool)
    for a, b in zip(c[:-1], c[1:]):
        if a[1] != b[1]:
            ins ^= ((a[1] <= Z) != (b[1] <= Z)) & (A < a[0] + (Z - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
    return np.where(ins, -D, D)


def jag(pts, amp=.0016, n=5, seed=0):
    """a crack: the polyline broken into short straight pieces"""
    r = np.random.default_rng(seed)
    p = [np.array(q, float) for q in pts]
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        nrm = np.array([-(b - a)[1], (b - a)[0]])
        nrm /= np.linalg.norm(nrm) + 1e-9
        for k in range(1, n):
            out.append(a + (b - a) * (k + r.uniform(-.25, .25)) / n + nrm * r.uniform(-1, 1) * amp)
        out.append(b)
    return np.array(out)


# cracks on his right side (-a), in unrolled units; (points, width)
CR = [(jag([(-.030, .098), (-.026, .070), (-.034, .052), (-.020, .034), (-.0165, .012), (-.028, -.004), (-.024, -.024), (-.013, -.034), (-.016, -.054)], .0022, 4, 3), .0032),
      (jag([(-.034, .052), (-.052, .058), (-.066, .050), (-.090, .058)], .0018, 4, 5), .0022),
      (jag([(-.052, .058), (-.058, .076), (-.052, .094)], .0016, 3, 6), .0014),
      (jag([(-.026, .070), (-.012, .066), (-.004, .054)], .0014, 3, 8), .0014),
      (jag([(-.058, -.004), (-.066, -.016), (-.060, -.026), (-.066, -.036)], .0014, 3, 9), .0022),
      (jag([(-.066, -.016), (-.082, -.014), (-.10, -.022)], .0014, 3, 10), .0014),
      (jag([(-.028, -.004), (-.040, -.022), (-.038, -.034)], .0012, 3, 12), .0014),
      (jag([(.062, .030), (.072, .040), (.074, .054), (.086, .060)], .0014, 3, 14), .0018),
      (jag([(.030, -.048), (.034, -.032), (.044, -.026)], .0012, 3, 15), .0013)]


def relief():
    f = '/root/work/anime/master/relief.npz'
    na, nz = int(2 * TH * R0 / STEP), int((Z1 - Z0) / STEP)
    a = np.linspace(-TH * R0, TH * R0, na)
    z = np.linspace(Z0, Z1, nz)
    if os.path.exists(f):
        q = np.load(f)
        if q['r'].shape == (nz, na):
            return a, z, q['r']
    sk, = bundle('Skull - Realistic')
    sk.modifiers[0].levels = 2
    me = sk.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3) * .9457
    T = np.empty(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get('vertices', T)
    T = T.reshape(-1, 3)
    # cranium only: the island that holds the top point
    lab = np.arange(len(V))
    E = np.vstack([T[:, :2], T[:, 1:]])
    while True:
        m = np.minimum(lab[E[:, 0]], lab[E[:, 1]])
        o = lab.copy()
        np.minimum.at(lab, E[:, 0], m)
        np.minimum.at(lab, E[:, 1], m)
        lab = lab[lab]
        if (o == lab).all():
            break
    T = T[lab[T[:, 0]] == lab[V[:, 2].argmax()]]
    t = bvh(V, T)
    r = np.full((nz, na), np.nan)
    for j, zz in enumerate(z):
        for i, aa in enumerate(a):
            th = aa / R0
            d = Vector((math.sin(th), -math.cos(th), 0))
            h = t.ray_cast(Vector((0, AX, zz)) + d * .3, -d)
            if h[0] is not None:
                r[j, i] = .3 - h[3]
    np.savez(f, r=r)
    bpy.data.objects.remove(sk)
    return a, z, r


EYE = [(.0135, .0005), (.022, .0125), (.038, .0225), (.0525, .0255), (.0565, .016), (.052, .003), (.040, -.0065), (.026, -.0075)]
NOSE = [(-.004, .0050), (.0055, -.006), (.0125, -.021), (.0105, -.0295), (.0045, -.0285), (.0012, -.0245), (-.004, -.0235)]


def build(rig, col, parts_only=False):
    a, z, r = relief()
    A, Z = np.meshgrid(a, z)
    # fill what the rays missed or what lies far inside, then calm the small bumps
    bad = np.isnan(r) | (r < .052)
    q = np.where(bad, .066, r)
    for s in (14, 8, 5, 3):
        q = np.where(bad, gauss(q, s), q)
    q = .5 * (q + q[:, ::-1])                      # a carved mask is even on both sides
    AA = np.abs(A)
    q = gauss(q, 3.4)
    # sockets become shallower bowls with a hard rim, brows heavy and slanted, cheekbones sharp
    base = gauss(np.where((np.hypot((AA - .036) / 1.15, Z - .008) < .034) | (np.hypot(AA * 1.4, Z + .012) < .024), np.nan_to_num(gauss(q, 16)), q), 6)
    es = poly_sdf(AA, Z, EYE)
    ns = poly_sdf(AA, Z, NOSE)
    q = np.maximum(q, base - .013)
    q = np.maximum(q, base - .013 * smooth(.012, 0, es) - .010 * smooth(.006, 0, ns))
    D, T = seg(AA, Z, spline([(.004, .012), (.014, .0165), (.034, .0325), (.058, .0375), (.072, .026), (.078, .010)], 30))
    q += .0115 * np.exp(-(D / .0066) ** 2) * (1 - .45 * T)
    D, T = seg(AA, Z, spline([(.022, -.021), (.040, -.0195), (.060, -.010), (.078, .002), (.095, .006)], 30))
    q += .0085 * np.exp(-(D / .0068) ** 2) * smooth(0, .2, T)
    D, T = seg(AA, Z, spline([(.030, -.030), (.048, -.032), (.060, -.026)], 20))
    q -= .008 * np.exp(-(D / .008) ** 2)
    D, T = seg(AA, Z, np.array([(0., .010), (0., -.0005)]))
    q += .006 * np.exp(-(D / .0052) ** 2)           # nose bone
    D, T = seg(AA, Z, np.array([(0., .034), (0., .085)]))
    q += .0022 * np.exp(-(D / .010) ** 2)           # ridge up the forehead
    D, T = seg(AA, Z, spline([(.050, .048), (.062, .066), (.066, .090)], 20))
    q -= .0035 * np.exp(-(D / .009) ** 2)           # temples pulled in
    D = np.hypot(AA - .049, (Z - .070) * 1.1)
    q += .0085 * np.exp(-((D - .0235) / .0052) ** 2) * (1 + .35 * np.sin(np.arctan2(Z - .07, AA - .049) * 5)) * smooth(.094, .080, Z)
    q = gauss(q, 1.5)
    # where the mask ends: below at the tooth row, cut up under the cheeks; sides behind the temples; top over the forehead
    low = np.interp(AA, [0, .030, .036, .044, .056, .070, .086, .11, .15], [-.046, -.046, -.043, -.034, -.0275, -.022, -.010, .006, .01])
    low = low + .0012 * np.sin(AA * 900) * (AA > .036)
    edge = np.minimum.reduce([Z - low, .118 - AA + .10 * np.clip(Z - .02, 0, .05), .0945 - Z, es, ns])
    # cracks
    cdist = np.full(A.shape, 9.)
    for pts, w in CR:
        D, T = seg(A, Z, pts)
        ww = w * (1 - .75 * T)
        q -= .0030 * np.clip(ww / .0032, .3, 1) * np.exp(-(D / (ww * .75)) ** 2)
        q += .0006 * np.exp(-((D - ww * 1.6) / (ww * .7)) ** 2)
        cdist = np.minimum(cdist, D / np.maximum(ww, .0006))
    # a bite out of the edge where the main crack ends
    D, T = seg(A, Z, np.array([(-.016, -.060), (-.0145, -.044)]))
    edge = np.minimum(edge, D - .0042 * (1 - T))
    gz, ga = np.gradient(edge, STEP)
    g2 = gz ** 2 + ga ** 2 + .05
    near = np.abs(edge) < 1.1 * STEP
    A2, Z2 = A.copy(), Z.copy()
    mv = np.clip(edge / g2, -STEP, STEP)
    A2 = np.where(near, A - mv * ga, A)
    Z2 = np.where(near, Z - mv * gz, Z)
    qz, qa = np.gradient(gauss(q, 1.2), STEP)
    q = q + np.clip(np.where(near, -(mv * (gz * qz + ga * qa)), 0), -.004, .004)
    th = A2 / R0
    X = q * np.sin(th)
    Y = AX - q * np.cos(th)
    # longer face, narrower jaw
    zf = Z2 * 1.0 - .010 * smooth(-.01, -.05, Z2)
    X *= 1.0 - .06 * smooth(.0, -.045, Z2) + .03 * smooth(.02, .05, Z2)
    V = np.stack([X, Y, zf], -1).reshape(-1, 3) * S + OFF
    nz, na = A.shape
    ok = edge > -.35 * STEP
    c = ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:]
    j, i = np.nonzero(c)
    F = np.stack([j * na + i, j * na + i + 1, (j + 1) * na + i + 1, (j + 1) * na + i], 1)
    use = np.zeros(len(V), bool)
    use[F.ravel()] = True
    new = np.cumsum(use) - 1
    F = new[F]
    vv = V[use]
    AZ = np.stack([A2.ravel()[use], Z2.ravel()[use]], 1)

    # calm the open borders: no stairs, no crumbs
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
    e, cn = np.unique(e, axis=0, return_counts=True)
    e = e[cn == 1]
    for _ in range(12):
        su, nn = np.zeros_like(vv), np.zeros(len(vv))
        for i, j2 in ((0, 1), (1, 0)):
            np.add.at(su, e[:, i], vv[e[:, j2]])
            np.add.at(nn, e[:, i], 1)
        w = nn == 2
        vv[w] = .5 * vv[w] + .5 * su[w] / 2

    # ---- line art
    cv = Canvas((-TH * R0, Z0, TH * R0, Z1), 3072)
    for pts, w in CR:
        cv.stroke(pts, w * .80, taper=(.8, .05), peak=.1, smooth=False)
        # hatching beside the crack
        r2 = np.random.default_rng(len(pts))
        for k in range(2, len(pts) - 1, 2):
            d = pts[k] - pts[k - 1]
            nn = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9) * r2.choice([-1, 1])
            l = r2.uniform(.002, .0065)
            cv.stroke([pts[k], pts[k] + nn * l * .6 + d * .2, pts[k] + nn * l + d * .5], w * .30, taper=(1, 0), peak=.05)
    for sg in (1, -1):
        m = np.array([sg, 1.])
        for st, w, tp in [
            ([(.0095, .0185), (.012, .026), (.0105, .036)], .0009, (.2, 0)), ([(.005, .0195), (.0052, .027), (.004, .033)], .0008, (.2, 0)),
            ([(.030, .0385), (.044, .0445), (.058, .0445)], .0007, (0, 0)), ([(.036, .0455), (.046, .049), (.054, .0495)], .0006, (0, 0)),
            ([(.022, -.026), (.034, -.0275), (.044, -.026)], .0009, (0, 0)), ([(.050, -.0215), (.060, -.0165), (.072, -.008)], .0009, (0, 0)),
            ([(.0145, -.013), (.0185, -.023), (.0175, -.031)], .0009, (.1, 0)), ([(.0185, -.014), (.022, -.0205)], .0006, (.1, 0)),
            ([(.070, .048), (.080, .040), (.086, .026)], .0010, (0, 0)), ([(.074, .054), (.086, .046), (.093, .030)], .0008, (0, 0)),
            ([(.063, .020), (.068, .010), (.066, .001)], .0009, (0, 0)), ([(.0405, -.0105), (.049, -.006), (.057, .002)], .0008, (0, 0))]:
            cv.stroke(np.array(st) * m, w, taper=tp)
        for k in range(8):                       # short ticks above the teeth
            x = .0035 + k * .0042
            cv.stroke(np.array([(x, -.0455), (x * .98, -.0455 + .006 + .003 * math.sin(k * 2.1)), (x * .95, -.036 + .002 * math.sin(k * 3.7))]) * m, .0008, taper=(1, 0), peak=.05)
        sc = spline(np.array(EYE + EYE[:1]) * m, 80)
        cv.stroke(sc, .0016, taper=(1, 1), smooth=False)
    # soft violet inside the sockets and the nose, warm wear on the ridges
    t = cv.a
    yy, xx = np.mgrid[0:cv.h:4, 0:cv.w:4].astype(np.float32)
    aa, zz = xx / cv.s + cv.box[0], yy / cv.s + cv.box[1]
    e2 = np.minimum(poly_sdf(np.abs(aa), zz, EYE), poly_sdf(np.abs(aa), zz, NOSE) * 1.8)
    tone = .95 * smooth(.0066, .0050, e2 + .0015 * np.sin(aa * 700 + zz * 300))
    tone = np.kron(tone, np.ones((4, 4), np.float32))[:cv.h, :cv.w]
    t[..., 2] = np.maximum(t[..., 2], tone)
    im = cv.image('mask_art')
    bone = look.toon('M_bone', P['bone'], P['bone_s'], P['bone_d'], edge=.10, deep_edge=-.42, rim=1., rim_w=.36, spec='#fffdf4', spec_pow=.93, cast_len=.5, bounce=.18,
                     tex=art(im, ('#4a2440', '#241640'), tone=('#7a5a94', '#3d2f70')))
    inner = look.toon('M_bone_in', '#6a5a90', '#3a2f66', '#1d1640', rim=0, spec=None)
    ob = mesh('mask_shell', vv, F, col, [bone, inner])
    set_uv(ob, cv.uv(AZ))
    attr(ob, 'crack', cdist.ravel()[use])
    parts = dict(shell=ob, V=vv, F=F, AZ=AZ, crack=cdist.ravel()[use], bone=bone, inner=inner, cv=cv)
    parts['q'] = (a, z, q)
    return parts


def at(parts, aa, zz):
    """point and normal of the mask at unrolled (a, z)"""
    d = np.hypot(parts['AZ'][:, 0] - aa, parts['AZ'][:, 1] - zz)
    i = int(d.argmin())
    p = parts['V'][i]
    m = d < .006
    n = np.zeros(3)
    F = parts['F']
    f = F[m[F[:, 0]]]
    if len(f):
        V = parts['V']
        n = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 3]] - V[f[:, 0]]).sum(0)
    return p, n / (np.linalg.norm(n) + 1e-12)


def horn_mat():
    def tex(t, c, f):
        a = t.n('ShaderNodeAttribute', attribute_name='ring')
        b = t.n('ShaderNodeAttribute', attribute_name='tip')
        c = t.mix(t.m('MULTIPLY', t.step(b.outputs['Fac'], .55, .45), .55), c, t.mix(f, look.lin('#5c3f7a'), look.lin('#c8905c')))
        return t.mix(t.step(a.outputs['Fac'], .5, .12), c, t.mix(f, look.lin('#33204f'), look.lin('#6b3f52')))
    return look.toon('M_horn', '#f1e3c4', '#9d8fc2', '#5a4f92', edge=.06, deep_edge=-.45, rim_w=.40, spec='#fffdf4', spec_pow=.955, cast_len=.5, tex=tex)


def horn(pts, r0, n, rings, tip=True, k=28, amp=.055, seed=1):
    """ridged horn: each ring steep below and flat above, a thin drawn line in every groove"""
    c = catmull(pts, n)
    t = np.linspace(0, 1, n)
    rad = r0 * (1 - t) ** .62 * (1 - .18 * t) if tip else r0 * (1 - .16 * t)
    if tip:
        rad[-1] = r0 * .012
    ph = rings * (1 - (1 - t) ** 1.35) if tip else rings * t
    fr = ph % 1
    fade = smooth(.80, .60, t) if tip else 1.
    rad = rad * (1 + amp * fade * (np.sqrt(np.clip(np.sin(np.pi * fr), 0, 1)) - .6))
    v, f, tt, u = sweep(c, rad, rad * .9, k=k)
    ln = np.where(np.minimum(fr, 1 - fr) < .09, 1., 0.) * (fade > .2) * (.5 + .5 * fade)
    # lines are open on one side, like a brush lifted off
    uu = np.cos(2 * np.pi * (u - .12))
    ring = np.repeat(ln, k) * np.clip(.75 + .55 * uu, 0, 1)
    return v, f, ring, np.repeat(smooth(.45, 1, t), k) if tip else np.zeros(len(v))


def teeth(parts, mat, col):
    """long upper teeth along the arch"""
    V, F, C = [], [], []
    W = [.0088, .0078, .0084, .0078, .0076]
    L = [.026, .0235, .031, .0235, .020]
    for sg in (1, -1):
        s = .0004
        for k, (w, l) in enumerate(zip(W, L)):
            x = s + w / 2
            s += w + .0005
            if sg < 0 and k == 1:
                l *= .45                    # one is broken off
            x0 = min(x, .0355)
            p, n = at(parts, sg * x0, -.0445)
            back = max(0, x - .031) * 1.2
            p = p + np.array([0, back * S * 1.3, .012])
            n = np.array([n[0], n[1], 0])
            n /= np.linalg.norm(n)
            if x > .03:
                n = np.array([sg * .8, -.6, 0])
            q = np.array([n[1], -n[0], 0]) * -1
            m = 13
            t = np.linspace(0, 1, m)
            broken = sg < 0 and k == 1
            hw = w * S / 2 * 1.13 * np.interp(t, [0, .25, .6, .88, 1], [.86, 1, .97, .80, .60 if not broken else .85])
            hd = .0062 * np.interp(t, [0, .3, .8, 1], [1, 1, .75, .35])
            sh = np.array([(1, 0), (.92, .5), (.55, .92), (0, 1.05), (-.55, .92), (-.92, .5), (-1, 0), (-.8, -.7), (0, -.9), (.8, -.7)])
            c = p + np.outer(t, np.array([-n[0] * -.0, 0, -l * S])) - n * .004 + np.outer(np.sin(t * 2.2) * .0035, n)
            v = (c[:, None] + q * (sh[None, :, 0:1] * hw[:, None, None]) + n * (sh[None, :, 1:2] * hd[:, None, None])).reshape(-1, 3)
            if broken:
                v[-10:, 2] += rng.uniform(-.004, .005, 10)
            f = [(i * 10 + a, i * 10 + (a + 1) % 10, (i + 1) * 10 + (a + 1) % 10, (i + 1) * 10 + a) for i in range(m - 1) for a in range(10)]
            f.append(tuple(range((m - 1) * 10 + 9, (m - 1) * 10 - 1, -1)))
            V.append((v, f))
    return V


def gem(p, n, h=.031, w=.0185):
    """a cut diamond, long upright"""
    up = np.array([0, 0, 1.]) - n * n[2]
    up /= np.linalg.norm(up)
    s = np.cross(up, n)
    o = [p + up * h, p + s * w, p - up * h, p - s * w]
    i = [p + up * h * .45 + n * .010, p + s * w * .45 + n * .010, p - up * h * .45 + n * .010, p - s * w * .45 + n * .010]
    b = [q - n * .010 for q in o]
    v = np.array(o + i + b)
    f = [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)] + [(4, 5, 6, 7)] + [(k + 8, (k + 1) % 4 + 8, (k + 1) % 4, k) for k in range(4)]
    return v, f


def merge(name, obs, col, rig=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name
    return obs[0]


def fix(ob):
    """normals outward"""
    import bmesh
    b = bmesh.new()
    b.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(ob.data)
    b.free()


def make(rig, col, shards=True):
    p = build(rig, col)
    V, AZ, F = p['V'], p['AZ'], p['F']
    sh = p['shell']
    hm = horn_mat()
    # ---- horns: his left one great, his right one broken
    b, n = at(p, .049, .072)
    b = b - n * .035
    g = np.array([(0, 0, 0), (.045, -.012, .055), (.098, -.004, .120), (.140, .030, .205), (.146, .066, .300), (.118, .078, .392), (.074, .062, .462)])
    v, f, ring, tip = horn(b + g, .0315, 190, 23)
    hl = mesh('horn_l', v, f, col, hm)
    fix(hl)
    attr(hl, 'ring', ring)
    attr(hl, 'tip', tip)
    b, n = at(p, -.049, .072)
    b = b - n * .035
    g = np.array([(0, 0, 0), (-.040, -.012, .048), (-.074, -.008, .098), (-.098, .010, .142)])
    v, f, ring, tip = horn(b + g, .0325, 56, 7.4, tip=False)
    k = 28
    m = len(v) // k
    r = np.random.default_rng(4)
    ax = v[-k:].mean(0) - v[-4 * k:-3 * k].mean(0)
    ax /= np.linalg.norm(ax)
    j = np.repeat(r.uniform(-1, 1, 14), 2) * .5 + r.uniform(-1, 1, k) * .5
    v[-k:] += ax * (.016 * j + .010)[:, None]          # splinters
    cc = v[-k:].mean(0)
    f = f[:-1]
    in1 = cc + (v[-k:] - cc) * .72 - ax * .012 + ax * (r.uniform(-1, 1, k) * .008)[:, None]
    in2 = cc + (v[-k:] - cc) * .35 - ax * .030
    o = len(v)
    v = np.vstack([v, in1, in2, [cc - ax * .036]])
    for q in range(k):
        w = (q + 1) % k
        f += [(o - k + q, o - k + w, o + w, o + q), (o + q, o + w, o + k + w, o + k + q), (o + k + q, o + k + w, o + 2 * k)]
    hr = mesh('horn_r', v, f, col, hm)
    fix(hr)
    attr(hr, 'ring', np.r_[ring, np.zeros(2 * k + 1)])
    attr(hr, 'tip', np.r_[np.zeros(len(ring)), np.ones(k) * .9, np.ones(k + 1)])
    # bone collar round both horns
    coll = []
    for s in ():
        b, n = at(p, s * .049, .072)
        d = np.array([s * .62, -.16, .77])
        d /= np.linalg.norm(d)
        c0 = b - n * .035 + d * .034
        e1 = np.cross(d, [0, 1, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        an = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        rr = .0415 + .0022 * np.sin(an * 5 + s) + .0012 * np.sin(an * 11)
        c = c0 + np.outer(np.cos(an) * rr, e1) + np.outer(np.sin(an) * rr * .92, e2) - np.outer(.006 + .006 * np.sin(an * 3 + 1), d)
        v, f, _, _ = sweep(c, .0105, .0105, k=10, up=d, closed=True)
        o = mesh('collar', v, f, col, p['bone'])
        fix(o)
        set_uv(o, np.tile([[.5, .98]], (len(v), 1)))
        coll.append(o)
    # ---- teeth and gem
    bt = look.toon('M_teeth', '#f3e6c6', '#a598c6', '#6a5f9c', edge=.05, rim_w=.3, spec='#fffdf4', spec_pow=.95, cast_len=.5, grad=None)
    tv = teeth(p, bt, col)
    to = []
    for i, (v, f) in enumerate(tv):
        o = mesh(f'tooth_{i:02d}', v, f, col, bt)
        fix(o)
        to.append(o)
    gp, gn = at(p, 0, .0635)
    gm = look.toon('M_gem', '#ff4a4e', '#c01540', '#6c0834', edge=.05, rim=.3, spec='#ffe9d8', spec_pow=.90, glow=.25, normal='', cast=False)
    v, f = gem(gp + gn * .002, gn)
    ge = mesh('gem', v, f, col, gm, False)
    fix(ge)
    v, f = gem(gp - gn * .0035, gn, .0385, .0240)
    gs = mesh('gem_seat', v, f, col, look.toon('M_seat', '#e6b45c', '#9a4f44', '#552a3a', normal='', spec='#fff3c8', spec_pow=.9), False)
    fix(gs)
    # ---- shards: every piece grows from a seed and hardly crosses a crack
    out = []
    if shards:
        C = p['crack']
        seeds = [(-.052, .076), (-.041, .080), (-.012, .080), (.024, .074), (.066, .072), (-.080, .062), (-.052, .044), (-.008, .040), (.030, .046), (.074, .038), (.095, .040),
                 (-.092, .010), (-.072, -.004), (-.080, -.022), (-.034, -.024), (-.019, -.036), (.018, -.034), (.048, -.024), (.088, .000), (.004, .016)]
        N = len(V)
        E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])
        E = np.unique(np.sort(E, 1), axis=0)
        # rough cost makes jagged edges
        no = gauss(np.random.default_rng(3).normal(size=(60, 160)), 1.2)
        no /= no.std()
        ix = (np.clip((AZ[:, 1] - Z0) / (Z1 - Z0) * 59, 0, 59)).astype(int), (np.clip((AZ[:, 0] / (TH * R0) + 1) * 79.5, 0, 159)).astype(int)
        cost = np.exp(.55 * no[ix]) + 26 * (C < .55)
        nb = [[] for _ in range(N)]
        L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) * (cost[E[:, 0]] + cost[E[:, 1]]) / 2
        for (i, j2), l in zip(E.tolist(), L.tolist()):
            nb[i].append((j2, l))
            nb[j2].append((i, l))
        dist = np.full(N, 1e9)
        lab = np.full(N, -1)
        hp = []
        for s, (x, y) in enumerate(seeds):
            i = int(np.hypot(AZ[:, 0] - x, AZ[:, 1] - y).argmin())
            dist[i] = 0
            lab[i] = s
            hp.append((0., i))
        heapq.heapify(hp)
        dl = dist.tolist()
        ll = lab.tolist()
        while hp:
            d, i = heapq.heappop(hp)
            if d > dl[i]:
                continue
            for j2, l in nb[i]:
                if d + l < dl[j2]:
                    dl[j2] = d + l
                    ll[j2] = ll[i]
                    heapq.heappush(hp, (d + l, j2))
        lab = np.array(ll)
        fl = np.sort(lab[F], 1)[:, 1]
        # straighten the stairs of the grid along every break
        cnt = {}
        for q4, l in zip(F, fl):
            for i in q4:
                cnt.setdefault(int(i), set()).add(int(l))
        bd = np.zeros(N, bool)
        bd[[i for i, x in cnt.items() if len(x) > 1]] = True
        e = E[bd[E[:, 0]] & bd[E[:, 1]]]
        V, AZ = V.copy(), AZ.copy()
        for _ in range(5):
            for arr in (V, AZ):
                su, nn = np.zeros_like(arr), np.zeros(N)
                for i, j2 in ((0, 1), (1, 0)):
                    np.add.at(su, e[:, i], arr[e[:, j2]])
                    np.add.at(nn, e[:, i], 1)
                w = nn > 1
                arr[w] = .4 * arr[w] + .6 * su[w] / nn[w][:, None]
        attached = {}
        for i, o in enumerate(to):
            c = co(o).mean(0)
            k = int(np.linalg.norm(V - c - np.array([0, 0, .02]), axis=1).argmin())
            attached.setdefault(int(lab[k]), []).append(o)
        for o in coll:
            c = co(o).mean(0)
            attached.setdefault(int(lab[int(np.linalg.norm(V - c, axis=1).argmin())]), []).append(o)
        k = int(np.linalg.norm(V - gp, axis=1).argmin())
        attached.setdefault(int(lab[k]), []).extend([ge, gs])
        uv = p['cv'].uv(AZ)
        for s in range(len(seeds)):
            f = F[fl == s]
            if len(f) < 60:
                continue
            u = np.unique(f)
            mp = np.full(N, -1)
            mp[u] = np.arange(len(u))
            o = mesh(f'shard_{s:02d}', V[u], mp[f], col, [p['bone'], p['inner']])
            set_uv(o, uv[u])
            thick(o)
            bpy.context.view_layer.objects.active = o
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = me
            ex = []
            for q in attached.get(s, []):
                c = q.copy()
                c.data = q.data.copy()
                col.objects.link(c)
                ex.append(c)
            if ex:
                o = merge(f'shard_{s:02d}', [o] + ex, col)
            out.append(o)
        for h, nm in ((hl, 'shard_horn_l'), (hr, 'shard_horn_r')):
            c = h.copy()
            c.data = h.data.copy()
            c.name = nm
            col.objects.link(c)
            out.append(c)
        for o in out:
            c = co(o)
            m = (c.max(0) + c.min(0)) / 2
            setco(o, c - m)
            o.location = m
            look.outline(o, 1.7, blur=0, face=2)
            o.hide_render = True
            o.hide_viewport = True
    thick(sh)
    sh.modifiers.clear()
    sm = sh.modifiers.new('thick', 'SOLIDIFY')
    sm.thickness, sm.offset, sm.material_offset = .011, -1, 1
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(sh.evaluated_get(dg))
    sh.modifiers.clear()
    sh.data = me
    mk = merge('mask', [sh, hl, hr, ge, gs] + coll + to, col)
    group(mk, 'head', np.ones(len(mk.data.vertices)))
    # ---- darkness behind the holes and the eyes that burn in it
    an = np.linspace(-.95, .95, 22)
    zz = np.linspace(-.027, .034, 12)
    v = [(math.sin(x) * .067 * S, (AX - math.cos(x) * .067) * S + OFF[1], zc * S + OFF[2]) for zc in zz for x in an]
    f = [(j * 22 + i, j * 22 + i + 1, (j + 1) * 22 + i + 1, (j + 1) * 22 + i) for j in range(11) for i in range(21)]
    vo = mesh('mask_void', v, f, col, look.flat('M_void', '#150b28'))
    group(vo, 'head', np.ones(len(v)))
    ey = eyes(col)
    group(ey, 'head', np.ones(len(ey.data.vertices)))
    for o in (mk, vo, ey):
        o.modifiers.new('rig', 'ARMATURE').object = rig
        o.parent = rig
    look.outline(mk, 1.9, blur=0, face=2)
    return mk, vo, ey, out


def thick(o):
    s = o.modifiers.new('thick', 'SOLIDIFY')
    s.thickness, s.offset, s.material_offset, s.material_offset_rim = .011, -1, 1, 1


def eyes(col):
    """two flat almonds of light; brightness = value node 'eye_power' in material M_eye"""
    v, f, uv = [], [], []
    for s in (1, -1):
        c = np.array([s * .0365 * S, OFF[1] - .064 * S, OFF[2] + .0072 * S])
        w, h = .030, .024
        yaw = s * .42
        for (x, z) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(c + np.array([x * w * math.cos(yaw), abs(0) + x * w * math.sin(yaw) * s * s, z * h]))
            uv.append((x * s, z))
        o = len(v) - 4
        f.append((o, o + 1, o + 2, o + 3))
    m = bpy.data.materials.new('M_eye')
    m.use_nodes = True
    m.node_tree.nodes.clear()
    t = look.NT(m.node_tree)
    a = t.n('ShaderNodeUVMap', uv_map='art')
    x = t.n('ShaderNodeSeparateXYZ')
    t.l(a.outputs[0], x.inputs[0])
    X, Y = x.outputs[0], x.outputs[1]
    Y = t.m('SUBTRACT', Y, t.m('MULTIPLY', X, .30))                       # slant
    up = t.m('MULTIPLY', t.m('GREATER_THAN', Y, 0), .9)
    ax = t.m('POWER', t.m('ABSOLUTE', t.m('MULTIPLY', X, 1.75)), 1.7)
    ay = t.m('ABSOLUTE', t.m('MULTIPLY', Y, t.m('ADD', 3.6, up)))
    d = t.m('ADD', ax, ay)
    core = t.step(t.m('MULTIPLY', d, -1), -.55, .06)
    ring = t.step(t.m('MULTIPLY', d, -1), -1.0, .07)
    r2 = t.m('ADD', t.m('MULTIPLY', X, X), t.m('MULTIPLY', t.m('MULTIPLY', Y, Y), 1.8))
    halo = t.m('POWER', t.m('SUBTRACT', 1, r2, clamp=True), 2.6)
    pw = t.n('ShaderNodeValue')
    pw.name = 'eye_power'
    pw.outputs[0].default_value = 1.
    col1 = t.mix(core, look.lin('#ffb52e'), look.lin('#fffbd0'))
    col1 = t.mix(ring, look.lin('#ff7a1e'), col1)
    em = t.n('ShaderNodeEmission')
    t.put(em.inputs[0], col1)
    t.put(em.inputs[1], t.m('MULTIPLY', pw.outputs[0], t.m('ADD', .9, t.m('MULTIPLY', core, .9))))
    al = t.m('MULTIPLY', t.m('MAXIMUM', ring, t.m('MULTIPLY', halo, .50)), t.m('MULTIPLY', pw.outputs[0], 2.0, clamp=True), clamp=True)
    tr = t.n('ShaderNodeBsdfTransparent')
    mx = t.n('ShaderNodeMixShader')
    t.put(mx.inputs[0], al)
    t.l(tr.outputs[0], mx.inputs[1])
    t.l(em.outputs[0], mx.inputs[2])
    o = t.n('ShaderNodeOutputMaterial')
    t.l(mx.outputs[0], o.inputs[0])
    ob = mesh('mask_eyes', v, f, col, m, False)
    set_uv(ob, uv)
    return ob
