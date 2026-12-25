"""Hold Still, green: the foliage of the tall firs and the incense cedar. Every limb is a branch of its own: bare dark wood inside, a flat plate of narrow side boughs on its outer part, clear air to the next limb.
foliage(kind, H, seed, base, cen, rad) -> dict(wood=[soups], unit, bough=dict(pos, R, scl, idx, tint, brown)), the same layout as green_trees.conifer. UNITS[name](seed, detail) = the bough about 1 m long along +Z, upper side +X; LIGHT[name](seed) = the same with about 50 triangles; MAT[name] = leaf material kind."""
import numpy as np
import green_mesh as G
from green_mesh import nrm, turn, Cords, GA
UP = np.array([0, 0, 1.])
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# cap: longest limb (share of H); k, p: limb length below the top; ring: height between storeys (m); per: limbs in a storey; jz: how far they stray from it; top, low: steepness at the top and low down (rad); w: how fast it changes (share of H); curl: upward bend; green: share of the limb that carries foliage; most: longest foliage (m); step: distance of side boughs on one side; side: longest side bough; ang: angle to the limb; hang: how far side boughs hang; roll: unevenness of the plate
SPEC = dict(
    white=dict(cap=.100, k=.56, p=.80, ring=.90, per=6, jz=.12, top=.62, low=-.46, w=.17, curl=.17, green=(.62, .84), most=3.7, step=.26, side=1.35, ang=(.80, 1.10), hang=.24, roll=.24, gap=.12, tint=0., unit='firfan'),
    red=dict(cap=.080, k=.48, p=.80, ring=.90, per=6, jz=.08, top=.42, low=-.22, w=.20, curl=.07, green=(.64, .84), most=3.2, step=.265, side=1.0, ang=(.80, 1.10), hang=.10, roll=.24, gap=.09, tint=-.30, unit='firflat'),
    cedar=dict(cap=.080, k=.50, p=.76, ring=.67, per=5, jz=.20, top=.85, low=-.42, w=.24, curl=.42, green=(.62, .82), most=3.4, step=.70, side=.95, ang=(.70, 1.05), hang=.34, roll=.50, gap=.13, tint=.10, unit='cedarfan'))


def limbs(S, H, g, base, cen, rad, flat):
    """the limbs as cords, and how far below the top each one starts"""
    zz = [H - .35]
    while zz[-1] > base * H: zz.append(zz[-1] - S['ring'] * (1 + .18 * float(smooth(46, 58, H))) * g.uniform(.66, 1.42) * min(1., .42 + .085 * (H - zz[-1])))
    zz = np.array(zz[:-1]); n = np.maximum(S['per'] + g.integers(-1, 2, len(zz)), 2); i = np.repeat(np.arange(len(zz)), n); m = len(i)
    az = (g.uniform(0, 6.283, len(zz)))[i] + np.concatenate([np.arange(q) * 2 * np.pi / q for q in n]) + g.normal(0, .24, m); z = zz[i] + g.normal(0, S['jz'], m); big = np.ones(m)
    e = int(len(zz) * .8); z = np.r_[z, g.uniform(base * H, H - 2.5, e)]; az = np.r_[az, g.uniform(0, 6.283, e)]; big = np.r_[big, g.uniform(.28, .62, e)]; m += e; z = np.minimum(z, H - .12); d = H - z      # weaker limbs between the storeys
    cap = S['cap'] * H; prof = S['k'] * (d + 2.5 * flat) ** S['p'] * (.55 + .45 * smooth(0, 7, d + 5 * flat)) + .10; L = cap * (1 - np.exp(-prof / cap)) * (1 - .38 * smooth(.62, 1., d / (H * (1 - base) + 1e-6)))
    wave = 1 + .13 * np.sin(z * .9 + g.uniform(0, 6.3)) * np.sin(az + g.uniform(0, 6.3)) + .15 * np.sin(2 * az + z * .33 + g.uniform(0, 6.3)); L = L * wave * np.clip(g.lognormal(0, .20, m), .50, 1.36) * big
    gone = g.random(m) < S['gap'] * smooth(1., 5., d)
    for _ in range(int(3 + H / 9)):                                   # places where a few limbs died or broke off: one sees the stem
        q, a, r = g.uniform(base * H, H * .93), g.uniform(0, 6.283), g.uniform(.45, .85); gone |= (np.abs(z - q) < g.uniform(.6, 1.5)) & (np.abs((az - a + np.pi) % 6.2832 - np.pi) < r)
    h = np.stack([np.cos(az), np.sin(az), 0 * az], 1); sd = np.stack([-h[:, 1], h[:, 0], 0 * az], 1); p = S['top'] * np.exp(-d / (S['w'] * H * .45)) + S['low'] * (1 - np.exp(-d / (S['w'] * H))) + g.normal(0, .10, m)
    A = Cords(cen(z) + h * (rad(z) * .7)[:, None], h * np.cos(p)[:, None] + UP * np.sin(p)[:, None], L, UP * (S['curl'] * g.uniform(.6, 1.45, m) * smooth(.2, 3., L))[:, None] + sd * g.normal(0, .13, m)[:, None], np.minimum(.006 + .0105 * L, rad(z) * .55), .0045, g.random(m), 1., 1.)
    return A.take(~gone), d[~gone]


