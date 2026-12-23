"""World 6 helper: the towns, in metres. Timber, thatch, bamboo and shingle; decks, stairs, bridges, lifts, looms, terraces, people and the birds they ride."""
from w6_tree import *
from w1_life import figure, sitter
from w1_props import stall as w1_stall, barrels, laundry
from w1_kit import wheel
KEY = {'robe': 'robe2', 'wood': 'plank', 'iron': 'timber', 'leaf': 'leafs'}

def ring_pts(r, n, z=0.0, ph=0.0): a = np.arange(n) * TAU / n + ph; return np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)]
def thatch(g, r, z, rise, over=.9, layers=5, n=40, mat='thatch', curve=.16, top=.10):
    """A round roof in shaggy courses: each course has a ragged lower edge and lies on the one below."""
    rng = g.rng; R_ = r + over; prof = lambda t: (R_ * (1 - t) ** (1 + curve) + top * t, z - over * rise / R_ * .75 + (rise + over * rise / R_ * .75) * t)
    for k in range(layers):
        t0, t1 = k / layers, min((k + 1.35) / layers, 1.0); a = np.arange(n) * TAU / n + rng.uniform(0, 1); rows = []
        for j, f in enumerate((-.03, 0.0, .45, 1.0)):
            t = t0 + (t1 - t0) * max(f, 0); rr, zz = prof(t); jag = (rng.uniform(-.09, .16, n) if j < 2 else rng.normal(0, .02, n)) * (1 if k == 0 else .75); th = (.0, .22, .17, .04)[j]
            rr = np.full(n, rr) + jag * 1.1 + (.06 if j == 1 else 0); zz = np.full(n, zz) - jag * rise / R_ + th - (.30 if j == 0 else 0); rows.append(np.c_[rr * np.cos(a), rr * np.sin(a), zz])
        tone = np.tile(rng.normal(0, .17, n) + rng.uniform(.28, .72) + .06 * np.sin(a * 3 + k), 3) % 1; g.add(grid(np.array(rows), wrap_v=True), mat, rnd=tone)
    rr, zz = prof(.0); g.add(lathe([(rr * .98, zz - .12), (r * .6, z + .35)], n // 2), 'timber', rnd=.2); return prof(1.0)[1]
def shingles(g, r, z, rise, over=.7, rows=9, mat='shingle', curve=.10):
    """A round roof of split shingles, each one its own board."""
    rng = g.rng; R_ = r + over; z0 = z - over * rise / R_ * .8
    for k in range(rows):
        t = k / rows; r0 = R_ * (1 - t) ** (1 + curve) + .08; t1 = min((k + 1.5) / rows, 1.0); r1 = R_ * (1 - t1) ** (1 + curve) + .08; h0, h1 = z0 + (z + rise - z0) * t, z0 + (z + rise - z0) * t1; n = max(7, int(TAU * r0 / .52)); a = np.arange(n) * TAU / n + (k % 2) * TAU / n / 2; w = TAU / n * .47; j = rng.uniform(-.07, .07, n); lift = rng.uniform(.02, .08, n)
        p = lambda rr, an, zz: np.c_[rr * np.cos(an), rr * np.sin(an), zz + 0 * an]; V = np.stack([p(r0 + j, a - w, h0 + lift - j * .5), p(r0 + j, a + w, h0 + lift - j * .5), p(r1, a + w, np.full(n, h1)), p(r1, a - w, np.full(n, h1)), p(r0 + j, a - w, h0 + lift - .09), p(r0 + j, a + w, h0 + lift - .09)], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 6
        g.add((V, [np.r_[i + np.array([[0, 1, 2, 3]]), i + np.array([[4, 5, 1, 0]])]]), mat, rnd=np.tile(rng.random(n), 2))
    g.add(lathe([(R_ * .97, z0 - .05), (r * .6, z + .3)], 20), 'timber', rnd=.2); return z + rise
def finial(g, z, s=1.0, kind=0):
    g.add(lathe(np.array([(.30, -.30), (.34, -.05), (.16, .12), (.20, .22), (.07, .34), (.05, 1.0), (.12, 1.1), (1e-3, 1.35)]) * s + [0, z], 8), 'timber', rnd=.7)
    if kind: [g.add(tube(np.array([[0, 0, z + .2 * s], [c * .5 * s, 0, z + .9 * s], [c * .7 * s, 0, z + 1.3 * s]]), [.07, .05, .02], 4), 'timber', rnd=.7) for c in (-1, 1)]
def railing(g, P, h=1.0, every=1.25, rope=True, closed=False):
    """Posts, a hand rope and a lower rope along points P."""
    P = np.asarray(P, float); P = np.r_[P, P[:1]] if closed else P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(2, int(L[-1] / every) + 1); s = np.linspace(0, L[-1], n); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    for q in Q[:-1] if closed else Q: g.add(tube([q - [0, 0, .1], q + [0, 0, h]], .055, 4, caps=True), 'timber', rnd=g.rng.random())
    for hh, rr in ((h - .06, .04), (h * .52, .028)):
        t = np.linspace(0, 1, n * 3 - 2); f = np.arange(n * 3 - 2) / 3.0; W_ = np.stack([np.interp(f, np.arange(n), Q[:, i]) for i in range(3)], 1); W_[:, 2] += hh - (.07 * np.sin(np.pi * (f % 1)) if rope else 0); g.add(tube(W_, rr, 4), 'rope' if rope else 'bamboo', rnd=.5)
def deck(g, r, z=0.0, n=None, r0=0.0, th=.13, gap=None, joist=True):
    """Round deck of boards laid like a fan of straight runs, with joists and an edge beam."""
    rng = g.rng; w = .42; ys = np.arange(-r + w / 2, r, w)
    for y in ys:
        h = math.sqrt(max(r * r - y * y, 0)); cuts = [-h, h]
        if h > 2: cuts = [-h, rng.uniform(-.4, .4) * h, h]
        for a, b in zip(cuts[:-1], cuts[1:]):
            if b - a > .3 and (r0 == 0 or math.hypot(max(abs(a), abs(b)), y) > r0): e = rng.uniform(-.02, .14, 2); g.add(box(a - e[0] * (a == -h), b + e[1] * (b == h), y - w / 2 + .012, y + w / 2 - .012, z - .07, z + rng.uniform(-.008, .012)), 'plank', rnd=rng.random())
    if joist: [g.add(box(x - .10, x + .10, -math.sqrt(max(r * r - x * x, 0)) * .97, math.sqrt(max(r * r - x * x, 0)) * .97, z - .34, z - .07), 'timber', rnd=.3) for x in np.linspace(-r * .8, r * .8, max(3, int(r / 1.1)))]
    g.add(tube(np.r_[ring_pts(r * .93, 24, z - .22), ring_pts(r * .93, 1, z - .22)], .13, 5), 'timber', rnd=.4)
def struts(g, r, z, reach, drop, n=3, spread=.8):
    """Braces from the deck's edge back to the trunk at -x."""
    for a in np.linspace(-spread, spread, n): p = np.array([r * .85 * math.cos(a), r * .85 * math.sin(a), z - .3]); q = np.array([-reach, p[1] * .45, z - drop]); g.add(rod(p, q, .15, 6), 'timber', rnd=g.rng.random()); g.add(rod(p * .55 + q * .45, [p[0] * .1 - reach * .5, p[1] * .6, z - .3], .09, 5), 'timber', rnd=.4)
def wall_round(g, r, z0, z1, n, rng, door=None, style='weave', lit=.16):
    """Posts with panels between them: woven, boarded or daubed, some with a shuttered window. door = index of the panel with the way in (faces +x at 0)."""
    a = (np.arange(n) - .5) * TAU / n; H = z1 - z0; A, B = ring_pts(r, n, z0, -TAU / n / 2), np.roll(ring_pts(r, n, z0, -TAU / n / 2), -1, 0)
    for i in range(n):
        g.add(tube([A[i] + [0, 0, -.1], A[i] + [0, 0, H + .1]], .11, 6), 'timber', rnd=rng.random()); u = B[i] - A[i]; L = np.linalg.norm(u); M = np.c_[u / L, np.cross([0, 0, 1], u / L), [0, 0, 1]]; kind = 'door' if i == door else 'win' if (i % 2 == 1 and rng.random() < .72) else 'wall'; t = A[i]      # local x along the wall, -y outwards
        def slab(x0, x1, a0, a1, mat, y0=-.03, y1=.05, rnd=None): g.add(box(x0, x1, y0, y1, a0, a1), mat, M, t, rnd=rng.random() if rnd is None else rnd)
        sty = style if style != 'mixed' else ('weave', 'daub', 'plank')[rng.integers(3)]
        def fill(x0, x1, a0, a1):
            if x1 - x0 < .05 or a1 - a0 < .05: return
            if sty == 'plank': k = max(1, int((x1 - x0) / .26)); e = np.linspace(x0, x1, k + 1); [slab(e[j] + .006, e[j + 1] - .006, a0, a1, 'plank', -.03 - .02 * rng.random()) for j in range(k)]
            else: slab(x0, x1, a0, a1, sty)
        if kind == 'wall': fill(0, L, 0, H)
        else:
            w = min(L * (.66 if kind == 'door' else .56), 1.3); x0, x1 = L / 2 - w / 2, L / 2 + w / 2; a0, a1 = (0, min(2.1, H * .86)) if kind == 'door' else (H * .34, H * .78); fill(0, x0, 0, H); fill(x1, L, 0, H); fill(x0, x1, a1, H); fill(x0, x1, 0, a0)
            slab(x0, x1, a0, a1, 'pane' if kind == 'win' else 'dark', .10, .14, .02 if rng.random() > lit else .9 + .1 * rng.random()); [slab(*q, 'timber', -.10, .02) for q in ((x0 - .09, x0 + .03, a0, a1 + .09), (x1 - .03, x1 + .09, a0, a1 + .09), (x0 - .12, x1 + .12, a1 - .02, a1 + .12))]
            if kind == 'win':
                slab(x0 - .12, x1 + .12, a0 - .10, a0 + .02, 'timber', -.16); slab(L / 2 - .025, L / 2 + .025, a0, a1, 'timber', .04, .09); slab(x0, x1, (a0 + a1) / 2 - .025, (a0 + a1) / 2 + .025, 'timber', .04, .09)
                if rng.random() < .6:
                    c = rng.random()
                    for sg, x in ((-1, x0), (1, x1)): q = Geo(1).add(box(0, w * .48, -.03, .02, a0, a1), 'paint', rnd=c); q.add(box(.06, w * .48 - .06, -.05, -.03, a0 + .12, a0 + .2), 'paint', rnd=c); an = rng.uniform(1.9, 2.8); R_ = rotz(-an) if sg > 0 else np.diag([-1, 1, 1]) @ rotz(-an); g.put(q, M @ R_ @ rotz(math.pi) if sg > 0 else M @ np.diag([-1, 1, 1]) @ rotz(-an) @ rotz(math.pi), t + M @ [x, -.04, 0])
            else: g.add(box(x0 - .1, x1 + .1, -.6, 0, -.06, .06), 'plank', M, t); slab(x0 + .02, x0 + w * .30, 0, a1, 'cloth', .02, .05)
    for zz in (z0 + .02, z1 - .04): g.add(tube(np.r_[ring_pts(r + .05, n, zz, -TAU / n / 2), ring_pts(r + .05, 1, zz, -TAU / n / 2)], .09, 5), 'timber', rnd=.45)

def house(seed, r=3.0, floors=1, roof='thatch', style='weave', pod=True, deck_out=1.3, form=''):
    """A round house on its own deck. pod: braced off a trunk that stands at -x; else on stilts. The door and the open deck face +x."""
    rng = np.random.default_rng(seed); g = Geo(seed); n = int(round(TAU * r / 1.75)); rd = r + deck_out; deck(g, rd)
    if pod: struts(g, rd, 0, r * .95, r * 1.5, 3)
    else:
        for q in ring_pts(r * .86, 6, 0): g.add(tube([q, q + [rng.normal(0, .12), rng.normal(0, .12), -5.5]], [.16, .20], 6), 'timber', rnd=rng.random())
    z, rr = 0.0, r
    for f in range(floors):
        h = (3.1, 2.9, 2.7)[f] * rng.uniform(.95, 1.08); wall_round(g, rr, z, z + h, n, rng, door=0 if f == 0 else None, style=style if f == 0 else ('plank', 'weave', 'daub')[rng.integers(3)]); z += h
        if f < floors - 1:
            nr = rr * .80; (thatch(g, rr, z, (rr - nr) * .9, .40, 1, 30, top=nr * .97, curve=0) if roof == 'thatch' else thatch(g, rr, z, (rr - nr) * .8, .38, 1, 26, mat='bark_r', top=nr * .97, curve=0)); z += .45; rr = nr
            if rng.random() < .75: wd_ = rr + .75; deck(g, wd_, z + .08, joist=False); railing(g, ring_pts(wd_ * .97, 18, z + .08), .8, 1.1, closed=True); z += .08
    rise = rr * rng.uniform(1.0, 1.35) * dict(steep=1.55, low=.72).get(form, 1.0)
    if form == 'cupola':      # a smoke loft on top of the main roof, with its own small roof
        zc = thatch(g, rr, z, rise * .62, rng.uniform(.45, .70), 4, 42, top=rr * .46) - .25; rc = rr * .40; wall_round(g, rc, zc, zc + 1.15, 8, rng, style='plank', lit=.5); zt = thatch(g, rc, zc + 1.15, rr * .95, .75, 3, 28); finial(g, zt - .25, .9, 1)
        z = zc + 1.15; roof = None
    if roof: zt = thatch(g, rr, z, rise, rng.uniform(.45, .70), 5 if rise > 4 else 4, 42) if roof == 'thatch' else shingles(g, rr, z, rise, .55, 9 if rise > 4 else 8); finial(g, zt - .25, 1.0, seed % 2) if roof else None; g.height = zt + 1.2
    a = np.linspace(.42, TAU - .42, 22) if not pod else np.linspace(-2.2, 2.2, 17); P = np.c_[rd * .96 * np.cos(a), rd * .96 * np.sin(a), 0 * a]; railing(g, P)
    for _ in range(3): b = rng.uniform(.5, 1.8) * rng.choice([-1, 1]); q = np.array([(r + .65) * math.cos(b), (r + .65) * math.sin(b), 0]); pot(g, q, rng)
    if rng.random() < .6: b = rng.uniform(-1.2, 1.2); lantern(g, np.array([(rr + .7) * math.cos(b), (rr + .7) * math.sin(b), z - .35]), .22)
    g.r = r; return g
def pot(g, p, rng, s=1.0):
    k = s * rng.uniform(.8, 1.3); g.add(lathe(np.array([(.14, 0), (.25, .2), (.26, .34), (.20, .44), (.23, .48), (.17, .46)]) * k, 8), 'clay', t=p); m = str(rng.choice(['leafs', 'leafs', 'bloom', 'grass'])); n = 22; d = unit(rng.normal(size=(n, 3)) + [0, 0, .9]); c = p + np.array([0, 0, .5 * k]); e = c + d * .48 * k * rng.uniform(.6, 1.2, n)[:, None]; s_ = unit(np.cross(d, rng.normal(size=(n, 3)))) * .10 * k; g.add((np.stack([c + 0 * e, (c + e) / 2 + s_, e, (c + e) / 2 - s_], 1).reshape(-1, 3), [np.arange(4 * n).reshape(n, 4)]), m, rnd='each')
def lantern(g, p, r=.24):
    """Paper lantern hanging from p."""
    g.add(rod(p, p - [0, 0, .35], .015, 3), 'rope'); t = np.linspace(-1.25, 1.25, 7); g.add(lathe(np.c_[r * np.cos(t), r * 1.15 * np.sin(t)], 9), 'lantern', t=p - [0, 0, .35 + r], rnd=g.rng.random()); g.add(cyl(r * .42, r * 1.02, r * 1.2, 7), 'timber', t=p - [0, 0, .35 + r]); g.add(cyl(r * .42, -r * 1.2, -r * 1.02, 7), 'timber', t=p - [0, 0, .35 + r])
def nest(seed, r=2.0):
    """A woven hanging nest-house, like a weaver bird's, on a bracket. The limb is at z=0 above it."""
    rng = np.random.default_rng(seed); g = Geo(seed); t = np.linspace(0, 1, 15); z = -1.2 - 4.6 * r / 2 * t; rr = r * np.sin(np.clip(t * .93 + .03, 0, 1) ** .75 * math.pi) ** .62 * (1 + .03 * rng.normal(size=15)); n = 24; a = np.arange(n) * TAU / n; P = np.stack([np.c_[q * np.cos(a), q * np.sin(a), np.full(n, w) + .04 * rng.normal(size=n)] for q, w in zip(rr, z)]); g.add(grid(P[::-1], wrap_v=True), 'weave', rnd=.3 + .4 * rng.random())
    g.add(tube([[0, 0, .3], [0, 0, -1.4]], [.14, .10], 5), 'rope'); c = np.array([r * .86, 0, z[8]]); g.add(lathe([(.62, 0), (.80, .10), (.66, .22), (.60, .1)], 14), 'bamboo', roty(math.pi / 2), c); g.add(cyl(.60, .0, .05, 14), 'pane', roty(math.pi / 2), c + [.06, 0, 0], rnd=.02 if rng.random() > .3 else .95); thatch(g, r * .72, z[3], 1.0, .55, 2, 22); deck(g, .95, 0, joist=False) if False else None
    for zz in z[4:12:3]: i = list(z).index(zz); g.add(tube(np.r_[ring_pts(rr[i] + .03, 18, zz), ring_pts(rr[i] + .03, 1, zz)], .06, 4), 'bamboo', rnd=.4)
    return g
def hall(seed, L=15.0, w=7.0):
    """A long hall with a saddle-backed thatch roof whose ridge sweeps up at both ends. Runs along y, front to +x."""
    rng = np.random.default_rng(seed); g = Geo(seed); h = 3.4
    for y in np.arange(-L / 2 - 1, L / 2 + 1.01, .42): g.add(box(-w / 2 - .9, w / 2 + 1.5, y - .20, y + .20, -.12, rng.uniform(-.01, .01)), 'plank', rnd=rng.random())
    for x in (-w / 2, 0, w / 2 + .8):
        for y in np.linspace(-L / 2, L / 2, 6): g.add(tube([[x, y, -6], [x, y, h if x else h + 3.0]], .19, 7), 'timber', rnd=rng.random())
        g.add(box(x - .14, x + .14, -L / 2 - .8, L / 2 + .8, -.42, -.12), 'timber', rnd=.3)
    ys = np.linspace(-L / 2, L / 2, 6);
    for i in range(5):
        for sx in (-1, 1):
            if sx > 0 and i in (1, 2, 3): g.add(box(w / 2 - .05, w / 2 + .05, ys[i] + .15, ys[i + 1] - .15, 0, .95), 'weave'); g.add(box(w / 2 - .5, w / 2 - .3, ys[i] + .15, ys[i + 1] - .15, 0, h), 'dark') if i != 2 else None; continue
            k = 9; e = np.linspace(ys[i] + .15, ys[i + 1] - .15, k + 1); [g.add(box(sx * w / 2 - .05, sx * w / 2 + .05, e[j] + .01, e[j + 1] - .01, 0, h + rng.uniform(-.05, .05)), 'plank', rnd=rng.random()) for j in range(k)]
    for sy in (-1, 1): k = 14; e = np.linspace(-w / 2, w / 2, k + 1); [g.add(box(e[j] + .01, e[j + 1] - .01, sy * L / 2 - .05, sy * L / 2 + .05, 0, h + min((1 - abs((e[j] + e[j + 1]) / w)) * 4.2, 2.3)), 'plank', rnd=rng.random()) for j in range(k)]
    v = np.linspace(-1, 1, 25); ridge_ = h + 5.4 + .5 * np.abs(v) ** 2.2; over = 1.6; X0, Y0 = w / 2 + over, L / 2 + 2.5; yr = v * Y0 * .60
    for sx, sy in ((-1, 0), (1, 0), (0, -1), (0, 1)):      # two long slopes and two hipped ends, in six courses
        for k in range(6):
            t0, t1 = k / 6, min((k + 1.4) / 6, 1); rows = []
            for j, f in enumerate((-.02, 0, .5, 1)):
                t = t0 + (t1 - t0) * max(f, 0); jag = rng.uniform(-.10, .14, 25) if j < 2 else 0 * v; a, b = X0 * (1 - t) ** 1.12, Y0 * (1 - .40 * t); z = h - 1.0 + ((ridge_ if sx else ridge_[0]) - h + 1.0) * t + (.0, .2, .16, .06)[j] - (.28 if j == 0 else 0) - np.abs(jag) * .5; rows.append(np.c_[sx * (a + jag), v * b, z] if sx else np.c_[v * a, sy * (b + jag), z])
            P = np.array(rows); g.add(grid(P if sx < 0 or sy > 0 else P[::-1]), 'thatch_h', rnd=np.clip(np.tile(rng.normal(0, .09, 24) + .50 - .36 * k / 5 + rng.uniform(-.05, .05), 3), .02, .95))
    tt = np.linspace(0, 1, 8); [g.add(tube(np.c_[sx * X0 * (1 - tt) ** 1.12, sy * Y0 * (1 - .40 * tt), h - 1.0 + (ridge_[0] - h + 1.0) * tt + .28], .20, 6, caps=True), 'thatch_h', rnd=.10) for sx in (-1, 1) for sy in (-1, 1)]
    for sx in (-1, 1):
        for t in (.16, .38, .60, .82): g.add(tube(np.c_[0 * v + sx * X0 * (1 - t) ** 1.12, v * Y0 * (1 - .40 * t), h - 1.0 + (ridge_ - h + 1.0) * t + .30], .085, 5), 'bamboo', rnd=.2 + t * .5)
    for j in range(2, 23, 3): g.add(tube([[-1.05, yr[j], ridge_[j] - 1.15], [.36, yr[j], ridge_[j] + .62]], .075, 4), 'timber', rnd=.6); g.add(tube([[1.05, yr[j] + .12, ridge_[j] - 1.15], [-.36, yr[j] + .12, ridge_[j] + .62]], .075, 4), 'timber', rnd=.4)
    g.add(tube(np.c_[0 * v, yr, ridge_ + .1], .30, 6, caps=True), 'thatch_h', rnd=.08); [g.add(tube([[c * .9, yr[i], ridge_[i] - 1.2], [-c * .55, yr[i] + np.sign(yr[i]) * .2, ridge_[i] + 1.2]], [.11, .06], 5), 'timber') for i in (0, -1) for c in (-1, 1)]; g.height = h + 8.5; railing(g, [[w / 2 + 1.4, -L / 2, 0], [w / 2 + 1.4, -2, 0]]); railing(g, [[w / 2 + 1.4, 2, 0], [w / 2 + 1.4, L / 2, 0]])
    rz = lambda y: h + 5.4 + .5 * abs(y / yr[-1]) ** 2.2
    for sx in (-1, 1):      # dormers: small gables that stand out of the slope
        for y0 in ((-4.7, 0, 4.7) if sx > 0 else (-2.5, 2.5)):
            H_, t_ = rz(y0), lambda z: (z - h + 1.0) / (rz(y0) - h + 1.0); xs = lambda z: X0 * max(1 - t_(z), .02) ** 1.12; zr, ze, hw, xf = h + 3.5, h + .9, 1.55, X0 * .99
            for sy in (-1, 1):
                for c0, c1, up in ((0, .58, .10), (.46, 1.10, 0)):
                    rows = []
                    for q_ in (c1, c0): z = zr + (ze - zr) * q_; rows.append(np.c_[np.linspace(sx * (xs(z) - .5), sx * (xf + .45 * (1 - q_)), 7), np.full(7, y0 + sy * hw * q_), z + .16 + up + rng.uniform(-.03, .03, 7)])
                    P = np.array(rows); g.add(grid(P if sx * sy > 0 else P[::-1]), 'thatch_h', rnd=rng.uniform(.45, .9))
            for j in range(7): e0, e1 = y0 - hw * .86 + j * hw * 1.72 / 7, y0 - hw * .86 + (j + 1) * hw * 1.72 / 7; g.add(box(min(sx * (xf - .5), sx * (xf - .4)), max(sx * (xf - .5), sx * (xf - .4)), e0 + .01, e1 - .01, ze - .9, zr - (zr - ze) * abs((e0 + e1) / 2 - y0) / hw - .05), 'plank', rnd=rng.random())
            g.add(box(min(sx * (xf - .42), sx * (xf - .34)), max(sx * (xf - .42), sx * (xf - .34)), y0 - .42, y0 + .42, ze - .1, ze + 1.15), 'pane', rnd=.95 if rng.random() < .7 else .02); g.add(tube([[sx * (xs(zr) - .4), y0, zr + .34], [sx * (xf + .6), y0, zr + .40]], .13, 5, caps=True), 'timber', rnd=.2)
    for y0 in (0.0,): z0 = rz(y0) - .55; g.add(box(-.55, .55, y0 - 1.5, y0 + 1.5, z0, z0 + 1.35), 'dark'); [g.add(box(sx * .62 - .05, sx * .62 + .05, y0 - 1.55, y0 + 1.55, z0 + .15 + .4 * j, z0 + .40 + .4 * j), 'plank', rnd=rng.random()) for sx in (-1, 1) for j in range(3)]; [g.add(grid(np.array([np.c_[np.full(4, sx * 1.25), np.linspace(y0 - 2.0, y0 + 2.0, 4), np.full(4, z0 + 1.15)], np.c_[np.zeros(4), np.linspace(y0 - 1.6, y0 + 1.6, 4), np.full(4, z0 + 2.15)]])[::-sx]), 'thatch_h', rnd=.12) for sx in (-1, 1)]
    [lantern(g, np.array([w / 2 + 1.0, y, h - .4]), .28) for y in (-L * .3, 0, L * .3)]; return g
def pavilion(seed, r=2.6):
    """Open round shelter: posts, a roof, benches."""
    rng = np.random.default_rng(seed); g = Geo(seed); deck(g, r + .9); [g.add(tube([q, q + [0, 0, 2.7]], .10, 6), 'timber', rnd=rng.random()) for q in ring_pts(r, 8)]; zt = thatch(g, r, 2.6, r * 1.15, .9, 4, 36) if seed % 2 == 0 else shingles(g, r, 2.6, r * 1.1, .8, 7); finial(g, zt - .2); railing(g, np.r_[ring_pts(r + .8, 24)[2:23]], .9); [g.add(tube([q, q + [0, 0, -5.5]], .16, 6), 'timber') for q in ring_pts(r * .8, 5)]; lantern(g, np.array([0, 0, 2.9]), .34)
    a = np.linspace(.8, 5.4, 12); g.add(grid(np.stack([np.c_[(r - .25) * np.cos(a), (r - .25) * np.sin(a), 0 * a + .45], np.c_[(r - .75) * np.cos(a), (r - .75) * np.sin(a), 0 * a + .45]])[::-1]), 'plank'); [g.put(sitter(seed * 3 + i), rotz(b + math.pi / 2), [(r - .5) * math.cos(b) * .96, (r - .5) * math.sin(b) * .96, .05], remap=KEY) for i, b in enumerate((1.4, 2.3, 4.4))]; g.height = zt + 1.2; return g
def loom(seed):
    """A tall frame with a length of cloth coming off it, and the weaver."""
    rng = np.random.default_rng(seed); g = Geo(seed); w = 2.0; H = 4.4; c = rng.random(); c2 = (c + .37) % 1
    for x in (-w / 2 - .12, w / 2 + .12): g.add(tube([[x, 0, 0], [x, -.1, H]], .08, 5), 'timber'); g.add(rod([x, 0, 1.4], [x, 1.6, 0], .06, 4), 'timber')
    for z in (H - .1, 2.2, .9): g.add(rod([-w / 2 - .35, 0, z], [w / 2 + .35, 0, z], .07, 6), 'bamboo')
    U, Vv = np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(0, 1, 17)); z = .9 + (H - 1.0) * Vv; g.add(grid(np.stack([U, -.10 + .05 * np.sin(Vv * 3 + U), z], -1)), 'cloth', rnd=np.repeat(np.where(np.isin(np.arange(16) % 8, (2, 5)), c2, c), 8))
    P = np.stack([U, .1 + 1.9 * Vv, .9 - .85 * np.sin(Vv * math.pi * .62) ** .8], -1); g.add(grid(P), 'cloth', rnd=np.repeat(np.where(np.isin(np.arange(16) % 8, (3,)), c2, c), 8)); g.put(sitter(seed), rotz(math.pi), [0, -.9, 0], remap=KEY); g.put(figure(seed + 3, 'stand'), rotz(1.2), [1.5, 1.2, 0], remap=KEY); return g
def dyeline(seed, L=7.0):
    """Long lengths of dyed cloth drying from a bamboo beam."""
    rng = np.random.default_rng(seed); g = Geo(seed); H = 4.6
    for x in (-L / 2, L / 2): g.add(tube([[x, 0, -.5], [x, 0, H + .3]], .09, 5), 'bamboo'); g.add(rod([x, 0, 1.8], [x, 1.2, 0], .06, 4), 'bamboo')
    g.add(rod([-L / 2 - .4, 0, H], [L / 2 + .4, 0, H], .07, 6), 'bamboo'); x = -L / 2 + .25; base = rng.random()
    while x < L / 2 - 1:
        w = rng.uniform(.9, 1.5); h = rng.uniform(2.6, 4.0); U, Vv = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 10)); ph = rng.uniform(0, 6); c = (base + rng.choice([0, .18, .36])) % 1
        for sg in (-1, 1): k = h if sg < 0 else h * rng.uniform(.4, .9); g.add(grid(np.stack([x + U * w, sg * (.07 + .18 * Vv * np.abs(np.sin(U * 5 + ph))) + .22 * Vv * np.sin(ph), H + .06 - Vv * k], -1)), 'cloth', rnd=c)
        x += w + rng.uniform(.08, .3)
    return g
