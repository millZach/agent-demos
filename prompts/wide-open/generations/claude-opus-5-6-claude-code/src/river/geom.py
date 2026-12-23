"""Plants as numpy arrays. Every maker returns a Mesh: points, faces, and for each point k = (along 0..1, across -1..1, random 0..1), and a material number for each face."""
import math
import numpy as np

UP = np.array([0, 0, 1.0])


def unit(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Mesh:
    def __init__(s):
        s.V, s.K, s.T, s.Q, s.mt, s.mq, s.n = [], [], [], [], [], [], 0

    def add(s, v, k, tri=None, quad=None, mat=0):
        v = np.asarray(v, float).reshape(-1, 3); s.V.append(v); s.K.append(np.broadcast_to(np.asarray(k, float), v.shape))
        if tri is not None and len(tri):
            t = np.asarray(tri, int).reshape(-1, 3); s.T.append(t + s.n); s.mt.append(np.full(len(t), mat))
        if quad is not None and len(quad):
            q = np.asarray(quad, int).reshape(-1, 4); s.Q.append(q + s.n); s.mq.append(np.full(len(q), mat))
        s.n += len(v); return s

    def join(s, o, m=np.eye(4), mats=None):
        off = s.n; v = np.concatenate(o.V) @ m[:3, :3].T + m[:3, 3]; s.V.append(v); s.K.append(np.concatenate(o.K)); f = (lambda a: a) if mats is None else (lambda a: np.asarray(mats)[a])
        s.T += [t + off for t in o.T]; s.Q += [q + off for q in o.Q]; s.mt += [f(a) for a in o.mt]; s.mq += [f(a) for a in o.mq]; s.n += len(v); return s

    # -- parts
    def tube(s, path, rad, sides=6, mat=0, rnd=.5, cap=False):
        p = np.asarray(path, float); r = np.broadcast_to(np.asarray(rad, float), (len(p),)); d = unit(np.gradient(p, axis=0)); a = unit(np.cross(d[0], UP if abs(d[0][2]) < .9 else [1, 0, 0])); fr = []
        for i in range(len(p)):
            a = unit(a - d[i] * a.dot(d[i])); fr.append(a)
        a = np.array(fr); b = np.cross(d, a); th = np.arange(sides) * 2 * math.pi / sides
        v = p[:, None] + (a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None]) * r[:, None, None]
        n = len(p); k = np.zeros((n, sides, 3)); k[..., 0] = np.linspace(0, 1, n)[:, None]; k[..., 1] = np.cos(th); k[..., 2] = rnd
        i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij"); q = np.stack([i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j], -1)
        return s.add(v.reshape(-1, 3), k.reshape(-1, 3), quad=q.reshape(-1, 4), mat=mat)

    def leaves(s, P, A, N, L, W, form="kite", mat=0, rnd=None, rng=None):
        """Many leaves at once. P base, A direction, N upper side, L length, W width."""
        t, tri, quad = FORMS[form]; P, A = np.asarray(P, float), unit(A); S = unit(np.cross(A, N)); N = np.cross(S, A); c = len(P); L, W = np.broadcast_to(L, (c,)), np.broadcast_to(W, (c,)); m = len(t)
        v = P[:, None] + (S * W[:, None])[:, None] * t[None, :, 0:1] + (A * L[:, None])[:, None] * t[None, :, 1:2] + (N * L[:, None])[:, None] * t[None, :, 2:3]
        k = np.zeros((c, m, 3)); k[..., 0] = t[None, :, 1]; k[..., 1] = t[None, :, 0] * 2; k[..., 2] = (rng.random(c) if rnd is None else np.broadcast_to(rnd, (c,)))[:, None]; o = (np.arange(c) * m)[:, None, None]
        return s.add(v.reshape(-1, 3), k.reshape(-1, 3), None if tri is None else (tri[None] + o).reshape(-1, 3), None if quad is None else (quad[None] + o).reshape(-1, 4), mat)

    def sheet(s, g, k, mat=0):
        """g: (n, m, 3) grid of points."""
        n, m = g.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1)
        return s.add(g.reshape(-1, 3), k.reshape(-1, 3), quad=q.reshape(-1, 4), mat=mat)