class Boughs:
    def __init__(s): s.l = []
    def put(s, c, ii, back, an, lift, size, tint, roll, brown=0., side=False):
        """boughs on the cords c[ii], `back` metres behind their ends, leaving them at the angle an (sideways), lift = up or down. side: the fan stands on its edge instead of lying flat"""
        q, e = c.at(ii, 1 - np.clip(back / c.L[ii], 0, .97)); sd = nrm(np.cross(e, UP)); o = nrm(e * np.cos(an)[:, None] + sd * np.sin(an)[:, None] + UP * lift[:, None]); u = UP if not side else nrm(np.cross(o, UP) + UP * .45); x = nrm(u - o * (o * u).sum(1)[:, None]); y = np.cross(o, x); q_ = np.where(side & (y[:, 2:] < 0), -1., 1.); x, y = x * q_, y * q_; k, j = np.cos(roll)[:, None], np.sin(roll)[:, None]; x, y = x * k + y * j, y * k - x * j; s.l.append((q, np.stack([x, y, o], -1), size, tint, np.broadcast_to(brown, len(ii)).astype(float)))


def foliage(kind, H, seed, base, cen, rad, lite=False, thin=1., flat=0.):
    S = SPEC[kind]; g = np.random.default_rng(seed + 5000); A, d = limbs(S, H, g, base, cen, rad, flat); n = len(A); L = A.L; a = np.arange(n); F = np.minimum(L * g.uniform(*S['green'], n), S['most']); F = np.where(L < 1.2, L * .80, F); B = Boughs(); lt = g.normal(0, .16, n); br = (g.random(n) < .003) * .75; wood = [A.tubes(4, 4)]; hang = S['hang'] * smooth(2., .30 * H, d); low = smooth(.5, 1., d / (H * (1 - base)))
    if kind != 'cedar':
        end = np.clip(.52 * L, .22, .92) * g.uniform(.85, 1.12, n); B.put(A, a, end * .55, g.normal(0, .06, n), g.normal(.05, .05, n), end, S['tint'] + .46 + lt, g.normal(0, S['roll'], n), br)
        b = end * .30 + .15                                           # short upright twigs on the back of the limb: they hide its straight line and make the ends knobbly
        while (b < F * .85).any():
            ii = a[(b < F * .85) & (g.random(n) < .85 * thin) & (L > .8)]; k = len(ii); B.put(A, ii, b[ii], g.normal(0, .45, k), g.uniform(.10, .60, k), g.uniform(.24, .52, k) * np.clip(L[ii] / 2.4, .5, 1.), S['tint'] + .40 - .75 * b[ii] / F[ii] + lt[ii], g.normal(0, .5, k), br[ii]); b = b + S['step'] * 1.35 * g.uniform(.7, 1.4, n)
        for sg in (-1., 1.):
            b = end * .55 + S['step'] * g.uniform(.15, .75, n)
            while (b < F).any():
                ok = (b < F) & (g.random(n) < .90 * thin) & (L > .55); ii = a[ok]; b_ = b[ok]; u = b_ / F[ok]; k = len(ii)
                sz = np.minimum(.34 + .66 * b_, S['side'] * np.clip(L[ok] / 2.4, .35, 1.)) * (1 - .45 * smooth(.62, 1., u)) * np.clip(g.lognormal(0, .17, k), .6, 1.35); B.put(A, ii, b_, sg * (S['ang'][0] + (S['ang'][1] - S['ang'][0]) * u + g.normal(0, .10, k)), .03 - hang[ok] * g.uniform(.4, 1.6, k), sz, S['tint'] + .30 - .75 * u + lt[ok] + g.normal(0, .08, k), g.normal(0, S['roll'], k) - sg * .5 * hang[ok], br[ok])
                b = b + S['step'] * g.uniform(.72, 1.35, n) * np.clip(L / 2.2, .45, 1.)
    else:                                                             # every limb carries a few separate clumps, each a small branch with hanging fans
        P = [np.minimum(.95, .75 * L)]; K = []; b = P[0] * .75
        def clump(ii, back, an, ln, u):
            q, e = A.at(ii, 1 - np.clip(back / L[ii], 0, .97)); sd = nrm(np.cross(e, UP)); k = len(ii); o = nrm(e * np.cos(an)[:, None] + sd * np.sin(an)[:, None] + UP * g.normal(.10, .12, k)[:, None]); c = Cords(q, o, ln, UP * g.uniform(-.05, .25, k)[:, None], .004 + .006 * ln, .003, A.rnd[ii], 1., 1.); K.append((c, ii, u))
        clump(a, 0 * L + .02, 0 * L, np.clip(.24 * L, .12, .55), 0 * L)
        while (b < F).any():
            sg = np.where(g.random(n) < .5, -1., 1.)
            for f in (1., -1.):
                ok = (b < F) & (L > .8) & (g.random(n) < (.92 if f > 0 else .55) * thin); ii = a[ok]; k = len(ii); clump(ii, b[ok] + g.uniform(-.1, .1, k), f * sg[ok] * g.uniform(*S['ang'], k), np.clip(.30 * b[ok] + .22, .2, S['side']) * g.uniform(.7, 1.25, k), b[ok] / F[ok])
            b = b + S['step'] * g.uniform(.75, 1.35, n)
        for c, ii, u in K:
            wood.append(c.tubes(1 if lite else 2, 3)); k = len(ii); j = np.arange(k)
            for back, an, sc in ((.0, .0, 1.), (.16, .75, .92), (.22, -.75, .92), (.55, 1.05, .84), (.62, -1.05, .84)):
                m = (g.random(k) < (1 if back == 0 else .84) * thin) & ((back < .6) | (c.L > .38)); j_ = j[m]; q = len(j_); sz = np.clip(.58 + .52 * c.L[m], .28, 1.12) * sc * g.uniform(.78, 1.22, q) * np.clip(L[ii[m]] / 1.8, .40, 1.)
                B.put(c, j_, back * c.L[m] + .01, an + g.normal(0, .22, q), -hang[ii[m]] * g.uniform(.2, 2.2, q) + g.normal(.04, .12, q), sz, S['tint'] + .34 - .62 * u[m] - .16 * back + lt[ii[m]] + g.normal(0, .09, q), g.normal(0, S['roll'], q), br[ii[m]], side=True)
    # bare twigs on the shaded inner half of the limbs
    if not lite:
        ii = np.repeat(a[L > 1.4], 3); k = len(ii); q, e = A.at(ii, g.uniform(.10, .48, k)); c = Cords(q, nrm(e * .6 + nrm(np.cross(e, UP)) * np.where(g.random(k) < .5, -1, 1)[:, None] + UP * g.normal(-.25, .3, k)[:, None]), g.uniform(.15, .60, k), g.normal(0, .15, (k, 3)), .005, .002, g.random(k), 1., 1., 1.); wood.append(c.tubes(3, 3))
    # the leading shoot
    f = kind != 'cedar'; m = 17; zt = H - np.r_[.55, .42, .50, .62, .78, .92, 1.1, 1.1 + .19 * np.arange(1, 11)]; az = GA * np.arange(m) + seed; el = np.r_[1.5, np.linspace(1.05, .35, m - 1)]; hh = np.stack([np.cos(az), np.sin(az), 0 * az], 1); o = nrm(hh * np.cos(el)[:, None] + UP * np.sin(el)[:, None]); v = np.where(np.arange(m)[:, None] == 0, np.array([1., 0, 0]), UP); x = nrm(v - o * (o * v).sum(1)[:, None]); B.l.append((cen(zt), np.stack([x, np.cross(o, x), o], -1), np.r_[.62, np.linspace(.24, .66, m - 1) * g.uniform(.8, 1.15, m - 1)], S['tint'] + .35 + g.normal(0, .1, m), np.zeros(m)))
    P, R, Z, T, W = [np.concatenate(v) for v in zip(*B.l)]; q = P[:, None] + R[:, None, :, 2] * (np.linspace(.2, 1, 6)[None] * Z[:, None])[..., None]; ok = (np.linalg.norm((q - cen(q[..., 2].ravel()).reshape(q.shape))[..., :2], axis=-1) > rad(q[..., 2]) * 1.08).all(1); ok[-17:] = True; P, R, Z, T, W = [v[ok] for v in (P, R, Z, T, W)]      # nothing may grow through the stem
    return dict(wood=wood, unit=S['unit'], bough=dict(pos=P, R=R, scl=Z, idx=g.integers(0, 6, len(P)), tint=np.clip(T, -.9, .9), brown=W))


