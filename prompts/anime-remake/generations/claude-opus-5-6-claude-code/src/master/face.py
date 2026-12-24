"""face.py - the old man: head with painted lines, drawn eyes, brows; hands and feet"""
from kit import *
from canvas import *
SH = dict(mh.MASTER)
SH.update({
 'head/head-age-incr':.55,'head/head-rectangular':.3,'head/head-scale-horiz-incr':.25,
 'nose/nose-hump-incr':.5,'nose/nose-scale-vert-incr':.2,'nose/nose-scale-depth-incr':.25,'nose/nose-scale-horiz-incr':.4,'nose/nose-volume-incr':.5,'nose/nose-width1-incr':.3,
 'mouth/mouth-angles-up':.45,'mouth/mouth-laugh-lines-in':.8,
 'cheek/l-cheek-bones-incr':.55,'cheek/r-cheek-bones-incr':.55,'cheek/l-cheek-volume-incr':.3,'cheek/r-cheek-volume-incr':.3,
 'eyebrows/eyebrows-trans-forward':.4,'eyebrows/eyebrows-trans-up':.45,'eyebrows/eyebrows-angle-down':.15,
 'chin/chin-prominent-incr':.3,
 'neck/measure-neck-circ-incr':.3})
for s in 'lr':
    SH.update({f'eyes/{s}-eye-scale-incr':1.0,f'eyes/{s}-eye-height2-incr':.75,f'eyes/{s}-eye-height1-incr':.3,f'eyes/{s}-eye-height3-incr':.3,f'eyes/{s}-eye-bag-incr':.5,f'eyes/{s}-eye-corner2-down':.25,f'eyes/{s}-eye-eyefold-down':.35,
      f'hands/{s}-hand-scale-incr':.75,f'hands/{s}-hand-fingers-diameter-incr':.35,f'hands/{s}-hand-fingers-length-incr':.2})
H = 2.25
EZ = 1.40           # the eyes are drawn this much larger than nature


def eye_centres():
    Pt, s = mh.points(SH, H)
    G = mh._obj()['groups']
    return {k: (Pt[G[f'joint-{k}-eye']].mean(0), (np.ptp(Pt[G[f'helper-{k}-eye']], axis=0) / 2)) for k in 'lr'}


def warp(p, ec):
    p = p.copy()
    for k, (c, q) in ec.items():
        d = p - c
        r = np.hypot(d[:, 0], d[:, 2])
        w = smooth(.050, .022, r) * smooth(.05, .0, d[:, 1])
        p += d * np.array([EZ - 1, .55 * (EZ - 1), EZ - 1]) * w[:, None]
    return p


U = 'expression/units/caucasian/'
KEYS = {
    'blink_l': {U + 'eye-left-closure': 1}, 'blink_r': {U + 'eye-right-closure': 1},
    'wide': {U + 'eye-left-opened-up': 1, U + 'eye-right-opened-up': 1, U + 'eyebrows-left-up': .5, U + 'eyebrows-right-up': .5, U + 'eyebrows-left-inner-up': .6, U + 'eyebrows-right-inner-up': .6},
    'squint': {U + 'eye-left-slit': 1, U + 'eye-right-slit': 1},
    'brow_down': {U + 'eyebrows-left-down': 1, U + 'eyebrows-right-down': 1},
    'brow_up': {U + 'eyebrows-left-up': 1, U + 'eyebrows-right-up': 1},
    'brow_inner': {U + 'eyebrows-left-inner-up': 1, U + 'eyebrows-right-inner-up': 1},
    'jaw': {U + 'mouth-open': 1}, 'smile': {U + 'mouth-corner-puller': 1},
    'snarl': {U + 'mouth-upward-retraction': 1, U + 'nose-left-elevation': .6, U + 'nose-right-elevation': .6},
    'grit': {U + 'mouth-retraction': 1, U + 'mouth-part-later': .8},
    'press': {U + 'mouth-compression': 1},
    'kind': {U + 'mouth-corner-puller': 1.0, U + 'eye-left-slit': .12, U + 'eye-right-slit': .12, U + 'eyebrows-left-extern-up': .25, U + 'eyebrows-right-extern-up': .25,
             'cheek/l-cheek-trans-up': .8, 'cheek/r-cheek-trans-up': .8, 'cheek/l-cheek-volume-incr': .5, 'cheek/r-cheek-volume-incr': .5},
}
SKIN = ('#bd8055', '#8a4f4c', '#5b2c44')
AY = -.06
AR = .115