# little leaves: x across (whole width 1), y along 0..1, z up
FORMS = {
    "kite": (np.array([(0, 0, 0), (.5, .42, .07), (0, 1, -.10), (-.5, .42, .07)]), np.array([(0, 1, 2), (0, 2, 3)]), None),
    "leaf": (np.array([(0, 0, 0), (.42, .22, .05), (.5, .52, .05), (0, 1, -.16), (-.5, .52, .05), (-.42, .22, .05), (0, .38, -.01)]), np.array([(0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)]), None),
    "blade": (np.array([(0, 0, 0), (.5, .30, .02), (-.5, .30, .02), (.40, .68, -.06), (-.40, .68, -.06), (0, 1, -.22)]), np.array([(0, 1, 2), (3, 5, 4)]), np.array([(1, 3, 4, 2)])),
    "heart": (np.array([(0, .06, 0), (.36, -.10, .03), (.52, .22, .05), (.36, .60, .01), (0, 1, -.14), (-.36, .60, .01), (-.52, .22, .05), (-.36, -.10, .03), (0, .5, -.03)]), np.array([(0, 1, 2), (0, 2, 8), (2, 3, 8), (3, 4, 8), (4, 5, 8), (5, 6, 8), (6, 0, 8), (0, 6, 7)]), None),
}


def curve(a, b, sag=0.0, n=6, rng=None, wob=0.0):
    u = np.linspace(0, 1, n)[:, None]; p = np.asarray(a) * (1 - u) + np.asarray(b) * u; p[:, 2] += sag * 4 * (u * (1 - u))[:, 0]
    if rng is not None and wob:
        w = rng.normal(0, wob, (n, 3)); w[0] = w[-1] = 0; p += w
    return p


def ball(rng, n, up=.0):
    v = rng.normal(size=(n, 3)); v = unit(v); f = v[:, 2] < up; v[f, 2] *= -1 if up >= 0 else 1; return v