# ---------------------------------------------------------------- boughs, 1 m long
def fir_axes(g, up, per, flat, wide):
    A = Cords([[0., 0, 0]], [[0, 0, 1.]], 1., [[up, g.normal(0, .06), 0]], .0065, .0025, .5, 1, .5); B = G.kids(A, per, .07, .985, lambda l, s: wide * l * (1 - s) ** .55 * np.minimum(1, .40 + 2.2 * s) + .05, (1.10, .72), g, .16, .0036, .0016, alternate=np.pi / 2, jit=.45); B = B.take(g.random(len(B)) > .14); B.w0[:] = .9; B.w1[:] = .3; B.d[:, 0] = B.d[:, 0] * flat + g.normal(.03, .05, len(B)); B.d = nrm(B.d); B.b[:, 0] = up * .7 + g.normal(0, .03, len(B)); return A, B


def firfan(seed, detail=1, up=.20, flat=.30, nl=.029, wide=.52):
    """narrow flat branch of a fir: fingers with air between them, ends turned up"""
    g = np.random.default_rng(seed + 300); A, B = fir_axes(g, up, 19, flat, wide); C = G.kids(B.take(B.L > .10), 19, .22, .95, lambda l, s: .44 * l * (1 - s) ** .8 + .028, (.85, .65), g, .14, .0024, .0014, alternate=np.pi / 2, jit=.28); C.w0[:] = .5; C.d[:, 0] *= flat; C.d = nrm(C.d); C.b[:, 0] = up * .6
    for c in (B, C): c.dead[g.random(len(c)) < .025] = 1
    if detail >= 2: return G.join([A.tubes(8, 5), B.tubes(3, 4), C.tubes(2, 3), G.leaves(A, 420, nl, .0014, .95, g, 'thin', .25), G.leaves(B, 540, nl, .0014, .95, g, 'thin'), G.leaves(C, 580, nl * .92, .0014, .92, g, 'thin')])
    return G.join([A.tubes(4, 3), darts(B, .020 + .02 * B.L, g), darts(B, .020 + .02 * B.L, g), darts(C, .020, g), darts(C, .020, g), G.leaves(A, 170, nl, .0040, .75, g, 'thin', .15), G.leaves(B, 200, nl, .0042, .75, g, 'thin'), G.leaves(C, 200, nl * .95, .0042, .75, g, 'thin')])