def cyl(p):
    return np.stack([AR * np.arctan2(p[:, 0], -(p[:, 1] - AY)), p[:, 2]], 1)


class Front:
    """draw with plain front coordinates (x, z): the point is looked up on the face"""
    def __init__(self, v, f):
        self.t = bvh(v, f)

    def p(self, x, z):
        h = self.t.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0)))
        return np.array(h[0]) if h[0] is not None else np.array([x, -.1, z])

    def a(self, pts, m=1):
        return cyl(np.array([self.p(x * m, z) for x, z in spline(pts, 14)]))


def lids(fr, c):
    """upper and lower edge of the eye opening, from his nose side outwards"""
    s = np.sign(c[0])
    up, lo = [], []
    for u in np.linspace(-.034, .036, 71):
        x = c[0] + s * u
        zs = np.linspace(c[2] - .022, c[2] + .022, 89)
        y = np.array([fr.p(x, z)[1] for z in zs])
        deep = y > c[1] - .0145                 # behind the lids
        if deep.sum() < 3:
            continue
        i = np.nonzero(deep)[0]
        mid = i[np.abs(zs[i] - c[2]).argmin()]
        a = b = mid
        while a > 0 and deep[a - 1]:
            a -= 1
        while b < 88 and deep[b + 1]:
            b += 1
        if a > 0:
            lo.append(fr.p(x, zs[a - 1]))
        if b < 88:
            up.append(fr.p(x, zs[b + 1]))
    return np.array(up), np.array(lo)