def tree(seed, H=15, base=5, R=4.5, lumps=10, flat=.75, clusters=190, per=62, leaf=.17, ratio=.45, trunk=.24, lean=0.0, droop=.25, spread=.62, form="kite", airy=0.0, flowers=0.0, shape="round"):
    """A broad-leaved tree: trunk, limbs to a dozen sub-crowns, twigs, leaf pads on the outside of each. Materials: 0 bark, 1 leaf, 2 flower."""
    r = np.random.default_rng(seed); m = Mesh(); top = H - R * flat * .9; tp = np.array([lean * H * .35, 0, top]); n = 9; u = np.linspace(0, 1, n)
    tr = np.stack([tp[0] * u ** 1.6, .02 * H * np.sin(u * 5 + seed), u * top], 1) + np.concatenate([[[0, 0, 0]], r.normal(0, .05 + .006 * H, (n - 1, 3)) * (1, 1, 0)])
    m.tube(np.concatenate([[tr[0] - (0, 0, 1.2)], tr]), np.concatenate([[trunk * 1.7], trunk * (1.35 - .95 * u ** .7)]), 9, 0, .5)
    C = []
    for i in range(lumps):
        a = 2.399963 * i + r.uniform(-.5, .5); q = math.sqrt((i + .4) / lumps)
        if shape == "umbrella":
            c = np.array([math.cos(a) * R * q * .86, math.sin(a) * R * q * .86, H - R * flat * (.35 + .55 * q * q) + r.normal(0, .3)]); br = R * r.uniform(.24, .34); bf = .5
        elif shape == "tall":
            z = (i + .5) / lumps; c = np.array([math.cos(a) * R * .55 * math.sin(math.pi * (.15 + .8 * z)), math.sin(a) * R * .55 * math.sin(math.pi * (.15 + .8 * z)), base + (H - base) * (.08 + .82 * z)]); br = R * r.uniform(.52, .70) * (1.1 - .45 * z); bf = .85
        else:
            z = r.uniform(0, 1) if i else 1; c = np.array([math.cos(a) * R * .66 * (1 - .75 * z * z), math.sin(a) * R * .66 * (1 - .75 * z * z), base + (H - base) * (.18 + .66 * z)]); br = R * r.uniform(.42, .60); bf = .74
        C.append((c + np.array([tp[0] * (c[2] / top) ** 1.6, 0, 0]), br, bf))
    per_l = max(1, clusters // lumps)
    for c, br, bf in C:
        k = min(n - 1, max(2, int(np.searchsorted(tr[:, 2], c[2] - R * .55)))); s0 = tr[k]; limb = curve(s0, c - (0, 0, br * .3), -.06 * R, 7, r, .09); lr0 = trunk * r.uniform(.30, .5); m.tube(limb, np.linspace(lr0, lr0 * .3, 7), 5, 0, .4)
        d = ball(r, per_l, 0); low = r.random(per_l) < .28; d[low, 2] *= -.5; d = unit(d); q = c + d * (1, 1, bf) * br * r.uniform(.72, 1.06, (per_l, 1))
        for j in range(0, per_l, 2):
            m.tube(curve(limb[r.integers(3, 7)], q[j], -.04 * br, 4, r, .03), np.linspace(lr0 * .28, .008, 4), 3, 0, .3)
        kk = r.poisson(per, per_l) * (r.random(per_l) > airy); o = np.repeat(np.arange(per_l), kk); pad = r.uniform(.75, 1.25, per_l)[o, None]; g = unit(r.normal(size=(len(o), 3))) * (r.random((len(o), 1)) ** .42) * (1, 1, .46) * br * spread * .74 * pad; P = q[o] + g; P[:, 2] -= .16 * br * (g[:, 0] ** 2 + g[:, 1] ** 2) / (br * spread * .74) ** 2
        A = unit(d[o] * (1, 1, .35) + unit(g) * .8 + r.normal(0, .45, (len(o), 3)) - UP * droop); N = unit(UP * .9 + d[o] * .55 + r.normal(0, .42, (len(o), 3))); L = leaf * r.uniform(.65, 1.3, len(o)); fl = r.random(len(o)) < flowers * np.clip(.4 + d[o][:, 2] + r.normal(0, .3, len(o)), 0, 1.4)
        shade = np.clip(.5 + .28 * d[o][:, 2] + r.normal(0, .2, len(o)), 0, 1)
        m.leaves(P[~fl], A[~fl], N[~fl], L[~fl], L[~fl] * ratio, form, 1, shade[~fl])
        if fl.any():
            m.leaves(P[fl], A[fl], N[fl], L[fl] * 1.0, L[fl] * .85, "kite", 2, r.random(fl.sum()))
    return m


def frond(seed, L=2.6, rise=60, bend=95, n=44, leaflet=.62, width=.035, hang=.55, vee=.5, rough=.12, form="blade", tip=.35, stalk=.16, side=0.0, mat=1, plume=0.0):
    """A feather leaf growing from the origin towards +x. rise: angle at the base, bend: how much it curves over, in degrees. Materials: 0 stalk, 1 leaflets."""
    r = np.random.default_rng(seed); m = Mesh(); u = np.linspace(0, 1, 22); an = np.radians(rise - bend * u ** 1.35); st = L / 21; p = np.zeros((22, 3)); p[1:, 0] = np.cumsum(np.cos(an[1:])) * st; p[1:, 2] = np.cumsum(np.sin(an[1:])) * st; p[:, 1] = side * u ** 2 * L
    m.tube(p, np.linspace(.013, .003, 22) * L / 2.2, 5, 0, .5); q = np.linspace(stalk, .985, n); at = np.stack([np.interp(q, u, p[:, i]) for i in range(3)], 1); d = unit(np.stack([np.interp(q, u, np.gradient(p[:, i])) for i in range(3)], 1)); nn = unit(np.cross(d, np.cross(UP, d) + (0, 1e-6, 0)))
    for sg in (1, -1):
        s = np.cross(nn, d) * sg; x = (q - stalk) / (1 - stalk); ln = leaflet * np.minimum(1, .45 + 2.6 * x) * (1 - (1 - tip) * x ** 2.2) * r.uniform(1 - rough, 1 + rough * .6, n); lean = .30 + .85 * x
        A = unit(s + d * lean[:, None] + nn * (vee * (1 - x)[:, None] - .05 + r.normal(0, plume + .04, (n, 1))) + r.normal(0, rough * .5, (n, 3))); N = unit(nn + r.normal(0, .12, (n, 3)) - s * .35)
        # each leaflet bends down on its own
        k = 6; w = np.linspace(0, 1, k); c = at[:, None] + A[:, None] * (ln[:, None] * w)[..., None]; c[..., 2] -= hang * ln[:, None] * w ** 2 * r.uniform(.6, 1.3, (n, 1)); wd = width * np.array([.35, .95, 1, .85, .5, .02])[None] * r.uniform(.8, 1.15, (n, 1)); S = unit(np.cross(A, N))
        g = np.stack([c - S[:, None] * wd[..., None] * .5 + N[:, None] * wd[..., None] * .22, c, c + S[:, None] * wd[..., None] * .5 + N[:, None] * wd[..., None] * .22], 2)
        kk = np.zeros(g.shape); kk[..., 0] = w[None, :, None]; kk[..., 1] = np.array([-1, 0, 1]); kk[..., 2] = r.random(n)[:, None, None]
        i, j = np.meshgrid(np.arange(k - 1), np.arange(2), indexing="ij"); f = np.stack([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j], -1).reshape(-1, 4); f = (f[None] + (np.arange(n) * k * 3)[:, None, None]).reshape(-1, 4)
        m.add(g.reshape(-1, 3), kk.reshape(-1, 3), quad=f, mat=mat)
    return m


def light_frond(seed, L=2.6, rise=60, bend=95, n=34, leaflet=.6, width=.05, hang=.5, stalk=.14):
    """The same for far away: six points a leaflet."""
    r = np.random.default_rng(seed); m = Mesh(); u = np.linspace(0, 1, 9); an = np.radians(rise - bend * u ** 1.35); p = np.zeros((9, 3)); p[1:, 0] = np.cumsum(np.cos(an[1:])) * L / 8; p[1:, 2] = np.cumsum(np.sin(an[1:])) * L / 8
    m.tube(p, np.linspace(.03, .008, 9) * L / 2.6, 3, 0, .5); q = np.linspace(stalk, .99, n); at = np.stack([np.interp(q, u, p[:, i]) for i in range(3)], 1); d = unit(np.stack([np.interp(q, u, np.gradient(p[:, i])) for i in range(3)], 1)); nn = unit(np.cross(d, np.cross(UP, d)))
    for sg in (1, -1):
        s = np.cross(nn, d) * sg; x = (q - stalk) / (1 - stalk); ln = leaflet * np.minimum(1, .5 + 2.6 * x) * (1 - .6 * x ** 2.2) * r.uniform(.8, 1.1, n)
        A = unit(s + d * (.35 + .8 * x)[:, None] + nn * .3 - UP * hang + r.normal(0, .1, (n, 3))); m.leaves(at, A, unit(nn + r.normal(0, .2, (n, 3))), ln, width, "blade", 1, r.random(n))
    return m


def turn(yaw, tilt=0, pos=(0, 0, 0), size=1.0, roll=0):
    a, b, c = math.radians(yaw), math.radians(tilt), math.radians(roll); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); Ry = np.array([[math.cos(b), 0, -math.sin(b)], [0, 1, 0], [math.sin(b), 0, math.cos(b)]]); Rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    m = np.eye(4); m[:3, :3] = Rz @ Ry @ Rx * size; m[:3, 3] = pos; return m


