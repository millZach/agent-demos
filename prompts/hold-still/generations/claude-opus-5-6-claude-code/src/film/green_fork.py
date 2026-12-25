"""Hold Still, green: the dead giant beside our tree. Lightning strikes it at 11.50 s, the outer half of its forked limb comes free at 11.60 at 60 m and falls beside us until 15.0975. It stands at compass 325, 15 m out (hidden behind our trunk when it falls about the year 850)."""
import numpy as np, film
import green_mesh as G
from green_mesh import Cords, nrm
UP = np.array([0, 0, 1.]); N = np.r_[film.polar(325., 15.), 0.]; F = np.r_[film.polar(20., 8.7), 0.]; END = 850.; T0, T1 = 11.60, 15.0975; Z0 = 60.; LEN = 8.4
FALL, ROT, WAY = 1.85, 1.35, 235.; DIR = nrm((F - N) * [1, 1, 0]); BREAK = 5.6                                   # the limb leaves the trunk towards F; it breaks 5.6 m out


def parts():
    """soups: standing (trunk, limbs) in world place with the foot at height 0, and the falling piece around its own middle, lying along +X, the burning end at +X"""
    import green_dead as Q
    g = np.random.default_rng(12); z = np.linspace(0, 70, 141); off = lambda h: np.stack([.5 * np.sin(h * .05) * h / 60 + .10 * np.sin(h * .31 + 1) * np.sin(h * .045), .4 * np.sin(h * .043 + 1) * h / 60 + .11 * np.sin(h * .27) * np.sin(h * .045)], -1); R = lambda h: np.interp(h, [0, .7, 1.8, 4, 12, 30, 52, 56, 59, 60.5, 63, 66, 70], [2.75, 2.35, 2.1, 1.85, 1.55, 1.25, 1.0, .84, .72, .56, .44, .27, .10]) * (1 + .035 * np.sin(h * 1.1 + 2) + .025 * np.sin(h * 2.7)); ax = lambda h: np.array([N[0] + off(h)[0], N[1] + off(h)[1], h]); fa, fb = [q[0] for q in G.frame(np.array([UP]))]; turn_ = lambda d: float(np.arctan2(d @ fb, d @ fa)); L = []
    # broken limbs of very different thickness
    n = 38; h = np.sort(g.uniform(9, 67, n)); az = np.arange(n) * G.GA + 1.; e = nrm(np.stack([np.cos(az), np.sin(az), g.normal(.12, .28, n)], 1)); ok = (e @ DIR < .55) | (np.abs(h - 60) > 9); h, e = h[ok], e[ok]; r = np.minimum(np.clip(g.lognormal(-2.35, .75, len(h)), .03, .36), .42 * R(h)); l = np.clip(r * g.uniform(5, 19, len(h)) + g.uniform(.1, .8, len(h)), .3, 5.6); knots = [(0.25, k * 1.05 + .3 * np.sin(k * 5.), g.uniform(.7, 1.15)) for k in range(6)] + [(q, turn_(d), max(1.5 * w, .16)) for q, d, w in zip(h, e, r)] + [(g.uniform(4, 66), g.uniform(0, 6.283), g.uniform(.14, .34)) for _ in range(26)] + [(53.4, turn_(-DIR), 1.0), (59.4, turn_(DIR), .85)]
    thr = lambda Z: np.interp(Z, [0, 5, 12, 20, 30, 42, 49, 54, 58, 63, 70], [.40, .44, .53, .62, .73, .82, .74, .64, .70, .95, 1.2]); bark = lambda T, Z, q: Q.smooth(0, .035, q - thr(Z) - .045 * np.sin(3 * T + .8 * Z) - .03 * np.sin(5 * T - 1.3 * Z)); scar = lambda T, Z: np.abs((T - 2.4 - .045 * Z - .3 * np.sin(Z * .55) + np.pi) % 6.283 - np.pi)
    char = lambda T, Z, q: np.maximum(Q.smooth(-.10, .16, .50 - Z / 13. + .9 * (q - .5) + .30 * np.sin(2 * T + 1.2) + .12 * np.sin(5 * T + .4)), Q.smooth(.0, .10, .20 + .16 * (q - .5) - scar(T, Z)) * Q.smooth(41, 50, Z) * .92)
    L.append(Q.log(np.c_[N[0] + off(z)[:, 0], N[1] + off(z)[:, 1], z], R(z), 5, 330, .085, .045, 4.6, 1.15, .075, knots, bark, char, None, 'torn', 1.5))
    # second top: the fork
    w = Q.crooked(ax(52.7), nrm(-DIR * .42 + UP), 12.2, g, .035, 60, .03); L.append(Q.log(w, np.interp(np.linspace(0, 1, 60), [0, .04, .08, .2, .6, .9, 1], [.45, .62, .76, .62, .40, .24, .19]), 6, 150, .06, .07, 6., 1., .07, [(4., 1., .3), (7., 3.8, .22), (9., 5.2, .2)], lambda T, Z, q: Q.smooth(0, .035, q - np.interp(Z, [0, 3, 6], [.52, .72, 1.1])), lambda T, Z, q: Q.smooth(0, .1, .13 - np.abs((T - 1.2 - .1 * Z + np.pi) % 6.283 - np.pi)) * .9 * (Z > 3), None, 'torn', 2.2))
    # the limb that breaks: the stump stays, the outer piece falls
    w = Q.crooked(ax(59.4), nrm(DIR + UP * .10), BREAK + .55, g, .02, 50); L.append(Q.log(w, np.interp(np.linspace(0, 1, 50), [0, .08, .14, .25, .6, 1], [.40, .62, .72, .60, .53, .485]), 7, 170, .045, .10, 7., 1.1, .06, [(2.6, 2., .24), (4.2, 5., .2)], lambda T, Z, q: Q.smooth(0, .035, q - np.interp(Z, [0, 2, 4], [.50, .66, .9])), None, None, 'torn', .75))
    for q, d, r_, l_ in zip(h, e, r, l):
        w = Q.crooked(ax(q) + d * R(q) * .55, d, l_ + R(q) * .45, g, .09, 30, g.uniform(-.05, .12)); u = np.linspace(0, l_ + R(q) * .45, 30); c = r_ * (1 + .8 * np.exp(-np.maximum(u - R(q) * .45, 0) / (1.3 * r_))) * (1 - .42 * u / u[-1]); L.append(Q.log(w, c, int(q * 1000), int(np.clip(r_ * 260, 14, 90)), float(np.clip(r_ * .3, .03, .10)), .15, 7., 1., .08, [(l_ * g.uniform(.4, .9), g.uniform(0, 6), r_ * .8)], lambda T, Z, q_: Q.smooth(0, .04, q_ - np.interp(Z, [0, 1.6], [.60, .95])), None, None, 'torn', float(g.uniform(.9, 2.6))))
        if r_ > .10: k = g.integers(8, 26, 2); L += Q.twigs(w[k], nrm(d + g.normal(0, .8, (2, 3))), g.uniform(.4, 1.7, 2), g.uniform(.012, .035, 2), g)
    n = 30; q = g.uniform(16, 68, n); t = g.uniform(0, 6.283, n); d = nrm(np.stack([np.cos(t), np.sin(t), g.normal(.2, .4, n)], 1)); L += Q.twigs([ax(a) + c * R(a) * .9 for a, c in zip(q, d)], d, g.uniform(.4, 2.1, n), g.uniform(.010, .030, n), g)
    # the piece: a heavy broken limb, torn at -X, charred and glowing at +X
    X = np.array([1., 0, 0]); H = LEN / 2; u = np.linspace(0, 1, 90); w = np.stack([-H + LEN * u, .16 * np.sin(u * 5.2) * np.sin(np.pi * u) + .05 * np.sin(u * 13.) * u * (1 - u) * 4, .20 * np.sin(np.pi * u) * np.sin(u * 3.4 + .4)], 1); rr = np.interp(u, [0, .25, .50, .62, .85, 1], [.475, .43, .40, .335, .30, .27]) * (1 + .03 * np.sin(u * 31))
    M = Q.log(w, rr, 21, 260, .026, .16, 11., 1.25, .07, [(5.0, 1.0, .33), (2.6, 4.4, .24), (6.8, 5.3, .16), (1.3, 2.4, .17), (3.8, 3., .13)], lambda T, Z, q: Q.smooth(0, .035, q - .73 - .05 * np.sin(Z * 2.2)) * (Z < 5.5), lambda T, Z, q: np.maximum(Q.smooth(-.22, .30, Z - LEN + 1.35 + .9 * (q - .5) + .22 * np.sin(3 * T)), .8 * Q.smooth(0, .1, .16 - np.abs((T - 1. - .3 * Z + np.pi) % 6.283 - np.pi)) * Q.smooth(2.5, 5., Z)), 'torn', 'burnt', .8); v = M['v']; end = np.clip((v[:, 0] - (H - .60)) / .60, 0, 1.2); jag = .10 * np.sin(np.arctan2(v[:, 2], v[:, 1]) * 3 + 1) + .05 * np.sin(np.arctan2(v[:, 2], v[:, 1]) * 7); M['c'][:, 3] = np.where(v[:, 0] > 2.5, np.clip((end + jag - .55) * 2.4, 0, 1) ** 1.5, M['c'][:, 3]); P = [M]
    P.append(Q.log(Q.crooked(w[56] - [.12, 0, 0], [.72, .62, .30], 2.35, g, .07, 40, .05), np.interp(np.linspace(0, 1, 40), [0, .14, .3, 1], [.33, .26, .215, .13]), 22, 110, .028, .2, 11., 1.1, .08, [(1.5, 2., .13)], None, lambda T, Z, q: 1 - Q.smooth(.45, 1.25, Z + .2 * np.sin(3 * T) + .5 * (q - .5)), None, 'torn', 2.0)); P.append(Q.log(Q.crooked(w[27], [.38, -.80, .30], 1.35, g, .08, 26), np.interp(np.linspace(0, 1, 26), [0, .30, .38, .52, 1], [.33, .30, .245, .19, .12]), 23, 84, .028, .2, 10., 1., .08, (), None, lambda T, Z, q: 1 - Q.smooth(.55, 1.20, Z + .16 * np.sin(3 * T + 1) + .5 * (q - .5)), None, 'torn', 1.6)); P.append(Q.log(Q.crooked(w[72], [.45, -.45, .70], .85, g, .10, 20), np.linspace(.12, .055, 20), 24, 48, .025, .2, 9., 1., .08, (), None, lambda T, Z, q: .55 + 0 * T * Z, None, 'torn', 2.4))
    k = np.array([12, 20, 34, 44, 50, 63]); d = nrm(np.stack([g.uniform(.1, .8, 6), np.cos(k * 2.4), np.sin(k * 2.4)], 1)); P += Q.twigs(w[k] + d * .30 * [0, 1, 1], d, g.uniform(.35, 1.25, 6), g.uniform(.011, .028, 6), g); P.append(Q.needles_of_wood(-X * H, -X, .40, g, 70, .55)); return Q.join(L), Q.join(P)