def strips(c, w, g, tilt, mid=.45):
    """twigs as pointed flat strips of 3 triangles lying in the plane of the fan, each one tilted a little"""
    n = len(c); i = np.arange(n); a, b, e = c.at(i, np.zeros(n)), c.at(i, np.full(n, mid)), c.at(i, np.ones(n))[0]; s = nrm(np.cross(b[1], [1., 0, 0])); s = nrm(s + np.array([1., 0, 0]) * g.normal(0, tilt, n)[:, None]); r = np.broadcast_to(w, n)[:, None]; v = np.stack([a[0] + s * r * .45, a[0] - s * r * .45, b[0] + s * r, b[0] - s * r, e], 1); f = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]]); col = np.stack([np.repeat(c.rnd[:, None], 5, 1), np.zeros((n, 5)), np.tile([0, 0, .5, .5, 1.], (n, 1)), np.repeat(c.dead[:, None], 5, 1)], -1); return G.soup(v.reshape(-1, 3), (f[None] + i[:, None, None] * 5).reshape(-1, 3), col.reshape(-1, 4))


def darts(c, w, g):
    """twigs as single long triangles, each turned its own way round its axis"""
    n = len(c); i = np.arange(n); a, b = c.at(i, np.zeros(n))[0], c.at(i, np.ones(n))[0]; d = c.at(i, np.full(n, .5))[1]; q = turn(d, np.full(n, np.pi / 2), g.uniform(0, 6.283, n)) * np.broadcast_to(w, n)[:, None]; k = b - a; v = np.stack([a + k * .12 + q, a + k * .30 - q, b], 1); col = np.stack([np.repeat(c.rnd[:, None], 3, 1), np.zeros((n, 3)), np.tile([.1, .3, 1.], (n, 1)), np.repeat(c.dead[:, None], 3, 1)], -1); return G.soup(v.reshape(-1, 3), np.arange(3 * n).reshape(-1, 3), col.reshape(-1, 4))