def head_art(fr, L, c):
    z = lambda q: q
    cv = Canvas((-.30, 1.90, .30, 2.27), 2560)
    S = lambda pts, w, tp=(0, 0), m=1, ch=0, pk=.5, val=1.: cv.stroke(fr.a(pts, m), w, ch=ch, taper=tp, peak=pk, val=val)
    r = np.random.default_rng(2)
    ex, ez = abs(c['l'][0][0]), c['l'][0][2]
    for m in (1, -1):
        j = lambda: r.uniform(-.0012, .0012)
        # forehead: long, broken in the middle, each its own wave
        for k, (zz, x0, x1, w) in enumerate(((2.168, .006, .062, .0024), (2.181, .010, .056, .0021), (2.194, .004, .046, .0018))):
            S([(x0, zz - .003 + j()), (x0 + .018, zz + .003 + j()), ((x0 + x1) / 2 + .008, zz + .001 + j()), (x1, zz - .006 + j())], w, m=m)
        S([(.0065, 2.129), (.0085, 2.140), (.0070, 2.152)], .0014, m=m, tp=(.2, 0))
        # crow's feet
        ox = ex + .0335
        for a, l, w in ((.50, .020, .0016), (.12, .025, .0020), (-.25, .024, .0019), (-.62, .019, .0015)):
            S([(ox + .002, ez - .003 + a * .008), (ox + .002 + l * .5, ez - .003 + a * .008 + a * l * .42 + .001), (ox + l, ez - .003 + a * .008 + a * l)], w, m=m, tp=(.5, 0), pk=.2)
        # lid crease and the two bags
        up, lo = L['l' if m > 0 else 'r']
        q = up[np.argsort(np.abs(up[:, 0]))]
        n = len(q)
        cr = [(abs(q[int(t * (n - 1))][0]) + dx, q[int(t * (n - 1))][2] + dz) for t, dx, dz in ((.10, -.001, .006), (.35, 0, .0085), (.65, .001, .0085), (.92, .004, .005), (1, .010, -.002))]
        S(cr, .0021, m=m, tp=(0, 0))
        q = lo[np.argsort(np.abs(lo[:, 0]))]
        n = len(q)
        S([(abs(q[int(t * (n - 1))][0]), q[int(t * (n - 1))][2] - .0006) for t in (.25, .5, .75, 1)], .0015, m=m, tp=(0, .2), pk=.7)
        S([(ex - .022, ez - .021), (ex - .006, ez - .030), (ex + .012, ez - .0295), (ex + .026, ez - .021)], .0021, m=m, pk=.4)
        S([(ex - .014, ez - .034), (ex + .002, ez - .041), (ex + .020, ez - .037)], .0015, m=m)
        # laugh lines
        S([(.0300, 2.046), (.0420, 2.034), (.0510, 2.014), (.0525, 1.992), (.0480, 1.976)], .0036, m=m, tp=(.25, 0), pk=.35)
        S([(.0600, 2.036), (.0675, 2.016), (.0655, 1.994)], .0020, m=m)
        S([(.0400, 2.012), (.0430, 2.004), (.0415, 1.995)], .0020, m=m)
        S([(.0780, 2.055), (.0830, 2.035), (.0800, 2.012)], .0016, m=m)
        # nose
        S([(.0215, 2.030), (.0300, 2.033), (.0310, 2.045), (.0245, 2.053)], .0022, m=m, tp=(.1, 0), pk=.4)
        S([(.0060, 2.0215), (.0125, 2.0245), (.0185, 2.0225)], .0040, m=m)
        S([(.0050, 2.112), (.0110, 2.106), (.0135, 2.098)], .0014, m=m)
    S([(-.007, 2.116), (0, 2.1135), (.008, 2.1165)], .0019)
    S([(-.005, 2.1095), (.001, 2.1075), (.007, 2.110)], .0014)
    # the mouth: a line in the seam of the lips, found as the deepest place
    xs = np.linspace(-.0335, .0335, 15)
    zz_ = np.linspace(1.990, 2.018, 57)
    seam = []
    for x in xs:
        y = np.array([fr.p(x, q)[1] for q in zz_])
        y = y - np.interp(zz_, [zz_[0], zz_[-1]], [y[0], y[-1]])
        seam.append(zz_[y.argmax()])
    seam = np.array(seam)
    seam = np.clip(seam, np.median(seam) - .0012, np.median(seam) + .0012) + .0016 * (xs / .0335) ** 2
    for _ in range(3):
        seam[1:-1] = (seam[:-2] + 2 * seam[1:-1] + seam[2:]) / 4
    print('seam', seam.round(4)[::3])
    S([(x, q) for x, q in zip(xs[::2], seam[::2])], .0034, tp=(.25, .25))
    S([(-.013, seam[7] - .0105), (0, seam[7] - .0120), (.013, seam[7] - .0105)], .0022)
    # scar from the brow over his right cheek: pale skin, thin dark edge
    sc = [(-.0700, 2.150), (-.0760, 2.128), (-.0745, 2.100), (-.0690, 2.072), (-.0620, 2.052)]
    S(sc, .0056, ch=1, val=.85)
    S([(x + .0024, zz) for x, zz in sc], .0013)
    for t in (.62, .74, .86):
        i = 2 + int((t - .5) * 4)
        x, zz = sc[i]
        S([(x - .006, zz + .001 - t * .004), (x + .007, zz - .002 - t * .004)], .0013)
    # warm nose and cheeks
    yy, xx = np.mgrid[0:cv.h:4, 0:cv.w:4].astype(np.float32)
    aa, zz = xx / cv.s + cv.box[0], yy / cv.s + cv.box[1]
    g = lambda x, zc, sx, sz: np.exp(-((np.abs(aa) - x) / sx) ** 2 - ((zz - zc) / sz) ** 2)
    tone = .75 * g(0, 2.032, .022, .016) + .55 * g(.052, 2.055, .022, .015)
    cv.a[..., 2] = np.kron(np.clip(tone, 0, 1), np.ones((4, 4), np.float32))[:cv.h, :cv.w]
    return cv


