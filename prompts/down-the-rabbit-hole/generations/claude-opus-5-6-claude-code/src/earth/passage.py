"""ERT_passage: well floor, low stone wall, arched tunnel, long low hall. bl passage.py -> cache/earth/passage.blend"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
import plan
wipe(); t0 = time.time(); r = np.random.default_rng(7)
C = coll('ERT_passage')
RW = 1.7; HX = .85; SPR = 1.05; YT0, YT1, YH1 = 1.7, 5.7, 19.7; HW = 1.5; WS = 1.75; CR = 2.3
VR = (HW * HW + (CR - WS) ** 2) / (2 * (CR - WS))
ceil = lambda x: CR - VR + np.sqrt(np.maximum(VR * VR - np.asarray(x) ** 2, 0))


# ---------- materials ----------
def rockmat(name, val, sat, tint, tile=1.6, damp=.5):
    m = NT(name); p = m.paint(); ob = m.coord('Object', 1 / tile)
    a = m.img(T('worn_rock_natural_01', 'diff', '2k'), ob, proj='BOX'); b = m.img(T('rock_pitted_mossy', 'diff', '2k'), m.coord('Object', .8 / tile, loc=(.4, .2, .1)), proj='BOX')
    c = m.hsv(m.mix(m.math('MULTIPLY', p[0], .7), a, b), .5, sat, val); c = m.mix(1., c, tint, 'MULTIPLY')
    c = m.mix(1., c, m.ramp(p[0], [(0, (.62, .61, .62)), (.35, (.88, .84, .78)), (.7, (1.05, 1.0, .92)), (1, (1.38, 1.28, 1.12))]), 'MULTIPLY')
    oc = m.coord('Object'); c = m.mix(.85, c, m.ramp(m.noise(oc, 11, 6, .72), [(.28, .45), (.5, .95), (.75, 1.5)]), 'MULTIPLY'); c = m.mix(m.math('MULTIPLY', m.ramp(m.noise(oc, 75, 4, .7), [(.60, 0), (.66, 1)]), .45), c, m.mix(1., c, (.35, .32, .30), 'MULTIPLY'))
    obj = m.coord('Object')
    dm = m.math('ADD', p[1], m.math('MULTIPLY_ADD', m.noise(obj, 1.6, 5, .6), 1.6, -.75), clamp=True); w = m.math('MULTIPLY', dm, damp)
    c = m.mix(w, c, m.mix(1., c, (.34, .33, .31), 'MULTIPLY'))
    soot = m.ramp(m.noise(obj, 9, 5, .7), [(.45, 0), (.7, .6)]); c = m.mix(soot, c, (.030, .025, .020))
    c = m.mix(p[2], c, m.mix(.34, c, (.25, .22, .18)))
    c = m.mix(1., c, m.ramp(m.noise(oc, 330, 3, .7), [(.32, .62), (.5, 1.), (.70, 1.32)]), 'MULTIPLY')      # grain of the stone
    vein = m.math('MULTIPLY', m.ramp(m.noise(oc, 1.7, 2.2, .42), [(.4965, 0), (.4992, 1), (.5008, 1), (.5035, 0)]), m.ramp(m.noise(oc, 1.1, 2, .5), [(.50, 0), (.58, 1)])); c = m.mix(m.math('MULTIPLY', vein, .55), c, (.035, .028, .022))      # hairline cracks with dirt in them
    h = m.math('ADD', m.img(T('worn_rock_natural_01', 'disp', '2k'), ob, True, 'BOX'), m.math('ADD', m.math('MULTIPLY', m.noise(obj, 150, 5, .72), .40), m.math('MULTIPLY', m.noise(obj, 34, 4, .6), .45)))
    h = m.mixf(m.math('MULTIPLY', p[2], .45), h, .5); h = m.math('SUBTRACT', m.math('ADD', h, m.math('MULTIPLY', m.noise(oc, 330, 3, .7), .22)), m.math('MULTIPLY', vein, .3))
    return m.done(c, m.mixf(p[2], m.mixf(w, .92, .50), m.mixf(m.noise(oc, 13, 5, .7), .22, .70)), m.bump(h, .8, .012), .45)


WALL = rockmat('ERT_wallstone', .40, .50, (.92, .96, 1.))
FLAG = rockmat('ERT_flagstone', .42, .42, (.95, .96, 1.), 1.9, .6)
TRIM = rockmat('ERT_dressed', .43, .45, (1., .96, .90), 1.05, .6)


def dirtmat():
    m = NT('ERT_mortar'); ob = m.coord('Object'); c = m.hsv(m.img(T('brown_mud_02', 'diff', '4k'), m.coord('Object', .77), proj='BOX'), .5, .7, .45)
    return m.done(c, .95, m.bump(m.math('ADD', m.img(T('brown_mud_02', 'disp', '4k'), m.coord('Object', .77), True, 'BOX'), m.math('MULTIPLY', m.noise(ob, 150, 4), .3)), .9, .02), .3)


DIRT = dirtmat()


def plastermat():
    m = NT('ERT_plaster'); uv = m.coord('UV', 1 / 1.85); ob = m.coord('Object'); p = m.paint()
    c = m.hsv(m.img(T('damaged_plaster', 'diff', '4k'), uv), .5, .62, .62)
    c = m.mix(1., c, (1., .93, .80), 'MULTIPLY')
    t2 = m.coord('UV', .7, loc=(.37, .21, 0)); coat = m.hsv(m.img(T('worn_rock_natural_01', 'diff', '2k'), t2), .5, .45, .80); cov = m.ramp(m.noise(ob, 1.7, 6, .62), [(.40, 0), (.455, 1)]); c = m.mix(cov, c, coat)
    big = m.noise(ob, 1.1, 5, .65); c = m.mix(m.ramp(big, [(.40, 0), (.66, .75)]), c, m.mix(1., c, (.42, .36, .29), 'MULTIPLY'))
    c = m.mix(m.math('MULTIPLY', p[0], .85), c, m.mix(1., c, (.26, .23, .20), 'MULTIPLY'))          # damp foot, soot above lamps
    nor = m.nmap(m.img(T('damaged_plaster', 'nor_gl', '4k'), uv, True), 1.1)
    mm = m.n('Mix', data_type='VECTOR'); m.set(mm.inputs[0], cov); m.set(mm.inputs[4], nor); m.set(mm.inputs[5], m.n('NewGeometry').outputs['Normal']); hh = m.math('ADD', m.math('MULTIPLY', cov, .55), m.math('MULTIPLY', m.math('MULTIPLY', m.img(T('worn_rock_natural_01', 'disp', '2k'), t2, True), cov), .5))
    n2 = m.bump(m.math('ADD', hh, m.math('ADD', m.math('MULTIPLY', m.noise(ob, 14, 5, .6), .7), m.math('MULTIPLY', m.noise(ob, 160, 3), .12))), .7, .014, mm.outputs[1])
    return m.done(c, m.mixf(p[0], .9, .62), n2, .3)


PLAST = plastermat()


def woodmat(name, tex, res, val, sat, tint, tile=(1., 1.), paintcol=None, wear=.5):
    """uv in metres, v along the grain"""
    m = NT(name); p = m.paint(); uvm = m.coord('UV', (1 / tile[0], 1 / tile[1], 1)); ob = m.coord('Object')
    c = m.mix(1., m.hsv(m.img(T(tex, 'diff', res), uvm), .5, sat, val), tint, 'MULTIPLY')
    st = m.noise(m.coord('UV', (150, 3.2, 1)), 1., 5, .68); fine = m.noise(m.coord('UV', (520, 14, 1), loc=(7, 2, 0)), 1., 3, .6); st2 = m.noise(m.coord('UV', (60, 1.6, 1), loc=(3, 1, 0)), 1., 4, .6)
    c = m.mix(.75, c, m.ramp(st2, [(.28, .36), (.72, 1.5)]), 'MULTIPLY'); c = m.mix(.7, c, m.ramp(fine, [(.34, .42), (.60, 1.22)]), 'MULTIPLY'); crack = m.ramp(st, [(.355, 1), (.405, 0)])
    dent = m.ramp(m.noise(ob, 48, 4, .7), [(.60, 0), (.66, 1)]); c = m.mix(m.math('MULTIPLY', dent, .5), c, m.mix(1., c, (.45, .42, .40), 'MULTIPLY'))
    c = m.mix(m.math('MULTIPLY', crack, .8), c, (.010, .007, .005))
    h = m.math('SUBTRACT', m.math('ADD', m.math('ADD', m.math('MULTIPLY', st, .7), m.math('MULTIPLY', fine, .25)), m.math('MULTIPLY', st2, .6)), m.math('ADD', m.math('MULTIPLY', crack, 1.1), m.math('MULTIPLY', dent, .25))); ro = .72
    if paintcol:
        ch = m.math('ADD', m.math('ADD', m.noise(ob, 24, 6, .72), m.math('MULTIPLY', st2, .28)), m.math('MULTIPLY', p[0], .30)); mask = m.ramp(ch, [(.60, 1), (.63, 0)])
        pc = m.mix(m.noise(ob, 5, 4), paintcol, tuple(x * .5 for x in paintcol)); c = m.mix(mask, c, pc); h = m.math('ADD', m.math('MULTIPLY', h, .45), m.math('MULTIPLY', mask, .5)); ro = m.mixf(mask, .8, .55)
    else:
        ro = m.mixf(p[0], .78, .42); c = m.mix(m.math('MULTIPLY', p[0], .5), c, m.mix(1., c, (1.9, 1.7, 1.5), 'MULTIPLY'))
    g = m.ramp(m.noise(ob, 7, 6, .74), [(.40, 0), (.66, .85)]); c = m.mix(m.math('MAXIMUM', g, m.math('MULTIPLY', p[1], .85)), c, (.022, .017, .012))
    return m.done(c, ro, m.bump(h, .8, .004), .35)


OAK = woodmat('ERT_oak_old', 'oak_veneer_01', '2k', .34, .50, (1., .87, .74)); DARK = woodmat('ERT_oak_dark', 'oak_veneer_01', '2k', .19, .50, (1., .84, .70)); GREY = woodmat('ERT_oak_grey', 'oak_veneer_01', '2k', .38, .35, (.95, .95, .92))
GREEN = woodmat('ERT_paint_green', 'oak_veneer_01', '2k', .34, .6, (1, .85, .7), paintcol=(.060, .078, .052)); RED = woodmat('ERT_paint_red', 'oak_veneer_01', '2k', .34, .6, (1, .85, .7), paintcol=(.105, .030, .020)); CREAM = woodmat('ERT_paint_cream', 'oak_veneer_01', '2k', .34, .6, (1, .85, .7), paintcol=(.27, .23, .16))


def metal(name, base, rust, metal_=1., ro=(.38, .8), amt=(.42, .62)):
    m = NT(name); ob = m.coord('Object'); n = m.ramp(m.noise(ob, 38, 6, .7), [(amt[0], 0), (amt[1], 1)]); p = m.paint()
    n = m.math('MULTIPLY', n, m.math('SUBTRACT', 1., p[0])); c = m.mix(n, base, rust); m.set(m.b.inputs['Metallic'], m.mixf(n, metal_, .15)); return m.done(c, m.mixf(n, ro[0], ro[1]), m.bump(m.noise(ob, 190, 4), .4, .0015), .5)


IRON = metal('ERT_iron', (.075, .072, .070), (.060, .030, .017)); BRASS = metal('ERT_brass', (.62, .42, .17), (.13, .085, .035), ro=(.26, .55), amt=(.38, .75))
m = NT('ERT_keyhole_black'); BLACK = m.done((.002, .002, .002), 1., None, 0.)


def clothmat():
    m = NT('ERT_curtain'); uv = m.coord('UV', 3.2); p = m.paint(); ob = m.coord('Object')
    c = m.mix(.55, m.mix(p[0], (.030, .012, .010), (.105, .036, .026)), m.hsv(m.img(T('rough_linen', 'diff', '2k'), uv), .5, .4, 1.), 'MULTIPLY'); c = m.mix(p[1], c, (.045, .034, .024))
    c = m.mix(m.ramp(m.noise(ob, 6, 5, .7), [(.45, 0), (.7, .6)]), c, (.030, .022, .016)); return m.done(c, .88, m.nmap(m.img(T('rough_linen', 'nor_gl', '2k'), uv, True), 1.), .15, sheen=.12)


CLOTH = clothmat()

# ---------- pieces ----------
g = np.array([-1, -.95, -.80, -.55, -.28, 0, .28, .55, .80, .95, 1.]); _n = len(g); gs = np.array([-1, -.86, 0., 1.])


def _tmpl(g, gs):
    V = []; F_ = []; k = 0
    for ax, sg in ((1, -1), (0, -1), (0, 1), (2, -1), (2, 1)):         # face -Y is the show side, no back
        o = [i for i in range(3) if i != ax]; ga, gb = [gs if i == 1 else g for i in o]; A, B = np.meshgrid(ga, gb); A = A.ravel(); B = B.ravel()
        P = np.zeros((len(A), 3)); P[:, ax] = sg; P[:, o[0]] = A; P[:, o[1]] = B; f = grid_faces(len(ga), len(gb))
        nrm = np.cross(P[f[0, 1]] - P[f[0, 0]], P[f[0, 3]] - P[f[0, 0]])
        if nrm[ax] * sg < 0:
            f = f[:, ::-1]
        V.append(P); F_.append(f + k); k += len(P)
    return np.concatenate(V), np.concatenate(F_)


TV, TF = _tmpl(g, gs)
gh = np.concatenate([[-1, -.975], np.linspace(-.92, .92, 21), [.975, 1]]); TVH, TFH = _tmpl(gh, np.array([-1, -.94, -.7, -.2, 1.]))
gm = np.concatenate([[-1, -.965], np.linspace(-.88, .88, 13), [.965, 1]]); TVM, TFM = _tmpl(gm, np.array([-1, -.9, -.4, 1.]))


def stone(l, h, d, rad, seed, rough=.012, skew=.06, hi=False):
    """rounded block: x -l/2..l/2, z -h/2..h/2, y 0 (face) .. d (back). face looks to -Y"""
    TV, TF = {True: (TVH, TFH), False: (globals()['TV'], globals()['TF']), 2: (TVM, TFM)}[hi]
    rr = np.random.default_rng(seed); hs = np.array([l / 2, d / 2, h / 2]); rad = min(rad, .45 * min(l, h, d))
    P = TV * hs; q = np.clip(P, -(hs - rad), hs - rad); e = P - q; n = np.linalg.norm(e, axis=1); m = n > 1e-9; P[m] = q[m] + e[m] / n[m][:, None] * rad
    U_, W2 = P[:, 0] / hs[0], P[:, 2] / hs[2]; j = skew * 2.2 * min(l, h)       # every corner sits a little off, so no block is a true rectangle
    c_ = rr.uniform(-.5, .5, (4, 2)) * j; w4 = np.stack([(1 - U_) * (1 - W2), (1 + U_) * (1 - W2), (1 + U_) * (1 + W2), (1 - U_) * (1 + W2)], 1) / 4; P[:, 0] += w4 @ c_[:, 0]; P[:, 2] += w4 @ c_[:, 1]
    o = rr.uniform(0, 60, 3); nn = TV / np.linalg.norm(TV, axis=1)[:, None]
    fh, fe = facets(P + o, 7.5, seed % 53); shw = TV[:, 1] < -.99
    chip = np.clip(fbm(P + o, 16., 2, seed=seed % 41) - .12, 0, 1) * smooth(.7, 1., np.maximum(np.abs(U_), np.abs(W2)))          # broken arrises
    P = P + nn * (fbm(P + o, 7., 3, seed=seed % 71) * rough * 1.5 + fbm(P + o, 30., 3, .6, seed=seed % 67) * rough * .8)[:, None]
    P[:, 1] += fh * rough * (1.4 if hi else .7) * shw + chip * rough * 5 + (U_ * rr.normal() + W2 * rr.normal()) * rough * .5
    if hi:          # stones that fill the frame at the end of the film: pick marks, pits and grain in real relief
        P[:, 1] += shw * (fbm(P + o, 62., 3, .6, seed=seed % 61) * .0034 + np.clip(facets(P + o, 24., seed % 37)[0], -.6, .6) * .0045 + np.clip(fbm(P + o, 34., 2, seed=seed % 29) - .22, 0, 1) * .020)
    P[:, 1] += d / 2
    return P, TF


def put(mb, P, f, mp, mat, paint, uv=None):
    mb.add(mp(P), f, uv, mat, paint)


def orient(f, P, inward):
    return f


mb = MB()


def paintv(P, tone, low, wear=None):
    c = np.zeros((len(P), 3), F); c[:, 0] = tone; c[:, 1] = low
    if wear is not None:
        c[:, 2] = wear
    return c


def arch_hw(z, off=0.):
    z = np.asarray(z, float); R = HX + off; return np.where(z < SPR, R, np.sqrt(np.maximum(R * R - (z - SPR) ** 2, 0)))


# ---- well wall: rubble courses round the cylinder, mouth of the passage at +Y (u=0)
def cyl(P):
    a = P[:, 0] / RW; rad = RW + P[:, 1]; return np.stack([rad * np.sin(a), rad * np.cos(a), P[:, 2]], 1)


def courses(umin, umax, vmax, mp, gap, hr=(.10, .235), lr=(.16, .52), dep=.16, seed=0, prot=.018, mat=None, rough=.013, flip=False, hires=False):
    v = -.03; k = seed; n = 0
    while v < vmax - .05:
        h = float(r.uniform(*hr)); h = min(h, vmax - v + .02); segs = [(umin, umax)]; gg = gap(v + h * .25) if gap else 0
        if gg > 0:
            segs = [(umin, -gg), (gg, umax)]
        for a, b in segs:
            u = a + (r.uniform(-.2, 0) if not gap else 0)
            while u < b - .02:
                l = min(float(r.uniform(*lr)) * (1.15 if h > .17 else .85), b - u)
                if b - u - l < .10:
                    l = b - u
                hh = h * r.uniform(.90, 1.02); split = l < .28 and h > .16 and r.random() < .35
                for s_ in ((0,) if not split else (-1, 1)):
                    k += 1; h2 = hh if not split else hh * .48; P, f = stone(l - r.uniform(.006, .020), h2 - r.uniform(.006, .016), dep, r.uniform(.005, .018), k, rough, hi=hires and abs(u + l / 2) < 2.9)
                    P = P + [u + l / 2, r.uniform(-prot, prot), v + h / 2 + s_ * hh * .25]; low = np.clip(1 - P[:, 2] / .7, 0, 1) if not flip else 0
                    mb.add(mp(P), f[:, ::-1] if flip else f, None, mat or WALL, paintv(P, r.random(), low)); n += 1
                u += l
        v += h
    return n


circ = np.pi * RW
# jamb stones first, so that the wall courses can be cut to them: (z, height, width)
QUOINS = []; z = 0.
while z < SPR - .05:
    h = min(r.uniform(.20, .34), SPR - z); h = SPR - z if SPR - z - h < .12 else h; QUOINS.append((z, h, .21 + (.10 if len(QUOINS) % 2 else -.02))); z += h
RINGW = .21


def inner(z, side=1):
    """where the wall stones stop beside the opening, at height z"""
    z = np.asarray(z, float); out = arch_hw(z, RINGW + .008) * (z < SPR + HX + RINGW)
    for z0, h, t_ in QUOINS:
        out = np.where((z >= z0 - .001) & (z < z0 + h), HX + t_ + .006, out)
    return out


rows = []; v = 0.
for z0, h, t_ in QUOINS:
    k_ = 2 if h > .235 else 1; cut = h * (r.uniform(.42, .58) if k_ == 2 else 1); rows += [(z0, cut)] + ([(z0 + cut, h - cut)] if k_ == 2 else [])
v = SPR
while v < 2.48:
    h = min(float(r.uniform(.105, .225)), 2.52 - v); rows.append((v, h)); v += h
n1 = 0; k = 100
for v, h in rows:
    g_ = float(inner(v + h * .97)) if v < SPR + HX + RINGW else 0; open_ = g_ > .02
    for sd in ((-1, 1) if open_ else (0,)):
        a, b = (g_, circ) if open_ else (-circ + r.uniform(-.2, 0), circ); u = a
        while u < b - .02:
            first = open_ and u == a; l = float(r.uniform(.17, .50)) * (1.15 if h > .16 else .9); l = max(l, float(inner(v + .002)) - u + .13) if first else l; l = min(l, b - u); l = b - u if b - u - l < .10 else l
            k += 1; split = not first and l < .30 and h > .16 and r.random() < .4
            for s_ in ((0,) if not split else (-1, 1)):
                h2 = h * r.uniform(.94, 1.) if not split else h * .49; k += 1; mid = u + l / 2
                P, f = stone(l - r.uniform(.005, .015), h2 - r.uniform(.005, .013), .16, r.uniform(.004, .014), k, .010, hi=mid < 2.9 or not open_)
                P = P + [mid, r.uniform(-.013, .015), v + h / 2 + s_ * h * .25]
                if first and v > SPR - .3:         # cut to the back of the arch
                    e = u + l; lo_ = inner(np.clip(P[:, 2], v, v + h)); P[:, 0] = e - (e - P[:, 0]) * (e - lo_) / (e - u)
                if sd == -1:
                    P[:, 0] *= -1
                mb.add(cyl(P), f[:, ::-1] if sd == -1 else f, None, WALL, paintv(P, r.random(), np.clip(1 - P[:, 2] / .7, 0, 1))); n1 += 1
            u += l
# backing behind the stones, with the opening left free
nu, nz = 420, 110; U, W_ = np.meshgrid(np.linspace(-circ, circ, nu), np.linspace(-.05, 2.52, nz)); P = np.stack([U.ravel(), np.full(nu * nz, .020), W_.ravel()], 1); P[:, 1] += fbm(P, 9, 4, seed=2) * .045
f = grid_faces(nu, nz); cen = P[f].mean(1); f = f[~(np.abs(cen[:, 0]) < arch_hw(cen[:, 2], .06))]; mb.add(cyl(P), f, None, DIRT)

U, W_ = np.meshgrid(np.linspace(-1.3, 1.3, 330), np.linspace(-.05, 2.25, 280)); P = np.stack([U.ravel(), np.zeros(U.size), W_.ravel()], 1); P[:, 1] = -.004 + fbm(P, 13, 4, .6, seed=12) * .035      # mortar in the joints of the jambs and arch
f = grid_faces(330, 280); ce = P[f].mean(1); f = f[(np.abs(ce[:, 0]) > arch_hw(ce[:, 2], .022)) & (np.abs(ce[:, 0]) < inner(ce[:, 2]) + .006)]; mb.add(cyl(P), f, None, DIRT)

# ---- arch rings: dressed stones round the openings
def archring(mp, seed, th=.21, dep=.26):
    k = seed; z = 0.
    hs = QUOINS
    for sx in (-1, 1):
        for i, (z, h, t_) in enumerate(hs):
            k += 1; P, f = stone(t_, h - .005, dep, .009, k, .0115, .035, hi=True); P = P + [sx * (HX + t_ / 2), -.030 + r.normal() * .004, z + h / 2]; mb.add(mp(P), f, None, TRIM, paintv(P, r.random(), np.clip(1 - P[:, 2] / .6, 0, 1)))
    N = 13
    for i in range(N):
        k += 1; a = np.pi * (i + .5) / N; ln = np.pi * (HX + th / 2) / N; t_ = th * (1.16 if i == N // 2 else 1); P, f = stone(ln - .004, t_, dep, .009, k, .0110, .02, hi=True)
        P[:, 0] *= 1 + P[:, 2] / (HX + th / 2); q = P.copy(); rad = HX + t_ / 2 + P[:, 2]; an = np.pi / 2 - a; ca, sa = math.cos(an), math.sin(an)
        x = P[:, 0] * ca + (HX + t_ / 2 + P[:, 2]) * sa; z_ = -P[:, 0] * sa + (HX + t_ / 2 + P[:, 2]) * ca; Q = np.stack([x, P[:, 1] - .030 + .006 * math.sin(i * 2.7), SPR + z_], 1); mb.add(mp(Q), f, None, TRIM, paintv(Q, r.random(), 0))


archring(cyl, 2000)
# ---- tunnel: courses along y, wrapped on the arch profile
PER = SPR + np.pi * HX / 2


def prof(s, out):
    """s from -PER (left foot) to PER (right foot) along the arch, out = distance behind the face"""
    s = np.asarray(s); a = np.clip(np.abs(s), 0, np.pi * HX / 2); R = HX + out; straight = np.maximum(np.abs(s) - np.pi * HX / 2, 0)
    ang = a / HX; return np.sign(s) * R * np.sin(ang), SPR + R * np.cos(ang) - straight


def tun(P):
    # local x -> y along the tunnel, local z -> s round the arch, local y -> out
    x, z = prof(P[:, 2], P[:, 1]); wall = np.sqrt(np.maximum(RW ** 2 - np.clip(x, -1.5, 1.5) ** 2, 0)); t = (P[:, 0] - YT0) / (YT1 - YT0)
    y = wall + .215 + (YT1 - wall - .215) * t; sag = .03 * np.sin(y * 1.7 + x) + .02 * np.sin(y * 3.1 - 2 * z); return np.stack([x * (1 + .025 * np.sin(y * 2.1)), y, z + sag * (z / 1.9)], 1)


s = -PER; k = 3000; nt = 0
while s < PER - .03:
    h = min(float(r.uniform(.11, .20)), PER - s); y = YT0
    while y < YT1 - .02:
        l = min(float(r.uniform(.18, .50)) * (r.uniform(.45, 1) if y == YT0 else 1), YT1 - y); l = YT1 - y if YT1 - y - l < .1 else l; k += 1; P, f = stone(l - r.uniform(.006, .016), h - r.uniform(.006, .014), .15, r.uniform(.004, .013), k, .009, hi=True if y < 4.4 else 2)
        P = P + [y + l / 2, r.uniform(-.016, .016), s + h / 2]; Q = tun(P); mb.add(Q, f, None, WALL, paintv(P, r.random(), np.clip(1 - Q[:, 2] / .7, 0, 1) + .25 * (Q[:, 2] > 1.5))); y += l; nt += 1
    s += h
nu, nz = 170, 190; U, W_ = np.meshgrid(np.linspace(YT0, YT1 + .05, nu), np.linspace(-PER, PER, nz)); P = np.stack([U.ravel(), np.full(nu * nz, .020), W_.ravel()], 1); P[:, 1] += fbm(P, 9, 4, seed=4) * .045; mb.add(tun(P), grid_faces(nu, nz), None, DIRT)

# ---- hall doors
BAYS = [plan.HOOKS[0][1] + 1.8 * i + .9 for i in range(7)]
DOORS = [  # bay, side, w, h, design, material
    (0, -1, .74, 1.62, 'plank', OAK), (0, 1, .46, .92, 'panel', GREEN), (1, -1, .92, 1.70, 'panel', DARK), (1, 1, .84, 1.58, 'stud', GREY), (2, -1, .38, .62, 'plank', RED), (2, 1, .78, 1.66, 'panel', OAK), (3, -1, .82, 1.60, 'stud', DARK), (3, 1, .62, 1.24, 'plank', GREEN),
    (4, -1, .56, 1.10, 'panel', CREAM), (4, 1, .90, 1.68, 'plank', DARK), (5, -1, .76, 1.64, 'panel', RED), (5, 1, .34, .50, 'plank', OAK), (6, -1, .70, 1.45, 'plank', GREY), (6, 1, .80, 1.62, 'panel', DARK)]


def bar(path, w, h, up, seed, mat, wob=.006, n=None, roundr=.10, paint=(0, 0, 0), uoff=0.):
    """swept timber with a soft rectangular section. path (k,3) control points"""
    path = np.asarray(path, float); L = np.linalg.norm(np.diff(path, axis=0), axis=1).sum(); n = n or max(5, int(L / .07)); Q = resample(path, n) if len(path) > 2 else resample(path, n)
    T_ = np.gradient(Q, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; up = np.broadcast_to(np.asarray(up, float), (n, 3)); S_ = np.cross(T_, up); S_ /= np.linalg.norm(S_, axis=1)[:, None]; U_ = np.cross(S_, T_)
    c = roundr * min(w, h); X_ = np.array([-1, -.33, .33, 1]) * (w / 2 - c); Z_ = np.array([-1, 0, 1]) * (h / 2 - c)
    sec = [(x, -h / 2) for x in X_] + [(w / 2, z) for z in Z_] + [(x, h / 2) for x in X_[::-1]] + [(-w / 2, z) for z in Z_[::-1]]; sec = np.array(sec); m = len(sec)
    V = Q[:, None] + S_[:, None] * sec[None, :, 0, None] + U_[:, None] * sec[None, :, 1, None]; q = V.reshape(-1, 3); dr = (V - Q[:, None]).reshape(-1, 3); dr /= np.linalg.norm(dr, axis=1)[:, None]
    q = q + dr * ((fbm(q + seed * 3.1, 4., 3, seed=seed % 60) * 1.6 + fbm(q + seed, 21, 2, seed=seed % 50) * .5 + (facets(q * [1, 1, 1] + seed * 1.7, 11., seed % 40)[0] * .8 if wob > .006 else 0)) * wob)[:, None]
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]); ss = np.linspace(0, L, n)
    uv = np.stack([np.tile(per, n) + seed * .37 + uoff, np.repeat(ss, m) + seed * .61], 1); f = grid_faces(m, n, True)
    pc = np.zeros((n * m, 3), F) + paint; edge = np.tile([1, 0, 0, 1] + [1, 0, 1] + [1, 0, 0, 1] + [1, 0, 1], n); pc[:, 0] = np.clip(pc[:, 0] + edge * .5, 0, 1)
    v = np.concatenate([q, Q[:1], Q[-1:]]); uv = np.concatenate([uv, uv[:1], uv[-1:]]); pc = np.concatenate([pc, pc[:2]]); i = np.arange(m); j = (i + 1) % m
    f = np.concatenate([f, np.stack([j, i, np.full(m, n * m), np.full(m, -1)], 1), np.stack([i + (n - 1) * m, j + (n - 1) * m, np.full(m, n * m + 1), np.full(m, -1)], 1)]); return v, f, uv, pc


def door(y, side, w, h, design, mat, seed, front=None):
    """built in a local frame: x across, z up, y = depth (0 wall face, + into the wall); then turned to the wall"""
    rr = np.random.default_rng(seed); hang = rr.normal() * .004
    def mp(v):
        v = np.asarray(v, float); lo = v.copy(); lo[:, 2] += lo[:, 0] * hang
        if front is not None:
            return np.stack([lo[:, 0] + front, y + lo[:, 1], lo[:, 2]], 1)
        # side +1 is the wall at x=+HW. viewer in the hall looks along +x: local x -> -y
        return np.stack([side * (HW + lo[:, 1]), y - side * lo[:, 0], lo[:, 2]], 1)
    def B(p0, p1, w_, h_, up, m_, **k):
        v, f, uv, pc = bar([p0, p1], w_, h_, up, int(rr.integers(1, 900)), m_, **k); mb.add(mp(v), f, uv, m_, pc)
    fw = .055 + .05 * h / 1.7; fd = .11; ins = .045; st = .035
    fm_ = DARK if mat in (GREEN, RED, CREAM) else mat
    for sx in (-1, 1):
        B((sx * (w / 2 + fw / 2), .02, 0), (sx * (w / 2 + fw / 2), .02, h + .01), fw, fd, (0, 1, 0), fm_, wob=.005)
    B((-w / 2 - fw * 1.25, .015, h + fw * .55), (w / 2 + fw * 1.25, .015, h + fw * .55), fd * 1.1, fw * 1.15, (0, 0, 1), fm_, wob=.005)
    P, f = stone(w + fw * 2.4, .06, .26, .015, seed + 7000, .005, .01); wr = np.exp(-(P[:, 0] / (w * .3)) ** 2) * (P[:, 2] > 0); P[:, 2] -= wr * .012; P += [0, -.07, .012]; mb.add(mp(P), f, None, TRIM, paintv(P, .5, .6, wr * .8))
    b0 = st + .008; z0 = b0
    th = .022 + .012 * min(1, h / 1.5)
    grime = lambda z: np.clip(1 - z / .25, 0, 1)
    def plank(x0, x1, za, zb, yy, m_, t_=th, along='z', pt=(0, 0, 0)):
        cx, cz = (x0 + x1) / 2, (za + zb) / 2
        if along == 'z':
            v, f, uv, pc = bar([(cx, yy, za), (cx, yy, zb)], x1 - x0, t_, (0, 1, 0), int(rr.integers(1, 900)), m_, wob=.0018, n=max(4, int((zb - za) / .16)), roundr=.16, paint=pt)
        else:
            v, f, uv, pc = bar([(x0, yy, cz), (x1, yy, cz)], zb - za, t_, (0, 1, 0), int(rr.integers(1, 900)), m_, wob=.0018, n=max(4, int((x1 - x0) / .16)), roundr=.16, paint=pt)
        pc[:, 1] = np.clip(pc[:, 1] + grime(v[:, 2] - z0) * .7, 0, 1); hz = np.exp(-((v[:, 0] - w * .36) ** 2 + (v[:, 2] - h * .5) ** 2) / (.09 ** 2)); pc[:, 0] = np.clip(pc[:, 0] + hz, 0, 1); mb.add(mp(v), f, uv, m_, pc)
    yb = ins
    if design in ('plank', 'stud'):
        n = max(3, int(round(w / rr.uniform(.13, .19)))); e = np.linspace(-w / 2 + .003, w / 2 - .003, n + 1); e[1:-1] += rr.normal(size=n - 1) * .012
        for a, b in zip(e[:-1], e[1:]):
            plank(a + .0012, b - .0012, z0 + rr.uniform(0, .006), h - .004, yb + rr.normal() * .0016, mat)
        if design == 'plank':
            for q in ((.16, .84) if h > .7 else (.22, .78)):       # iron strap hinges
                z = z0 + (h - z0) * q; L_ = w * rr.uniform(.62, .80); hx = -w / 2; t = np.linspace(0, 1, 9); hw = (.010 + .012 * h / 1.7) * (1 - .45 * t); hw[-2] *= 1.7; hw[-1] = .002
                top = np.stack([hx + t * L_, np.full(9, yb - th / 2 - .0045), np.full(9, z)], 1); v = np.concatenate([top + [0, 0, 1] * hw[:, None], top - [0, 0, 1] * hw[:, None], top + [0, .006, 0] + [0, 0, 1] * hw[:, None], top + [0, .006, 0] - [0, 0, 1] * hw[:, None]])
                i = np.arange(8); f = np.concatenate([np.stack([i, i + 1, i + 10, i + 9], 1), np.stack([i, i + 18, i + 19, i + 1], 1), np.stack([i + 9, i + 10, i + 28, i + 27], 1)]); mb.add(mp(v), f, None, IRON, (0, 0, 0), False)
                tv, tf, tu = tube([(hx - .006, yb - th / 2 - .006, z - .028), (hx - .006, yb - th / 2 - .006, z + .028)], .0075, 8); mb.add(mp(tv), tf, tu, IRON)
                for q2 in (.12, .4, .68):
                    v, f = ico(1); mb.add(mp(v * [.005, .003, .005] + [hx + q2 * L_, yb - th / 2 - .005, z]), f, None, IRON, (.4, 0, 0))
        else:
            nz = max(3, int(h / .16)); nx = max(3, int(w / .14))
            for i in range(nz):
                for j in range(nx):
                    v, f = ico(1); mb.add(mp(v * [.009, .007, .009] + [(-.5 + (j + .5) / nx) * w * .94, yb - th / 2 - .001, z0 + (h - z0) * (i + .5) / nz]), f, None, IRON, (rr.random() * .5, 0, 0), False)
            for q in (.18, .82):
                plank(-w / 2 + .01, w / 2 - .01, z0 + (h - z0) * q - .028, z0 + (h - z0) * q + .028, yb - th / 2 - .002, IRON, .008, 'x')
    else:
        sw = .075 + .055 * h / 1.7; tw = sw * .95; rows = 3 if h > 1.4 else 2; colm = 2 if w > .6 else 1; bot = sw * 1.7
        zs = [z0 + bot]; hh = h - .004 - tw - (z0 + bot); fr = [.40, .40, .20] if rows == 3 else [.56, .44]
        plank(-w / 2 + .003, -w / 2 + sw, z0, h - .004, yb, mat); plank(w / 2 - sw, w / 2 - .003, z0, h - .004, yb, mat); plank(-w / 2 + sw - .002, w / 2 - sw + .002, z0, z0 + bot, yb + .0008, mat, along='x'); plank(-w / 2 + sw - .002, w / 2 - sw + .002, h - .004 - tw, h - .004, yb + .0008, mat, along='x')
        z = z0 + bot; xs = [(-w / 2 + sw, -sw * .42), (sw * .42, w / 2 - sw)] if colm == 2 else [(-w / 2 + sw, w / 2 - sw)]
        for i in range(rows):
            zt = z + hh * fr[i] - (tw * .8 if i < rows - 1 else 0)
            if i < rows - 1:
                plank(-w / 2 + sw - .002, w / 2 - sw + .002, zt, zt + tw * .8, yb + .0008, mat, along='x')
            if colm == 2:
                plank(-sw * .42, sw * .42, z, zt, yb + .0012, mat)
            for a, b in xs:              # fielded panel: rings of a stepped profile
                lv = [(-.004, .010), (.006, .012), (.007, .017), (.034, .010), (.036, .005), (.05, .005)]; V = []
                cxp, czp = (a + b) / 2, (z + zt) / 2; hx, hz_ = (b - a) / 2, (zt - z) / 2; nseg = 5
                for off, dy in lv:
                    X_ = hx - off; Z_ = hz_ - off; t = np.linspace(-1, 1, nseg)[:-1]; ringp = [(q * X_, -Z_) for q in t] + [(X_, q * Z_) for q in t] + [(-q * X_, Z_) for q in t] + [(-X_, -q * Z_) for q in t]; V.append([(cxp + p, yb - th / 2 + dy, czp + q) for p, q in ringp])
                V = np.array(V).reshape(-1, 3); m_ = 4 * (nseg - 1); f = grid_faces(m_, len(lv), True); ce = len(V); V = np.concatenate([V, [[cxp, yb - th / 2 + .005, czp]]]); i_ = np.arange(m_); f = np.concatenate([f, np.stack([i_ + m_ * (len(lv) - 1), (i_ + 1) % m_ + m_ * (len(lv) - 1), np.full(m_, ce), np.full(m_, -1)], 1)])
                pc = np.zeros((len(V), 3), F); pc[:m_ * 3, 1] = .75; pc[m_ * 3:, 0] = .15; mb.add(mp(V), f, np.stack([V[:, 0] + rr.random(), V[:, 2] + rr.random()], 1), mat, pc)
            z = zt + tw * .8
        for q in (.15, .5, .85) if h > 1.2 else (.18, .82):
            tv, tf, tu = tube([(-w / 2 - .002, yb - th / 2 - .003, h * q - .04), (-w / 2 - .002, yb - th / 2 - .003, h * q + .04)], .007, 8); mb.add(mp(tv), tf, tu, BRASS)
    # lock plate, keyhole, handle. everything scales with the door
    sc_ = .55 + .45 * min(1, h / 1.6); hx = w * .5 - (.055 + .02 * sc_) * (1 if w > .5 else .75); hz_ = h * .5; M_ = IRON if design != 'panel' else BRASS; yf = yb - th / 2
    v, f, uv, pc = bar([(hx, yf - .002, hz_ - .062 * sc_), (hx, yf - .002, hz_ + .045 * sc_)], .046 * sc_, .005, (0, 1, 0), 3, M_, wob=.0004, n=5, roundr=.3); mb.add(mp(v), f, uv, M_, pc)
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False); kh = np.concatenate([np.stack([.0052 * np.cos(a), np.zeros(14), .0052 * np.sin(a) + .004], 1), [[-.0022, 0, 0], [.0022, 0, 0], [.0036, 0, -.014], [-.0036, 0, -.014]], [[0, 0, .004]]]) * sc_ * 1.15 + [hx, yf - .0062, hz_ - .036 * sc_]
    mb.add(mp(kh), [[i, (i + 1) % 14, 18, -1] for i in range(14)] + [[14, 15, 16, 17]], None, BLACK, (0, 0, 0), False)
    if design == 'panel':
        pr = [(.012, 0), (.010, -.012), (.009, -.020), (.017, -.028), (.0235, -.038), (.0225, -.049), (.013, -.056), (.0005, -.058)]; ns = 18; a = np.linspace(0, 2 * np.pi, ns, endpoint=False)
        V = np.concatenate([np.stack([rd * np.cos(a), np.full(ns, dy), rd * np.sin(a)], 1) for rd, dy in pr]) * sc_ + [hx, yf - .003, hz_ + .012 * sc_]; mb.add(mp(V), grid_faces(ns, len(pr), True), None, M_, (.75, 0, 0))
    else:
        a = np.linspace(0, 2 * np.pi, 25); R_ = .036 * sc_; ringp = np.stack([hx + R_ * np.sin(a), yf - .012 - .010 * (1 - np.cos(a)) * .5, hz_ + .014 * sc_ - R_ * (1 - np.cos(a))], 1)
        tv, tf, tu = tube(ringp, .0047 * sc_, 8, caps=False); mb.add(mp(tv), tf, tu, M_, (.5, 0, 0)); v, f = ico(2); mb.add(mp(v * np.array([.010, .012, .010]) * sc_ + [hx, yf - .008, hz_ + .016 * sc_]), f, None, M_, (.5, 0, 0))
    # black box behind so that no light comes through
    q = np.array([[-w / 2 - .03, .09, 0], [w / 2 + .03, .09, 0], [w / 2 + .03, .09, h + .03], [-w / 2 - .03, .09, h + .03]]); mb.add(mp(q), [[0, 1, 2, 3]], None, BLACK, (0, 0, 0), False)


for i, (b, sd, w, h, ds, mt) in enumerate(DOORS):
    door(BAYS[b] + r.uniform(-.12, .12) * (1.55 - w), sd, w, h, ds, mt, 500 + i)

# ---- hall shell: plastered walls and low vault, cut for the doors
x_ = np.linspace(-HW, HW, 90); path = np.concatenate([np.stack([np.full(48, -HW), np.linspace(-.06, WS, 48, endpoint=False)], 1), np.stack([x_, ceil(x_)], 1), np.stack([np.full(48, HW), np.linspace(WS, -.06, 49)[1:]], 1)])
sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); ny = 400; ys = np.linspace(YT1 - .02, YH1 + .02, ny); m_ = len(path)
P = np.zeros((ny, m_, 3)); P[..., 0] = path[:, 0]; P[..., 2] = path[:, 1]; P[..., 1] = ys[:, None]; nrm = np.gradient(path, axis=0); nrm = np.stack([nrm[:, 1], -nrm[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]  # points inwards
q = P.reshape(-1, 3); ds_ = fbm(q, 1.1, 3, seed=61) * .035 + fbm(q, 5, 3, seed=62) * .012; foot = np.clip(1 - q[:, 2] / .35, 0, 1); ds_ = np.minimum(ds_, .02) - foot * .012 * (fbm(q, 9, 2, seed=63) > 0)
NN = np.tile(nrm, (ny, 1)); q = q + np.stack([NN[:, 0], np.zeros(len(NN)), NN[:, 1]], 1) * ds_[:, None]; uv = np.stack([np.repeat(ys, m_), np.tile(sl, ny)], 1)
f = grid_faces(m_, ny); cen = P.reshape(-1, 3)[f].mean(1); cut = np.zeros(len(f), bool)
for i, (b, sd, w, h, dsn, mt) in enumerate(DOORS):
    cut |= (cen[:, 0] * sd > HW - .02) & (np.abs(cen[:, 1] - BAYS[b]) < w / 2 + .12 * (1.55 - w) * 0 + .02) & (cen[:, 2] < h + .02)
pc = np.zeros((len(q), 3), F); hy = np.array([h[1] for h in plan.HOOKS]); near = np.abs(q[:, 1:2] - hy[None]).min(1)
pc[:, 0] = np.clip(np.clip(1 - q[:, 2] / .55, 0, 1) + np.exp(-(near / .28) ** 2 - (q[:, 0] / .45) ** 2) * (q[:, 2] > 2.) * .9, 0, 1)


def facein(v, f, c):
    """turn faces so that the normal looks towards point c"""
    v = np.asarray(v); a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fl = np.einsum('ij,ij->i', a, np.asarray(c) - v[f[:, 0]]) < 0; f = f.copy(); f[fl] = f[fl][:, ::-1]; return f


CUTF = f[~cut]
mb.add(q, facein(q, CUTF, (0, 12.7, 1.1)), uv, PLAST, pc)
for y_, hole in ((YT1, True), (YH1, False)):        # end walls
    a, b = 76, 60; U, W_ = np.meshgrid(np.linspace(-HW - .03, HW + .03, a), np.linspace(-.05, CR + .02, b)); P = np.stack([U.ravel(), np.full(a * b, y_), W_.ravel()], 1); P[:, 1] += fbm(P, 2.3, 4, seed=64) * .015
    f = grid_faces(a, b); ce = P[f].mean(1); f = f[~(np.abs(ce[:, 0]) < arch_hw(ce[:, 2], .06))] if hole else f; ce = P[f].mean(1); f = f[ce[:, 2] < ceil(np.clip(ce[:, 0], -HW, HW)) + .05]
    pc = np.zeros((len(P), 3), F); pc[:, 0] = np.clip(1 - P[:, 2] / .55, 0, 1); mb.add(P, facein(P, f, (0, 12.7, 1)), P[:, [0, 2]], PLAST, pc)
archring(lambda P: np.stack([-P[:, 0], YT1 - P[:, 1], P[:, 2]], 1), 2600)

# ---- ribs: posts and a curved head, pegged, with an iron hook under each crown
for i, (hx, hy_, hz_) in enumerate(plan.HOOKS):
    xs = np.linspace(-HW + .07, HW - .07, 15); arc = np.stack([xs, np.full(15, hy_), ceil(xs) - .0], 1); arc[:, 2] = np.minimum(arc[:, 2], ceil(xs) + .01) - .005; arc[0, 2] -= .02; arc[-1, 2] -= .02
    mt = [OAK, DARK, OAK, GREY, OAK, DARK, OAK][i]
    v, f, uv, pc = bar(arc, .155, .13, (0, 0, 1), 40 + i, mt, .010, 60, .085); pc[:, 1] = np.exp(-(v[:, 0] / .3) ** 2) * .5; mb.add(v, f, uv, mt, pc)
    for sx in (-1, 1):
        x = sx * (HW - .055); p = [(x + r.normal() * .008, hy_ + r.normal() * .012, .10), (x - sx * .012, hy_, .8), (x, hy_, 1.42), (x - sx * .02, hy_, WS + .02)]
        v, f, uv, pc = bar(p, .17, .14, (sx, 0, 0), 60 + i * 2 + (sx > 0), mt, .010, 44, .085); pc[:, 1] = np.clip(1 - v[:, 2] / .5, 0, 1) * .8; mb.add(v, f, uv, mt, pc)
        # curved brace
        xs2 = np.array([x - sx * .05, x - sx * .13, x - sx * .30, x - sx * .52]); zz = np.array([1.18, 1.52, 1.84, float(ceil(x - sx * .52)) - .06]); v, f, uv, pc = bar(np.stack([xs2, np.full(4, hy_), zz], 1), .085, .10, (sx, 0, .4), 80 + i * 2 + (sx > 0), mt, .007, 26, .10); mb.add(v, f, uv, mt, pc)
        P, f = stone(.27, .125, .24, .02, 8000 + i * 2 + (sx > 0), .008); P += [0, -.12, .055]; P[:, 0] += sx * (HW - .08); P[:, 1] += hy_; mb.add(P, f, None, TRIM, paintv(P, r.random(), .8))
        for q_ in (1.50, 1.62):
            tv, tf, tu = tube([(x - .02, hy_ - .078, q_), (x - .02, hy_ + .078, q_)], .010, 8); mb.add(tv, tf, tu, mt)
    un = float(ceil(0)) - .068; R_ = .016; a = np.linspace(-.35 * np.pi, 1.0 * np.pi, 18)
    hk = np.concatenate([[[0, hy_, un + .03], [0, hy_, hz_ + R_ * 2 + .012]], np.stack([-R_ * np.sin(a[::-1] - np.pi / 2 - .0) * 0 + R_ * np.cos(np.linspace(np.pi / 2, -np.pi * 1.15, 18)), np.full(18, hy_), hz_ + R_ + R_ * np.sin(np.linspace(np.pi / 2, -np.pi * 1.15, 18))], 1)])
    tv, tf, tu = tube(resample(hk, 34), np.linspace(.0052, .0034, 34), 8); tv[:, 2] -= 0; mb.add(tv, tf, tu, IRON, (.35, 0, 0))
    v, f, uv, pc = bar([(-.03, hy_, un - .001), (.03, hy_, un - .001)], .042, .007, (0, 0, 1), 5, IRON, .0005, 4, .3); mb.add(v, f, uv, IRON)


# ---- floors: flagstones, worn hollow down the middle
def hollow(x, y):
    m = np.exp(-(x / .42) ** 2) * (.030 + .010 * np.sin(y * .9) + .006 * np.sin(y * 2.3 + 1)); return np.where(y > .9, m, m * np.clip((y + .2) / 1.1, 0, 1) * .4)


def flag(x0, x1, y0, y1, k):
    near_ = .6 < (y0 + y1) / 2 < 6.6; a, b = (45, 37) if near_ else (15, 13); ga = np.concatenate([[0, .010], np.linspace(.07, .93, a - 4), [.990, 1]]); gb = np.concatenate([[0, .010], np.linspace(.08, .92, b - 4), [.990, 1]]); U, W_ = np.meshgrid(x0 + (x1 - x0) * ga, y0 + (y1 - y0) * gb); U = U.ravel(); W_ = W_.ravel(); rr = np.random.default_rng(k)
    q = np.stack([U, W_, np.zeros(a * b)], 1); q[:, :2] += np.stack([fbm(q + k, 3.3, 2, seed=5), fbm(q - k, 3.3, 2, seed=6)], 1) * .016
    ho = hollow(U, W_); z = rr.normal() * .003 + (U - (x0 + x1) / 2) * rr.normal() * .006 + (W_ - (y0 + y1) / 2) * rr.normal() * .006 - ho + fbm(q + k, 5, 3, seed=7) * .006 * (1 - ho / .05)
    ed = np.minimum(np.minimum(np.tile(ga, b), 1 - np.tile(ga, b)) * (x1 - x0), np.minimum(np.repeat(gb, a), 1 - np.repeat(gb, a)) * (y1 - y0)); z = z - (.007 + .012 * np.clip(fbm(q + k, 9, 2, seed=8) + .1, 0, 1)) * np.exp(-ed / .006); q[:, 2] = z
    if near_:         # she walks over these: tool marks, pits and broken edges in real relief
        q[:, 2] += (fbm(q + k, 38, 3, .6, seed=11) * .0016 + fbm(q * [1, .35, 1] + k, 60, 2, seed=13) * .0010) * (1 - .55 * np.clip(ho / .034, 0, 1)) - np.clip(fbm(q + k, 21, 3, seed=14) - .20, 0, 1) * .016 - np.clip(fbm(q - k, 12, 3, seed=15) + .02, 0, 1) * .030 * np.exp(-ed / .018)
    G_ = np.arange(a * b).reshape(b, a); loop = np.concatenate([G_[0, :-1], G_[:-1, -1], G_[-1, :0:-1], G_[:0:-1, 0]]); n = len(loop); low = q[loop].copy(); low[:, 2] = -.09; i = np.arange(n); f = np.concatenate([grid_faces(a, b), np.stack([a * b + i, a * b + (i + 1) % n, loop[(i + 1) % n], loop[i]], 1)])
    pc = paintv(np.zeros((a * b + n, 3)), rr.random(), .2 + .3 * rr.random()); pc[:a * b, 2] = np.clip(ho / .034, 0, 1) * smooth(.004, .06, ed); pc[:a * b, 1] += 1.1 * np.exp(-ed / .03); mb.add(np.concatenate([q, low]), f, None, FLAG, pc)


k = 9000; nf = 0; y = -1.95
while y < YH1 + .1:
    d_ = r.uniform(.42, .74); y1 = y + d_
    if y < YT1 < y1 + .2:
        y1 = YT1 + .06
    ym = (y + y1) / 2; W0 = (1.95 if y < 1.0 else (1.5 if y < 1.7 else 1.02)) if ym < YT1 else HW + .04; x = -W0 + 0.
    while x < W0 - .02:
        l = min(r.uniform(.38, .92), W0 - x); l = W0 - x if W0 - x - l < .2 else l; k += 1
        if ym > 1.7 or np.hypot(x + l / 2, ym) < 2.02:
            if l > .5 and r.random() < .3:
                c_ = y + (y1 - y) * r.uniform(.4, .6); flag(x + .005, x + l - .005, y + .005, c_ - .004, k); k += 1; flag(x + .005, x + l - .005, c_ + .004, y1 - .005, k); nf += 2
            else:
                flag(x + .005, x + l - .005, y + .005, y1 - .005, k); nf += 1
        x += l
    y = y1
a, b = 110, 600; U, W_ = np.meshgrid(np.linspace(-2, 2, a), np.linspace(-2, YH1 + .1, b)); P = np.stack([U.ravel(), W_.ravel(), np.zeros(a * b)], 1); P[:, 2] = -.0085 - hollow(P[:, 0], P[:, 1]) + fbm(P, 7, 3, seed=9) * .010
half = np.where(P[:, 1] < YT1, np.where(P[:, 1] < 1.6, 2.1, 1.1), HW + .1); P[:, 2] += np.clip(np.abs(P[:, 0]) - (half - .28), 0, .2) ** 1.3 * .25 * (P[:, 1] > 1.7)      # dirt drifted against the walls
mb.add(P, grid_faces(a, b), None, DIRT, (0, 0, 0))

g2 = np.random.default_rng(31)      # grit and crumbs in the joints, along the walls and trodden into the first metres
for k_ in range(1500):
    y = g2.uniform(1.2, 7.5); hw_ = .84 if y < YT1 else 1.45; x = g2.choice([-1, 1]) * (hw_ - abs(g2.normal()) * .10) if g2.random() < .72 else g2.uniform(-hw_, hw_); s_ = min(.011, .0022 * math.exp(g2.normal() * .55)); v, f = rock((s_, s_ * .8, s_ * .65), 1, int(g2.integers(1, 9999)), .5, .12)
    mb.add(v @ rand_rot(g2).T + [x, y, s_ * .35 - float(hollow(np.array(x), np.array(y)))], f, None, DIRT if g2.random() < .6 else WALL, (g2.random(), .3, 0))

# ---- the low curtain on its rod at the far end
yc = YH1 - .075; zc = .80
tv, tf, tu = tube([(-.62, yc, zc), (.62, yc + .004, zc - .004)], .011, 12, .06, 3); mb.add(tv, tf, tu, BRASS, (.3, 0, 0))
for sx in (-1, 1):
    v, f = ico(2); mb.add(v * .021 + [sx * .635, yc, zc], f, None, BRASS, (.5, 0, 0)); tv, tf, tu = tube([(sx * .56, yc + .09, zc - .03), (sx * .56, yc + .02, zc - .03), (sx * .56, yc, zc - .012)], .006, 7); mb.add(tv, tf, tu, IRON)
a, b = 300, 46; u = np.linspace(-1, 1, a); v_ = np.linspace(0, 1, b); fr = np.random.default_rng(12); ph = np.cumsum(np.abs(1 + .55 * np.interp(np.linspace(0, 30, a), np.arange(31), fr.normal(size=31)))); ph = ph / ph[-1] * 2 * np.pi * 14; amp = np.interp(np.linspace(0, 14, a), np.arange(15), fr.uniform(.5, 1.25, 15)); V = []
for t in v_:
    A = .013 + .024 * smooth(0, .7, t); drift = .18 * np.sin(ph / 14 * 1.7 + 2.2 * t) * t; x = u * (.545 + .02 * t) + .010 * np.cos(ph + drift) * (1 - .3 * t); yy = yc - .012 * t - A * amp * np.sin(ph + drift) - .012 * np.sin(ph * .37 + 4 * t) * t; z = zc - .013 - t * (zc - .028) + .006 * np.sin(ph * .5) * t; V.append(np.stack([x, np.minimum(yy, YH1 - .02), z], 1))
V = np.array(V); pc = np.zeros((b, a, 3), F); pc[..., 0] = np.clip(.5 + .5 * np.sin(ph), 0, 1) * .8; pc[..., 1] = (np.clip(v_ * 6 - 5, 0, 1) * .8)[:, None]; mb.add(V.reshape(-1, 3), facein(V.reshape(-1, 3), grid_faces(a, b), (0, 10, .5)), np.stack([np.tile(np.linspace(0, 1.9, a), b), np.repeat(v_ * zc, a)], 1), CLOTH, pc.reshape(-1, 3))
for i in range(15):
    x = -.53 + 1.06 * i / 14; a_ = np.linspace(0, 2 * np.pi, 17); tv, tf, tu = tube(np.stack([np.full(17, x + r.normal() * .004), yc + .016 * np.sin(a_), zc - .004 + .016 * np.cos(a_)], 1), .0018, 6, caps=False); mb.add(tv, tf, tu, BRASS, (.4, 0, 0))

o = mb.obj('ERT_passage', C)
print('stones', n1, nt, 'flags', nf, 'tris', tris(o.data), 'time', time.time() - t0)
save('passage')
