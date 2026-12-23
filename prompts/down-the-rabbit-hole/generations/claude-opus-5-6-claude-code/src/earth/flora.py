"""Daisies, grass, roots, soil: materials and generators shared by the mouth and the small pieces."""
from ertlib import *


# ---------- materials ----------
def soilmat(name='ERT_soil', scale=1., hero=True):
    m = NT(name); ob = m.coord('Object', scale); p = m.paint()
    a = m.hsv(m.img(T('brown_mud_02', 'diff', '4k'), m.coord('Object', .77 * scale), proj='BOX'), .492, 1.35, 2.3)
    b = m.hsv(m.img(T('excavated_soil_wall', 'diff', '4k'), m.coord('Object', .5 * scale, loc=(.3, .1, .7)), proj='BOX'), .502, .72, 1.65)
    big = m.noise(ob, 2.3, 4, .6)
    f = m.math('ADD', p[0], m.math('MULTIPLY_ADD', big, 1.4, -.7), clamp=True)
    c = m.mix(f, a, b)
    # layered ground lower down: paint y runs from 0 at 3 m to -1 at 7 m. buried topsoil, gravel, sand, chalk rubble, clay,
    # and at the end the darker tone of the director's own wall below
    st = m.math('MULTIPLY', p[1], -1., clamp=True)
    c = m.mix(1., c, m.ramp(st, [(0, (1, 1, 1)), (.10, (1, 1, 1)), (.125, (.36, .33, .31)), (.205, (.46, .41, .37)), (.225, (.95, .93, .90)), (.275, (1.05, 1., .94)), (.295, (1.22, 1.02, .80)), (.375, (1.02, .84, .68)), (.395, (1.75, 1.75, 1.72)), (.465, (1.55, 1.52, 1.46)), (.485, (.62, .52, .44)), (.60, (.72, .60, .50)), (.72, (.50, .45, .41)), (.90, (.33, .30, .28))]), 'MULTIPLY')
    # humus just under the turf
    c = m.mix(m.math('MULTIPLY', p[1], .80), c, m.mix(1., c, (.62, .54, .47), 'MULTIPLY'))
    # crumb to crumb colour change and pale chalk dust
    cr = m.noise(ob, 95, 2, .6)
    c = m.mix(.8, c, m.ramp(cr, [(.3, .72), (.7, 1.3)]), 'MULTIPLY')
    ck = m.math('MULTIPLY', m.ramp(m.noise(ob, 60, 5, .75), [(.63, 0), (.70, 1)]), m.math('MULTIPLY', f, .5))
    c = m.mix(ck, c, (.42, .39, .33))
    wet = m.ramp(m.noise(ob, 1.7, 3, .6, 0), [(.42, 0), (.60, 1)])
    c = m.mix(m.math('MULTIPLY', wet, .6), c, m.mix(1., c, (.56, .50, .46), 'MULTIPLY'))
    c = m.mix(p[2], c, (.004, .003, .002))
    h1 = m.img(T('brown_mud_02', 'disp', '4k'), m.coord('Object', .77 * scale), True, 'BOX')
    h2 = m.img(T('excavated_soil_wall', 'disp', '4k'), m.coord('Object', .5 * scale, loc=(.3, .1, .7)), True, 'BOX')
    h = m.math('ADD', m.mixf(f, h1, h2), m.math('MULTIPLY', m.noise(ob, 260, 4, .7), .22))
    ro = m.mixf(wet, .92, m.ramp(cr, [(.35, .17), (.7, .52)]))
    return m.done(c, ro, m.bump(h, 1., .022 / scale), .6)


def stonemat(name, a, b, cortex=None, rough=.7):
    m = NT(name); ob = m.coord('Object'); n = m.noise(ob, 28, 5, .65)
    c = m.mix(m.ramp(n, [(.35, 0), (.65, 1)]), a, b)
    if cortex:
        c = m.mix(m.ramp(m.noise(ob, 13, 3, .6), [(.47, 0), (.52, 1)]), c, cortex)
    d = m.ramp(m.noise(ob, 22, 5, .7), [(.40, 1), (.62, 0)])
    c = m.mix(m.math('MULTIPLY', d, .85), c, (.045, .031, .021))
    return m.done(c, m.mixf(d, rough, .92), m.bump(m.noise(ob, 240, 4, .6), .5, .0015), .45)