def smile(q, V, ec):
    """what the shape targets cannot do: apples of the cheeks, lower lids pushed up into arcs, corners of the mouth out and up"""
    q = q.copy()
    ax = np.abs(V[:, 0])
    sg = np.sign(V[:, 0])
    fr = smooth(-.08, -.13, V[:, 1])
    g = lambda x, z, sx, sz: np.exp(-((ax - x) / sx) ** 2 - ((V[:, 2] - z) / sz) ** 2) * fr
    c = g(.053, 2.052, .020, .017)
    q += np.stack([sg * c * .0035, -c * .0100, c * .0075], 1)
    m = g(.040, 2.002, .013, .012)
    q += np.stack([sg * m * .0050, m * .0020, m * .0075], 1)
    ex, ez = abs(ec['l'][0][0]), ec['l'][0][2]
    low = g(ex + .003, ez - .014, .023, .0095) * (V[:, 2] < ez - .002)
    q[:, 2] += low * .0095
    q[:, 1] -= low * .0010
    return q


def bindto(pts, tree, V, F):
    """each point -> triangle corner ids and weights, plus its fixed distance vector"""
    from mathutils.interpolate import poly_3d_calc
    I, W, D = [], [], []
    for p in pts:
        c, n, k, d = tree.find_nearest(Vector(p))
        q = F[k]
        w = poly_3d_calc([Vector(V[i]) for i in q], c)
        w = np.array(w)
        o = (w[:, None] * V[list(q)]).sum(0)
        I.append(list(q) + [q[0]] * (4 - len(q)))
        W.append(list(w) + [0] * (4 - len(q)))
        D.append(p - o)
    return np.array(I), np.array(W), np.array(D)