def lift(seed, drop=34.0):
    """Pulley beam with a wheel, two ropes and a wicker car. Beam root at the origin, reaching out along +x."""
    g = Geo(seed); x = 4.6
    for y in (-.5, .5): g.add(rod([-1.5, y, 0], [x + .4, y, .5], .14, 5), 'timber'); g.add(rod([-1, y, -2.6], [x * .7, y, .25], .10, 5), 'timber')
    g.add(lathe([(.72, -.10), (.86, -.10), (.86, .10), (.72, .10), (.72, -.10)], 20), 'timber', rotx(math.pi / 2), [x, 0, .55]); [g.add(rod([x, 0, .55], [x + .74 * math.cos(a), 0, .55 + .74 * math.sin(a)], .05, 4), 'timber') for a in np.arange(6) * TAU / 6]
    z = -drop * .55; g.add(rod([x + .8, 0, .5], [x + .8, 0, z + 2.6], .035, 4), 'rope'); g.add(rod([x - .8, 0, .5], [x - .8, 0, -drop], .035, 4), 'rope'); c = np.array([x + .8, 0, z]); g.add(cyl(1.05, 0, .1, 12), 'plank', t=c); g.add(lathe([(1.0, .05), (1.12, .5), (1.16, 1.0), (1.10, 1.0), (1.0, .1)], 14), 'weave', t=c); [g.add(rod(c + q, c + [0, 0, 2.6], .03, 3), 'rope') for q in ring_pts(1.1, 4, 1.0)]; thatch_ = Geo(2); thatch(thatch_, .9, 2.0, .9, .35, 2, 18); g.put(thatch_, None, c)
    g.put(figure(seed + 4, 'stand'), rotz(1.0), c + [.3, .2, .1], remap=KEY); g.put(figure(seed + 9, 'stand'), rotz(-2.0), c + [-.35, -.2, .1], remap=KEY); q = np.array([x - .8, 0, -drop]); g.add(ball(.55, 8, 6, (1, 1, 1.2)), 'sack', t=q); return g
