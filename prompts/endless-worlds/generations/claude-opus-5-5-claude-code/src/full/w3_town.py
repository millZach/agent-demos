"""World 3 helper: what people built, in metres. Fronts face -y. Glass and mother-of-pearl domes with lit rooms, towers grown like screw shells,
nautilus shells cut open into halls, carved coral palaces, arcades, stairs, lifts and nautilus boats."""
from w3_life import *
NPH = math.log(3.1) / TAU                             # a nautilus grows about three times wider every turn

def slit(w, h, kind='point', depth=.22, frame=.16, fill='lit', mat='stone'):
    """Window: moulded frame standing proud of the wall (y=0) and a pane set in it."""
    g = Part(0); L, Rr = outline(kind, w, h, 5); g.add(trim(L, Rr, [(0, .05), (0, -depth), (frame * .6, -depth * 1.05), (frame, -depth * .6), (frame, .05)]), mat, a=.8); g.add(pane(L, Rr, -.04), fill, a=.5); g.add(cbox(-w / 2 - frame, w / 2 + frame, -depth * 1.3, .05, -.14, .0, .03), mat, a=.8); return g
def around(g, part, r, n, z=0.0, a0=0.0, skip=None, scale=1.0):
    a = a0 + np.arange(n) * TAU / n
    if skip is not None: a = a[~skip(a)]
    return g.many(part, np.c_[r * np.cos(a), r * np.sin(a), np.full(len(a), z)], a + PI / 2, scale)
def torus(g, r, z, s, mat, n=48, k=6, a=.8, c=(0, 0)):
    t = np.arange(k) * TAU / k; b = np.arange(n) * TAU / n; g.add(grid(np.stack([c[0] + (r + s * np.cos(t))[:, None] * np.cos(b), c[1] + (r + s * np.cos(t))[:, None] * np.sin(b), np.repeat((z + s * np.sin(t))[:, None], n, 1)], -1), wrap_u=True, wrap_v=True), mat, a=a); return g
def finial(s, mat='brass'): return Part(0).add(lathe(np.array([(.30, 0), (.12, .35), (.16, .5), (.42, .8), (.5, 1.1), (.40, 1.42), (.12, 1.65), (.08, 2.3), (1e-3, 3.2)]) * s, 10), mat, a=.8)
def vault(g, R_, z0, sq, ribs, hoops, rib, mat='brass', n=48, m=12):
    """Glass dome on a ring, held by meridian ribs and hoops."""
    e = np.linspace(0, PI / 2 - .02, m); g.add(lathe(np.c_[np.cos(e) * R_, z0 + np.sin(e) * R_ * sq], n), 'glass', rnd=.5, a=.5); a = np.arange(ribs) * TAU / ribs; k = 14; e = np.linspace(0, PI / 2 - .05, k); P = np.stack([np.cos(e)[None] * np.cos(a)[:, None] * R_ * 1.004, np.cos(e)[None] * np.sin(a)[:, None] * R_ * 1.004, np.broadcast_to(z0 + np.sin(e) * R_ * sq * 1.004, (ribs, k))], -1); (V, F), _ = tubes(P, np.full((ribs, k), rib), 5); g.add((V, F), mat, a=.8)
    for q in hoops: torus(g, R_ * math.cos(q) * 1.004, z0 + math.sin(q) * R_ * sq * 1.004, rib * .85, mat, n, 5)
def hut(rng, w, d, h, mat='pearl'):
    """Small house for inside the domes: rounded roof, two or three windows on each side."""
    g = Part(int(rng.integers(1e6))); g.add(cbox(-w / 2, w / 2, -d / 2, d / 2, 0, h, .12), mat, a=.7); t = np.linspace(0, PI, 7); P = np.stack([np.stack([np.full(7, x), -np.cos(t) * (d / 2 + .15), h + np.sin(t) * d * .30], -1) for x in (-w / 2 - .15, w / 2 + .15)]); g.add(grid(P), 'roof', a=.6); [g.add((P[i], [np.arange(7)[None, ::(1 if i else -1)]]), mat, a=.7) for i in (0, 1)]; k = max(2, int(w / 1.6))
    for fl in range(max(1, int(h / 2.6))):
        for i in range(k): x = -w / 2 + w * (i + .5) / k; g.add(box(x - .32, x + .32, -d / 2 - .03, -d / 2, fl * 2.6 + .9, fl * 2.6 + 2.0), 'lit', rnd=rng.random()); g.add(box(x - .32, x + .32, d / 2, d / 2 + .03, fl * 2.6 + .9, fl * 2.6 + 2.0), 'lit', rnd=rng.random())
    return g