def rootmat(name='ERT_root_bark'):
    m = NT(name); uv = m.coord('UV'); ob = m.coord('Object'); p = m.paint()
    t = m.hsv(m.img(T('bark_willow', 'diff', '2k'), uv), .505, .65, 1.35)
    base = m.mix(m.noise(ob, 26, 4, .6), (.105, .066, .041), (.36, .255, .165))
    ln = m.noise(m.coord('UV', (26, 2.2, 1)), 1., 6, .72); ln2 = m.noise(m.coord('UV', (70, 9, 1)), 1., 5, .7)
    c = m.mix(.35, base, t); c = m.mix(1., c, m.ramp(ln, [(.30, (.30, .26, .23)), (.48, (.95, .92, .88)), (.70, (1.55, 1.45, 1.3))]), 'MULTIPLY')
    d = m.ramp(m.math('ADD', m.noise(ob, 17, 5, .7), m.math('MULTIPLY', p[1], .25)), [(.52, 0), (.66, 1)])
    c = m.mix(m.math('MULTIPLY', d, .8), c, (.085, .056, .036))
    c = m.mix(p[0], c, (.36, .23, .13))
    x = m.n('SeparateXYZ'); m.t.links.new(uv, x.inputs[0])
    ring = m.math('SINE', m.math('ADD', m.math('MULTIPLY', x.outputs[1], 95), m.math('MULTIPLY', m.noise(ob, 40, 3), 16)))
    h = m.math('ADD', m.math('ADD', m.img(T('bark_willow', 'disp', '2k'), uv, True), m.math('MULTIPLY', ring, .06)), m.math('ADD', m.math('MULTIPLY', ln, 1.5), m.math('MULTIPLY', ln2, .6)))
    return m.done(c, m.mixf(d, .62, .92), m.bump(h, .9, .0055), .35)


def hairmat():
    m = NT('ERT_hair_root'); p = m.paint()
    c = m.mix(p[0], (.075, .046, .028), (.42, .31, .19)); return m.done(c, .6, None, .3, trans=.2)


def grassmat():
    m = NT('ERT_grass'); p = m.paint()
    c = m.mix(p[0], (.030, .072, .012), (.115, .185, .030)); c = m.mix(p[1], c, (.42, .31, .12))
    c = m.mix(m.math('MULTIPLY', m.noise(m.coord('Object'), 300, 2), .35), c, (.10, .12, .04))
    return m.done(c, .42, None, .4, trans=.45, trans_color=m.mix(p[1], m.mix(p[0], (.10, .22, .012), (.30, .42, .035)), (.55, .40, .13)))


def daisymats():
    m = NT('ERT_daisy_petal'); p = m.paint(); uv = m.n('SeparateXYZ'); m.t.links.new(m.coord('UV'), uv.inputs[0])
    st = m.math('SINE', m.math('MULTIPLY', uv.outputs[0], 38))
    c = m.mix(m.math('MULTIPLY', p[0], .55), (.80, .80, .77), (.62, .26, .36))
    c = m.mix(p[1], c, (.45, .33, .17))
    pet = m.done(c, .5, m.bump(st, .35, .00015), .3, trans=.42, trans_color=m.mix(p[0], (.85, .85, .78), (.80, .50, .55)))
    m = NT('ERT_daisy_disc'); p = m.paint()
    dis = m.done(m.mix(p[0], (.42, .17, .004), (.78, .47, .018)), .6, None, .3)
    m = NT('ERT_daisy_green'); p = m.paint(); n = m.noise(m.coord('Object'), 160, 3)
    c = m.mix(n, (.050, .095, .022), (.12, .17, .045)); c = m.mix(p[0], c, (.17, .10, .055))
    gr = m.done(c, .55, None, .35, trans=.2)
    return pet, dis, gr