def head(B, col):
    """B: naked body. returns the face object with every shape key"""
    ec = eye_centres()
    raw = B.v.copy()
    V = warp(raw, ec)
    F = B.f
    fr = Front(V, F)
    L = {k: lids(fr, ec[k][0]) for k in 'lr'}
    keep = (raw[:, 2] > 1.90) & (B.arm < .02)
    use = np.array([all(keep[i] for i in q) for q in F])
    FF = [q for q, u in zip(F, use) if u]
    ids = np.unique(np.concatenate([list(q) for q in FF]))
    mp = np.full(len(V), -1)
    mp[ids] = np.arange(len(ids))
    s = B.ob['mh_scale']
    KV = {}
    for k, mix in KEYS.items():
        q = raw.copy()
        for path, w in mix.items():
            i, d = mh.target(path)
            m = i < len(q)
            q[i[m]] += mh._z_up(d[m]) * .1 * s * w
        q = warp(q, ec)
        if k == 'kind':
            q = smile(q, V, ec)
        KV[k] = q
    # ---- extra pieces that ride on the skin
    ex = []            # (v, f, material index, kind)
    r = np.random.default_rng(12)
    for k in 'lr':
        up, lo = L[k]
        m = 1 if k == 'l' else -1
        q = up[np.argsort(np.abs(up[:, 0]))]
        q = q[::4] if len(q) > 20 else q
        end = q[-1] + np.array([m * .0065, .004, -.0035])
        c = catmull(np.vstack([q, end]), 26) + np.array([0, -.0016, .0002])
        t = np.linspace(0, 1, 26)
        w = .00235 * np.clip(np.sin(np.pi * (t * .80 + .10)) ** .6 * np.interp(t, [0, .4, .85, 1], [.55, 1, 1.05, .15]), .08, 2)
        ex.append((*sweep(c, w, w * .7, k=8, up=(0, -1, 0))[:2], 1))
        # brow: bushy, long hairs flying outwards
        for i in range(17):
            a = i / 16
            x = .014 + a * .060
            zz = 2.1440 + .0085 * math.sin(a * 2.3) - .005 * a ** 2 + r.uniform(-.0018, .0018)
            p = fr.p(m * x, zz)
            l = (.026 + .020 * a) * r.uniform(.85, 1.2)
            up_ = np.array([m * (.20 + .62 * a), 0, 1.0 - .72 * a + r.uniform(-.12, .12)])
            up_ /= np.linalg.norm(up_)
            tt = np.linspace(0, 1, 8)
            c = p + np.outer(tt * l, up_) + np.outer(-np.sin(tt * np.pi * .8) * .0085 - .0015, [0, 1, 0]) + np.outer(-tt ** 2 * l * (.10 + .22 * a), [0, 0, 1]) - up_ * .006
            for h in range(1, 8):
                sf = fr.p(c[h, 0], c[h, 2])[1]
                c[h, 1] = min(c[h, 1], sf - .003)
            import robe
            v, f, _, _ = robe.lock(c, .0056 * r.uniform(.85, 1.2), .0032, (0, -1, 0))
            ex.append((v, f, 2))
    n0 = len(ids)
    base = [V[ids]]
    keys = {k: [q[ids]] for k, q in KV.items()}
    faces = [tuple(int(mp[i]) for i in q) for q in FF]
    mi = [0] * len(faces)
    o = n0
    for v, f, mat in ex:
        # every lock is carried by its root, the lid line by the skin under each point
        if mat == 2:
            I, W, D = bindto(v[:8], fr.t, V, F)
            for k, q in KV.items():
                dl = ((q[I] - V[I]) * W[..., None]).sum(1).mean(0)
                keys[k].append(v + dl)
        else:
            I, W, D = bindto(v, fr.t, V, F)
            for k, q in KV.items():
                keys[k].append((q[I] * W[..., None]).sum(1) + D)
        base.append(v)
        faces += [tuple(x + o for x in q[::-1]) for q in f]
        mi += [mat] * len(f)
        o += len(v)
    base = np.vstack(base)
    cv = head_art(fr, L, ec)
    im = cv.image('face_art')
    c2 = Canvas(cv.box, 1536)
    S2 = lambda pts, w, m, tp=(0, 0), pk=.5: c2.stroke(fr.a(pts, m), w, taper=tp, peak=pk)
    ex_, ez_ = abs(ec['l'][0][0]), ec['l'][0][2]
    for m in (1, -1):
        S2([(ex_ - .020, ez_ - .0165), (ex_ + .002, ez_ - .0215), (ex_ + .026, ez_ - .0150)], .0026, m)          # lid pushed up by the cheek
        S2([(ex_ + .030, ez_ - .020), (ex_ + .044, ez_ - .025), (ex_ + .056, ez_ - .020)], .0021, m, (.3, 0), .2)
        S2([(ex_ + .034, ez_ - .010), (ex_ + .049, ez_ - .012), (ex_ + .061, ez_ - .005)], .0021, m, (.3, 0), .2)
        S2([(.0395, 2.0085), (.0440, 2.0035), (.0440, 1.9965)], .0034, m, (.2, 0), .4)                            # dimple at the corner of the mouth
        S2([(.0360, 2.0035), (.0415, 2.0055)], .0030, m, (.6, 0), .3)
    im2 = c2.image('face_smile')
    base_tex = art(im, ('#5a2530', '#3a1730'), second=('#e6a98a', '#b87870'), tone=('#c4614a', '#96403f'), tone_a=.55)

    def ftex(t, c, f):
        c = base_tex(t, c, f)
        u = t.n('ShaderNodeUVMap', uv_map='art')
        x = t.n('ShaderNodeTexImage', image=im2, interpolation='Cubic', extension='EXTEND')
        t.l(u.outputs[0], x.inputs[0])
        s_ = t.n('ShaderNodeSeparateColor')
        t.l(x.outputs[0], s_.inputs[0])
        v = t.n('ShaderNodeValue')
        v.name = 'smile_lines'
        return t.mix(t.m('MULTIPLY', s_.outputs[0], v.outputs[0], clamp=True), c, t.mix(f, look.lin('#3a1730'), look.lin('#5a2530')))
    sk = look.toon('M_face', *SKIN, edge=.02, soft=.010, deep_edge=-.80, rim_w=.36, cast_len=.6, bounce=.20,
                   tex=ftex)
    ln = look.flat('M_lid', '#2a1226')
    br = look.toon('M_brow', P['beard'], '#bdb4dc', '#8a82bd', edge=-.05, cast=False, rim_w=.35)
    ob = mesh('master_face', base, faces, col, [sk, ln, br])
    ob.data.polygons.foreach_set('material_index', mi)
    set_uv(ob, cv.uv(cyl(base)))
    ob.shape_key_add(name='Basis', from_mix=False)
    for k, q in keys.items():
        b = ob.shape_key_add(name=k, from_mix=False)
        b.data.foreach_set('co', np.vstack(q).ravel())
        b.slider_min, b.slider_max, b.value = -1., 1.5, 0.
    dr = sk.node_tree.nodes['smile_lines'].outputs[0].driver_add('default_value').driver
    dr.type = 'AVERAGE'
    va = dr.variables.new()
    va.targets[0].id_type = 'KEY'
    va.targets[0].id = ob.data.shape_keys
    va.targets[0].data_path = 'key_blocks["kind"].value'
    R = np.zeros((len(base), len(B.names)))
    R[:n0] = B.W[ids]
    R[n0:, B.names.index('head')] = 1
    lw = np.ones(len(base))
    lw[:n0] = 1 - .45 * smooth(-.10, -.16, base[:n0, 1])
    lw[n0:] = .55
    attr(ob, 'lw', lw)
    nb = np.zeros(len(base))
    nb[:n0] = .85
    attr(ob, 'nb', nb)
    # ---- eyeballs with bones of their own
    es = []
    for k in 'lr':
        c, q = ec[k]
        rad = q[2] * EZ
        cc = c + np.array([0, .0045, 0])
        an = np.linspace(0, np.pi, 25)
        v, uv = [], []
        for a in an:
            for b in np.linspace(0, 2 * np.pi, 40, endpoint=False):
                d = np.array([math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b)])
                v.append(cc + d * rad)
                uv.append((d[0] * (1 if a < 1.6 else 9), d[2]))
        e = mesh('eye_' + k, v, grid_faces(25, 40), col, eye_mat())
        fix_(e)
        set_uv(e, uv)
        group(e, 'eye_' + k, np.ones(len(v)))
        e['centre'] = [float(x) for x in cc]
        es.append(e)
    return ob, R, es, ec