def stairs(w, H, run, n=None, mat='stone'):
    """Straight flight going down towards -y from the origin."""
    g = Part(1); n = n or max(4, int(H / .34))
    for i in range(n): g.add(cbox(-w / 2, w / 2, -(i + 1) * run / n - .05, -i * run / n, -H - .4, -i * H / n, .03), mat, a=.75 + .1 * (i % 2))
    for s in (-1, 1): V, F = prism(np.array([[.2, .9], [.2, -H - .4], [-run, -H - .4], [-run, -H + .9]]), -.28, .28); g.add((np.c_[V[:, 2] + s * (w / 2 + .28), V[:, 0], V[:, 1]], F), mat, a=.6); g.add(lathe([(.45, 0), (.45, .5), (.3, .6), (.5, 1.0), (.3, 1.4), (1e-3, 1.5)], 10), mat, t=[s * (w / 2 + .28), -run - .1, -H + .7], a=.9)
    return g
def portal(g, w, h, y, z, proud, mat, k=.2, kind='round'):
    """Deep moulded doorway with light behind it."""
    L, Rr = outline(kind, w, h, 8); g.add(trim(L, Rr, [(0, proud), (0, -proud), (k, -proud * 1.05), (k * 1.4, -proud * .8), (k * 1.4, proud)]), mat, t=[0, y, z], a=.9); g.add(pane(L, Rr, proud * .1), 'litdoor', t=[0, y, z]); s = w * .022; [g.add(rod([q * w, y - proud * .12, z], [q * w, y - proud * .12, z + h * (1 - 1.5 * q * q)], s, 5), 'brass', a=.7) for q in (-.32, -.16, 0, .16, .32)]; [g.add(rod([-w * .5, y - proud * .12, z + h * q], [w * .5, y - proud * .12, z + h * q], s, 5), 'brass', a=.7) for q in (.22, .44, .66)]
def dome(seed, R_=14.0, floors=3):
    """The big house of a town: arcaded drum of mother-of-pearl, ribbed glass above, and a terraced quarter with a tower under it."""
    rng = np.random.default_rng(seed); g = Part(seed); hd = R_ * .30; n = 20
    for q, (o, z) in enumerate(((1.26, .35), (1.19, .7), (1.12, 1.05))): g.add(lathe([(R_ * o, -7.0 if q == 0 else z - .4), (R_ * o, z - .06), (R_ * o - .08, z), (R_ * .9, z)], 56), 'stone', a=.75)
    g.add(lathe([(R_ * 1.02, 1.0), (R_ * 1.02, 1.5), (R_, 1.6), (R_ * .995, hd - .5), (R_ * 1.03, hd - .3), (R_ * 1.05, hd), (R_ * .95, hd + .05)], 80), 'pearl', a=.7); w = TAU * R_ / n; front = lambda a: np.abs((a + PI / 2 + PI) % TAU - PI) < .28
    around(g, slit(w * .46, hd * .62, 'round', .3, .22), R_, n, 1.7, TAU / n / 2, front); around(g, Part(0).add(cbox(-.24, .24, -.34, .1, 0, hd - 1.2, .06), 'stone', a=.8).add(ball(.34, 8, 5), 'pearl', t=[0, -.1, hd - .9], a=.9), R_, n, 1.3, 0, front); vault(g, R_ * .97, hd, .90, 20, (.30, .62, .95, 1.22), .13)
    g.add(lathe([(R_ * .13, 0), (R_ * .14, .4), (R_ * .11, .6), (R_ * .11, 1.8), (R_ * .14, 2.0), (R_ * .10, 2.6), (R_ * .04, 3.1), (1e-3, 3.2)], 16), 'brass', t=[0, 0, hd + R_ * .865], a=.8); g.put(finial(.8), t=[0, 0, hd + R_ * .865 + 3.0])
    for k in range(floors):          # terraces inside
        r0 = R_ * (.90 - .26 * k); z = hd * .9 + k * R_ * .165; g.add(lathe([(r0, z - R_ * .165), (r0, z - .1), (r0 + .12, z), (1e-3, z)], 40), 'stone', a=.7); m = max(5, int(TAU * r0 / 4.6)); a = np.arange(m) * TAU / m + rng.uniform(0, 1)
        for b in a: g.put(hut(rng, rng.uniform(2.4, 3.6), 2.6, rng.uniform(2.6, 5.6)), rotz(b + PI / 2), [(r0 - 1.9) * math.cos(b), (r0 - 1.9) * math.sin(b), z])
        for b in a + PI / m: g.add(ball(rng.uniform(.5, .9), 7, 5), 'moss', t=[(r0 - .7) * math.cos(b), (r0 - .7) * math.sin(b), z + .6], a=.7)
    g.put(screw_tower(seed + 7, R_ * .62, R_ * .13, 5), t=[0, 0, hd * .9 + (floors - 1) * R_ * .165]); portal(g, 2.6, 3.6, -R_ * 1.02, 1.05, 1.4, 'pearl', .5); g.put(stairs(4.2, 3.4, 4.2), t=[0, -R_ * 1.15, 1.05]); return g