def palm(seed, H=11, stems=1, fronds=14, L=2.8, leaflet=.7, width=.05, trunk=.10, hang=.5, up=78, low=-25, n=34):
    r = np.random.default_rng(seed); m = Mesh(); F = [light_frond(seed * 7 + i, L * r.uniform(.85, 1.1), 0, r.uniform(55, 95), n, leaflet, width, hang) for i in range(4)]
    for s in range(stems):
        h = H * (1 if s == 0 else r.uniform(.5, .95)); a = r.uniform(0, 6.28); ln = r.uniform(.02, .10) * h * (1 if stems > 1 else .4); b = np.array([math.cos(a), math.sin(a), 0]) * (.35 if stems > 1 else 0); u = np.linspace(0, 1, 8)[:, None]
        p = b + np.array([math.cos(a), math.sin(a), 0]) * ln * u ** 1.8 + UP * h * u; m.tube(np.concatenate([[p[0] - UP], p]), np.concatenate([[trunk * 1.4], trunk * np.linspace(1.15, .75, 8)]), 7, 0, .6); m.tube([p[-1], p[-1] + UP * L * .16], [trunk * .9, trunk * .5], 6, 1, .5)
        for i in range(fronds):
            q = (i + .5) / fronds; el = up + (low - up) * q ** .85 + r.normal(0, 6); m.join(F[i % 4], turn(137.5 * i + r.uniform(-14, 14), el, p[-1] + UP * L * .12, 1, r.uniform(-25, 25)))
    return m