def pose(t, ground=0.):
    """middle of the falling piece and its rotation (3x3): columns = where its X, Y, Z go"""
    q = float(np.clip(t - T0, 0, T1 - T0)); mid = F.copy(); start = N + DIR * (BREAK + LEN / 2 + .8); w = min(1., q / 1.4); w = w * w * (3 - 2 * w); side = np.cross(UP, DIR); a0, a1 = .12, -.34; an = a0 + (a1 - a0) * q / (T1 - T0) * (.6 + .4 * q / (T1 - T0)); z = Z0 + .9 - 4.905 * q * q; roll = .5 * q / (T1 - T0); half = LEN * .5 * abs(np.sin(a1)) + .25
    z = ground + half + (z - (Z0 + .9 - 4.905 * (T1 - T0) ** 2)) * (Z0 - half) / Z0 if q > 0 else Z0 + .9
    if t > T1:                                       # the burnt end has struck; the heavy end comes down and settles
        u = (t - T1) / .42; b = a1 * (1 - min(u, 1.) ** 1.8); b += -.035 * np.sin(np.pi * np.clip((u - 1) / .55, 0, 1)); an = b; z = ground + .25 + LEN * .5 * abs(np.sin(an)) + .12 * min(u, 1.)
    x = DIR * np.cos(an) + UP * np.sin(an); y = side * np.cos(roll) + np.cross(x, side) * np.sin(roll); y = nrm(y - x * (x @ y)); p = start * (1 - w * .0); p = np.r_[p[:2] + DIR[:2] * .25 * q, z]; return p, np.stack([x, y, np.cross(x, y)], 1)