def pod(seed, R_=4.2):
    """One room under glass: a round floor, a lamp, a table, somebody at home."""
    rng = np.random.default_rng(seed); g = Part(seed); g.add(lathe([(R_ * 1.1, -5.0), (R_ * 1.12, .4), (R_ * 1.02, .7), (R_, .8), (R_ * .98, 1.6), (R_ * 1.04, 1.75), (R_ * .9, 1.8)], 28), 'pearl', a=.7); g.add(lathe([(R_ * .92, 1.0), (1e-3, 1.0)], 20), 'wood'); vault(g, R_ * .96, 1.7, .95, 10, (.5, 1.0), .08, n=28, m=8); g.put(finial(.5), t=[0, 0, 1.6 + R_ * .92]); g.add(cyl(.8, 1.0, 1.75, 10), 'wood'); g.add(ball(.28, 8, 6), 'lamp', t=[0, 0, 2.15]); g.put(diver(seed + 50, 'stand', helmet=False), rotz(rng.uniform(0, 6)), [1.5, .4, 1.0]); g.add(cbox(-2.4, -1.2, .8, 2.4, 1.0, 1.7, .1), 'cloth', rnd=rng.random())
    portal(g, 1.5, 2.3, -R_, .6, .7, 'brass', .3); g.put(stairs(2.2, 2.0, 2.2), t=[0, -R_ * 1.1, .6]); return g
def screw_tower(seed, H, r, turns=7, q=.80, base=True):
    """Tower grown like a screw shell: one whorl wound upwards, a stair rail along its seam, windows down its middle."""
    g = Part(seed); na = turns * 26 + 1; a = np.linspace(0, turns * TAU, na); end = 1 - q ** (turns + 1); hz = lambda b: H * (1 - q ** (b / TAU)) / end; t = np.linspace(0, 1, 7); R0 = lambda z: r * (1 - .96 * np.clip(z / H, 0, 1) ** 1.12) + .02 * r; A, T = np.meshgrid(a, t, indexing='ij'); Z = hz(A) + T * (hz(A + TAU) - hz(A)); b_ = np.sin(np.clip(T, 0, 1) * PI).clip(0) ** .65; rad = R0(Z) * (.93 + .17 * b_ + .012 * np.sin(A * 17) * b_)
    s, F = grid(np.stack([rad * np.cos(A), rad * np.sin(A), Z], -1)); st = .5 + .5 * np.sin(A * 5.0 + 5 * T + seed); g.add((s, [f[:, ::-1] for f in F]), 'pearl', rnd=.3, a=(.35 + .5 * b_ + .15 * st).ravel()); (V, F), _ = tubes(np.stack([R0(hz(a)) * 1.02 * np.cos(a), R0(hz(a)) * 1.02 * np.sin(a), hz(a)], -1)[None], (.030 * r * (1 - a / a[-1]) + .012 * r)[None], 5); g.add((V, F), 'stone', a=.9)
    b = .4 + np.arange(int(turns * 9)) * TAU / 9.3; z = hz(b) + .34 * (hz(b + TAU) - hz(b)); k = R0(z) / r; ok = k > .12; b, z, k = b[ok], z[ok], k[ok]; rr = R0(z) * 1.075; g.many(slit(.17 * r, .42 * r, 'round', .06 * r, .05 * r), np.c_[rr * np.cos(b), rr * np.sin(b), z], b + PI / 2, k); g.put(finial(.16 * r), t=[0, 0, H * .985])
    if base: g.add(lathe([(r * 1.5, -r * .6), (r * 1.5, .06 * r), (r * 1.34, .1 * r), (r * 1.3, .22 * r), (r * .9, .24 * r), (1e-3, .24 * r)], 28), 'stone', a=.75); portal(g, r * .42, r * .85, -r * 1.02, .2 * r, .24 * r, 'stone', .10 * r)
    return g
def whorl(turns, na, psi, wide=.82, a1=0.0):
    """Nautilus surface in the x-z plane, 1 = reach of the mouth."""
    ph = np.linspace(-turns * TAU, 0, na); a = np.exp(NPH * ph); ai = a * math.exp(-NPH * TAU); c, w = (a + ai) / 2, (a - ai) / 2; rad = c[:, None] + w[:, None] * np.cos(psi)[None]; y = wide * w[:, None] * np.sin(psi)[None]; t = ph + a1; return np.stack([rad * np.cos(t)[:, None], y, rad * np.sin(t)[:, None]], -1), ph