# ---------- generators ----------
def strip(P, side, w, fold=0., up=None, nx=1):
    """bent ribbon. P (n,3) spine, side (n,3) unit, w (n,) half widths, fold lifts the edges"""
    n = len(P); cols = []
    for k in np.linspace(-1, 1, 2 * nx + 1):
        c = P + side * (w * k)[:, None]
        if up is not None:
            c = c + up * (w * abs(k) * fold)[:, None]
        cols.append(c)
    V = np.stack(cols, 1); m = 2 * nx + 1
    uv = np.stack([np.tile(np.linspace(0, 1, m), n), np.repeat(np.linspace(0, 1, n), m)], 1)
    return V.reshape(-1, 3), grid_faces(m, n), uv


def basis(d):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); a = np.array([1., 0, 0]) if abs(d[2]) > .8 else np.array([0, 0, 1.])
    x = np.cross(a, d); x /= np.linalg.norm(x); return np.stack([x, np.cross(d, x), d], 1)


def daisy_head(mb, M, c, mats, r, hi=False, open_=1., size=1.):
    """flower head. M 3x3 with column z = facing, c = centre of the disc base"""
    pet, dis, gr = mats; R = .0036 * size
    tot = int(r.integers(38, 54)); droop = r.uniform(-.15, .25)
    for k in range(tot):
        row = k % 2; a = 2 * np.pi * k / tot + r.normal() * .05
        ln = R * r.uniform(2.15, 2.65) * (.92 if row else 1); hw = R * r.uniform(.24, .32); n = 7 if hi else 4
        if r.random() < .03:
            continue
        t = np.linspace(0, 1, n); el = (1 - open_) * 1.15 + r.normal() * .10 + row * .10
        cu = -droop + r.normal() * .35
        ang = el - cu * t; dl = ln / (n - 1)
        rad = R * .82 + np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * dl)]); z = R * (.12 - .10 * row) + np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * dl)])
        dr = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-math.sin(a), math.cos(a), 0])
        tw = r.normal() * .25
        w = hw * np.interp(t, [0, .3, .75, .92, 1], [.45, .85, 1., .72, .28])
        P = dr * rad[:, None] + np.array([0, 0, 1.]) * z[:, None] + sd * (r.normal() * .05 * ln * t ** 2)[:, None]
        S_ = sd * math.cos(tw) + np.array([0, 0, 1.]) * math.sin(tw)
        v, f, uv = strip(P, np.tile(S_, (n, 1)), w, .28, np.tile([0, 0, 1.], (n, 1)), 1)
        pk = np.zeros((len(v), 3)); pk[:, 0] = np.repeat(smooth(.72, 1.0, t), 3) * r.uniform(.1, 1); pk[:, 1] = r.random() ** 8 * .7
        mb.add(v @ M.T + c, f, uv, pet, pk)
    # dome and florets
    v, f = ico(2 if hi else 1); v = v * np.array([R, R, R * .62]); mb.add((v + [0, 0, R * .18]) @ M.T + c, f, None, dis, (.35, 0, 0))
    nf = 110 if hi else 26
    for k in range(nf):
        q = math.sqrt((k + .5) / nf); a = k * 2.39996; el = q * 1.35
        n_ = np.array([math.sin(el) * math.cos(a), math.sin(el) * math.sin(a), math.cos(el)]); p0 = n_ * np.array([R, R, R * .62]) + [0, 0, R * .18]
        B = basis(n_); s = R * (.085 if hi else .17); h = R * (.24 if q > .55 else .15) * r.uniform(.8, 1.2)
        rg = np.array([[s * .7, 0, 0], [0, s * .7, 0], [-s * .7, 0, 0], [0, -s * .7, 0], [s, 0, h * .8], [0, s, h * .8], [-s, 0, h * .8], [0, -s, h * .8], [0, 0, h]]) @ B.T + p0
        ff = [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)] + [[4 + i, 4 + (i + 1) % 4, 8, -1] for i in range(4)]
        mb.add(rg @ M.T + c, ff, None, dis, (np.clip(q * .9 + r.normal() * .15, 0, 1), 0, 0))
    # bracts under the head
    for k in range(13):
        a = 2 * np.pi * k / 13; dr = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-math.sin(a), math.cos(a), 0]); t = np.linspace(0, 1, 4)
        P = dr * (R * (.12 + 1.25 * t ** .8))[:, None] + np.array([0, 0, 1.]) * (R * (-.75 + .62 * t ** 1.4))[:, None]
        v, f, uv = strip(P, np.tile(sd, (4, 1)), R * np.array([.2, .3, .24, .05]), .1, np.tile([0, 0, -1.], (4, 1)), 1); mb.add(v @ M.T + c, f, uv, gr)
    v, f = ico(1); mb.add((v * R * np.array([.5, .5, .45]) + [0, 0, -R * .4]) @ M.T + c, f, None, gr)


