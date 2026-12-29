"""Clothes of the two people: cut flat, sewn on the body with level arms, simulated while the body moves from there into the pose of the recording, one layer after the other.
  people/py/bin/python src/people_dress.py <woman|child> <haul|home> [from=<garment>]      -> people/tmp/dress_<who>_<moment>.npz, one <who>_<moment>_<garment>.npz per layer (kept, so a run can start at any layer)
Own space of the person (people_body.Place brings it to the balcony). 30 pictures a second."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_body as B, people_human as H, people_make as K, people_sew as S, people_cloth as C, warp as wp
from people_human import unit
from scipy.spatial import cKDTree, ConvexHull
from scipy.interpolate import CubicSpline
OUT = K.OUT + '/tmp'
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
TIME = dict(woman=(40, 150, 196, 236), child=(26, 26, 70, 106))          # cloth has settled, body starts to move, body is in the pose, end


# ---------------------------------------------------------------- the body on its way into the pose
class Move:
    def __init__(s, who, mo):
        s.who, s.mo = who, mo; h = s.h = B.human(who); s.A = B.tpose(h); po, s.place = K.POSES[mo][who](h); s.B = po.state(); s.t = TIME[who]; s.T = K.tris(h)
        a, b = s.t[1], s.t[2]; s.X = []; s.M = []
        for k in range(s.t[3]):
            if k <= a or k >= b:
                if k in (0, b): B.between(h, s.A, s.B, 0. if k <= a else 1.); s.X.append(h.body()[:13380].astype('f4')); s.M.append(h.mats())
                else: s.X.append(s.X[-1]); s.M.append(s.M[-1])
            else: B.between(h, s.A, s.B, float(sm((k - a) / (b - a)))); s.X.append(h.body()[:13380].astype('f4')); s.M.append(h.mats())
        B.between(h, s.A, s.B, 0.); s.J = {n: h.P[i].copy() for n, i in h.I.items()}; W = h.b['W'][:13380]; s.W = W
        u, v = np.array([(a / 5, b / 5) for a in range(6) for b in range(6 - a)]).T; a, b, c = (s.X[0][s.T[:, i]] for i in range(3)); s.D = (a[:, None] * (1 - u - v)[None, :, None] + b[:, None] * u[None, :, None] + c[:, None] * v[None, :, None]).reshape(-1, 3); tw = W[:, [i for i, q in enumerate(h.N) if q.startswith(('pelvis', 'spine', 'thigh', 'clavicle'))]].sum(1); s.Dt = s.D[np.repeat(tw[s.T].mean(1) > .5, len(u))]
        s.part = lambda *n: np.flatnonzero(W[:, [i for i, q in enumerate(h.N) if q.startswith(n)]].sum(1) > .5)
        s.trunk = s.part('pelvis', 'spine', 'thigh', 'clavicle'); wx, wy, wz = s.place.dir([-1., 0, 0]); s.wind0 = np.array([wx, wy, wz])

    def wind(s, t): return tuple(s.wind0 * 1.3 * float(np.clip((t * 30 - s.t[2] + 6) / 12, 0, 1)) * (1 + .35 * np.sin(5 * t)))


@wp.kernel
def near(m: wp.uint64, x: wp.array(dtype=wp.vec3), f: wp.array(dtype=int), uv: wp.array(dtype=wp.vec2)):
    i = wp.tid(); q = wp.mesh_query_point_no_sign(m, x[i], .5); f[i] = q.face; uv[i] = wp.vec2(q.u, q.v)


def frame(a, b, c): x = unit(b - a); n = unit(np.cross(b - a, c - a)); return np.stack([x, np.cross(n, x), n], 1)


def stick(P, v, T):
    """points that ride on the surface (v, T) -> f(x) = where they are when the surface is at x"""
    P = np.asarray(P, float); n = len(P); T = np.asarray(T); m = wp.Mesh(points=C.V3(v), indices=C.IN(T.ravel())); f, u = wp.zeros(n, dtype=int), wp.zeros(n, dtype=wp.vec2); wp.launch(near, n, [m.id, C.V3(P), f, u]); f, u = f.numpy(), u.numpy(); b = np.c_[u, 1 - u.sum(1)]; t = T[f]
    at = lambda x: (np.einsum('nk,nkd->nd', b, x[t]), frame(x[t[:, 0]], x[t[:, 1]], x[t[:, 2]])); o, A = at(np.asarray(v, float)); L = np.einsum('nij,nj->ni', A, P - o)
    def go(x): o, A = at(np.asarray(x, float)); return o + np.einsum('nji,nj->ni', A, L)
    return go


def hull_ring(Q, z, gap, reach=.014, n=240):
    """tight line round points at height z -> r(angle), centre, length. Angle 0 = left (+x), -90 degrees = front"""
    q = Q[np.abs(Q[:, 2] - z) < reach][:, :2]; q = q[ConvexHull(q).vertices]; c = (q.min(0) + q.max(0)) / 2; a = np.linspace(-np.pi, np.pi, n, endpoint=False); d = np.stack([np.cos(a), np.sin(a)], 1); r = np.zeros(n); p = q - c
    for i in range(len(p)):
        x, y = p[i], p[(i + 1) % len(p)]; e = y - x; den = d[:, 0] * e[1] - d[:, 1] * e[0]; t = (x[0] * e[1] - x[1] * e[0]) / (den + 1e-15); u = (x[0] * d[:, 1] - x[1] * d[:, 0]) / (den + 1e-15); ok = (t > 0) & (u >= -1e-6) & (u <= 1 + 1e-6); r[ok] = t[ok]
    r += gap; P = c + d * r[:, None]; L = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum(); return (lambda b: np.interp(b, a, r, period=2 * np.pi)), c, L


def around(G, hw):
    """angle round the body of every point of a front-and-back garment"""
    f = np.clip(G['rest'][:, 0] / hw, -1, 1); return np.where(G['side'] == 2, np.pi / 2 - f * np.pi / 2, -np.pi / 2 + f * np.pi / 2)


# ---------------------------------------------------------------- garments
def bodice(m, ds, half, hem, L, low, neck, depth, ease=(.012, .020), nf=.075, nb=.015, gn=.7, gc=.7, band=.012, flare=.005, wave=0., bell=0.):
    """shirt or pullover cut from the measures of this body: low = room under the arm at the armpit and at the cuff, depth = armpit below the middle of the arm, bell = extra width half way down"""
    V = m.X[0]; J = m.J; ax = np.abs(V[:, 0]); X = np.linspace(neck * .7, L + .02, 50); V2 = m.D[(m.D[:, 2] < J['upperarm_l'][2] + .06)]; a2 = np.abs(V2[:, 0]); tp = S.filled([V2[np.abs(a2 - x) < .010, 2] .max(keepdims=True) if (np.abs(a2 - x) < .010).any() else [] for x in X]); tp = np.maximum.accumulate(tp[::-1])[::-1]; t = lambda x: np.interp(x, X, tp); za = J['upperarm_l'][2]
    xs = np.r_[neck, np.linspace(neck + .03, L, 6)]; up = S.curve(np.stack([xs, t(xs) + np.interp(xs, [neck, L], ease)], 1)); zu = lambda x: np.interp(x, up[:, 0], up[:, 1]); zL = zu(L) - ease[1]; x1 = half + .55 * (L - half); w0 = zu(half + .02) - depth
    und = S.curve([(L, zL - low[1]), (x1, .5 * (zL - low[1]) + .5 * (zu(x1) - low[0] - ease[1])), (half + .035, w0 + .030), (half + .004, w0 - .012), (half + bell, (w0 + hem) / 2), (half + flare, hem)]); mir = lambda P: np.asarray(P)[::-1] * [-1, 1]; u = np.linspace(half + flare, -half - flare, 60); he = np.stack([u, hem + wave * np.sin(u * 23) * np.cos(u / half * 1.5)], 1); zn = up[0, 1]; nk = lambda d: S.curve([(-neck, zn), (-neck * .62, zn - d * .8), (0, zn - d), (neck * .62, zn - d * .8), (neck, zn)])
    E = lambda d: [(up, 1), ([(L, up[-1, 1]), (L, und[0, 1])], 0), (und, 1), (he, 0), (mir(und), 1), ([(-L, und[0, 1]), (-L, up[-1, 1])], 0), (mir(up), 1), (nk(d), 0)]
    rest, sd, T, sewn, raw, If = S.join(E(nf), E(nb), ds); d = cKDTree(S.resample(np.concatenate([up, und]), .003)); d = np.minimum(d.query(rest)[0], d.query(rest * [-1, 1])[0]); R = np.abs(rest[:, 0]); by = S.filled([V2[(np.abs(a2 - x) < .012) & (V2[:, 2] > t(x) - .014), 1] for x in X]); y0 = np.interp(R, X, by); y = np.minimum(np.sqrt(np.clip(d, 0, None) * .24), .165)
    rd = cKDTree(rest[raw]).query(rest)[0]; bl = np.clip((rd - band) / .02, 0, 1); atn = (R < neck + .04) & (rest[:, 1] > zn - max(nf, nb) - .05); atc = R > L - .045; ga = np.where(atn, gn + (1 - gn) * bl, np.where(atc, gc + (1 - gc) * bl, 1.)); return dict(rest=rest, side=sd, tri=T, d=d, raw_d=rd, ga=ga, x0=np.stack([rest[:, 0], y0 + np.where(sd == 1, -y, np.where(sd == 2, y, 0)), rest[:, 1]], 1), zn=zn, L=L)


def blouse(m, half, hem, L, low, neck, depth=.15, ds=.0072, tucked=None, **k):
    """square-cut; tucked = height of the waistband it disappears in"""
    V = m.X[0]; G = bodice(m, ds, half, hem, L, low, neck, depth, wave=0. if tucked else .004, **k); hold = None; pins = None
    e, P = C.neckband(G, V, m.T, m.h_t(), neck=neck, up=m.neck_up); f = stick(P, V, m.T); hold = (e, lambda k: f(m.X[k]).astype('f4'), m.neck_hold)
    if tucked:
        R = G['rest']; b = np.flatnonzero((G['raw_d'] < 1e-6) & (R[:, 1] < hem + .004) & (np.abs(R[:, 0]) < half + .03)); r, c, Lw = hull_ring(m.Dt, tucked, .005); a = around(G, half + .01)[b]; q = np.c_[c + np.stack([np.cos(a), np.sin(a)], 1) * r(a)[:, None], np.full(len(b), tucked)]; g = stick(q, V, m.T); x0 = G['x0'][b].copy(); pins = (b, lambda k: (x0 * (1 - sm(k / 16)) + g(m.X[k]) * sm(k / 16)).astype('f4'))
        z = R[:, 1] - hem; k_ = Lw / (4 * half); G['ga'] = np.where((np.abs(R[:, 0]) < half + .03) & (z < .06), np.minimum(G['ga'], k_ + (1 - k_) * np.clip(z / .05, 0, 1)), G['ga'])
    return G, dict(pins=pins, hold=hold, shade=np.where(G['side'] == 1, .8, .8))


def skirt(m, zw, zh, top, low, gap=.013, ds=.0088, pleats=23, seed=2):
    """long gathered skirt: top, low = half widths of the flat panels at waist and hem"""
    V = m.X[0]; G = C.tube([(top, zw), (top + (low - top) * .5, (zw + zh) / 2), (low, zh)], ds); R = G['rest']; z = R[:, 1]; hw = np.interp(z, [zh, (zw + zh) / 2, zw], [low, top + (low - top) * .5, top]); a = around(G, hw); r, c, Lw = hull_ring(m.Dt, zw, gap); G['ga'] = np.where(zw - z < .05, Lw / (4 * top) + (1 - Lw / (4 * top)) * np.clip((zw - z - .012) / .035, 0, 1), 1.)
    b = sm((zw - z) / .22); q = np.random.default_rng(seed).uniform(0, 6.28, 4); w = np.sin(pleats * a + q[0] + .8 * np.sin(3 * a + q[1])) + .5 * np.sin(11 * a + q[2]); rr = r(a) * (1 - b) + (4 * hw / 2 / np.pi) * .96 * b + .010 * w * np.clip((zw - z) / .04, 0, 1); hip = np.array([hull_ring(m.Dt, y, .02)[0](a[i:i + 1])[0] if y > m.J['thigh_l'][2] - .1 else 0. for i, y in [(0, 0.)]]); G['x0'] = np.c_[c + np.stack([np.cos(a), np.sin(a)], 1) * rr[:, None], z]
    zs = np.linspace(m.J['thigh_l'][2] - .12, zw, 9); hr = [hull_ring(m.Dt, y, .012) for y in zs]
    for i in range(9):                                                    # outside of the hips from the start
        o = np.abs(z - zs[i]) <= (zs[1] - zs[0]) / 2 + 1e-6; ri, ci, _ = hr[i]; d = G['x0'][o, :2] - c; G['x0'][o, :2] = c + unit(d) * np.maximum(np.linalg.norm(d, axis=1), ri(a[o]) + np.linalg.norm(ci - c))[:, None]
    t = np.flatnonzero(z > zw - 1e-6); f = stick(np.c_[c + np.stack([np.cos(a[t]), np.sin(a[t])], 1) * r(a[t])[:, None], z[t]], V, m.T); G['ang'] = a; return G, dict(pins=(t, lambda k: f(m.X[k]).astype('f4')), shade=np.ones(len(z)))


def panel(E, ds, seed=3):
    P, T, idx = S.panel(E, ds, seed); e = np.concatenate([i[:-1] for i in idx]); return dict(rest=P, side=np.ones(len(P), int), tri=T, d=np.full(len(P), .01), raw_d=cKDTree(P[e]).query(P)[0], ga=np.ones(len(P))), idx


def apron(m, sk, Xs, zw, zl, top, low, wide=.36, gap=.022, ds=.0078):
    """linen apron over the skirt: top, low = half widths, `wide` = the length of waist it is gathered on"""
    x = np.linspace(-1, 1, 40); P = lambda q, z: np.stack([x * q, z + 0 * x], 1); E = [(np.array([(top, zw), (low, zl + .02), (low - .02, zl)]), 0), (P(low - .02, zl)[::-1], 0), (np.array([(-low + .02, zl), (-low, zl + .02), (-top, zw)]), 0), (P(top, zw), 0)]; G, idx = panel(E, ds, 5); R = G['rest']; V = m.X[0]; r, c, Lw = hull_ring(m.Dt, zw, gap); k = wide / (2 * top); z = R[:, 1]; G['ga'] = k + (1 - k) * np.clip((zw - z - .008) / .03, 0, 1)
    s = R[:, 0] * k; rm = r(np.array([-np.pi / 2]))[0]; a = -np.pi / 2 + s / (rm * 1.18); q = Xs[0]; oq = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]); rq = np.linalg.norm(q[:, :2] - c, axis=1); sp = R[:, 0] * (1 - .25 * np.clip((zw - z) / .3, 0, 1)); a2 = -np.pi / 2 + (a + np.pi / 2) * (1 + .5 * sm((zw - z) / .3)); tr = cKDTree(np.c_[oq * .4, q[:, 2]]); rad = rq[tr.query(np.c_[a2 * .4, z], k=6)[1]].max(1) + .012
    G['x0'] = np.c_[c + np.stack([np.cos(a2), np.sin(a2)], 1) * rad[:, None], z]; t = np.flatnonzero(z > zw - 1e-6); ring = np.c_[c + np.stack([np.cos(a[t]), np.sin(a[t])], 1) * r(a[t])[:, None], z[t]]; f = stick(ring, V, m.T); x0 = G['x0'][t].copy(); G['pin_a'] = a[t]; return G, dict(pins=(t, lambda k: (x0 * (1 - sm(k / 12)) + f(m.X[k]) * sm(k / 12)).astype('f4')), shade=np.ones(len(z)))


def path(P, t0, t1, up=None):
    """soft way through places, eased at both ends"""
    P = np.asarray(P, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = CubicSpline(u / u[-1], P); return lambda k: f(float(sm((k - t0) / (t1 - t0))))


def shawl(m, ds=.0105, deep=.62, tail=.13, seed=6):
    """a big triangle of wool: laid over back and level arms, its two corners are led over the shoulders, crossed on the chest, round under the arms and tied behind"""
    V = m.X[0]; J = m.J; zs = J['upperarm_l'][2]; nk = J['neck_01']; tr = V[m.trunk]; zc, zw = zs - .13, m.zw + .055; rc, cc, _ = hull_ring(m.Dt, zc, .035); rw, cw, _ = hull_ring(m.Dt, zw, .035); at = lambda r, c, a, z, o=0.: np.array([*(c + np.array([np.cos(a), np.sin(a)]) * (r(np.array([a]))[0] + o)), z]); d = np.radians
    # way of the left corner over the body: neck, shoulder, chest, right side of the waist, back
    way = [np.array([0, nk[1] + .075, nk[2] + .02]), np.array([.085, nk[1] - .01, zs + .055]), at(rc, cc, d(-90), zc), at(rw, cw, d(-150), zw + .02), at(rw, cw, d(170), zw), at(rw, cw, d(90), zw)]; L = sum(np.linalg.norm(b - a) for a, b in zip(way, way[1:])) * 1.12; HL = L + tail; print('  shawl: half of the long edge %.2f m' % HL)
    x = np.linspace(-1, 1, 90); low = np.stack([x * HL, -deep * (1 - np.abs(x)) ** .92 - .035 * (1 - np.abs(x) ** 8)], 1); top = np.stack([x[::-1] * HL, .035 * (1 - np.exp(-(x[::-1] / .10) ** 2)) - .035], 1); G, idx = panel([(low, 0), (top, 0)], ds, seed); R = G['rest']
    yb = tr[(tr[:, 2] > zc - .1), 1].max() + .03; armz = V[(np.abs(V[:, 0]) > .2), 2].max() + .035; X0 = np.stack([R[:, 0], np.full(len(R), yb), nk[2] + .03 + R[:, 1]], 1); over = np.clip((np.abs(R[:, 0]) - .06) / .05, 0, 1); lift = armz + .05 - (nk[2] + .03); X0[:, 2] += 0
    a = np.clip((np.abs(R[:, 0]) - .10) / .08, 0, 1); lay = np.clip(-R[:, 1], 0, None); X0[:, 1] = X0[:, 1] * (1 - a) + a * (yb + .02); G['x0'] = X0 + [0, 0, .01]      # hangs behind back and arms like a curtain
    c0, c1 = 28, 122; pins = []; sel = []; fin = []
    for g, late in ((-1, 0), (1, 5)):                                     # right corner first, the left one goes over it
        i = np.flatnonzero(np.linalg.norm(R - [g * (HL - tail), low[0, 1] * 0 - .03], axis=1) < .034); o = G['x0'][i]; ce = o.mean(0); M_ = np.array([g, 1, 1]); P = [ce, [g * .66, yb - .04, armz + .15], [g * .46, nk[1] - .22, armz + .12], [g * .20, at(rc, cc, d(-90), 0, .12)[1], zc + .20], [g * .02, at(rc, cc, d(-90), 0, .11)[1], zc + .08], at(rw, cw, d(-150), zw + .02, .09) * M_, at(rw, cw, d(170), zw, .07) * M_, at(rw, cw, d(118), zw + .004, .085) * M_, at(rw, cw, d(93), zw - .006 * g, .046 + .007 * (g > 0)) * M_]
        P = np.array([ce] + [np.asarray(p, float) for p in P[1:]]); f = path(P, c0 + late, c1 + late); q = (o - ce); sq = np.stack([q[:, 0] * .5, q[:, 1] + (np.arange(len(q)) % 3) * .002, q[:, 2] * .42], 1); sel.append(i); end = stick(P[-1:] + sq, V, m.T)
        def go(k, f=f, q=q, sq=sq, late=late, end=end): e = float(sm((k - c0 - late) / 60)); return (f(k) + q * (1 - e) + sq * e) if k < c1 + late else end(m.X[k])
        fin.append(go)
    # the middle of the long edge stays on the nape
    mid = np.flatnonzero((np.abs(R[:, 0]) < .10) & (R[:, 1] > -.05)); q0 = G['x0'][mid].copy(); y1 = V[(np.abs(V[:, 2] - nk[2] - .02) < .012) & (np.abs(V[:, 0]) < .02), 1].max() + .010; q1 = q0 * [.92, 0, 0] + np.c_[0 * q0[:, 0], y1 - .55 * np.abs(q0[:, 0]) ** 1.3 * 2, nk[2] + .020 + (q0[:, 2] - q0[:, 2].max()) * .95]; f1 = stick(q1, V, m.T)
    def choose(x, b=m.h.I['spine_03']):
        i = np.flatnonzero((np.abs(R[:, 0]) < .19 + .25 * R[:, 1]) & (R[:, 1] > -.33)); A = m.M[0][b]; p = x[i].copy(); p[:, 1] -= .005; p[:, 0] *= .97; return i, (p - A[:, 3]) @ A[:, :3]
    grab = (c0 + 2, choose, lambda k: m.M[min(k, len(m.M) - 1)][m.h.I['spine_03']], .035)
    def shoulders(x, b=m.h.I['spine_03']):                                # once it is tied it stays on both shoulders
        i = np.flatnonzero((x[:, 2] > zs - .035) & (np.abs(x[:, 0]) < .20) & (np.abs(x[:, 0]) > .06)); A = m.M[0][b]; return i, (x[i] - A[:, 3]) @ A[:, :3]
    grab = [grab, (c1 + 12, shoulders, grab[2], .03)]
    G['tie'] = np.concatenate(sel); hold = (mid, lambda k: (q0 * (1 - sm(k / 25)) + f1(m.X[k]) * sm(k / 25)).astype('f4'), .10); return G, dict(pins=(np.concatenate(sel), lambda k: np.concatenate([g(k) for g in fin]).astype('f4')), hold=hold, grab=grab, shade=np.ones(len(R)))


def scarf(m, ds=.0072, seed=7):
    """square of linen folded to a triangle, laid over the head, tied under the chin"""
    V = m.X[0]; J = m.J; hd = m.part('head'); q = V[hd]; k = m.h.k / .1; zt = q[:, 2].max(); yf = q[:, 1].min(); ey = m.h_t(); e = V[hd]; br = m.brow; ch = m.chin                     # forehead edge and chin on the level-armed body
    side = np.abs(q[np.abs(q[:, 2] - (br[2] - .03 * k)) < .02, 0]).max(); fr = np.array([0, br[1], br[2]]); ear = np.array([side + .012, br[1] + .075 * k, br[2] - .055 * k]); kn = ch + [0, .028 * k, -.026 * k]
    L = (np.linalg.norm(ear - fr) * 1.08 + np.linalg.norm(kn - ear)) * 1.03; HL = L + .075; deep = .46 * k; x = np.linspace(-1, 1, 70); low = np.stack([x * HL, -deep * (1 - np.abs(x)) ** .95 - .018 * (1 - np.abs(x) ** 8)], 1); top = np.stack([x[::-1] * HL, 0 * x], 1); G, idx = panel([(low, 0), (top, 0)], ds, seed); R = G['rest']; print('  scarf: half of the front edge %.2f m' % HL)
    # starts as a tent above the head: front edge at the forehead, falling to both sides and to the back
    hy = q[np.abs(q[:, 2] - br[2]) < .02 * k, 1]; ce_ = np.array([0, (hy.min() + hy.max()) / 2, br[2] - .010]); ra, rb, rc_ = side + .016, np.ptp(hy) / 2 + .016, zt - br[2] + .026; sc = .5 * np.pi * (rb + rc_) / 2 * .93; w_ = np.stack([R[:, 0], -R[:, 1] - sc], 1); rho = np.linalg.norm(w_, axis=1); u_ = w_ / (rho[:, None] + 1e-9); rd_ = 1 / np.sqrt((u_[:, 0] / ra) ** 2 + (u_[:, 1] / rb) ** 2); q4 = np.pi / 2 * (rd_ + rc_) / 2; th = np.minimum(rho / q4, 1) * np.pi / 2; more = np.maximum(rho - q4, 0); G['x0'] = ce_ + np.c_[u_ * (rd_ * np.sin(th) + more * .42)[:, None], rc_ * np.cos(th) - more * .90]; c0, c1 = 24, 78
    f0 = np.flatnonzero((np.abs(R[:, 0]) < .062 * k) & (R[:, 1] > -.004)); a0 = G['x0'][f0]; xx = a0[:, 0]; a1 = np.stack([xx, br[1] - .006 + 4.2 * xx ** 2 / k, br[2] + .004 - 1.2 * xx ** 2 / k], 1); g1 = stick(a1, V, m.T); sel, fin = [], []
    for g in (-1, 1):
        i = np.flatnonzero(np.linalg.norm(R - [g * (HL - .075), -.018], axis=1) < .022); o = G['x0'][i]; ce = o.mean(0); M_ = np.array([g, 1, 1]); P = np.array([ce, (ear + [.10, -.03, .02]) * M_, (ear + [.045, -.05, -.07 * k]) * M_, kn * [1, 1, 1] + [g * .008, -.004 * g, 0]]); f = path(P, c0, c1); q_ = o - ce; sq = np.stack([q_[:, 0] * .35, q_[:, 1] * .4 + (np.arange(len(q_)) % 3) * .0015, q_[:, 0] * -.5 * g + q_[:, 2] * .3], 1); end = stick(P[-1:] + sq, V, m.T); sel.append(i)
        def go(k, f=f, q_=q_, sq=sq, end=end): e = float(sm((k - c0) / (c1 - c0))); return (f(k) + q_ * (1 - e) + sq * e) if k < c1 else end(m.X[k])
        fin.append(go)
    ids = np.concatenate([f0] + sel); G['tie'] = np.concatenate(sel); return G, dict(pins=(ids, lambda k: np.concatenate([a0 * (1 - sm(k / 14)) + g1(m.X[k]) * sm(k / 14)] + [g(k) for g in fin]).astype('f4')), shade=np.full(len(R), .7))


def trousers(m, za, wide_hip=.075, wide_knee=.055, ds=.0068, over=.09):
    """knee trousers: za = height of the cut"""
    V = m.X[0]; J = m.J; hip, kn = J['thigh_l'], J['calf_l']; k = m.h.k / .1; xm = lambda z: np.abs(V[(np.abs(V[:, 2] - z) < .02) & (np.abs(V[:, 0]) < .3)][:, 0]).mean(); r = lambda z: (lambda q: np.ptp(q[q[:, 0] > 0, 0]) / 2)(V[(np.abs(V[:, 2] - z) < .012) & (np.abs(V[:, 0]) < .3)]); zc = hip[2] - .085 * k; zw = hip[2] + over; hw = np.abs(V[m.trunk][np.abs(V[m.trunk][:, 2] - zw) < .015, 0]).max()
    out = S.curve([(hw + .030, zw), (hip[0] + r(hip[2] - .12) + wide_hip, hip[2] - .04), (xm(kn[2] + .06) + r(kn[2] + .06) + wide_knee, kn[2] + .06), (xm(za) + r(za) + wide_knee, za)]); inn = S.curve([(max(.008, xm(za) - r(za) - wide_knee * .7), za), (max(.006, xm(kn[2] + .06) - r(kn[2] + .06) - wide_knee * .4), kn[2] + .06), (.006, zc - .03), (0, zc)]); mir = lambda Q: np.asarray(Q)[::-1] * [-1, 1]; hm = [(out[-1, 0], za), (inn[0, 0], za)]
    E = [(out, 1), (hm, 0), (inn, 1), (mir(inn), 1), (mir(np.array(hm)), 0), (mir(out), 1), ([(-hw - .030, zw), (0, zw), (hw + .030, zw)], 0)]; rest, side, T, sewn, raw, If = S.join(E, E, ds); d = cKDTree(S.resample(np.concatenate([out, inn]), .003)); d = np.minimum(d.query(rest)[0], d.query(rest * [-1, 1])[0]); zs = np.linspace(0, 1.0, 51); yb = S.filled([V[(np.abs(V[:, 2] - z) < .02) & (np.abs(V[:, 0]) < .25), 1] for z in zs]); y = np.minimum(np.sqrt(np.clip(d, 0, None) * .26), .15); y0 = np.interp(rest[:, 1], zs, yb)
    G = dict(rest=rest, side=side, tri=T, d=d, raw_d=cKDTree(rest[raw]).query(rest)[0], ga=np.ones(len(rest)), x0=np.stack([rest[:, 0], y0 + np.where(side == 1, -y, np.where(side == 2, y, 0)), rest[:, 1]], 1)); t = np.flatnonzero(rest[:, 1] > zw - 1e-6); rr, c, Lw = hull_ring(m.Dt, zw, .006); a = around(G, hw + .030)[t]; q = np.c_[c + np.stack([np.cos(a), np.sin(a)], 1) * rr(a)[:, None], np.full(len(t), zw)]; f = stick(q, V, m.T); x0 = G['x0'][t].copy(); g = Lw / (4 * (hw + .030)); z = rest[:, 1]; G['ga'] = np.minimum(1.05, g + (1 - g) * np.clip((zw - z - .012) / .03, 0, 1))
    return G, dict(pins=(t, lambda k: (x0 * (1 - sm(k / 10)) + f(m.X[k]) * sm(k / 10)).astype('f4')), shade=np.ones(len(z)))


# ---------------------------------------------------------------- who wears what
def setup(m):
    h = m.h; V = m.X[0]; J = m.J; k = h.k / .1; hd = m.part('head'); q = V[hd]
    class HT:                                                             # what tee() and neckband() want to know, on the level-armed body
        pass
    o = HT(); o.J = np.array([J[n] for n in h.N]); o.I = h.I; o.k = h.k; o.T = h.T; m.h_t = lambda: o
    e = np.concatenate([h.v0[14598:14670], h.v0[14670:14742]]).mean(0) - h.J[h.I['head']] + J['head']; zz = e[2] + .052 * k; mid = q[np.abs(q[:, 0]) < .012 * k]; f = mid[np.abs(mid[:, 2] - zz) < .008 * k]; m.brow = np.array([0, f[:, 1].min(), zz]); c = mid[mid[:, 2] < e[2] - .055 * k]; m.chin = c[np.argmin(c[:, 1] + .6 * c[:, 2])] * [0, 1, 1]
    m.zw = J['spine_01'][2] + .035 * k; m.neck_up = (.030, .000, .034); m.neck_hold = .05; el, wr = J['lowerarm_l'][0], J['hand_l'][0]; bw = np.abs(V[m.trunk][np.abs(V[m.trunk][:, 2] - m.zw) < .02, 0]).max()
    print(m.who, m.mo, 'waist %.3f (half width %.3f), shoulder %.3f, elbow %.3f, wrist %.3f, forehead' % (m.zw, bw, J['upperarm_l'][2], el, wr), m.brow.round(3), 'chin', m.chin.round(3))
    if m.who == 'woman':
        return [('blouse', lambda X: blouse(m, half=bw + .075, hem=m.zw - .035, L=el + .035, low=(.150, .115), neck=.090, tucked=m.zw - .012, gn=.7, gc=.70, bell=.012), dict(bend=.004, air=1.6)),
                ('skirt', lambda X: skirt(m, m.zw, .185, .50, .72), dict(bend=.0007, air=.7, mu=.3)),
                ('apron', lambda X: apron(m, None, X['skirt'], m.zw - .002, .300, .30, .335), dict(bend=.004, air=1.4, mu=.4)),
                ('shawl', lambda X: shawl(m), dict(bend=.0007, air=.8, mu=.6)),
                ('scarf', lambda X: scarf(m), dict(bend=.0016, air=1.4, mu=.5))]
    m.neck_up = (.020, .006, .026)
    return [('trousers', lambda X: trousers(m, J['calf_l'][2] - .030), dict(bend=.004, air=.8)),
            ('pullover', lambda X: blouse(m, half=bw + .085, hem=J['thigh_l'][2] - .055, L=wr - .030, low=(.105, .080), neck=.078, depth=.120, ds=.0066, gn=.9, gc=.8, ease=(.008, .012), nf=.05, bell=.015), dict(bend=.0022, air=.6))]


UNDER = dict(blouse=[], skirt=[], apron=['skirt'], shawl=['blouse', 'skirt', 'apron'], scarf=['blouse', 'shawl'], trousers=[], pullover=['trousers'])
THICK = dict(blouse=.0032, skirt=.0045, apron=.0035, shawl=.0050, scarf=.0035, trousers=.0040, pullover=.0045)


def rails():
    """the rails and bars at the corner she stands in, in world space"""
    P = [((12.627, -3.6, 8.685), (12.627, -1.45, 8.685), .036), ((12.627, -3.6, 8.20), (12.627, -1.45, 8.20), .034), ((12.4, -1.507, 8.62), (15.5, -1.507, 8.62), .034)] + [((12.665, y, 7.7), (12.665, y, 8.70), .022) for y in np.arange(-3.40, -1.5, .195)] + [((12.70, y, 7.7), (12.70, y, 8.80), .055) for y in (-3.48, -2.52, -1.58)]
    V, F = [], []
    for p, q, r in P:
        p, q = np.array(p), np.array(q); d = unit(q - p); e = unit(np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0])); f = np.cross(d, e); a = np.arange(14) * 2 * np.pi / 14; n = max(2, int(np.linalg.norm(q - p) / .05)); R = r * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * f); o = sum(len(v) for v in V); V.append((p + (q - p) * np.linspace(0, 1, n)[:, None, None] + R).reshape(-1, 3)); i = o + np.arange(n * 14).reshape(n, 14); A, B_, C_, D = i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]; F += [np.stack([A, B_, C_], 2).reshape(-1, 3), np.stack([A, C_, D], 2).reshape(-1, 3)]; F.append(np.array([[i[0, 0], i[0, j + 1], i[0, j]] for j in range(1, 13)] + [[i[-1, 0], i[-1, j], i[-1, j + 1]] for j in range(1, 13)]))
    return np.concatenate(V), np.concatenate(F)


def check(m, X, G, name):
    """how deep the finished garment is in what lies under it, and its stretch"""
    k = m.t[3] - 1; g = G[name]; x = X[name][-1]; r = []
    def sheet(y, T):                                                     # the same rule as in the simulation: beside and far behind an open sheet does not count
        me = wp.Mesh(points=C.V3(y), indices=C.IN(np.asarray(T).ravel())); f, u = wp.zeros(len(x), dtype=int), wp.zeros(len(x), dtype=wp.vec2); wp.launch(near, len(x), [me.id, C.V3(x), f, u]); f, u = f.numpy(), u.numpy(); b = np.c_[u, 1 - u.sum(1)]; t = T[f]; d = x - np.einsum('nk,nkd->nd', b, y[t]); nn = unit(np.cross(y[t[:, 1]] - y[t[:, 0]], y[t[:, 2]] - y[t[:, 0]])); L = np.linalg.norm(d, axis=1); a = (d * nn).sum(1); return np.where((np.abs(a) > .75 * L) & (a > -.014), a, .05)
    for n, y, T in [('body', m.X[k], m.T)] + [(u, X[u][-1], G[u]['tri']) for u in UNDER[name]] + ([('rail', m.rail(k), m.railT)] if m.mo == 'haul' else []): d = sheet(y, T) if n in UNDER else C.poke(x, y, T); r.append('%s %.1f mm, %.2f %% inside' % (n, d.min() * 1000, 100 * (d < -.001).mean()))
    T = g['tri']; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); l = np.linalg.norm(g['rest'][E[:, 0]] - g['rest'][E[:, 1]], axis=1) * g['ga'][E].mean(1); s = np.linalg.norm(x[E[:, 0]] - x[E[:, 1]], axis=1) / np.maximum(l, 1e-4); print('  CHECK', name, '|', ' | '.join(r), '| stretch 99 %%: %.2f' % np.percentile(s[l > .002], 99), '| lowest %.3f' % x[:, 2].min(), flush=True)


def run(who, mo, start=None, dry=False):
    m = Move(who, mo); L = setup(m); X, G = {}, {}; a, b = m.t[1], m.t[2]; names = [n for n, *_ in L]; go = names.index(start) if start else 0
    if mo == 'haul':
        v, m.railT = rails(); v = m.place.inn(v); far = m.place.dir([-1.2, 0, 0]); m.rail = lambda k: (v + far * (1 - float(sm((k - b + 4) / 14)))).astype('f4')
    for i, (n, make, mat) in enumerate(L):
        f = f'{OUT}/{who}_{mo}_{n}.npz'; t0 = time.time(); G[n], kw = make(X)
        if dry: X[n] = G[n]['x0'].astype('f4')[None]; print('  dry', n, len(X[n][0]), 'points', X[n][0].min(0).round(3), X[n][0].max(0).round(3), 'gathered %.2f to %.2f' % (G[n]['ga'].min(), G[n]['ga'].max())); [f_(k) for k in (0, 50, 100, m.t[3] - 1) for f_ in [kw[q][1] for q in ('pins', 'hold') if kw.get(q)]]; continue
        if i < go and os.path.exists(f): z = np.load(f); X[n] = C.unpack(z); G[n] = {**G[n], **{q: z[q] for q in z.files if q not in ('q', 'lo', 'sp')}}; continue
        so = [C.Solid(lambda k: m.X[k], m.T, .0062 if n == 'scarf' else .0035, mat.get('mu', .35))] + [C.Solid(lambda k, u=u: X[u][max(k, m.t[1] - 2)], G[u]['tri'], THICK[n], mat.get('mu', .35), .014) for u in UNDER[n]] + ([C.Solid(m.rail, m.railT, .004, .3)] if mo == 'haul' and n != 'scarf' else [])
        for q in (f, f + '.state.npz'): (os.remove(q) if os.path.exists(q) else 0)
        X[n] = C.wear(G[n], so, m.t[3], f, wind=m.wind, tag=f'{who} {n}', **{**mat, **kw}); check(m, X, G, n)
    if dry: np.savez(f'{OUT}/dressed_dry{who}_{mo}.npz', **{q: v for n in names for q, v in ((who + n + '_v', m.place.out(X[n][0])), (who + n + '_f', G[n]['tri']))}); return
    D = {}
    for n in names: D[n + '_v'] = X[n][-1]; D[n + '_f'] = G[n]['tri']; D[n + '_uv'] = G[n]['rest']; D[n + '_raw'] = G[n]['raw_d']; D[n + '_side'] = G[n]['side']; D[n + '_ga'] = G[n]['ga']; (D.update({n + '_tie': G[n]['tie']}) if 'tie' in G[n] else 0)
    D['early'] = np.concatenate([X[n][m.t[1] - 2] for n in names]); np.savez(f'{OUT}/dress_{who}_{mo}.npz', body=m.X[-1], mats=m.M[-1], **D)
    # quick look: everything worn, in world space, body only where it is bare
    bare = np.concatenate([m.part('head', 'neck', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'lowerarm', 'foot', 'ball', 'calf')]); keep = np.zeros(13380, bool); keep[bare] = 1; T = m.T[keep[m.T].all(1)]; Q = {who + 'body_v': m.place.out(m.X[-1]), who + 'body_f': T}
    for n in names: Q[who + n + '_v'] = m.place.out(X[n][-1]); Q[who + n + '_f'] = G[n]['tri']
    if who == 'woman' and mo == 'haul': Q['rope_line'] = np.concatenate([K.ROPE, [K.HAND_R, K.HAND_L]])
    np.savez(f'{OUT}/dressed_{who}_{mo}.npz', **Q)


if __name__ == '__main__':
    st = [a[5:] for a in sys.argv[3:] if a.startswith('from=')]; run(sys.argv[1], sys.argv[2], st[0] if st else None, 'dry' in sys.argv)