def swing(seed, L=9.0):
    """A child on a rope swing, hung from z=0, swinging along x. Animated by world6."""
    g = Geo(seed); [g.add(rod([0, y, 0], [0, y, -L], .03, 4), 'rope') for y in (-.45, .45)]; g.add(box(-.22, .22, -.62, .62, -L - .06, -L + .02), 'plank'); g.put(sitter(seed), rotz(math.pi / 2) * .82, [0, 0, -L - .36], remap=KEY); return g
def stair_step(w=1.7):
    """One tread of a spiral stair; the trunk is at -x."""
    g = Geo(4); g.add(box(-.5, w, -.24, .24, -.07, .03), 'plank'); g.add(rod([w * .75, 0, -.1], [-.4, 0, -1.2], .07, 4), 'timber'); g.add(tube([[w - .08, 0, -.1], [w - .08, 0, 1.0]], .045, 4), 'timber'); return g
def board(w=3.2): g = Geo(5); [g.add(box(x0, x1, -.24, .24, -.06, .02), 'plank', rnd=r) for x0, x1, r in ((-w / 2, w * .04, .3), (w * .05, w / 2, .7))]; return g
def bridge_plank(): g = Geo(6); g.add(box(-.95, .95, -.20, .20, -.05, .02), 'plank'); [g.add(rod([s * .9, 0, 0], [s * 1.0, 0, 1.05], .022, 3), 'rope') for s in (-1, 1)]; return g
def lamp_post(): g = Geo(7); g.add(tube([[0, 0, -.3], [0, 0, 3.0], [.25, 0, 3.4], [.7, 0, 3.35]], [.08, .06, .05, .04], 5), 'timber'); lantern(g, np.array([.68, 0, 3.3]), .26); return g
def channel(): g = Geo(8); a = np.linspace(math.pi, TAU, 9); P = np.stack([np.c_[np.full(9, x), .42 * np.cos(a), .42 * np.sin(a)] for x in (0, 4.1)]); g.add(grid(P[::-1]), 'bamboo', rnd=.6); g.add(grid(P * [1, 1.12, 1.12]), 'bamboo', rnd=.4); g.add(box(0, 4.1, -.36, .36, -.2, -.14), 'stream'); g.add(tube([[2, -.5, -.5], [2, 0, -.5], [2, .5, -.5]], .08, 4), 'timber'); [g.add(rod([2, s * .4, .1], [2, s * .9, -4.5], .08, 5), 'timber') for s in (-1, 1)]; return g