def stripes(ph, psi, k=13): return np.clip(.5 + 1.1 * np.sin(ph[:, None] * k + 2.6 * np.cos(psi)[None] + 1.2 * np.sin(ph[:, None] * 5)), 0, 1) * ss(-.75, .1, np.cos(psi))[None]
def nautilus_hall(seed, R_=12.0):
    """A nautilus shell cut down the middle: every chamber is a room, each a smaller copy of the next, lit behind its glass."""
    rng = np.random.default_rng(seed); g = Part(seed); a1 = math.radians(200); psi = np.linspace(0, PI, 13); turns = 2.55; up = np.array([0, 0, R_ * .42 + 1.5]); P, ph = whorl(turns, 170, psi, .85, a1); g.add(grid(P * R_), 'tiger', rnd=.5, t=up, a=stripes(ph, psi).ravel()); n_ch = 26; span = turns * TAU - 1.9; room = np.clip((ph + 1.9) / -span * n_ch, -1, n_ch).astype(int); rr = rng.random(64)
    Q, _ = whorl(turns, 170, psi, .80, a1); s, F = grid(Q * R_ * .985 + np.array([0, -.02, 0])); g.add((s, [F[0][:, ::-1]]), 'room', rnd=np.repeat(rr[room][:-1], 12), t=up, a=.8); at = lambda f, sg: np.exp(NPH * f) * ((1 + math.exp(-NPH * TAU)) / 2 + (1 - math.exp(-NPH * TAU)) / 2 * sg)
    for j in range(n_ch):            # walls between the rooms
        f0 = -1.9 - j * span / n_ch; u = np.linspace(-1, 1, 9); f = f0 - .20 * (1 - u ** 2); w_ = math.exp(NPH * f0) * (1 - math.exp(-NPH * TAU)) / 2; X = []
        for q in np.linspace(0, 1, 5): ff = f - .10 * q; rad = at(ff, u * .985); X.append(np.stack([rad * np.cos(ff + a1), q * .80 * w_ * np.sqrt(np.clip(1 - u ** 2, 0, 1)), rad * np.sin(ff + a1)], -1))
        X = np.array(X) * R_; g.add(grid(X), 'room', rnd=rr[j], t=up, a=.6); (V, F), _ = tubes(X[:1], np.full((1, 9), .030 * w_ * R_ + .03), 5); g.add((V, F), 'pearl', t=up, a=.95); c = f0 - .34; rd = at(c, -.15); fl = rd * R_ * np.array([math.cos(c + a1), .10, math.sin(c + a1)]) + up; k = w_ * R_
        if k > .5: g.add(ball(.13 * k, 7, 5), 'lamp', t=fl + [0, .25 * k, .35 * k]); g.add(box(-.5 * k, .5 * k, .05, .55 * k, -.62 * k, -.50 * k), 'wood', t=fl)
        if k > 1.1: [g.put(diver(int(rng.integers(99)), 'stand', helmet=False), rotz(rng.uniform(-1, 1)), fl + [x * k, .25 * k, -.50 * k]) for x in ((-.25, .22) if k > 1.6 else (.1,))]
    for sg, r in ((1, .045), (-1, .03)): rad = at(ph, sg); C = np.stack([rad * np.cos(ph + a1), 0 * ph, rad * np.sin(ph + a1)], -1) * R_; (V, F), _ = tubes(C[None], (r * np.exp(NPH * ph) * R_ * .6 + .04)[None], 6); g.add((V, F), 'pearl', t=up, a=1.0)
    u = np.linspace(-1, 1, 7); G_ = np.stack([at(ph, q * .99) for q in u], 1); g.add(grid(np.stack([G_ * np.cos(ph + a1)[:, None], 0 * G_ - .004, G_ * np.sin(ph + a1)[:, None]], -1) * R_), 'glass', rnd=.5, t=up); b = np.arange(0, 1.9, .24)
    (V, F), _ = tubes(np.stack([np.stack([at(-q + 0 * u, u) * math.cos(a1 - q), 0 * u - .004, at(-q + 0 * u, u) * math.sin(a1 - q)], -1) * R_ for q in b]), np.full((len(b), 7), .07), 5); g.add((V, F), 'brass', t=up, a=.8); g.add(lathe([(R_, -2), (R_, .5), (R_ * .94, .7), (R_ * .9, 1.2), (R_ * .5, 1.3), (1e-3, 1.3)], 48), 'stone', np.diag([1, .62, 1]), a=.75)
    for x in (-.30, -.16, 0.0, .16, .30): h = up[2] - R_ * .40 * math.sqrt(max(1 - (x / .46) ** 2, .02)) + .9; g.add(prism(np.array([[-.5, -2.6], [.5, -2.6], [.5, 2.8], [-.5, 2.8]]), 1.0, h, np.array([[-.3, -1.2], [.3, -1.2], [.3, 2.0], [-.3, 2.0]])), 'stone', t=[x * R_, 0, 0], a=.8)
    g.put(stairs(7, 2.6, 4.0), t=[0, -R_ * .60, .7]); return g