def fan_palm(seed, H=12, leaves=13, R=1.15, trunk=.17):
    r = np.random.default_rng(seed); m = Mesh(); u = np.linspace(0, 1, 7)[:, None]; p = UP * H * u + np.array([.25, .1, 0]) * u ** 2; m.tube(np.concatenate([[p[0] - UP], p]), trunk * np.linspace(1.3, .9, 8), 8, 0, .6)
    for i in range(leaves):
        q = (i + .5) / leaves; el = math.radians(80 - 125 * q); a = 2.4 * i + r.uniform(-.2, .2); d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]); st = r.uniform(1.1, 1.6); c = p[-1] + d * st - UP * .12 * st; m.tube(curve(p[-1], c, .08, 4), [.03, .025, .02, .015], 3, 0, .5)
        s = unit(np.cross(d, UP + (0, .01, 0))); nn = np.cross(s, d); k = 30; th = np.linspace(-2.45, 2.45, k); A = d * np.cos(th)[:, None] + s * np.sin(th)[:, None]; A = A - UP * .22 + nn * .15; m.leaves(np.repeat(c[None], k, 0), A, np.repeat(nn[None], k, 0) + r.normal(0, .35, (k, 3)), R * r.uniform(.85, 1.1, k) * (1 - .18 * np.abs(th) / 2.45), .13, "blade", 1, r.random(k))
    return m


def candelabra(seed, H=11, arms=9, R=3.0):
    """Thin pale stems, each ending in a wheel of big hand-shaped leaves."""
    r = np.random.default_rng(seed); m = Mesh(); u = np.linspace(0, 1, 7)[:, None]; p = UP * H * .82 * u + np.array([.3, .2, 0]) * u ** 2; m.tube(np.concatenate([[p[0] - UP], p]), .12 * np.linspace(1.3, .6, 8), 7, 0, .8)
    for i in range(arms):
        a = 2.4 * i; z = r.uniform(.5, 1.0) if i else 1; e = np.array([math.cos(a), math.sin(a), 0]) * R * r.uniform(.45, 1) * (1.15 - .6 * z) + UP * H * (.55 + .45 * z); s = p[int(2 + z * 3)]; m.tube(curve(s, e, -.35, 6), np.linspace(.055, .03, 6), 5, 0, .8)
        for j in range(9):
            b = 2.4 * j + r.uniform(-.2, .2); el = math.radians(65 - 95 * j / 9); d = np.array([math.cos(b) * math.cos(el), math.sin(b) * math.cos(el), math.sin(el)]); c = e + d * r.uniform(.35, .55); m.tube([e, c], [.012, .008], 3, 0, .7); s1 = unit(np.cross(d, UP + (0, .01, 0))); nn = np.cross(s1, d); k = 9; th = np.linspace(-2.6, 2.6, k)
            A = d * np.cos(th)[:, None] + s1 * np.sin(th)[:, None] - UP * .35; m.leaves(np.repeat(c[None], k, 0), A, np.repeat(nn[None], k, 0), .42 * (1 - .4 * np.abs(th) / 2.6) * r.uniform(.9, 1.1, k), .15, "leaf", 1, r.uniform(.2, .9))
    return m