def daisy(mb, base, top, facing, mats, r, hi=False, open_=1., size=1., leaves=True):
    base = np.asarray(base, float); top = np.asarray(top, float); M = basis(facing); f_ = M[:, 2]
    ln = np.linalg.norm(top - base); mid = (base + top) / 2 + r.normal(size=3) * ln * .07
    a = r.uniform(0, 6.28); M = M @ rotm((0, 0, 1), a)
    end = top - f_ * .0024 * size
    P = resample([base, mid, end - f_ * ln * .14, end], 16 if hi else 8)
    n = len(P); rr = np.linspace(.00085, .00075, n) * size; rr[-2:] *= 1.35
    v, f, uv = tube(P, rr, 7 if hi else 4, .12, 3); mb.add(v, f, uv, mats[2], np.stack([np.repeat(np.linspace(.6, 0, n), 7 if hi else 4).tolist() + [0, 0]] * 3, 1) * [1, 0, 0])
    daisy_head(mb, M, top, mats, r, hi, open_, size)
    if leaves:
        for k in range(int(r.integers(4, 8))):
            a = r.uniform(0, 6.28); L_ = r.uniform(.018, .034); t = np.linspace(0, 1, 7); el = r.uniform(.15, .7)
            dr = np.array([math.cos(a), math.sin(a), 0]); P = base + dr * (L_ * t * math.cos(el))[:, None] + np.array([0, 0, 1.]) * (L_ * (t * math.sin(el) - .45 * t * t))[:, None]
            w = L_ * np.interp(t, [0, .35, .7, .9, 1], [.05, .08, .24, .20, .04])
            v, f, uv = strip(P, np.tile([-dr[1], dr[0], 0], (7, 1)), w, .3, np.tile([0, 0, 1.], (7, 1)), 1); mb.add(v, f, uv, mats[2])


def gnarl(P0, D0, length, r, wander=.35, pull=None, step=.03):
    """random walking root path; pull(p, d, s) returns an extra direction"""
    n = max(5, int(length / step)); P = [np.asarray(P0, float)]; d = np.asarray(D0, float); d = d / np.linalg.norm(d); w = np.zeros(3)
    for i in range(n):
        w = .7 * w + r.normal(size=3) * wander * .5
        d = d + w * .5
        if pull is not None:
            d = d + pull(P[-1], d, i / n)
        d /= np.linalg.norm(d); P.append(P[-1] + d * length / n)
    return np.array(P)