def terrace(seed, n=3):
    """House of carved coral in round steps, each with its ring of arched windows, planted ledges and a swelling tiled cap."""
    rng = np.random.default_rng(seed); g = Part(seed); z, r, y0 = 0.0, 5.6, 0.0
    for k in range(n):
        h = 3.3 - .3 * k; c = np.array([rng.uniform(-.5, .5), rng.uniform(0, .5), 0]) * k; m = max(6, int(r * 2.1)); g.add(lathe([(r * 1.10, z - (7.0 if k == 0 else .2)), (r * 1.10, z + .25), (r, z + .4), (r * .985, z + h - .5), (r * 1.06, z + h - .25), (r * 1.08, z + h), (r * .4, z + h + .02)], 40), 'stone', t=c, rnd=rng.random(), a=np.repeat([.5, .7, .6, .75, .95, 1, .8], 40)); w = slit(.95, 1.55, 'round', .16, .16); a = np.arange(m) * TAU / m + .1; g.many(w, np.c_[r * np.cos(a), r * np.sin(a), np.full(m, z + .95)] + c, a + PI / 2, 1.0)
        for b in rng.uniform(0, TAU, 5): g.add(ball(rng.uniform(.3, .6), 7, 5), 'moss', t=c + [r * .95 * math.cos(b), r * .95 * math.sin(b), z + h + .2], a=.7)
        z += h; r *= .70
    r *= 1.25; e = np.linspace(0, 1, 9); g.add(lathe(np.c_[r * np.cos(e * PI / 2) ** .8 + .02, z + r * 1.15 * e ** .9], 24), 'roof', t=c, rnd=rng.random(), a=.6); (V, F), _ = tubes(np.stack([np.stack([(r * np.cos(e * PI / 2) ** .8 + .05) * math.cos(b), (r * np.cos(e * PI / 2) ** .8 + .05) * math.sin(b), z + r * 1.15 * e ** .9], -1) for b in np.arange(8) * TAU / 8]) + c, np.full((8, 9), .07), 4); g.add((V, F), 'brass', a=.8); g.put(finial(.45), t=c + [0, 0, z + r * 1.12]); portal(g, 1.5, 2.2, -5.9, .3, .8, 'pearl', .28); return g
def flight(w, H, run, n):
    """Open stair on three arches, going down towards -y."""
    g = Part(2)
    for i in range(n): g.add(cbox(-w / 2, w / 2, -(i + 1) * run / n - .08, -i * run / n, -i * H / n - .55, -i * H / n, .04), 'stone', a=.75 + .12 * (i % 2), rnd=(i * .37) % 1)
    for s in (-1, 1): V, F = prism(np.array([[.1, .35], [.1, -1.1], [-run, -H - 1.0], [-run, -H + .35]]), -.2, .2); g.add((np.c_[V[:, 2] + s * (w / 2 + .2), V[:, 0], V[:, 1]], F), 'stone', a=.85); t = np.linspace(.03, .97, 12); [g.add(lathe([(.10, 0), (.06, .25), (.11, .5), (.06, .9)], 6), 'pearl', t=[s * (w / 2 + .2), -run * q, -H * q + .3], a=.9) for q in t]; g.add(tube([[s * (w / 2 + .2), -.02 * run, 1.2], [s * (w / 2 + .2), -run, -H + 1.2]], .09, 6, caps=True), 'brass', a=.8)
    for k in range(3):
        y0, y1 = -run * (k + .12) / 3, -run * (k + 1.0) / 3; top = -H * (k + 1.0) / 3 - .6; bot = -H - 1.5
        for y in (y1,): g.add(cbox(-w / 2, w / 2, y - .5, y + .5, bot, -H * -y / run - .5, .06), 'stone', a=.6)
        a = np.linspace(0, PI, 9); c, r = (y0 + y1) / 2, (y0 - y1) / 2 * .98; zc = max(-H * -y0 / run - .7 - r * 1.15, bot + .3); P = np.stack([np.stack([np.full(9, x), c + r * np.cos(a), zc + r * np.sin(a) * 1.1 - (a / PI) * H * .22], -1) for x in (-w / 2 + .05, w / 2 - .05)]); g.add(grid(P), 'stone', a=.45)
    return g