def grid_faces(nr, nc):
    return [(j * nc + i, j * nc + (i + 1) % nc, (j + 1) * nc + (i + 1) % nc, (j + 1) * nc + i) for j in range(nr - 1) for i in range(nc)]


def fix_(ob):
    import robe
    robe.fix(ob)


def eye_mat():
    m = bpy.data.materials.get('M_eyeball')
    if m:
        return m

    def tex(t, c, f):
        u = t.n('ShaderNodeUVMap', uv_map='art')
        x = t.n('ShaderNodeSeparateXYZ')
        t.l(u.outputs[0], x.inputs[0])
        X, Y = x.outputs[0], x.outputs[1]

        def disc(cx, cy, r, soft=.02, sy=1.):
            a = t.m('SUBTRACT', X, cx)
            b = t.m('DIVIDE', t.m('SUBTRACT', Y, cy), sy)
            d = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', a, a), t.m('MULTIPLY', b, b)))
            return t.m('SUBTRACT', 1, t.step(d, r, soft))
        R = .50
        ir = t.mix(t.step(Y, -.02, .26), look.lin('#a9d3e2'), look.lin('#4c7496'))         # bright below, deep above
        c = t.mix(disc(0, 0, R), c, look.lin('#26304f'))
        c = t.mix(disc(0, 0, R - .055), c, ir)
        c = t.mix(t.m('MULTIPLY', disc(0, -.24, .30, .08, .62), .85), c, look.lin('#d8f0ee'))
        c = t.mix(disc(0, 0, .225), c, look.lin('#33506f'))
        c = t.mix(disc(0, 0, .19), c, look.lin('#120f26'))
        sh = t.step(t.m('ADD', Y, t.m('MULTIPLY', t.m('MULTIPLY', X, X), .25)), .36, .03)       # shadow of the lid
        c = t.mix(t.m('MULTIPLY', sh, .48), c, look.lin('#4a3566'))
        c = t.mix(disc(-.19, .20, .135, .015, 1.2), c, look.lin('#ffffff'))
        c = t.mix(disc(.20, -.23, .070, .015), c, look.lin('#ffffff'))
        return c
    return look.toon('M_eyeball', '#fff8ee', '#dccfe0', None, edge=-.35, soft=.05, rim=0, cast=False, bounce=0, tex=tex, normal='')