def root(mb, mat, hair, P, r0, r1, r, seg=12, depth=0, maxd=2, nb=5, pull=None, density=.0085, fix=None, hairs=0):
    """gnarled root along P with branches and hair roots"""
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); N = max(8, int(L / max(density, r0 * .35))); Q = resample(P, N); t = np.linspace(0, 1, N)
    rr = r0 * (1 - t) ** (.8 if depth == 0 else .65) + r1
    sd = int(r.integers(1, 90))
    kn = fbm(np.stack([t * L * 9, np.full(N, sd), t * 0], 1), 1., 3, seed=sd) * .45
    for q in r.uniform(0, 1, int(3 + L * 9)):
        kn = kn + np.exp(-((t - q) * L / (r0 * r.uniform(.8, 2.2))) ** 2) * r.uniform(-.12, .38)
    rr = rr * (1 + np.clip(kn, -.4, .8))
    v, f, uv = tube(Q, rr, seg, .42 if depth == 0 else .3, sd, twist=r.uniform(-3, 3), bscale=.7, ribs=int(r.integers(2, 4)) if depth < 2 else 0, tile=.22)
    c = np.zeros((len(v), 3), F); c[:, 1] = np.append(np.repeat(1 - t, seg), [1, 0]); mb.add(v, f, uv, mat, c)
    if depth < maxd:
        for q in np.sort(r.uniform(.12, .95, nb)):
            i = min(int(q * (N - 1)), N - 2); T_ = Q[i + 1] - Q[i]; T_ /= np.linalg.norm(T_); s = np.cross(T_, r.normal(size=3)); s /= np.linalg.norm(s) + 1e-9
            bl = max(L * r.uniform(.18, .55) * (1 - .5 * q), .05); br = min(rr[i] * r.uniform(.25, .6), bl / 38)
            B = gnarl(Q[i], T_ * r.uniform(.3, 1.2) + s, bl, r, .5, pull, max(.012, bl / 16))
            if fix is not None:
                B = fix(B, br)
            root(mb, mat, hair, B, br, .0003, r, max(4, seg - 4), depth + 1, maxd, max(1, nb // 2), pull, density, fix, hairs // 3)
    for k in range(hairs):
        i = int(r.integers(0, N)); hairroot(mb, hair, Q[i], r.normal(size=3), r.uniform(.02, .11), r)


def hairroot(mb, mat, p, d, ln, r, rad=None, n=8, grav=.55):
    P = gnarl(p, d, ln, r, .55, lambda q, dd, s: np.array([0, 0, -grav * .4]), ln / n)
    rd = rad or r.uniform(.00025, .0007)
    v, f, uv = tube(P, np.linspace(rd, rd * .35, len(P)), 3, caps=False); mb.add(v, f, uv, mat, (r.random(), 0, 0))


def clod(mb, mat, size, seed, sub=5, hair=None, c=(0, 0, 0)):
    r = np.random.default_rng(seed); v, f = ico(sub); off = r.uniform(0, 40, 3)
    ax = np.array([1, r.uniform(.72, .95), r.uniform(.55, .85)])
    n = v.copy(); p = v * ax
    f1, f2, idv = worley(p + off, 2.1, seed); g1, g2, idg = worley(p + off, 5.5, seed + 1)
    ha, ea = facets(p + off, 1.5, seed); hb, eb = facets(p + off, 4.2, seed + 1); hc, ec = facets(p + off, 9.5, seed + 2)
    d = fbm(p + off, 1.1, 3, seed=seed) * .5 + ha * .19 + hb * .085 + hc * .035 + fbm(p + off, 14, 3, seed=seed + 2) * .05
    p = p + n * d[:, None]; p *= size / np.ptp(p, axis=0).max(); p -= (p.max(0) + p.min(0)) / 2
    cv = np.zeros((len(p), 3), F); cv[:, 0] = r.uniform(0, .5); cv[:, 1] = r.uniform(.1, .7); cv[:, 2] = np.clip((.12 - ea) * 3, 0, .35)
    mb.add(p + np.asarray(c), f, None, mat, cv)
    if hair is not None:
        for k in range(int(3 + size * 160)):
            i = int(r.integers(0, len(p))); hairroot(mb, hair, p[i] * .9 + np.asarray(c), n[i] + r.normal(size=3) * .6, size * r.uniform(.4, 1.3), r, rad=r.uniform(.0001, .00035), n=6, grav=.1)