def spire(H, r, seed, n=10, top='pearl'):
    """A carved coral spire: a swelling fluted cone with rows of lancets between the ribs, the rows shrinking with the tower."""
    rng = np.random.default_rng(seed); g = Part(seed); z = np.linspace(0, 1, 27); R_ = lambda q: r * (1 - np.clip(q, 0, 1) ** 1.75) ** .85 * (1 - .12 * np.clip(q, 0, 1)) + .05 * r; m = n * 6; a = np.arange(m) * TAU / m; fl = np.cos(a * n); rr = R_(z)[:, None] * (1 + .060 * np.sign(fl) * np.abs(fl) ** .6 + .020 * np.sin(z[:, None] * H)); g.add(grid(np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(z[:, None] * H, m, 1)], -1), wrap_v=True), 'stone', rnd=rng.random(), a=np.repeat((.60 + .35 * fl)[None], 27, 0).ravel())
    g.add(lathe([(r * 1.22, -7.0), (r * 1.22, .25), (r * 1.10, .5), (r * .9, .6)], 24), 'stone', a=.75); w = slit(.30 * r, .66 * r, 'point', .05 * r, .055 * r); q = .08; b = (np.arange(n) + .5) * TAU / n
    while q < .84: k = R_(q) / r; rad = R_(q + .02) * .955; kz = max(k, .35); g.many(w, np.c_[rad * np.cos(b), rad * np.sin(b), np.full(n, q * H)], b + PI / 2, np.c_[np.full(n, k), np.ones(n), np.full(n, kz)]); q += 1.05 * r * kz / H; torus(g, R_(q - .015) * 1.07, q * H - .12 * r, .035 * r, 'stone', 30, 5, .95)
    g.add(ball(.16 * r, 12, 8), top, t=[0, 0, H + .10 * r], a=.9); c = np.arange(6) * TAU / 6; d = np.c_[np.cos(c), np.sin(c), np.full(6, 1.1)]; p = np.array([0, 0, H * .965]); (V, F), u = tubes(np.stack([p + d * e * .42 * r for e in (.15, .5, 1)], 1), np.array([.05, .04, .015]) * r, 5); g.add((V, F), 'stone', a=.9); return g
def palace(seed):
    """Carved coral palace, 75 m tall: spires of every size round one great one, on two arcaded terraces with a grand stair."""
    rng = np.random.default_rng(seed); g = Part(seed); g.put(spire(66, 7.2, seed), t=(0, 0, 9)); k = 0
    for R_, n, H, r, z in ((10.5, 5, 44, 4.4, 9), (17.0, 7, 27, 3.1, 8), (22.5, 12, 15, 1.8, 3.8)):
        for i in range(n):
            a = (i + .5 * (n % 2)) * TAU / n + .3 * seed + rng.normal(0, .07); k += 1
            if not (z < 5 and abs((a + PI / 2 + PI) % TAU - PI) < .35): g.put(spire(H * rng.uniform(.82, 1.12), r * rng.uniform(.92, 1.08), seed + k, 8 if r < 4 else 10), t=(R_ * math.cos(a), R_ * math.sin(a), z))
    for R_, z0, z1, n in ((26.0, -4, 4.0, 30), (19.5, 3.8, 9.4, 22)):
        g.add(lathe([(R_ - .9, z0), (R_ - .9, z1 - .9), (R_ + .2, z1 - .6), (R_ + .3, z1 - .1), (R_ + .1, z1), (R_ * .3, z1 + .01)], n * 3), 'stone', a=.65); w = TAU * R_ / n; h = z1 - max(z0, 0) - .9; bay = Part(0); L, Rr = outline('point', w * .66, h * .88, 6); bay.add(hole_wall(-w / 2, w / 2, 0, h, L, Rr), 'stone', a=.75); bay.add(reveal(L, Rr, 0, .7), 'stone', a=.5); bay.add(trim(L, Rr, [(0, 0), (.0, -.16), (.18, -.2), (.26, 0)]), 'stone', a=.95); bay.add(pane(L, Rr, .68), 'lit'); bay.add(lathe([(.30, 0), (.20, .3), (.18, h - .5), (.34, h)], 8), 'stone', t=[-w / 2, -.12, 0], a=.95)
        around(g, bay, R_ + .05, n, max(z0, 0), TAU / n / 2); around(g, Part(0).add(lathe([(.16, 0), (.10, .3), (.2, .55), (.1, .85), (.16, 1.0)], 6), 'stone', a=.9), R_ + .05, n * 3, z1); torus(g, R_ + .05, z1 + 1.05, .16, 'stone', n * 3, 5)
    g.put(stairs(9, 9.4, 13, 28), t=[0, -19.3, 9.4]); g.put(stairs(12, 4.4, 7, 14), t=[0, -32.0, .2]); g.add(box(-6.2, 6.2, -32.2, -18, -4, .2), 'stone'); portal(g, 5, 9, -7.2, 9.4, 1.3, 'stone', .6, 'point'); return g