def terrace(seed, R_=27.0, n=9, dz=1.25):
    """A great bracket fungus cut into stepped paddies: the shelf grows out along +x from its limb at -x; people live on the top step. z=0 is the lowest field."""
    rng = np.random.default_rng(seed); g = Geo(seed); m = 150; a = np.arange(m) * TAU / m; H = []
    def line(k):
        f = k / n; rr = R_ * (1 - .86 * f) * (1 + (.16 - .05 * f) * (fbm(np.cos(a) * 1.4 + 9 + .22 * k, np.sin(a) * 1.4 + 9, seed, 3) - .5) * 2); return np.c_[rr * np.cos(a) * .78 - R_ * .44 * f, rr * np.sin(a) * (1 - .04 * k * (seed % 2))]
    L = [line(k) for k in range(n + 1)]; wrap = lambda A: grid(np.array(A), wrap_v=True); lift_ = lambda p, z: np.c_[p, np.full(m, z)]; inn = lambda p, d: p - d * unit(p - p.mean(0))
    for k in range(n):
        z = k * dz; p, q = L[k], L[k + 1]; w = .42; top = z + .30; low = lift_(p, z - dz - .1 if k else z - .9); low[:, :2] += .10 * unit(p - p.mean(0)) * 1.5
        g.add(wrap([low, lift_(p, z - .25), lift_(inn(p, .06), top)]), 'soil', rnd=np.tile((.3 + .4 * vnoise(a * 9, np.full(m, k * 3.1), seed)), 2)); g.add(wrap([lift_(inn(p, .06), top), lift_(inn(p, w), top)]), 'bund', rnd=.5); g.add(wrap([lift_(inn(p, w), top), lift_(inn(p, w + .12), z)]), 'soil', rnd=.2)
        cuts = np.sort(rng.choice(m, rng.integers(4, 7), replace=False)); sec = np.searchsorted(cuts, np.arange(m)) % len(cuts); crop = rng.choice(['water', 'rice', 'rice2', 'rice3', 'water', 'field'], len(cuts), p=[.26, .20, .20, .16, .10, .08]); inner, outer = q, inn(p, w); P = np.stack([lift_(outer + (inner - outer) * t, z + .02) for t in (0, .5, 1.02)]); V, F = grid(P, wrap_v=True); F = F[0]; s = np.tile(sec, 2)
        for c in sorted(set(crop)): f = np.isin(s, np.nonzero(crop == c)[0]); g.add((V, [F[f]]), str(c), rnd=(s[f] * .37 + k * .21) % 1)
        for c in cuts: A, B = lift_(outer, z)[c], lift_(inner, z)[c]; ln = np.linalg.norm(B - A); u = (B - A) / ln; M = np.c_[u, np.cross([0, 0, 1], u), [0, 0, 1]]; g.add(box(0, ln, -.18, .18, 0, .24), 'bund', M, A)
        H.append((outer, inner, z, sec, crop))
    p = L[n]; g.add(wrap([lift_(p, (n - 1) * dz - .1), lift_(p, n * dz), lift_(p * 0 + p.mean(0), n * dz + .05)]), 'lawn', rnd=.5)
    t = np.linspace(0, 1, 9); prof = [(1 - .07 * q - .66 * q ** 2.2, -.9 - .30 * R_ * q ** 1.15) for q in t]; b = L[0]; g.add(wrap([np.c_[b * f + np.array([-R_ * .52 * (1 - f), 0]), np.full(m, z)] for f, z in prof][::-1]), 'fungus', rnd=np.repeat(t[:-1][::-1], m)); g.add(wrap([lift_(b * 1.012, -.95), lift_(b * 1.03, -.6), lift_(b * 1.0, -.2)]), 'fungus', rnd=.0)
    g.steps = H; g.top = (p, n * dz); g.R_ = R_; return g