def shrub(seed, R=2.0, H=2.4, clusters=90, per=46, leaf=.16, ratio=.5, form="kite", droop=.5):
    r = np.random.default_rng(seed); m = Mesh(); lum = [(np.array([math.cos(2.4 * i) * R * .6 * math.sqrt(i / 7), math.sin(2.4 * i) * R * .6 * math.sqrt(i / 7), H * r.uniform(.25, .62)]), R * r.uniform(.38, .55)) for i in range(8)]
    for c, br in lum:
        k = clusters // 8; d = ball(r, k, -.25); q = c + d * (1, 1, .85) * br; q[:, 2] = np.maximum(q[:, 2], -.5); m.tube(curve((c[0] * .2, c[1] * .2, -.6), c, .1, 5), np.linspace(.045, .015, 5), 4, 0, .3)
        o = np.repeat(np.arange(k), per); g = unit(r.normal(size=(len(o), 3))) * (r.random((len(o), 1)) ** .42) * (1, 1, .6) * br * .46; A = unit(d[o] + unit(g) * .6 + r.normal(0, .4, (len(o), 3)) - UP * droop); N = unit(UP * .7 + d[o] * .8 + r.normal(0, .35, (len(o), 3))); L = leaf * r.uniform(.6, 1.3, len(o))
        m.leaves(q[o] + g, A, N, L, L * ratio, form, 1, np.clip(.5 + .3 * d[o][:, 2] + r.normal(0, .2, len(o)), 0, 1))
    return m


def curtain(seed, W=5.0, H=8.0, strands=64, leaf=.17):
    """Climbers hanging over the edge of the trees in folds. Hangs in the x-z plane, front towards -y, foot at z = 0."""
    r = np.random.default_rng(seed); m = Mesh()
    for i in range(strands):
        x = r.uniform(-W / 2, W / 2); top = H * (.72 + .28 * math.cos(x / W * 2.6) + r.normal(0, .06)); ln = top * r.uniform(.35, 1.02) * (.75 + .3 * math.sin(x * 2.1 + seed)); y = .55 * math.sin(x * 2.3 + seed) + r.normal(0, .22); k = 10; u = np.linspace(0, 1, k); p = np.stack([x + .10 * np.sin(u * 5 + i), y - .7 * np.sin(u * 1.4) * .5, top - ln * u], 1)
        m.tube(p, .010, 3, 0, .3); c = int(ln * 15); q = r.uniform(0, 1, c); P = np.stack([np.interp(q, u, p[:, j]) for j in range(3)], 1) + r.normal(0, .10, (c, 3)); A = unit(np.stack([r.normal(0, .7, c), r.normal(-.35, .4, c), r.normal(-.9, .4, c)], 1)); N = unit(np.stack([r.normal(0, .45, c), np.full(c, -1.0), r.uniform(.1, .9, c)], 1)); L = leaf * r.uniform(.6, 1.35, c)
        m.leaves(P, A, N, L, L * .8, "kite", 1, np.clip(r.normal(.5, .22, c), 0, 1))
    return m


def reeds(seed, n=130, H=2.6, R=.9, width=.035):
    r = np.random.default_rng(seed); m = Mesh()
    for i in range(n):
        a = r.uniform(0, 6.28); b = np.array([math.cos(a), math.sin(a), 0]) * R * math.sqrt(r.random()); h = H * r.uniform(.55, 1.1); o = r.uniform(.15, .75); u = np.linspace(0, 1, 7); d = np.array([math.cos(a + r.normal(0, .5)), math.sin(a + r.normal(0, .5)), 0]); c = b + d * (o * h * u ** 2)[:, None] + UP * (h * (u - .42 * o * u ** 3))[:, None]; s = np.cross(d, UP); w = width * np.array([.6, .9, 1, 1, .8, .5, .03])[:, None]
        g = np.stack([c - s * w, c + s * w], 1); k = np.zeros(g.shape); k[..., 0] = u[:, None]; k[..., 1] = (-1, 1); k[..., 2] = r.random(); m.sheet(g, k, 1)
    return m