def arcade(seed, w=8.0, H=11.5):
    """One bay of quay wall: a tall arch below, a little gallery of three above, a parapet on top. Front at y=0, 3 m deep."""
    g = Part(seed); h1 = H * .62; L, Rr = outline('round', w * .70, h1 * .86, 9); g.add(hole_wall(-w / 2, w / 2, -2, h1, np.r_[[[L[0, 0], -2]], L], np.r_[[[Rr[0, 0], -2]], Rr]), 'stone', a=.7); g.add(reveal(L, Rr, 0, 2.6, False), 'stone', a=.45); g.add(pane(L, Rr, 2.5), 'shade'); g.add(trim(L, Rr, [(0, 0), (0, -.18), (.3, -.24), (.42, 0)]), 'stone', a=.95); g.add(cbox(-w / 2 - .02, w / 2 + .02, -.34, .2, h1 - .1, h1 + .25, .06), 'stone', a=.95); ww = w / 3; h2 = H - h1 - .9
    for i in range(3): l, r_ = outline('round', ww * .62, h2 * .84, 6); t = [(i - 1) * ww, 0, h1 + .25]; g.add(hole_wall(-ww / 2, ww / 2, 0, h2, l, r_), 'stone', t=t, a=.7); g.add(reveal(l, r_, 0, 1.2, False), 'stone', t=t, a=.5); g.add(pane(l, r_, 1.15), 'lit' if (seed + i) % 3 == 0 else 'shade', t=t); g.add(lathe([(.26, 0), (.17, .2), (.15, h2 * .5), (.26, h2 * .58)], 7), 'pearl', t=[(i - 1.5) * ww, -.1, h1 + .25], a=.9)
    g.add(cbox(-w / 2 - .02, w / 2 + .02, -.5, 11.0, H - .65, H - .2, .08), 'stone', a=.95); g.add(box(-w / 2 - .01, w / 2 + .01, 2.7, 10.9, -2, H - .6), 'stone', a=.6); g.add(prism(np.array([[-w / 2 - .25, -.45], [-w / 2 + .45, -.45], [-w / 2 + .45, .3], [-w / 2 - .25, .3]]), -2, H + .9), 'stone', a=.85); g.add(ball(.42, 8, 6), 'pearl', t=[-w / 2 + .1, -.08, H + 1.2], a=.9)
    for i in range(9): g.add(lathe([(.14, 0), (.08, .25), (.16, .5), (.09, .8)], 6), 'stone', t=[-w / 2 + .9 + i * (w - 1.0) / 9, -.1, H - .2], a=.9)
    g.add(cbox(-w / 2, w / 2, -.28, .08, H + .58, H + .78, .04), 'stone', a=.95); return g
def glass_tube():
    """Walkway: one unit long in y, hoops every eighth."""
    g = Part(0); a = np.arange(16) * TAU / 16; ring_ = lambda r, y: grid(np.stack([np.repeat((r * np.cos(a))[None], len(y), 0), np.repeat(np.asarray(y)[:, None], 16, 1), np.repeat((r * np.sin(a))[None], len(y), 0)], -1), wrap_v=True); g.add(ring_(1.5, [0, .5, 1]), 'glass', rnd=.5); [g.add(ring_(1.62, [q - .006, q + .006]), 'brass', a=.8) for q in np.linspace(0, 1, 9)]; g.add(box(-1.0, 1.0, 0, 1, -1.0, -.88), 'stone'); return g
def leg(): return Part(0).add(lathe([(.7, -6), (.5, -.5), (.35, 0), (.9, .6), (1.0, .8)], 8), 'stone', a=.7)
def bell(seed):
    """Diving-bell lift: riveted copper bell with round windows, people on the plate below its rim."""
    g = Part(seed); g.add(lathe([(2.1, 0), (2.16, .12), (2.0, .25), (1.95, 1.7), (1.75, 2.6), (1.2, 3.3), (.45, 3.65), (.4, 4.0), (.16, 4.1)], 26), 'copper', a=.7); g.add(lathe([(1.2, 3.2), (1.8, 2.5), (1.9, .1), (2.1, 0)][::-1], 20), 'copper', a=.1); torus(g, 2.0, 1.15, .09, 'brass', 30); torus(g, 2.14, .05, .12, 'brass', 30); torus(g, .5, 4.35, .10, 'brass', 12)
    for i in range(6): M = rotz(i * TAU / 6 + PI / 6 + PI / 2); g.add(lathe([(.42, 0), (.48, .06), (.42, .14), (.32, .14)], 12), 'brass', M @ rotx(PI / 2), M @ [0, -1.93, 1.75], a=.9); g.add(lathe([(.33, .10), (1e-3, .12)], 12), 'litdoor', M @ rotx(PI / 2), M @ [0, -1.93, 1.75])
    for i in range(3): a = i * TAU / 3; p = np.array([1.7 * math.cos(a), 1.7 * math.sin(a), 0]); g.add(rod(p, p * .55 - [0, 0, 1.9], .05, 5), 'brass')
    g.add(lathe([(1.1, -2.0), (1.15, -1.85), (1e-3, -1.8)], 16), 'brass', a=.5); [g.put(diver(seed * 3 + i, 'stand'), rotz(2.1 * i), [.5 * math.cos(2.1 * i), .5 * math.sin(2.1 * i), -1.8]) for i in range(3)]; return g