# ---------------------------------------------------------------- hands and feet
def limb(B, col, name, sel):
    use = [q for q in B.f if all(sel[i] for i in q)]
    ids = np.unique(np.concatenate([list(q) for q in use]))
    mp = np.full(len(B.v), -1)
    mp[ids] = np.arange(len(ids))
    ob = mesh(name, B.v[ids], [tuple(int(mp[i]) for i in q) for q in use], col)
    return ob, B.W[ids]


def hands(B, col):
    out = []
    for sd in 'lr':
        n = B.names
        sel = np.zeros(len(B.v))
        for k, nm in enumerate(n):
            if nm.endswith('_' + sd) and any(q in nm for q in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')):
                sel += B.W[:, k]
        ha, hb = B.bone[f'lowerarm_{sd}'][0], B.bone[f'hand_{sd}'][0]
        fd = (hb - ha) / np.linalg.norm(hb - ha)
        sel = (sel > .5) | ((B.arm > .5) & (np.sign(B.v[:, 0]) == (1 if sd == 'l' else -1)) & ((B.v - hb) @ fd > -.05))
        ob, W = limb(B, col, 'hand_' + sd, sel)
        v = co(ob)
        b = {k: B.bone[f'{k}_{sd}'] for k in ['hand'] + [f'{f}_0{i}' for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for i in (1, 2, 3)]}
        w = b['hand'][0]
        f = b['middle_01'][0] - w
        f /= np.linalg.norm(f)
        l = b['index_01'][0] - b['pinky_01'][0]
        l -= f * (l @ f)
        l /= np.linalg.norm(l)
        nrm = np.cross(f, l) * (1 if sd == 'l' else -1)            # out of the back of the hand
        # check the direction with the curl of the fingers: tips bend towards the palm
        tip = b['middle_03'][1] - b['middle_01'][0]
        if tip @ nrm > 0:
            nrm = -nrm
        # knuckles and tendons stand out
        ob.data.update()
        N = np.array([x.normal for x in ob.data.vertices])
        back = np.clip(N @ nrm, 0, 1)
        for fn in ('index', 'middle', 'ring', 'pinky'):
            for j, am in ((1, .0042), (2, .0030), (3, .0018)):
                d = np.linalg.norm(v - b[f'{fn}_0{j}'][0], axis=1)
                v += N * (back * am * np.exp(-(d / .013) ** 2))[:, None]
            a, c = w + (b[f'{fn}_01'][0] - w) * .25, b[f'{fn}_01'][0]
            t = np.clip((v - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
            d = np.linalg.norm(v - a - t[:, None] * (c - a) - nrm * ((v - a) @ nrm)[:, None], axis=1)
            v += N * (back * .0030 * np.exp(-(d / .0050) ** 2) * (t > 0) * (t < 1))[:, None]
        setco(ob, v)
        pl = lambda p: np.stack([(p - w) @ l, (p - w) @ f], -1)
        J = {k: (pl(q[0]), pl(q[1])) for k, q in b.items()}
        # canvas: left half back of the hand, right half palm
        W2 = .20
        cv = Canvas((-.10, -.10, .30, .26), 1800)
        r = np.random.default_rng(3)
        off = np.array([W2, 0])
        for fn in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for j in (2, 3):
                p = J[f'{fn}_0{j}'][0]
                d = J[f'{fn}_0{j}'][1] - p
                d /= np.linalg.norm(d)
                sdv = np.array([-d[1], d[0]])
                ww = .0078 if j == 2 else .0066
                for q, k in ((-.0042, .75), (0, 1), (.0042, .8)):                       # wrinkles over the joint
                    a = p + d * q
                    cv.stroke([a - sdv * ww * k, a + d * .0016 * np.sign(q + .0001), a + sdv * ww * k], .0011)
                for q, k in ((-.0012, 1.05), (.0016, .8)):
                    a = p + d * (q - .002) + off
                    cv.stroke([a - sdv * ww * k, a - d * .0010, a + sdv * ww * k], .0013)
            p, q = J[f'{fn}_03']
            d = (q - p)
            L = np.linalg.norm(d)
            d /= L
            sdv = np.array([-d[1], d[0]])
            if fn != 'thumb':                                                             # nail
                a, hw, hl = p + d * L * .60, .0058 if fn != 'pinky' else .0048, L * .30
                sh = [a - sdv * hw * .82 - d * hl * .75, a - d * hl * 1.0, a + sdv * hw * .82 - d * hl * .75, a + sdv * hw + d * hl * .6, a + d * hl * 1.05, a - sdv * hw + d * hl * .6]
                cv.fill(sh, ch=1)
                cv.stroke(np.array(sh + sh[:1]), .0010, taper=(1, 1))
                p1 = J[f'{fn}_01'][0]
                a = p1 * .22
                cv.stroke([a, a + (p1 - a) * .5 + sdv * .001, p1 - (p1 - a) * .14], .0013)
                for q in (-1, 1):
                    cv.stroke([p1 - d * .004 + sdv * q * .0105, p1 + d * .002 + sdv * q * .0085, p1 + d * .007 + sdv * q * .0060], .0012)
                a = p1 + d * .021 + off
                cv.stroke([a - sdv * .008, a - d * .001, a + sdv * .008], .0014)
        I, M, R_, K = (J[k + '_01'][0] for k in ('index', 'middle', 'ring', 'pinky'))
        th = J['thumb_01'][0]
        o = off
        cv.stroke([o + I + (.009, -.016), o + I * .72 + (-.002, .0), o + I * .42 + (-.010, 0), o + (.004, .004)], .0022, taper=(.2, 0), peak=.3)     # life
        cv.stroke([o + I + (.007, -.019), o + (I + M) / 2 * .72, o + (R_ * .62), o + K * .42 + (-.004, 0)], .0019, taper=(.2, 0))                      # head
        cv.stroke([o + (I + M) / 2 + (.0, -.012), o + M + (0, -.022), o + R_ + (0, -.022), o + K + (-.010, -.018)], .0020, taper=(0, .2))            # heart
        cv.stroke([o + M * .75, o + M * .5 + (-.004, 0), o + M * .22 + (-.003, 0)], .0012)
        for q in (0, .006):
            cv.stroke([o + (-.024, -.006 - q), o + (0, -.003 - q), o + (.024, -.008 - q)], .0013)
        # veins on the back
        cv.stroke([(.010, -.03), (.014, 0), I * .45 + (-.004, 0), (I + M) / 2 * .8], .0010)
        cv.stroke([(-.012, -.02), R_ * .4 + (.004, 0), (R_ + K) / 2 * .8], .0010)
        im = cv.image('hand_art_' + sd)
        nf = np.array([p.normal for p in ob.data.polygons])
        uv = []
        q = pl(v)
        for p in ob.data.polygons:
            h = nf[p.index] @ nrm < -.05
            for i in p.vertices:
                uv.append(q[i] + (off if h else 0))
        set_uv(ob, cv.uv(np.array(uv)))
        m = look.toon('M_hand_' + sd, *SKIN, edge=.05, deep_edge=-.62, rim_w=.34, cast_len=.8, bounce=.22,
                      tex=art(im, ('#5a2530', '#3a1730'), second=('#e2b08e', '#b07a78')))
        ob.data.materials.append(m)
        out.append((ob, W))
    return out


def feet(B, col, skin, wrap):
    n = B.names
    sel = B.W[:, [n.index(k) for k in ('foot_l', 'foot_r', 'ball_l', 'ball_r')]].sum(1) > .25
    ob, W = limb(B, col, 'feet', sel)
    v = co(ob)
    # cloth up to the toes: a slightly swollen foot, toes stay bare
    ys = {s: B.bone['ball_' + s][0][1] for s in 'lr'}
    toe = v[:, 1] < ys['l'] - .022
    ob.data.update()
    N = np.array([x.normal for x in ob.data.vertices])
    st = np.sin((v[:, 1] * 1.0 + v[:, 2] * .8) * 2 * np.pi / .030)
    v += N * (np.where(toe, 0, .0055 + .0016 * st))[:, None] * (v[:, 2] > .004)[:, None]
    v[:, 2] = np.maximum(v[:, 2], .001)
    setco(ob, v)
    ob.data.materials.append(wrap)
    ob.data.materials.append(skin)
    ob.data.polygons.foreach_set('material_index', [1 if all(toe[i] for i in p.vertices) else 0 for p in ob.data.polygons])
    return ob, W