def big_leaf(seed, L=1.7, W=.42, rise=70, bend=80, stalk=.55, tears=9, fold=.35, wave=.03, kind="oar", nu=132, nv=15, roll=0.0):
    """One broad leaf from the origin, towards +x: "oar" like a banana leaf, "heart" like an arum. Materials: 0 stalk, 1 blade."""
    r = np.random.default_rng(seed); m = Mesh(); a0 = math.radians(rise); st = np.linspace(0, 1, 8); ps = np.stack([np.cos(a0) * st * stalk + .06 * st ** 2 * stalk, 0 * st, np.sin(a0) * st * stalk], 1); m.tube(ps, np.linspace(.019, .010, 8) * (L / 1.6) ** .5, 7, 0, .5)
    u = np.linspace(0, 1, nu); an = a0 - np.radians(bend) * u ** 1.2 - (math.radians(45) if kind == "heart" else 0); dl = L / (nu - 1); c = np.zeros((nu, 3)); c[1:, 0] = np.cumsum(np.cos(an[1:])) * dl; c[1:, 2] = np.cumsum(np.sin(an[1:])) * dl; c += ps[-1]; d = np.stack([np.cos(an), 0 * an, np.sin(an)], 1); up = np.stack([-np.sin(an), 0 * an, np.cos(an)], 1); S = np.array([0, 1.0, 0])
    k = max(1, nu // 40); rib = np.unique(np.r_[np.arange(0, nu, k), nu - 1]); m.tube((c - up * .004)[rib], np.linspace(.009, .0010, len(rib)) * (L / 1.6) ** .5, 6, 0, .7); v = np.linspace(-1, 1, nv)
    if kind == "oar":
        w = W * np.clip(np.minimum((u / .16 + .02) ** .55, 1.0), 0, 1) * np.clip(1 - ((u - .32) / .68).clip(0) ** 2.6, 0, 1) ** .72
    else:
        w = W * np.clip(1 - ((u - .20) / .80) ** 2, 0, 1) ** .68 * (1 - .35 * u)
    slant = .28 if kind == "oar" else -.16; half = np.zeros((nu, nv, 3)); K = np.zeros((nu, nv, 3)); keep = np.ones((nu - 1, nv - 1), bool); mid = np.abs(v[:-1] + v[1:]) / 2; ease = lambda x: x.clip(0, 1) ** 2 * (3 - 2 * x.clip(0, 1))
    for sd in (0, 1):                                                    # wind tears a big leaf into strips, each hangs a little differently; the tears are open, a thin wedge from the edge inwards
        cols = np.nonzero((v > 0) == bool(sd))[0]; sag, push, rows = np.zeros(nu), np.zeros(nu), np.full(nu, 99.0)
        if tears:
            e = np.linspace(.10, .86, tears) + r.uniform(-.36, .36, tears) * .76 / tears; e = np.unique((e * nu).astype(int)); sag = r.normal(0, 1, len(e) + 1)[np.searchsorted(e, np.arange(nu), side="right")]
            for x in e:
                q = np.arange(nu) - x + .5; rows = np.minimum(rows, np.abs(q)); push += np.sign(q) * np.exp(-(np.abs(q) - .5) / 4.0) * r.uniform(.003, .020) * L / 1.6; keep[x - 1] &= ~((mid > r.uniform(.22, .62)) & ((v[:-1] + v[1:] > 0) == bool(sd)))
        ws = w * (1 - .13 * np.exp(-(rows / 2.2) ** 2))                    # rounded corners where a strip ends
        for j in cols:
            vv = v[j]; av = abs(vv); f = fold + .5 * av; q = ws * av; loose = float(ease(np.array((av - .25) / .75)))
            z = q * math.sin(f) - (.55 * av ** 2 * w) * (1 + .62 * sag * loose) + wave * np.sin(u * 23 + vv * 3 + seed) * av ** 2 * np.minimum(1, w / W)
            half[:, j] = c + S * (np.sign(vv) * q * math.cos(f * .6))[:, None] + up * z[:, None] + d * (slant * q + .02 * sag * loose + push * av ** 1.4)[:, None]
    j0 = nv // 2; half[:, j0] = c
    for j, vv in enumerate(v):
        K[:, j, 0] = u; K[:, j, 1] = vv; K[:, j, 2] = .5
    if kind == "heart":                                                   # two lobes behind the stalk
        back = np.clip(1 - u / .22, 0, 1)[:, None]; half -= d[0] * (np.abs(v)[None] * back * W * .95)[..., None]
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij"); q = np.stack([i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j], -1)[keep]; m.add(half.reshape(-1, 3), K.reshape(-1, 3), quad=q.reshape(-1, 4), mat=1); return m


def fern(seed, L=1.0, pairs=26, rise=68, bend=100):
    """One fern leaf: feathers of feathers."""
    r = np.random.default_rng(seed); m = Mesh(); u = np.linspace(0, 1, 16); an = np.radians(rise - bend * u ** 1.3); p = np.zeros((16, 3)); p[1:, 0] = np.cumsum(np.cos(an[1:])) * L / 15; p[1:, 2] = np.cumsum(np.sin(an[1:])) * L / 15; m.tube(p, np.linspace(.0055, .001, 16) * L, 5, 0, .4)
    q = np.linspace(.16, .985, pairs); at = np.stack([np.interp(q, u, p[:, i]) for i in range(3)], 1); d = unit(np.stack([np.interp(q, u, np.gradient(p[:, i])) for i in range(3)], 1)); nn = unit(np.stack([-d[:, 2], 0 * q, d[:, 0]], 1)); P, A, N, LL, WW, R = [], [], [], [], [], []
    for sg in (1, -1):
        for i in range(pairs):
            x = (q[i] - .16) / .83; ln = L * .27 * min(1, .55 + 2.2 * x) * (1 - x ** 1.7 * .93) * r.uniform(.88, 1.08); s = unit(np.array([0, sg, 0]) + d[i] * (.22 + .5 * x) + nn[i] * .18); k = max(5, int(ln / L * 62)); w = (np.arange(k) + .6) / k; b = at[i] + s * (w * ln)[:, None] - UP * (.30 * ln * w ** 2)[:, None]; e = np.cross(nn[i], s); l2 = L * .034 * (1 - .82 * w ** 1.6) * min(1, .5 + x * 3)
            for t in (1, -1):
                P.append(b); A.append(np.repeat((e * t + s * .45)[None], k, 0)); N.append(np.repeat(nn[i][None], k, 0) + r.normal(0, .12, (k, 3))); LL.append(l2 * (1 - x * .35)); WW.append(np.full(k, ln / k * 1.0)); R.append(np.full(k, r.random()))
    m.leaves(np.concatenate(P), np.concatenate(A), np.concatenate(N), np.concatenate(LL), np.concatenate(WW), "kite", 1, np.concatenate(R)); return m


def vine(seed, L=3.0, leaf=.11, gap=.09, bare=.0):
    """A hanging climber: from the origin straight down, heart-shaped leaves along it."""
    r = np.random.default_rng(seed); m = Mesh(); k = 26; u = np.linspace(0, 1, k); p = np.stack([.05 * np.sin(u * 7 + seed) + .06 * np.sin(u * 3), .05 * np.cos(u * 6 + seed) - .05, -L * u], 1); m.tube(p, np.linspace(.008, .0025, k), 5, 0, .4); q = np.arange(bare, 1, gap / L); q = np.clip(q + r.normal(0, .15 * gap / L, len(q)), 0, 1); at = np.stack([np.interp(q, u, p[:, i]) for i in range(3)], 1); a = np.arange(len(q)) * 2.6 + r.normal(0, .5, len(q)); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); pet = leaf * .7
    e = at + o * pet - UP * pet * .15
    for i in range(len(q)):
        m.tube([at[i], at[i] + o[i] * pet * .6 + UP * .01, e[i]], [.0022, .0018, .0014], 3, 0, .4)
    ln = leaf * r.uniform(.6, 1.2, len(q)) * (1 - .5 * q ** 4); m.leaves(e, o * .55 - UP * r.uniform(.5, 1.1, (len(q), 1)), o + UP * .55 + r.normal(0, .2, (len(q), 3)), ln, ln * .92, "heart", 1, r.random(len(q))); return m