def _torn(s, rows=5):
    """the foot, which nobody sees while it stands: below its lowest ring (30 cm under the ground) the wood goes on in torn and burnt splinters and stubs of roots, so that it does not look sawn off when the trunk topples. Only new rows are added, nothing that shows while it stands is moved"""
    v, c, F = s['v'], s['c'], s['f']; near = (v[:, 2] < .045) & (np.hypot(v[:, 0] - N[0], v[:, 1] - N[1]) < 4.5); Q = F[near[F].any(1)]; E = np.concatenate([np.stack([Q[:, k], Q[:, (k + 1) % Q.shape[1]]], 1) for k in range(Q.shape[1])]); E = E[E[:, 0] != E[:, 1]]; key = np.sort(E, 1); _, at, n = np.unique(key, axis=0, return_index=True, return_counts=True); E = E[at[n == 1]]; E = E[near[E].all(1)]          # the open edge at the bottom
    m = np.unique(E); no = np.full(len(v), -1); no[m] = np.arange(len(m)); dx, dy = v[m, 0] - N[0], v[m, 1] - N[1]; T = np.arctan2(dy, dx); g = np.random.default_rng(5)
    def cells(n, k): q = g.random(n) ** k; x = (T + np.pi) / (2 * np.pi) * n; i = np.floor(x).astype(int) % n; f = x - np.floor(x); return q[i] * (1 - np.abs(2 * f - 1) ** 1.6)          # teeth of different length, pointed
    big = np.maximum(0, .55 * np.sin(5 * T + .7) + .35 * np.sin(8 * T + 2.1) + .15 * np.sin(13 * T)); L = .10 + .75 * big ** 1.3 + .50 * cells(46, 1.8) + .26 * cells(120, 1.5) + .10 * cells(300, 1.); fresh = np.clip(.15 + 1.1 * cells(70, 1.2) - .5 * big, 0, 1); base = len(v); new = {k: [q] for k, q in s.items() if isinstance(q, np.ndarray) and len(q) == base}
    for r in range(1, rows + 1):
        u = r / rows; k = 1 + u ** 1.4 * (.10 * np.sin(5 * T + .7) - .10 - .16 * L)
        for a in new: new[a].append(s[a][m].copy())
        q = new['v'][-1]; q[:, 0] = N[0] + dx * k; q[:, 1] = N[1] + dy * k; q[:, 2] -= L * u; w_ = np.clip(u * 1.6 - .25, 0, 1); q = new['c'][-1]; q[:, 3] = np.maximum(q[:, 3], w_ * fresh); q[:, 2] *= 1 - w_ * fresh
    up = [E] + [base + (r - 1) * len(m) + no[E] for r in range(1, rows + 1)]; f = []
    for a, b in zip(up[:-1], up[1:]): f += [np.stack([a[:, 1], a[:, 0], b[:, 0], b[:, 1]], 1)] if F.shape[1] == 4 else [np.stack([a[:, 1], a[:, 0], b[:, 0]], 1), np.stack([a[:, 1], b[:, 0], b[:, 1]], 1)]
    s.update({a: np.concatenate(q) for a, q in new.items()}); s['f'] = np.concatenate([F] + f).astype(F.dtype); return len(E), len(m)


