"""World 1 helper: things cut into and hung on the canyon wall, in metres, front to -y, foot at z=0."""
from w1_land import *

def shell_box(g, w, h, dp, mat='stone'):
    for x in (-w / 2, w / 2): g.add((np.array([[x, 0, -1], [x, dp, -1], [x, dp, h], [x, 0, h]]), [np.array([[0, 1, 2, 3]])]), mat, rnd=.5)
    g.add((np.array([[-w / 2, 0, h], [w / 2, 0, h], [w / 2, dp, h], [-w / 2, dp, h]]), [np.array([[0, 1, 2, 3]])]), mat, rnd=.5)
def temple(seed, w=20.0, h=24.0, P=()):
    """Two-storey rock-cut front: portico below, broken pediment and round shrine above."""
    g = Geo(seed); shell_box(g, w, h, 6); L, Rr = outline('rect', 3.0, 6.6); g.add(hole_wall(-w / 2, w / 2, -1, 11.2, L + [0, .9], Rr + [0, .9]), 'stone', rnd=.5); g.add(reveal(L + [0, .9], Rr + [0, .9], 0, 3), 'trim'); g.add(pane(L + [0, .9], Rr + [0, .9], 3), 'glass', rnd=.93); g.add(trim(L, Rr, [(0, .02), (0, -.2), (.35, -.28), (.5, -.2), (.55, 0)]), 'trim', t=[0, 0, .9])
    g.add(cbox(-w / 2 + .6, w / 2 - .6, -3.4, 0, -2, .9, .06), 'trim'); [g.add(cbox(-w / 2 + .6 - .0, w / 2 - .6, -3.4 - .5 * (k + 1), -3.3 - .5 * k, -2, .9 - .18 * (k + 1), .02), 'trim') for k in range(5)]
    xs = [-8.2, -5.0, -2.6, 2.6, 5.0, 8.2]; g.many(column(7.6, .56, n=16), [[x, -2.3, .9] for x in xs]); g.add(cbox(-w / 2 + .4, w / 2 - .4, -3.1, .1, 8.5, 9.5, .06), 'trim')
    ent = rect(w - .6, 6.6); g.add(mould(ent, [(0, 9.5), (.1, 9.55), (.1, 10.2), (.3, 10.35), (.5, 10.6), (.5, 10.8), (-3, 10.85)]), 'trim', t=[0, .2, 0])
    def ped(x0, x1, y0, z, rise):
        m = (x0 + x1) / 2; V = np.array([[x0, y0, z], [x1, y0, z], [m, y0, z + rise], [x0, .2, z], [x1, .2, z], [m, .2, z + rise]]); g.add((V, [np.array([[0, 1, 2]]), np.array([[1, 4, 5, 2], [3, 0, 2, 5]])]), 'trim'); [g.add(tube([[a, y0 - .15, z + .1], [m, y0 - .15, z + rise + .15]], .26, 4), 'trim') for a in (x0 - .3, x1 + .3)]; g.add(tube([[x0 - .3, y0 - .15, z + .05], [x1 + .3, y0 - .15, z + .05]], .26, 4), 'trim')
    ped(-5.4, 5.4, -3.2, 10.8, 2.4)
    for sx in (-1, 1):
        for x in (6.6,): L, Rr = outline('round', 1.8, 4.2, 8); g.add(trim(L, Rr, [(0, 0), (0, -.15), (.25, -.18), (.3, 0)]), 'trim', t=[sx * x, 0, 2.4]); g.add(pane(L, Rr, -.02), 'dark', t=[sx * x, 0, 2.4]); g.put(statue(seed + sx + 2), np.eye(3) * 3.3, [sx * x, -.5, 2.5])
    g.add(flat(-w / 2, w / 2, 11.2, h), 'stone', rnd=.5); z = 12.6; col = column(6.4, .42, n=12)      # upper storey
    for sx in (-1, 1): g.many(col, [[sx * x, -1.5, z] for x in (4.8, 8.6)]); g.add(cbox(*sorted((sx * 4.1, sx * 9.3)), -2.2, .1, z + 6.4, z + 7.3, .05), 'trim'); ped(*sorted((sx * 4.2, sx * 9.2)), -2.2, z + 7.3, 1.7); g.put(statue(seed + 7 + sx), np.eye(3) * 4.2, [sx * 6.7, -.9, z]); g.add(cbox(*sorted((sx * 4.0, sx * 9.4)), -2.3, .1, z - 1.5, z, .05), 'trim')
    g.add(cyl(2.1, z - 1.4, z + 6.2, 24), 'stone', rnd=.5, t=[0, -.4, 0]); a = np.arange(8) * TAU / 8 + .2; g.many(column(6.0, .3, n=10), np.c_[2.6 * np.cos(a), -.4 + 2.6 * np.sin(a), np.full(8, z)]); g.add(lathe([(2.9, z - 1.4), (3.0, z - .2), (2.7, z)], 28), 'trim', t=[0, -.4, 0]); g.add(lathe([(2.5, z + 6), (2.9, z + 6.1), (2.9, z + 6.7), (3.3, z + 6.9), (3.3, z + 7.2), (2.6, z + 7.3), (1.5, z + 8.8), (.5, z + 9.9), (.35, z + 10.2), (.7, z + 10.6), (.5, z + 11.2), (1e-4, z + 11.5)], 28), 'trim', t=[0, -.4, 0])
    g.add(mould(rect(w, 1.2), [(0, h - .8), (.2, h - .7), (.5, h - .2), (.5, h + .1), (0, h + .2)]), 'trim'); roof_garden(g, w, 6, h + .02, np.random.default_rng(seed + 70), P, 6); return g
