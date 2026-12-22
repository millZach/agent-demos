"""Small things that lie in the boats: baskets, ropes, barrels, bales, lanterns, oars. Each returns a G standing on z = 0."""
from boats_geo import *
HULL, WOOD, BAMBOO, STRAW, COPPER, PAPER, RED, PAINT, DARK, SHOJI, ROOF, LACQ = range(12)
SEC4 = lambda w, h: np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
def basket(r0=.16, r1=.22, h=.24, stakes=20, rows=11, seed=0, lid=False, fill=None):
    """Woven split-bamboo fish basket: real over-and-under strips."""
    if G.lod: stakes, rows = (9, 5) if G.lod == 1 else (6, 3)
    g = G(seed); rg = g.rg; m = stakes * 2; t = np.arange(m) * TAU / m; prof = lambda v: r0 + (r1 - r0) * np.sin(v * math.pi / 2 * .95) + .012 * math.sin(v * math.pi)
    for i in range(rows):
        v = (i + .5) / rows; r = prof(v) + .0045 * np.where((np.arange(m) // 1 + i) % 2, 1, -1) * (np.arange(m) % 2 * 0 + 1); hh = h / rows * .46; z = h * v + rg.normal(0, .0015)
        V = np.stack([np.stack([r * np.cos(t), r * np.sin(t), np.full(m, z - hh)], 1), np.stack([r * np.cos(t), r * np.sin(t), np.full(m, z + hh)], 1)], 1).reshape(-1, 3); j = np.arange(m); k = (j + 1) % m; g.add(V, np.c_[2 * j, 2 * k, 2 * k + 1, 2 * j + 1], None, BAMBOO, np.stack([np.stack([t * r1, z * 0 * t, 0 * t], 1), np.stack([t * r1, 0 * t + hh, 0 * t], 1)], 1), None, np.full(3, rg.uniform(.75, 1.05)), False)
    for a in t[::2]:
        P = np.array([(prof(v) * math.cos(a), prof(v) * math.sin(a), h * v) for v in np.linspace(0, 1, 6)]); g.sweep(P, SEC4(.011, .004), (math.cos(a), math.sin(a), .01), 1, False, BAMBOO, False)
    g.tube(np.c_[(r1 + .004) * np.cos(np.linspace(0, TAU, 33)), (r1 + .004) * np.sin(np.linspace(0, TAU, 33)), h + .004 * np.sin(np.linspace(0, 40, 33))], .011, 7, BAMBOO, False); g.lathe([(0.001, .004), (r0, .004)], 20, mi=BAMBOO)
    w = np.linspace(0, math.pi, 13); g.tube(np.c_[r1 * np.cos(w), 0 * w, h + r1 * .85 * np.sin(w)], .008, 6, BAMBOO) if not lid else None
    if lid: g.lathe([(r1 + .012, h), (r1 + .01, h + .025), (r1 * .5, h + .045), (.002, h + .05)], 24, mi=BAMBOO, col=(.85, .8, .7))
    if fill == 'fish':
        for i in range((16, 7, 3)[G.lod]): a, q = rg.uniform(0, TAU), rg.uniform(0, r1 * .6); g.put(fish(seed + i), (q * math.cos(a), q * math.sin(a), h * .62 + rg.uniform(0, .05)), rot(rg.uniform(1.2, 1.9), rg.normal(0, .15), rg.uniform(0, TAU)))
    elif fill == 'veg':
        for i in range((12, 8, 4)[G.lod]): a, q = rg.uniform(0, TAU), rg.uniform(0, r1 * .7); g.ball((q * math.cos(a), q * math.sin(a), h * .85 + rg.uniform(0, .05)), rg.uniform(.04, .06), 10, PAINT, [(.82, .33, .07), (.5, .55, .16), (.75, .7, .55)][i % 3])
    return g
def fish(seed=0, ln=.2):
    g = G(seed); u = np.linspace(0, 1, 12); r = .021 * np.sin(np.clip(u * 1.05, 0, 1) ** .62 * math.pi) + .0025; P = np.c_[(u - .5) * ln, .012 * np.sin(u * 3 + seed), 0 * u]; g.tube(P, np.c_[r * .55, r], 10, LACQ, col=np.c_[lerp(.35, .7, u), lerp(.4, .72, u), lerp(.36, .68, u)]); e = P[-1]; g.add([e, e + (.035, 0, .024), e + (.026, 0, 0), e + (.035, 0, -.024)], None, [(0, 1, 2), (0, 2, 3)], LACQ, col=(.5, .5, .42)); return g
def rope_coil(r=.2, turns=5, layers=2, th=.011, seed=0, col=(.95, .85, .66)):
    g = G(seed); rg = g.rg; P = []
    for l in range(layers):
        n = turns * 22; t = np.arange(n) / 22; q = r - (turns - t if l % 2 else t) * th * 2.0; q = q + rg.normal(0, .0012, n) + .006 * np.sin(t * 2.1 + seed); P.append(np.c_[q * np.cos(t * TAU), q * np.sin(t * TAU), th + l * th * 1.75 + .004 * np.sin(t * 9 + l)])
    P = np.vstack(P); a = rg.uniform(0, TAU); e = P[-1]; tail = np.array([e + (.05 * k * math.cos(a + k * .25), .05 * k * math.sin(a + k * .25), -min(k * .012, e[2] - th)) for k in range(1, 9)]); g.tube(np.vstack([P, tail]), th, 7, STRAW, col=col); return g
def staved(r0, r1, h, n=18, hoops=(.2, .75), wall=.016, seed=0, lid=None, col=(1, 1, 1), hoopm=BAMBOO):
    """Coopered tub or barrel of separate staves with twisted bamboo hoops."""
    g = G(seed)
    if G.lod == 2: g.lathe([(r0, 0), (r1, h), (r1 - wall, h), (r0 - wall, .02), (.001, .02)], 24, mi=WOOD, col=col); return g if lid != 'wood' else g.lathe([(r1 - wall, h - .01), (.001, h - .01)], 24, mi=WOOD, col=col)
    for i in range(n):
        a, b = (i + .03) * TAU / n, (i + .97) * TAU / n; m = (a + b) / 2; q = lambda r, z: [(r * math.cos(x), r * math.sin(x), z) for x in (a, b)]; bul = lambda v: lerp(r0, r1, v) * (1 + .03 * math.sin(v * math.pi)); lv = np.linspace(0, 1, 5); R = np.array([[*q(bul(v), h * v), *q(bul(v) - wall, h * v)[::-1]] for v in lv]); g.rail(R, WOOD, np.asarray(col) * g.rg.uniform(.85, 1.1))
    for v in hoops:
        r = lerp(r0, r1, v) * (1 + .03 * math.sin(v * math.pi)) + .004; t = np.linspace(0, TAU, 49); [g.tube(np.c_[(r + .003 * np.cos(9 * t + p)) * np.cos(t), (r + .003 * np.cos(9 * t + p)) * np.sin(t), h * v + .007 * np.sin(9 * t + p)], .005, 5, hoopm, False) for p in (0, math.pi)]
    g.lathe([(.001, .015), (r0 - wall, .015)], 20, mi=WOOD)
    if lid == 'wood': [g.beam((-math.sqrt(max(r1 ** 2 - y * y, 1e-4)) * .95, y, h - .02), (math.sqrt(max(r1 ** 2 - y * y, 1e-4)) * .95, y, h - .02), r1 * .48, .02, mi=WOOD) for y in np.array([-.72, -.24, .24, .72]) * r1]
    elif lid == 'water': g.lathe([(.001, h * .8), (r1 - wall, h * .8)], 24, mi=LACQ, col=(.05, .07, .07))
    return g
def komodaru(seed=0, crest=(.62, .08, .05)):
    """Sake cask wrapped in straw matting and rope, with a plain round crest."""
    g = G(seed); t = np.linspace(0, 1, 9); r = .235 + .022 * np.sin(t * math.pi); g.lathe(np.c_[r, t * .5], 36, mi=STRAW, col=(1.12, 1.08, .98)); g.lathe([(.235, .5), (.2, .515), (.001, .515)], 36, mi=WOOD); g.lathe([(.22, .5), (.225, .535), (.2, .535), (.198, .5)], 36, mi=STRAW, col=(.9, .8, .6))
    for z in (.07, .11, .38, .42): a = np.linspace(0, TAU, 41); q = .238 + .022 * math.sin(z / .5 * math.pi) + .006; g.tube(np.c_[q * np.cos(a), q * np.sin(a), z + 0 * a], .008, 6, STRAW, False, col=(.95, .8, .5))
    for i in range(8):
        a = np.linspace(0, 1, 9); s = 1 if i % 2 else -1; th = i * TAU / 8 + s * a * .75; q = .238 + .022 * np.sin((.11 + a * .27) / .5 * math.pi) + .005; g.tube(np.c_[q * np.cos(th), q * np.sin(th), .11 + a * .27], .006, 5, STRAW, False, col=(.95, .8, .5))
    for a0 in (0, math.pi):      # the crest: a disc and a ring, laid on the curve
        for rr0, rr1, c in ((0, .055, crest), (.07, .085, crest)):
            a = np.arange(28) * TAU / 28; V = []; 
            for rr in (max(rr0, .001), rr1): y, z = rr * np.cos(a), .245 + rr * np.sin(a); x = .238 + .022 * np.sin(z / .5 * math.pi) + .0035; th = a0 + y / x; V.append(np.c_[x * np.cos(th), x * np.sin(th), z])
            g.add(np.vstack(V), ring_faces(2, 28)[:, ::-1], None, PAINT, col=c)
    return g
def bale(seed=0, ln=.72, r=.2):
    """Straw rice bale lying along x: soft barrel of straw, plaited discs at the ends, five double ropes, loose ends."""
    g = G(seed); rg = g.rg; nu, n = ((41, 44), (21, 18), (9, 10))[G.lod]; u = np.linspace(-1, 1, nu); a = np.arange(n) * TAU / n; ties = np.array([-.78, -.4, 0, .4, .78]); pinch = sum(np.exp(-((u - t) / .075) ** 2) for t in ties); R = r * 1.03 * (1 - .07 * np.abs(u) ** 8) * (1 - .13 * pinch); sag = 1 - .20 * np.clip(-np.sin(a), 0, 1) ** 3; lump = 1 + .035 * np.sin(3 * a + seed)[None] * np.cos(3 * u + seed)[:, None] + .022 * np.sin(23 * a + 2 * np.sin(4 * u)[:, None] + seed) + rg.normal(0, .008, (nu, n)); q = R[:, None] * lump
    V = np.stack([np.repeat((u * ln / 2)[:, None], n, 1), q * np.cos(a), q * np.sin(a) * sag + r * .86], -1); g.add(V, ring_faces(nu, n), None, STRAW, np.stack([V[..., 0], np.repeat((a * r)[None], nu, 0), 0 * q], -1), None, None, True)
    for s in (-1, 1) if not G.lod else (): 
        t = np.linspace(0, 6, 130); k = R[0] * (1 - t / 6 * .97); g.tube(np.c_[s * (ln / 2 + .004 - .030 * t / 6), k * np.cos(t * TAU * s), k * np.sin(t * TAU * s) * (1 - .12 * (np.sin(t * TAU * s) < 0)) + r * .86], .017, 5, STRAW, True, True, (1.05, .98, .8))
        m = 260; b = rg.uniform(0, TAU, m); k = R[0] * rg.uniform(.90, 1.03, m); P = np.c_[np.full(m, s * ln * .47), k * np.cos(b), k * np.sin(b) * (1 - .12 * (np.sin(b) < 0)) + r * .86]; o = rg.uniform(.02, .075, m); d = np.c_[s * (o + .012), np.cos(b) * o * rg.uniform(-.2, .45, m), np.sin(b) * o * rg.uniform(-.2, .45, m)]; w = np.c_[0 * b, -np.sin(b), np.cos(b)] * .0028; g.add(np.stack([P - w, P + w, P + d], 1).reshape(-1, 3), None, np.arange(3 * m).reshape(-1, 3), STRAW, col=(1.1, 1.0, .78))      # cut straw standing out round the end
    if G.lod: [g.add(np.vstack([V[e], V[e].mean(0)]), None, np.c_[np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)][:, ::o], STRAW, col=(.95, .88, .7)) for e, o in ((0, -1), (-1, 1))]
    for t in ties:
        for d in (-.011, .011) if not G.lod else (0.0,): b = np.linspace(0, TAU, 33); q = np.interp(t, u, R) + .007; g.tube(np.c_[t * ln / 2 + d + .003 * np.sin(3 * b), q * np.cos(b), q * np.sin(b) * (1 - .2 * np.clip(-np.sin(b), 0, 1) ** 3) + r * .86], .0095, 6, STRAW, False, True, (.82, .68, .42))
    if G.lod: return g
    n = 170; x = rg.uniform(-.98, .98, n); b = rg.uniform(-.5, 3.6, n); q = np.interp(x, u, R); P = np.c_[x * ln / 2, q * np.cos(b), q * np.sin(b) + r * .86]; d = np.c_[rg.choice([-1, 1], n) * rg.uniform(.02, .07, n), np.cos(b) * rg.uniform(.004, .03, n), np.sin(b) * rg.uniform(.004, .03, n)]; w = np.array([0, .0016, .0016]); g.add(np.stack([P - w, P + w, P + d], 1).reshape(-1, 3), None, np.arange(3 * n).reshape(-1, 3), STRAW, col=(1.15, 1.05, .8)); return g
def lantern(r=.11, h=.26, ribs=13, mi=PAPER, seed=0, crest=None, col=(1, 1, 1), n=28):
    """Paper lantern hanging from z = 0 downwards: bamboo ribs under paper, black wood rims, cord."""
    g = G(seed); v = np.linspace(0, 1, (ribs * 4 + 1, ribs * 2 + 1, 13)[G.lod]); body = r * (.62 + .38 * np.sin(np.clip(v * 1.0, 0, 1) * math.pi) ** .55); rib = .0035 * np.abs(np.sin(v * ribs * math.pi)); top = -.07; z = top - v * h; c = np.ones((len(v), 3)) * np.array(col)
    if crest is not None: c[(v > .09) & (v < .16)] = crest; c[(v > .84) & (v < .91)] = crest
    g.lathe(np.c_[body - .004 + rib, z][::-1], n, mi=mi, col=c[::-1])
    for zz, hh in ((top, .03), (top - h, .025)): q = r * .64; s = 1 if zz == top else -1; g.lathe(np.array([(q * .98, zz - .012 * 1), (q * 1.06, zz - .006), (q * 1.06, zz + hh * .5), (q * .9, zz + hh * .5), (q * .88, zz - .01)]), n, mi=PAINT, col=(.018, .014, .012), smooth=False)
    w = np.linspace(0, math.pi, 9); g.tube(np.c_[r * .6 * np.cos(w), 0 * w, top + .012 + .05 * np.sin(w)], .0022, 5, PAINT, col=(.03, .025, .02)); g.tube([(0, 0, top + .06), (0, 0, top + .07 * 1.0)], .002, 4, PAINT, col=(.03, .025, .02)); g.tube([(0, 0, -.012), (0, 0, 0)], .003, 5, STRAW); return g
def lantern_pole(h=1.75, lean=.12, seed=0, r=.115, lh=.28, crest=(.35, .03, .02)):
    """Bamboo pole with a crook, and the lantern hanging from it over the stern."""
    g = G(seed); t = np.linspace(0, 1, 15); P = np.c_[-lean * t - .32 * ss(.8, 1, t) ** 1.5, 0 * t, h * t - .10 * ss(.86, 1, t) ** 2]; bamboo(g, P, .017, .010); g.put(lantern(r, lh, seed=seed, crest=crest), P[-1] + (0.01, 0, -.004)); return g
def bamboo(g, P, r0, r1, node=.24, col=(1, 1, 1), n=8):
    """Bamboo stem along P with a raised ring at every joint."""
    P = np.asarray(P, float); al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = np.arange(node * .5, al[-1], node); s = np.unique(np.r_[al, (k[:, None] + (-.012, -.004, 0, .004, .012)).ravel().clip(0, al[-1])]); s = s[np.r_[True, np.diff(s) > 1e-4]]; q = np.stack([np.interp(s, al, P[:, i]) for i in range(3)], 1); d = np.abs(s[:, None] - k).min(1) if len(k) else np.ones(len(s)); r = lerp(r0, r1, s / al[-1]) * (1 + .16 * np.exp(-(d / .005) ** 2)); c = np.array(col) * np.where(d < .006, .72, 1)[:, None]; return g.tube(q, r, n, BAMBOO, True, True, c)
def oar(ln=4.4, seed=0):
    """Japanese sculling oar (ro): long blade below, arm lashed on at an angle. Lies along x, blade at -x."""
    g = G(seed); u = np.linspace(0, 1, 20); b = ln * .62; w = lerp(.055, .024, ss(.45, 1, u)); th = lerp(.012, .026, ss(.4, 1, u)); sec = np.array([(-1, -.35), (-.4, -1), (.4, -1), (1, -.35), (1, .35), (.4, 1), (-.4, 1), (-1, .35)]); g.sweep(np.c_[-b + b * u, 0 * u, .02 + .0 * u], sec, (0, 0, 1), np.c_[w, th], True, WOOD, True)
    g.sweep(np.c_[np.linspace(-.35, ln * .38, 9), 0 * np.arange(9), .055 + np.linspace(0, .16, 9)], sec, (0, 0, 1), np.c_[np.full(9, .024), np.full(9, .021)], True, WOOD, True)
    for x in (-.28, -.05): a = np.linspace(0, TAU * 6, 90); g.tube(np.c_[x + a / TAU * .012, .034 * np.cos(a), .042 + .04 * np.sin(a)], .005, 5, STRAW)
    g.beam((ln * .36, 0, .16), (ln * .36, 0, .27), .02, .02, mi=WOOD); return g
def grapnel(seed=0):
    g = G(seed); g.tube([(0, 0, .03), (0, 0, .42)], .012, 8, PAINT, col=(.09, .075, .065)); t = np.linspace(0, 1.9, 9); a = np.linspace(0, TAU, 17); g.tube(np.c_[.03 * np.cos(a), 0 * a, .45 + .03 * np.sin(a)], .006, 6, PAINT, False, col=(.09, .07, .06))
    for i in range(4): q = np.c_[.15 * np.sin(t), 0 * t, .16 - .15 * np.cos(t) + .02]; g.tube(q @ rot(0, 0, i * TAU / 4).T, np.linspace(.011, .003, 9), 6, PAINT, col=(.11, .07, .05))
    return g
def hat(seed=0):
    """Sedge hat (sugegasa) lying on the boards."""
    g = G(seed); u = np.linspace(0, 1, 13); g.lathe(np.c_[.235 * (1 - u) + .004, .15 * u ** .85 + .004 * np.abs(np.sin(u * 40))], 36, mi=STRAW, col=(1.1, 1.02, .85)); return g
def mat_roll(ln=.95, r=.07, seed=0, col=(.95, 1, .75)):
    g = G(seed); t = np.linspace(0, 4.5, 90); q = r * (.25 + .75 * t / 4.5); P = np.stack([q * np.cos(t * TAU), q * np.sin(t * TAU) + r], 1); V = np.stack([np.c_[np.full(90, s * ln / 2), P] for s in (-1, 1)], 1); g.add(V, ring_faces(90, 2, False), None, STRAW, np.stack([np.c_[np.full(90, s * ln / 2), t * .1, 0 * t] for s in (-1, 1)], 1), None, col, True)
    for x in (-.3, .3): a = np.linspace(0, TAU, 25); g.tube(np.c_[x * ln + 0 * a, (r + .004) * np.cos(a), (r + .004) * np.sin(a) + r], .006, 5, STRAW, False, col=(.6, .3, .15))
    return g
def mat_flat(w, d, seed=0, col=(.95, .98, .72), edge=(.03, .045, .09)):
    """Rush mat with a cloth border, slightly wavy."""
    g = G(seed); x, y = np.linspace(-w / 2, w / 2, 24), np.linspace(-d / 2, d / 2, 12); z = .008 + .004 * L.fbm(np.repeat(x[None], 12, 0) * 3 + seed, np.repeat(y[:, None], 24, 1) * 3, seed, 2); V, F = grid(x, y, z); g.add(V, F, None, STRAW, np.c_[V[:, 1], V[:, 0], V[:, 2]], None, col, True)
    for s in (-1, 1): V = np.stack([np.c_[x, np.full(24, s * d / 2 - .03), np.interp(x, x, z[0 if s < 0 else -1]) + .004], np.c_[x, np.full(24, s * d / 2 + .004), z[0 if s < 0 else -1] + .003]], 1); g.add(V, ring_faces(24, 2, False)[:, ::-s], None, PAINT, col=edge, smooth=True)
    return g
def cushion(col=(.35, .05, .06), s=.5, seed=0):
    g = G(seed); u = np.linspace(-1, 1, 15); X, Y = np.meshgrid(u, u); e = (1 - np.abs(X) ** 6) * (1 - np.abs(Y) ** 6); z = .085 * np.sqrt(np.clip(e, 0, 1)) * (1 - .18 * np.exp(-(X ** 2 + Y ** 2) * 9)); V = np.c_[(X * s / 2 * (1 - .05 * Y ** 2)).ravel(), (Y * s / 2 * (1 - .05 * X ** 2)).ravel(), z.ravel()]; g.add(V, grid(u, u, z)[1], None, PAINT, col=col, smooth=True); return g
def cup(c=(.75, .74, .68), r=.034, h=.055, mi=LACQ): g = G(0); g.lathe([(.001, .003), (r * .6, .003), (r * .7, .01), (r, h), (r * .9, h), (r * .75, .014), (.001, .012)], 14, mi=mi, col=c); return g
def bottle(c=(.78, .77, .72), h=.17, mi=LACQ): g = G(0); g.lathe([(.001, 0), (.032, 0), (.041, .03), (.043, .07), (.03, .11), (.014, .135), (.013, .15), (.019, h), (.014, h), (.009, .15)], 18, mi=mi, col=c); return g
def dish(c=(.16, .02, .015), r=.09, mi=LACQ, food=None, seed=0):
    g = G(seed); g.lathe([(.001, .006), (r * .55, .005), (r * .6, .009), (r, .024), (r * .97, .027), (r * .6, .014), (.001, .012)], 22, mi=mi, col=c)
    for i in range(0 if food is None else 7): a, q = g.rg.uniform(0, TAU), g.rg.uniform(0, r * .5); g.ball((q * math.cos(a), q * math.sin(a), .022), (.02, .017, .014), 8, PAINT, np.array(food) * g.rg.uniform(.8, 1.1))
    return g
def float_(seed=0): g = G(seed); u = np.linspace(0, 1, 9); g.lathe(np.c_[.05 * np.sin(np.clip(u, .03, .97) * math.pi) ** .5, u * .15 - .05], 14, R=rot(math.pi / 2, 0, seed * 1.1), at=(0, 0, .05), mi=WOOD, col=(1.2, .95, .7)); return g
def crate(w=.5, d=.36, h=.3, seed=0):
    """Slatted wooden box."""
    g = G(seed)
    for z in np.arange(.04, h, .085): [g.beam(a, b, .014, .07, mi=WOOD) for a, b in (((-w / 2, -d / 2, z), (w / 2, -d / 2, z)), ((-w / 2, d / 2, z), (w / 2, d / 2, z)), ((-w / 2, -d / 2, z), (-w / 2, d / 2, z)), ((w / 2, -d / 2, z), (w / 2, d / 2, z)))]
    for x in (-1, 1):
        for y in (-1, 1): g.beam((x * (w / 2 - .02), y * (d / 2 - .02), 0), (x * (w / 2 - .02), y * (d / 2 - .02), h), .03, .03, mi=WOOD)
    for y in np.linspace(-d / 2 + .045, d / 2 - .045, 4): g.beam((-w / 2, y, h + .008), (w / 2, y, h + .008), d / 4.4, .014, mi=WOOD)
    return g
def firewood(seed=0):
    g = G(seed); rg = g.rg
    for i in range(24):
        a, q = rg.uniform(0, TAU), .17 * math.sqrt(rg.random()); y, z = q * math.cos(a), .19 + q * math.sin(a); g.beam((-.24 + rg.normal(0, .012), y, z), (.24 + rg.normal(0, .012), y + rg.normal(0, .008), z), rg.uniform(.035, .06), rg.uniform(.035, .06), (0, math.cos(i), math.sin(i)), mi=WOOD, col=(1.15, 1, .82))
    for x in (-.13, .13): a = np.linspace(0, TAU, 25); g.tube(np.c_[x + 0 * a, .205 * np.cos(a), .19 + .205 * np.sin(a)], .008, 5, STRAW, False)
    return g
def gourd(seed=0): g = G(seed); g.lathe([(.001, 0), (.04, .006), (.058, .05), (.045, .09), (.022, .11), (.033, .14), (.03, .165), (.012, .185), (.01, .205)], 16, mi=LACQ, col=(.42, .22, .08)); return g
def cloth_heap(col=(.05, .08, .17), w=.5, seed=0):
    """A jacket or cloth dropped on the boards."""
    g = G(seed); u = np.linspace(-1, 1, 30); X, Y = np.meshgrid(u, u); r = np.hypot(X, Y); z = np.clip(1 - r ** 3, 0, 1) * (.07 + .05 * L.ridged(X * 2.2 + seed, Y * 2.2, seed, 3)) + .004; k = 1 + .16 * L.fbm(X * 2 + 9, Y * 2 + seed, seed + 4, 2); g.add(np.c_[(X * w / 2 * k).ravel(), (Y * w * .4 * k).ravel(), z.ravel()], grid(u, u, z)[1], None, PAINT, col=col, smooth=True); return g