def firfan_light(seed, up=.20, flat=.30, wide=.52):
    g = np.random.default_rng(seed + 300); A, B = fir_axes(g, up, 19, flat, wide); C = G.kids(B.take(B.L > .10), 6.6 / wide, .15, .92, lambda l, s: .50 * l * (1 - s) ** .7 + .05, (.85, .65), g, .14, .0024, .0014, alternate=np.pi / 2, jit=.28); C.d[:, 0] *= flat; C.d = nrm(C.d); T = Cords(A.at(np.array([0]), np.array([.55]))[0], A.at(np.array([0]), np.array([.8]))[1], .47, 0., .01, .01, .6); A.r0[:] = .009
    return G.join([A.tubes(1, 3), darts(B, .036 + .035 * B.L, g), darts(C, .034, g), strips(T, .036, g, .1)])


def cedar_axes(g, per):
    A = Cords([[0., 0, 0]], [[0, 0, 1.]], .66, [[.03, -g.uniform(.10, .42), 0]], .0055, .002, .5, 1, .5); B = G.kids(A, per, .06, .985, lambda l, s: .66 * l * (1 - s) ** .45 * np.minimum(1, .40 + 1.8 * s) + .10, (1.15, .30), g, .12, .0022, .0014, alternate=np.pi / 2, jit=.30); B.w0[:] = .5; B.d[:, 0] = B.d[:, 0] * .3 + g.normal(0, .16, len(B)); B.d = nrm(B.d); B.b[:, 0] = g.normal(0, .14, len(B)); B.b[:, 1] -= g.uniform(.05, .45, len(B)); return A, B