def roof_garden(g, w, dp, h, rng, P, n=5):
    """What people put on a flat rock-cut roof: tiles, planters, shade, company."""
    g.add(prism(rect(w - .3, dp - .3), h, h + .05), 'terrace', t=[0, dp / 2, 0])
    for x in np.linspace(-w / 2 + 1.5, w / 2 - 1.5, n):
        y = rng.uniform(1.2, dp - 1.0); k = rng.random()
        if k < .45: q = np.array([[-1.5, -1.1, 2.3], [1.5, -1.0, 2.1], [1.4, 1.1, 2.5], [-1.4, 1.1, 2.2]]); [g.add(rod([x + e[0], y + e[1], h], [x + e[0], y + e[1], h + e[2]], .05, 4), 'wood') for e in q]; g.add((q + [x, y, h], [np.array([[0, 1, 2, 3]])]), 'cloth'); g.add(cyl(.5, h + .5, h + .58, 10), 'wood', t=[x, y, 0])
        elif k < .75: g.add(cbox(x - .6, x + .6, y - .6, y + .6, h, h + .6, .05), 'trim'); leaves(g, [x, y, h + 1.7], (1.0, 1.0, 1.0), 260, .24, str(rng.choice(['leaf', 'olive', 'leafd'])), rng)
        else: leaves(g, [x, y, h + .35], (1.4, .9, .35), 160, .2, str(rng.choice(['bloom', 'leaf'])), rng)
        if P: g.put(P[int(rng.integers(len(P)))], rotz(rng.uniform(0, 6)), [x + rng.uniform(-1.6, 1.6), rng.uniform(.6, dp - .6), h], rshift=rng.random())