def rice(seed):
    """A patch of rice plants in rows, 2.4 m square."""
    rng = np.random.default_rng(seed); g = Geo(seed); q = np.arange(-1.0, 1.1, .5)
    for x in q:
        for y in q: n = 6; a = rng.uniform(0, TAU, n); p = np.array([x, y, 0]) + rng.normal(0, .05, 3) * [1, 1, 0]; d = np.c_[np.cos(a) * .45, np.sin(a) * .45, np.ones(n)]; l = rng.uniform(.45, .8, n)[:, None]; s = np.c_[-np.sin(a), np.cos(a), 0 * a] * .035; V = np.stack([p - s, p + s, p + d * l * .6 + s, p + d * l * .6 - s, p + d * l + np.c_[np.cos(a), np.sin(a), -.8 + 0 * a] * .12], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; g.add((V, [i + np.array([[0, 1, 2, 3]]), i + np.array([[3, 2, 4]])]), 'rices', rnd='each')
    return g
def fall(seed, L=46.0, w=3.6):
    """A thread of falling water: slips over an edge at the origin and drops. Front to +x."""
    rng = np.random.default_rng(seed); g = Geo(seed); k = 26; t = np.linspace(0, 1, k); x = np.where(t < .06, -1.6 + t / .06 * 1.6, 2.4 * np.sqrt(np.clip(t - .06, 0, 1) / .94)); z = np.where(t < .06, .05, -L * np.clip((t - .06) / .94, 0, 1) ** 1.25)
    for q, (o, f) in enumerate(((0, 1), (.4, .7))): u = np.linspace(-1, 1, 11); W_ = w / 2 * f * (1 - .25 * np.sin(t * 2.2)) ; P = np.stack([np.c_[np.full(11, x[i] + o) + .25 * np.cos(u * 4 + q), u * W_[i] * (1 + .06 * math.sin(i * .9)) + .3 * q, np.full(11, z[i])] for i in range(k)]); g.add(grid(P[::-1]), 'fall', rnd=np.repeat(t[:-1][::-1], 10))
    return g
def card(n=4): return Geo(0).add(grid(np.stack(np.meshgrid(np.linspace(-1, 1, 3), [0.0], np.linspace(0, 1, n), indexing='ij'), -1)[:, 0].transpose(1, 0, 2)), 'smoke', rnd=.5)

def mount(seed, flap=0.0, rider=True):
    """A long-tailed bird with a wing span of 12 m, rider and saddle. Flies along +x. Wing points are marked so world6 can beat them."""
    rng = np.random.default_rng(seed); g = Geo(seed); t = np.linspace(0, 1, 15); x = 2.9 - 5.4 * t; r = np.interp(t, [0, .05, .16, .30, .5, .75, 1], [.03, .28, .40, .62, .86, .55, .10]); z = np.interp(t, [0, .14, .30, .6, 1], [.80, .72, .28, 0, .10]); n = 12; a = np.arange(n) * TAU / n; hue = rng.random()
    g.add(grid(np.stack([np.c_[np.full(n, x[i]), r[i] * np.cos(a), z[i] + r[i] * .92 * np.sin(a)] for i in range(15)])[::-1], wrap_v=True), 'plume', rnd=np.repeat(np.where(t[:-1] < .22, .95, .15)[::-1], n)); g.add(tube([[2.75, 0, .84], [3.5, 0, .70], [3.95, 0, .42]], [.24, .15, .02], 6), 'beak'); g.add(tube([[2.6, 0, 1.12], [3.0, 0, 1.28], [3.3, 0, 1.1]], [.12, .13, .03], 5), 'beak', rnd=.8); [g.add(ball(.07, 5, 4), 'dark', t=[2.55, s * .28, .92]) for s in (-1, 1)]
    for s in (-1, 1):
        sp = np.linspace(0, 1, 9); ch = np.interp(sp, [0, .35, .7, 1], [1.9, 2.0, 1.5, .5]); le = np.interp(sp, [0, .4, 1], [1.0, 1.35, .1]); y = .55 + 5.6 * sp; lift_ = .30 * np.sin(sp * 2.4)
        g.add(grid(np.stack([np.c_[le, s * y, .42 + lift_], np.c_[le - ch * .45, s * y, .52 + lift_], np.c_[le - ch * .8, s * y, .40 + lift_]])[::s]), 'plume', rnd=np.tile([.15, .3], (8, 1)).T.ravel()[::1] if True else 0)
        for i in range(17): u = i / 16; y0 = .7 + 5.5 * u; l0 = np.interp(u, sp, le) - np.interp(u, sp, ch) * .55; L_ = 1.5 + .75 * u; ang = .10 + .95 * u ** 2.2; d = np.array([-math.cos(ang), s * math.sin(ang), 0]); q = np.array([-d[1], d[0], 0]) * .20; p = np.array([l0, s * y0, .45 + .30 * math.sin(u * 2.4)]); V = np.array([p - q, p + q, p + d * L_ * .85 + q * .9, p + d * L_, p + d * L_ * .85 - q * .9]); g.add((V, [np.array([[0, 1, 2, 4]]), np.array([[4, 2, 3]])]), 'plume', rnd=.55 if i % 2 else .68)
    for i in range(9): an = (i - 4) * .085; L_ = 3.6 - .18 * abs(i - 4); d = np.array([-math.cos(an), math.sin(an), -.06]); q = np.array([0, .17, 0]); p = np.array([-2.2, .05 * (i - 4), .12 - .02 * abs(i - 4)]); V = np.array([p - q, p + q, p + d * L_ + q * 1.3, p + d * (L_ + .3), p + d * L_ - q * 1.3]); g.add((V, [np.array([[0, 1, 2, 4]]), np.array([[4, 2, 3]])]), 'plume', rnd=.95 if i in (2, 6) else .6)
    if rider: g.add(lathe([(.5, 0), (.62, .05), (.55, .22), (.2, .25)], 10), 'cloth', np.diag([1.1, 1, 1]), [.1, 0, .72], rnd=hue); g.put(sitter(seed + 2), rotz(math.pi / 2), [.15, 0, .50], remap=KEY); [g.add(tube([[.4, s * .3, 1.5], [1.6, s * .35, 1.0], [2.6, s * .22, .80]], .03, 3), 'rope') for s in (-1, 1)]; g.add(ball(.42, 8, 6, (1, .7, .8)), 'weave', t=[-.8, 0, 1.0])
    return g
def butterfly(seed):
    """Wings spread, 1 m across; flies along +x."""
    g = Geo(seed); r = (.05, .3, .55, .8)[seed % 4]; g.add(tube([[.26, 0, 0], [.05, 0, .02], [-.28, 0, 0]], [.02, .045, .015], 5), 'dark')
    for s in (-1, 1):
        for pts, k in (([[.12, .02], [.30, .30], [.34, .55], [.20, .56], [.04, .34], [0, .03]], 0), ([[.02, .02], [.02, .34], [-.14, .46], [-.32, .34], [-.26, .12], [-.08, .02]], .06)): p = np.array(pts); V = np.c_[p[:, 0], s * p[:, 1], .02 + .0 * p[:, 1]]; V = np.r_[V, [V.mean(0)]]; i = np.arange(6); F = np.c_[i, (i + 1) % 6, np.full(6, 6)]; g.add((V, [F if s > 0 else F[:, ::-1]]), 'wing', rnd=r + k)
    return g

def library(W, M):
    """Every part as a mesh in the library, with how many there are of each kind."""
    P = [figure(i, q) for i, q in enumerate(['walk', 'stand', 'walk', 'carry', 'stand', 'walk', 'stand', 'carry', 'walk', 'walk', 'stand', 'carry'])]; G = {}
    H_ = [(3.0, 1, 'thatch', 'weave'), (3.4, 2, 'thatch', 'mixed'), (2.6, 1, 'shingle', 'plank'), (3.2, 2, 'shingle', 'daub'), (3.6, 3, 'thatch', 'mixed'), (2.5, 2, 'thatch', 'daub'), (3.1, 1, 'thatch', 'plank'), (3.8, 2, 'thatch', 'weave'), (2.9, 3, 'shingle', 'mixed'), (3.3, 1, 'thatch', 'daub')]; FM = ['', 'cupola', 'steep', '', 'cupola', 'steep', 'low', 'cupola', 'steep', 'low']
    G['pod'] = [house(i, r, f, ro, st, True, form=FM[i]) for i, (r, f, ro, st) in enumerate(H_)]; G['hut'] = [house(40 + i, r, f, ro, st, False, 1.5, FM[i]) for i, (r, f, ro, st) in enumerate(H_)]; G['hall'] = [hall(1), hall(2, 12, 6)]; G['nest'] = [nest(i) for i in range(4)]; G['pavilion'] = [pavilion(i) for i in range(4)]
    rec = lambda g: Geo(0).put(g, remap=KEY)
    for p in P: p.pack(); p.keep = True
    G['person'] = [rec(p) for p in P]; G['sitter'] = [rec(sitter(i)) for i in range(5)]; G['stall'] = [rec(w1_stall(i, P)) for i in range(7)]; G['goods'] = [rec(barrels(i)) for i in range(5)]; G['loom'] = [loom(i) for i in range(4)]; G['dye'] = [dyeline(i) for i in range(5)]; G['lift'] = [lift(i) for i in range(2)]; G['step'] = [stair_step()]; G['board'] = [board()]; G['bplank'] = [bridge_plank()]; G['lamp'] = [lamp_post()]; G['channel'] = [channel()]; G['mill'] = [rec(wheel(3.0, 1.2, 14))]
    T_ = [terrace(i) for i in range(4)]; N_ = [(t.steps, t.top) for t in T_]; G['terrace'] = T_; G['rice'] = [rice(i) for i in range(3)]; G['fall'] = [fall(i, L, w) for i, (L, w) in enumerate(((46, 3.6), (30, 2.4), (64, 4.4), (22, 1.6)))]; G['plume'] = [card()]; G['mist'] = [Geo(0).put(card(), remap={'smoke': 'mist'})]
    G['leafs'] = leaf_library(); G['clump'] = [clump(i) for i in range(8)]; G['fern'] = [fern(i, 8 + i % 3, 2.2 + .3 * i) for i in range(4)]; G['rosette'] = [rosette(i, 12 + 2 * i) for i in range(3)]; G['orchid'] = [orchid(i) for i in range(4)]; G['tuft'] = [tuft(i) for i in range(4)] + [tuft(9, 40, .35, .8, 'moss')]; G['vine'] = [vine(i, 9 + 3 * i) for i in range(4)] + [rootlet(5), rootlet(6, 24)]; G['conk'] = [conk(i) for i in range(4)]
    G['bird'] = [mount(i) for i in range(4)]; G['fly'] = [butterfly(i) for i in range(8)]; G['swing'] = [swing(i) for i in range(3)]
    obs = {k: [to_mesh(W, f'{k}{i}', g, M, smooth=30 if k in ('pod', 'hut', 'hall', 'pavilion') else 40) for i, g in enumerate(v)] for k, v in G.items()}; N = {k: len(v) for k, v in G.items()}; W.polys = sum(len(o.data.polygons) for v in obs.values() for o in v); return obs, N, N_