def cedarfan(seed, detail=1):
    """incense cedar: a branch end with separate flat fans of scale cords"""
    g = np.random.default_rng(seed + 600); A, B = cedar_axes(g, 23); C = G.kids(B, 48, .10, .98, lambda l, s: .40 * l * (1 - s) ** .45 + .030, (.95, .55), g, .2, .0016, .0011, alternate=np.pi / 2, jit=.3); D = G.kids(C.take(C.L > .034), 64, .1, .96, lambda l, s: .42 * l * (1 - s) ** .5 + .012, (.70, .5), g, .2, .0013, .001, alternate=np.pi / 2, jit=.3)
    for c in (B, C): c.dead[g.random(len(c)) < .02] = 1
    if detail >= 2: return G.join([A.tubes(6, 4), B.tubes(3, 3), C.tubes(2, 3), D.tubes(1, 3), G.leaves(C, 260, .008, .0011, .30, g, 'thin'), G.leaves(D, 280, .007, .0011, .30, g, 'thin')])
    return G.join([A.tubes(3, 3), B.tubes(2, 3), darts(B, .010 + .022 * B.L, g), darts(C, .0125, g), darts(C, .0125, g), darts(D.take(g.random(len(D)) < .7), .0085, g)])


def cedarfan_light(seed):
    g = np.random.default_rng(seed + 600); A, B = cedar_axes(g, 23); A.r0[:] = .008; C = G.kids(B, 13, .10, .95, lambda l, s: .42 * l * (1 - s) ** .45 + .06, (.95, .55), g, .2, .002, .001, alternate=np.pi / 2, jit=.3); return G.join([A.tubes(1, 3), darts(B, .026 + .06 * B.L, g), darts(C, .036, g)])


UNITS = dict(firfan=lambda s, d: firfan(s, d), firflat=lambda s, d: firfan(s + 50, d, up=.12, flat=.22, nl=.023, wide=.66), cedarfan=lambda s, d: cedarfan(s, d))
LIGHT = dict(firfan=lambda s: firfan_light(s), firflat=lambda s: firfan_light(s + 50, up=.12, flat=.22, wide=.66), cedarfan=lambda s: cedarfan_light(s))
MAT = dict(firfan='fir', firflat='fir', cedarfan='cedar')


def check(t, cen, rad):
    """boughs whose middle line or edges come inside the stem, and boughs that do not start on wood (m)"""
    b = t['bough']; bad = 0; s = np.linspace(.15, 1, 8); pts = b['pos'][:, None] + b['R'][:, None, :, 2] * (s[None] * b['scl'][:, None])[..., None]; v = np.concatenate([pts, pts + b['R'][:, None, :, 1] * (.25 * b['scl'])[:, None, None], pts - b['R'][:, None, :, 1] * (.25 * b['scl'])[:, None, None]], 1); z = v[..., 2]; r = np.linalg.norm(v[..., :2] - cen(z.ravel()).reshape(*z.shape, 3)[..., :2], axis=-1); bad = ((r < rad(z) * .95) & (z < cen(np.array([1.]))[0, 2] * 1e9)).any(1); from scipy.spatial import cKDTree
    w = G.join(t['wood']); q = w['v'][w['f']]; u = np.random.default_rng(0).dirichlet([1, 1, 1], (len(q), 12)); p = np.einsum('nkj,njc->nkc', u, q).reshape(-1, 3); far = cKDTree(p).query(b['pos'][:-17])[0]; return int(bad[:-17].sum()), float(far.max())