def balloon(seed):
    """The glass float a lift hangs from: a netted bubble of air with a ring of little windows below."""
    g = Part(seed); g.add(ball(6.0, 30, 18, (1, 1, .86)), 'float', a=.5); a = np.arange(12) * TAU / 12; e = np.linspace(-1.45, 1.45, 14)
    for s in (-1, 1): q = e[None] * .35 * s + a[:, None]; P = np.stack([6.06 * np.cos(e) * np.cos(q), 6.06 * np.cos(e) * np.sin(q), np.broadcast_to(5.2 * np.sin(e), q.shape)], -1); (V, F), _ = tubes(P, np.full(q.shape, .07), 4); g.add((V, F), 'rope', a=.7)
    g.add(lathe([(.5, -8.2), (1.5, -7.9), (1.7, -6.6), (1.2, -5.2)], 18), 'copper', a=.7); return around(g, Part(0).add(ball(.22, 7, 5), 'lamp'), 1.7, 8, -7.2)
def cable(): return Part(0).add(cyl(.07, 0, 1, 5), 'rope')
def sub(seed):
    """Nautilus boat, 9 m long, nose towards +y: the shell is the hull, the mouth a brass-ringed window, a screw behind."""
    g = Part(seed); psi = np.arange(20) * TAU / 20; P, ph = whorl(2.2, 150, psi, .80, math.radians(-8)); R_ = 4.6; Q = (P * R_)[..., [1, 0, 2]]; s, F = grid(Q, wrap_v=True); g.add((s, F), 'tiger', rnd=.5, a=stripes(ph, psi).ravel()); rim_ = Q[-1]; c = rim_.mean(0); nr_ = unit(np.cross(rim_[5] - c, rim_[0] - c)); nr_ = nr_ * (1 if (Q[-1].mean(0) - Q[-4].mean(0)) @ nr_ > 0 else -1)
    (V, F), _ = tubes(np.r_[rim_, rim_[:1]][None], np.full((1, 21), .15), 6, cap=False); g.add((V, F), 'brass', a=.8); P = np.array([c + (rim_ - c) * math.cos(q) * .98 + nr_ * 1.5 * math.sin(q) for q in np.linspace(0, PI / 2 - .05, 7)]); g.add(grid(P, wrap_v=True), 'glass', rnd=.5)
    for i in (0, 5, 10, 15): (V, F), _ = tubes(P[:, i][None] + nr_ * .03, np.full((1, 7), .07), 5); g.add((V, F), 'brass', a=.8)
    g.add(ball(.35, 8, 6), 'lamp', t=c + nr_ * .2); f_ = np.array([0, R_ * .55, -R_ * .62]); g.add(lathe([(.35, 0), (.5, .3), (.42, .6), (.1, .7)], 10), 'brass', face_to([0, .9, -.35]), f_, a=.8); g.add(ball(.40, 10, 6), 'lamp', t=f_ + [0, .55, -.22]); h = np.array([0, -R_ * .62, -R_ * .30]); g.add(lathe([(.9, 0), (.7, .9), (.35, 1.9), (.28, 2.2)], 12), 'brass', rotx(PI / 2), h + [0, .4, 0], a=.7)
    for i in range(4): a = i * TAU / 4 + .3; d = np.array([math.cos(a), 0, math.sin(a)]); e = np.array([-math.sin(a), .5, math.cos(a)]); p = h + [0, -2.0, 0]; g.add((np.array([p + d * .2 - e * .12, p + d * 1.3 - e * .42, p + d * 1.45 + e * .36, p + d * .2 + e * .14]), [np.array([[0, 1, 2, 3]])]), 'brass', a=.8)
    for q in (-1, 1): g.add((np.array([[q * 1.6, -1.0, -1.0], [q * 3.6, -2.4, -1.3], [q * 3.5, -3.2, -1.3], [q * 1.4, -2.7, -1.0]]), [np.array([[0, 1, 2, 3]])]), 'copper', a=.6); g.add(tube([[q * 1.1, 1.8, -2.6], [q * 1.25, 0, -3.1], [q * 1.1, -2.4, -2.8]], .13, 6, caps=True), 'brass', a=.7)
    return g
def lamp_post():
    """Coral-branch street lamp, 5 m."""
    g = Part(0); g.add(lathe([(.45, -.5), (.42, .2), (.2, .4), (.13, 1.2), (.11, 3.8), (.2, 4.1)], 8), 'stone', a=.8); g.add(ball(.34, 10, 7), 'lamp', t=[0, 0, 4.5]); [g.add(tube([[.12 * math.cos(a), .12 * math.sin(a), 3.9], [.42 * math.cos(a), .42 * math.sin(a), 4.4], [.2 * math.cos(a), .2 * math.sin(a), 5.0]], [.06, .05, .02], 5), 'brass', a=.8) for a in (0, 2.1, 4.2)]; return g