def place(year, t, ground):
    """call for every picture"""
    import bpy, math, green_bpy as B
    from mathutils import Matrix
    te = float(np.interp(END, film.YEAR[:, 1], film.YEAR[:, 0])); on = -181 < year < END or t is not None and te <= t < te + FALL + ROT;          # it falls over and rots away. (Until 25 December it was put out 40 years after it had begun to fall: gone from one picture to the next at 19.55 s)
    o = bpy.data.objects.get('green_fork'); p = bpy.data.objects.get('green_fork_piece')
    if not on:
        for q in (o, p):
            if q: q.hide_render = q.hide_viewport = True
        return None
    if o is None:
        import green_dead as Q
        C = B.coll('green_fork'); s, w = parts(); _torn(s); m = bpy.data.materials.get('green_silver') or Q.silver_mat(); em = bpy.data.materials.get('green_ember') or Q.silver_mat('green_ember', True); mi = (w['v'][w['f'], 0].mean(1) + .05 * np.sin(w['v'][w['f'][:, 0], 1] * 23) > LEN / 2 - .62).astype(int)
        for n, q, k in (('green_fork', s, None), ('green_fork_piece', w, mi)):
            me = B.mesh(n, q, None, True, mats=[m, em] if k is not None else [m], mi=k); at = me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', q['grain'].ravel()); B.obj(n, me, C)
        o, p = bpy.data.objects['green_fork'], bpy.data.objects['green_fork_piece']
    tg = t if t is not None else 12.; glow = bpy.data.materials['green_ember'].node_tree.nodes['green_glow'].outputs[0]; glow.default_value = 6. * float(np.interp(tg, [11.49, 11.56, 11.62, 11.8, 15.1, 15.6, 16.4], [0, 9 / 6, .7, 1., 1.15, .8, 0]))          # the lightning strikes at 11.50 s
    z = float(ground(N[0], N[1])) - .3
    def lie(q):
        """where the trunk is in second q: the fire at its foot lets it topple to compass 235, out of the picture on the left (the one way that is free of standing trees and shows us no open foot); it strikes, springs once, then rots thin and goes into the ground like the other fallen trees"""
        d = np.array(film.polar(WAY, 1.), float); u = (q - te) / FALL; a = 93. * float(np.clip(u, 0, 1)) ** 2.6; v = (q - te - FALL) / .16
        if 0 < v < 2: a -= (1.5 if v < 1 else .4) * math.sin(math.pi * (v % 1.))
        r = float(np.clip((q - te - FALL - .08) / (ROT - .08), 0, 1)); r = r * r * (3 - 2 * r); w = 1 - .95 * r; P = np.array(N[:2], float) + d * 1.9
        return Matrix.Translation((P[0], P[1], z - 2.6 * r)) @ Matrix.Rotation(math.radians(a), 4, (-d[1], d[0], 0.)) @ Matrix.Translation((N[0] - P[0], N[1] - P[1], 0.)) @ Matrix.Diagonal((w, w, 1., 1.)) @ Matrix.Translation((-N[0], -N[1], 0.))
    if t is not None and t > te:
        import beasts; h = beasts.H; beasts.keys(o, [lie(q) for q in (t - h, t, t + h)])
    else: o.animation_data_clear(); o.rotation_mode = 'XYZ'; o.matrix_world = Matrix.Translation((0., 0., z))
    o.hide_render = o.hide_viewport = False; tt = t if t is not None else (11. if year < 699.56 else 16.); q, R = pose(tt, float(ground(F[0], F[1]))); p.matrix_world = Matrix([[*map(float, R[0]), q[0]], [*map(float, R[1]), q[1]], [*map(float, R[2]), q[2]], [0, 0, 0, 1]]); p.hide_render = p.hide_viewport = True; return q      # the burning limb is gone (Zach: looks horrible)