def caves(seed, w=14.0, h=15.0, P=()):
    """Cave dwellings: small openings, timber galleries, ladders, washing."""
    rng = np.random.default_rng(seed); g = Geo(seed); shell_box(g, w, h, 5); st = dict(mat='stone' if seed % 2 else 'lime', win=str(rng.choice(['round', 'rect', 'point'])), arch='round', trim=rng.random() < .6, shut=rng.random() < .5, belt=False, quoin=False, flower=.25, dens=.75, balc=.12, shop=rng.random() < .5, ww=1.05, wh=1.6, r1=rng.random(), r2=rng.random()); ns = 5; fh = h / ns; facade(g, w, [(k * fh, (k + 1) * fh) for k in range(ns)], st, rng, None, None, main=True)
    for k in range(1, ns):
        if rng.random() < .62:
            a = rng.uniform(-w / 2, 0); b = a + rng.uniform(4, w / 2); z = k * fh; g.add(box(a, b, -1.5, 0, z - .1, z), 'wood'); rail(g, [[a, 0, z], [a, -1.45, z], [b, -1.45, z], [b, 0, z]], 1.0, 'wood', .3, .03)
            for x in np.arange(a + .2, b, 1.6): g.add(rod([x, -1.4, z - .1], [x, 0, z - 1.5], .06, 4), 'wood'); g.add(rod([x, -1.4, z], [x, -1.4, z + 2.3], .05, 4), 'wood')
            V = np.array([[a - .2, -1.8, z + 2.2], [b + .2, -1.8, z + 2.2], [b + .2, .05, z + 2.75], [a - .2, .05, z + 2.75]]); Ms = slope(1.8, .55)[1]; tile_plane(g, b - a + .4, 1.9, M=Ms, t=V[0], sp=.4)
            if rng.random() < .7: laundry(g, [a + .2, -1.5, z + 1.8], [b - .2, -1.5, z + 1.8], rng)
            x = b - .5; g.add(rod([x - 1.2, -.9, z - fh], [x, -.9, z], .05, 4), 'wood'); g.add(rod([x - 1.2, -1.3, z - fh], [x, -1.3, z], .05, 4), 'wood'); [g.add(rod([x - 1.2 * (1 - q), -.9, z - fh * (1 - q)], [x - 1.2 * (1 - q), -1.3, z - fh * (1 - q)], .03, 3), 'wood') for q in np.linspace(.05, .95, 9)]
    g.add(mould(rect(w, .6), [(0, h - .3), (.35, h), (.35, h + .25), (0, h + .4)]), 'trim'); roof_garden(g, w, 5, h + .05, rng, P, 4); return g
def loggia(seed, w=23.0, h=9.0, P=()):
    """Arcade with lit workshops behind it and a terrace on top."""
    rng = np.random.default_rng(seed); g = Geo(seed); shell_box(g, w, h, 5); n = 8; cw = w / n; kind = str(rng.choice(['round', 'point']))
    for i in range(n):
        x = -w / 2 + (i + .5) * cw; L, Rr = outline(kind, cw * .74, 5.2, 10); L, Rr = L + [x, 0], Rr + [x, 0]; g.add(hole_wall(x - cw / 2, x + cw / 2, 0, h, L, Rr), 'stone', rnd=.5); g.add(reveal(L, Rr, 0, 1.0), 'trim'); g.add(trim(L, Rr, [(0, 0), (0, -.14), (.2, -.2), (.34, -.12), (.36, 0)]), 'trim'); g.add(pane(L, Rr, 3.5), 'glass', rnd=.93 if rng.random() < .55 else .2); g.add(reveal(L, Rr, 1.0, 3.5), 'lime', rnd=.5)
        g.add(cbox(x - cw / 2 - .3, x - cw / 2 + .3, -.35, .1, 0, 6.6, .04), 'trim')
        if rng.random() < .5: awning(g, x, 5.0, cw * .9, 2.2, rng)
    g.add(mould(rect(w, 1.0), [(0, 6.6), (.15, 6.7), (.2, 7.0), (.6, 7.3), (.6, 7.5), (0, 7.55)]), 'trim', t=[0, .5, 0]); balustrade(g, [-w / 2, -.3, h - 1.4], [w / 2, -.3, h - 1.4], 1.2); g.add(flat(-w / 2, w / 2, -2, 0), 'stone', rnd=.5); roof_garden(g, w, 5, h, rng, P, 7); return g
def fall_sheet(H, w, fwd=3.2, seed=0, steps=1):
    """Falling water. Lip at the origin, flows towards +y, x across. rnd carries how solid it is."""
    g = Geo(seed); n = 26; s = np.linspace(0, 1, n); m = max(8, int(w / .8)); x = np.linspace(-w / 2, w / 2, m)
    for lay in range(2):
        X, S_ = np.meshgrid(x, s); e = vnoise(X * .7 + 9 * lay, S_ * 2, seed + lay); Y = fwd * S_ + .5 * e + lay * .5; Zz = -H * S_ ** 1.9 + .12 * e * (1 - S_); V, F = grid(np.stack([X, Y, Zz], -1)); F = F[0]; g.add((V, [F]), 'fall', rnd=(.45 - .25 * lay) * np.ones(len(F)))
    return g
