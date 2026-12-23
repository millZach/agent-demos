"""World 7: the Hive Empire, a city of wax inside a flower. Geometry kit in w7_geo, bees in w7_bee, the queen in w7_queen, cells and buildings in w7_city, materials in w7_mats.
The plan is a lattice of hexagons wrapped round the queen with exp(): every ward is seven blocks, every block is seven times seven cells, and all of it shrinks towards her."""
from w7_queen import *
from w7_city import *
import w7_mats, time as _time
from w7_mats import to_mesh, to_hair
from base import *
NB = 5; S1 = TAU / (7 * NB); RHO = S1 / S3; TH0 = .11                     # block spacing and circumradius, as a share of the distance from the centre
SUN = unit([-.78, -.02, .625]); KEY = unit([-.50, -.70, .52]); C0 = np.array([1.0, .85]); RD = 3.05; MOAT = -1.02      # the dais: centre and size; level of the honey round it
PULL, BS = .90, .86                                                       # wards draw together a little, which leaves room for canals

def back(th): return ss(-.35, .85, np.sin(th))
def floor(x, y): return -.62 + .15 * np.maximum(y, 0)                     # the dais leans towards the camera
def plateau(lr, th): k = np.floor(lr / math.log(2) + .25); r = 2 ** (k + .25); return -.62 + r * (.045 + .185 * back(th))
def xy(lr, th): r = np.exp(lr); return np.stack([r * np.cos(th), r * np.sin(th)], -1)
OFFS = {0: (0, 0), 1: (1, 0), 5: (0, 1), 4: (-1, 1), 6: (-1, 0), 2: (0, -1), 3: (1, -1)}
def node(i, j): return S1 * S3 / 2 * np.asarray(j, float), S1 * (np.asarray(i, float) + np.asarray(j, float) / 2) + TH0
def nearest(lr, th, s=S1, t0=TH0):
    """Which hexagon of the wrapped lattice a point falls in."""
    j = np.asarray(lr) / (s * S3 / 2); i = (np.asarray(th) - t0) / s - j / 2; k = -i - j; a, b, c = np.round(i), np.round(j), np.round(k); da, db, dc = np.abs(a - i), np.abs(b - j), np.abs(c - k); a = np.where((da > db) & (da > dc), -b - c, a); b = np.where((db >= da) & (db > dc), -a - c, b); return a.astype(int), b.astype(int)
def parent(i, j): f = (i + 5 * j) % 7; o = np.array([OFFS[k] for k in range(7)])[f]; return i - o[..., 0], j - o[..., 1]
def height(ic, jc):
    lr, th = node(ic, jc); u = (np.sin(ic * 12.9898 + jc * 78.233) * 43758.5453) % 1; return plateau(lr, th) + np.exp(lr) * (u - .5) * .022
def wrapped(V, ic, jc, z, pull=PULL):
    """Ward coordinates (one = a block's circumradius, x outwards) to the world, following the wrap exactly."""
    lr, th = node(ic, jc); s = RHO * math.exp(lr); P = xy(lr + RHO * V[:, 0] * pull, th + RHO * V[:, 1] * pull); return np.c_[P, z + V[:, 2] * s]

TOWNS = {'honey': (['vat', 'tank', 'pipes'], dict(comb_h=5, vat=2, pipes=2, keep=1, village=1)), 'nursery': (['hall', 'comb_n'], dict(comb_n=5, comb_c=3, village=1, pipes=1)),
         'market': (['market', 'spire'], dict(market=4, village=3, comb_p=3, hall=1)), 'craft': (['works', 'pipes'], dict(works=4, village=2, pipes=2, comb_h=2)), 'court': (['keep', 'hall'], dict(keep=3, spire=2, hall=2, dance=2, village=1))}

class Plan:
    """Where everything goes. Only numpy, so it can be drawn and counted without rendering."""
    def __init__(s, W, rng):
        s.rng = rng; j = np.arange(int(math.log(2.4) / (S1 * S3 / 2)), int(math.log(36.5) / (S1 * S3 / 2)) + 1); I, J = np.meshgrid(np.arange(7 * NB), j, indexing='ij'); i, j = I.ravel(), J.ravel(); ic, jc = parent(i, j); lr, th = node(i, j); clr, cth = node(ic, jc); s.W = W
        own = lambda a, b: (a % (7 * NB)) * 1000 + b; cp = xy(clr, cth); rc = np.exp(clr); dm = cp - C0; keep = ~in_hex(dm, np.maximum(3.55, RD + .42 + .24 * rc)) & (np.exp(lr) < 35.5) & (rc < 33)
        s.i, s.j, s.ic, s.jc = i[keep], j[keep], ic[keep], jc[keep]; s.wid = own(s.ic, s.jc); s.wards = {}
        n1, n2 = Wob(21, 7), Wob(33, 7); cath = [(5.4, 158), (6.6, 22), (10.5, 64), (12.5, 128), (13.5, -12), (19, 172), (22, 88), (25, 42), (27, 140), (30, 5)]; taken = []
        for w in np.unique(s.wid):
            k = np.flatnonzero(s.wid == w)[0]; a, b = int(s.ic[k]), int(s.jc[k]); l_, t_ = [float(q) for q in node(a, b)]; q = np.array([l_ * 1.5, math.cos(t_) * 1.7, math.sin(t_) * 1.7]); v, u = float(n1(q, 1.0)), float(n2(q, .8)); r = math.exp(l_)
            kind = 'lake' if v > .80 else 'meadow' if v < -.62 else 'town'; s.wards[w] = dict(ic=a, jc=b, lr=l_, th=t_, r=r, z=float(height(a, b)), kind=kind, town=['honey', 'nursery', 'market', 'craft', 'court'][min(4, int((ss(-1.7, 1.7, u)) * 5))], full=int((s.wid == w).sum()) == 7)
        for r0, a0 in cath:
            c = min((w for w in s.wards.values() if w['full'] and w['kind'] != 'cathedral'), key=lambda w: abs(w['lr'] - math.log(r0)) + abs((w['th'] - math.radians(a0) + PI) % TAU - PI)); p = np.r_[xy(c['lr'], c['th']), c['z']]; h = c['r'] * RHO * 4.8
            if not W.clear(p + np.outer(np.linspace(.1, 1, 6), [0, 0, h]), c['r'] * RHO * 1.2).any(): c['kind'] = 'cathedral'; c['z'] += c['r'] * .02
        for w in s.wards.values():
            if not w['full'] and w['kind'] != 'town': w['kind'] = 'town'
            if w['kind'] == 'lake': w['z'] -= w['r'] * .018
        n3 = Wob(57, 7)
        for w in s.wards.values(): q = np.array([w['lr'] * 1.1, math.cos(w['th']) * 1.5, math.sin(w['th']) * 1.5]); w['age'] = float(np.clip(.16 + .34 * n3(q, 1.0) + rng.normal(0, .05), -.12, .52)) * (1 if w['kind'] != 'cathedral' else .35)
        s.blocks(); s.tint = s.tint + np.array([s.wards[w]['age'] for w in s.bw])
    def ward_z(s, i, j):
        ic, jc = parent(i, j); w = (ic % (7 * NB)) * 1000 + jc; z = height(ic, jc); look = {k: v['z'] for k, v in s.wards.items()}; u, inv = np.unique(w, return_inverse=True); return np.array([look.get(k, np.nan) for k in u])[inv].reshape(np.shape(w)), z
    def blocks(s):
        W, rng = s.W, s.rng; B = []
        for w, d in s.wards.items():
            if d['kind'] != 'town': continue
            mid, ring = TOWNS[d['town']]; ks = list(ring); p = np.array([ring[k] for k in ks], float); p /= p.sum(); m = np.flatnonzero(s.wid == w)
            for k in m:
                i, j = s.i[k], s.j[k]; c = (i + 5 * j) % 7 == 0; l_, t_ = [float(q) for q in node(i, j)]; l2, t2 = d['lr'] + (l_ - d['lr']) * PULL, d['th'] + ((t_ - d['th'] + PI) % TAU - PI) * PULL; r = math.exp(l2); sc = r * RHO * BS; lift = (.10 if c else 0) + rng.uniform(0, .16) ** 1.3 * 1.4; t = mid[rng.integers(len(mid))] if c else ks[rng.choice(len(ks), p=p)]; pos = np.array([r * math.cos(t2), r * math.sin(t2), d['z'] + lift * sc])
                tall = {'keep': 3.1, 'spire': 4.4, 'tank': 1.8, 'hall': 1.7, 'pipes': 1.4, 'works': 1.05}.get(t, .5)
                if W.clear(pos + np.outer(np.linspace(0, 1, 4), [0, 0, tall * sc]), sc * .8).any(): t = 'comb_c' if tall > .6 else t
                if W.clear(pos[None], sc * .9).any(): continue
                B.append((t, *pos, sc, t2 + int(rng.integers(6)) * PI / 3, float(rng.normal(1, .13)), w, r, i, j))
        s.B = B; s.kind = np.array([b[0] for b in B]); s.pos = np.array([b[1:4] for b in B]); s.sc = np.array([b[4] for b in B]); s.rot = np.array([b[5] for b in B]); s.tint = np.array([b[6] for b in B]); s.bw = np.array([b[7] for b in B]); s.br = np.array([b[8] for b in B]); s.idx = {(b[9] % (7 * NB), b[10]): n for n, b in enumerate(B)}

def build():
    t0 = _time.time(); say = lambda m: print(f'  w7 {m} {_time.time() - t0:.1f}s', flush=True)
    W = World(6, 'Hive empire', horizon='c2c0b4', haze_len=90, haze_max=.27, sky='clear', sky_rot=math.radians(200), sky_strength=.62, sky_tint=(.80, .98, 1.08), sun_dir=(math.degrees(math.acos(SUN[2])), math.degrees(math.atan2(SUN[0], -SUN[1]))), sun=(1, .90, .70), sun_w=12.5, aperture=.0042, exposure=0.0)
    M = w7_mats.make(W); W.M = M; rng = np.random.default_rng(77); W.movers = []
    P = W.plan = Plan(W, rng); say(f'plan: {len(P.wards)} wards, {len(P.kind)} blocks, ' + str({k: sum(w["kind"] == k for w in P.wards.values()) for k in ('town', 'lake', 'meadow', 'cathedral')}))
    L, L6 = cells(), cells(6); ground(W, M, P); cliffs(W, M, P, L6, rng); city(W, M, P, L, rng); say('city')
    dais(W, M, L, rng); say('dais'); throne(W, M, rng); say('queen'); combs(W, M, L6, rng); say('combs'); hive_wall(W, M, L6, rng); say('wall'); bees(W, M, P, rng); light(W, M, rng); say('light')
    W.tick.append(lambda fr, u: [f(fr) for f in W.movers]); return W

# ==================================================================== ground, canals, wards
def ground(W, M, P):
    nr, nt = 440, 560; lr = np.linspace(math.log(.5), math.log(38.9), nr); th = np.linspace(0, TAU, nt + 1); A, B = np.meshgrid(lr, th, indexing='ij'); p = xy(A, B); i, j = nearest(A, B); zw, zh = P.ward_z(i, j); r = np.exp(A); z = np.where(np.isnan(zw), np.where(r > 30, zh, np.nan), zw) - .30 * RHO * r; z = np.where(np.isnan(z) | in_hex((p - C0).reshape(-1, 2), RD + .55).reshape(r.shape), MOAT, z); z = np.where((r < 6) & np.isnan(zw), MOAT, z)
    for _ in range(5): z = np.minimum(z, np.minimum(np.roll(np.c_[z[:, :-1]], 1, 1)[:, np.r_[0:nt, 0]], np.roll(z[:, :-1], -1, 1)[:, np.r_[0:nt, 0]])); z[1:-1] = np.minimum(z[1:-1], np.minimum(z[:-2], z[2:]))      # honey keeps to the lower side of every step, so the cliffs are comb
    V = np.stack([p[..., 0], p[..., 1], z], -1); n = np.linalg.norm(V, axis=-1, keepdims=True); V = V * np.minimum(1, 39.2 / n); gz = np.abs(np.gradient(z, axis=0)) / r + np.abs(np.gradient(z, axis=1)) / r; fl = np.stack([A * 1.0, B, np.clip(gz * 12, 0, 1)], -1); g = Geo(); v, F = grid(V); F = [q[:, ::-1] for q in F]; n_ = np.cross(v[F[0][0, 1]] - v[F[0][0, 0]], v[F[0][0, 2]] - v[F[0][0, 0]]); F = F if n_[2] > 0 else [q[:, ::-1] for q in F]; g.add((v, F), 'canal', rnd=.5); to_mesh(W, 'canals', g, M, 60, False, dict(flow=fl.reshape(-1, 3)))
    g = Geo(3); rs = np.random.default_rng(5)
    for n, d in enumerate(P.wards.values()):
        if d['kind'] == 'lake': q = lake(n)
        elif d['kind'] == 'meadow': continue
        else: q = plate(n)
        q.warp(lambda V, d=d: wrapped(V, d['ic'], d['jc'], d['z'])); g.many(q, [[0, 0, 0]], da=[[rs.uniform(-.04, .06) + .7 * d['age'], 0, 0]])
    to_mesh(W, 'wards', g, M, 38, False)

def level(P, p):
    """Height of the honey at points (n,2)."""
    r = np.hypot(*p.T); zw, zh = P.ward_z(*nearest(np.log(r), np.arctan2(p[:, 1], p[:, 0]))); return np.where(in_hex(p - C0, RD + .55) | (np.isnan(zw) & (r < 6)), MOAT, np.where(np.isnan(zw), zh, zw) - .30 * RHO * r)
def cliffs(W, M, P, L6, rng):
    """Wherever a ward stands above its neighbour its side is open comb, cells facing outwards as bees build them."""
    a = .108; Q0 = dense(ward_outline(), 12); Q0 = shrink(Q0, .085); D_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[Q0, Q0[:1]], axis=0), axis=1))]; out = []
    for n, d in enumerate(P.wards.values()):
        m = int(D_[-1] / (S3 * a)); sp = D_[-1] / m
        for row in range(26):
            x = (np.arange(m) + .5 * (row % 2)) * sp; q = np.stack([np.interp(x, D_, np.r_[Q0, Q0[:1]][:, e]) for e in (0, 1)], -1); q2 = np.stack([np.interp((x + .02) % D_[-1], D_, np.r_[Q0, Q0[:1]][:, e]) for e in (0, 1)], -1); t = unit(q2 - q); nl = np.c_[t[:, 1], -t[:, 0]]; h = -(.16 + a * (1 + 1.5 * row)); f = lambda v: wrapped(np.c_[v, np.full(len(v), h)], d['ic'], d['jc'], d['z'])
            w = f(q); nw = unit((f(q + nl * .05) - w) * [1, 1, 0]); r = np.hypot(w[:, 0], w[:, 1]); sc = RHO * math.exp(d['lr']); lo = level(P, (w + nw * .42 * sc)[:, :2]); k = (w[:, 2] > lo - a * sc) & (nw @ np.array([-.14, -.99, 0]) > -.25) & (lo < d['z'] - .36 * sc) & (np.linalg.norm(w, axis=1) < 38.5)
            if not k.any(): break
            v = row * .30 + .85 * Wob(300 + n % 9, 8)(np.c_[q, np.full(len(q), h * .6)], .55) + rng.normal(0, .10, len(q)); kd = np.where(v < .55, 3, np.where(v < 1.25, 0, np.where(v < 1.75, 4, np.where(v < 3.4, 1, 2)))); kd = np.where(rng.random(len(q)) < .035, 2, kd); out.append(np.c_[w, nw[:, :2], np.full(len(q), sc * a * PULL * 1.06), kd, np.clip(1.08 + d['age'] + .016 * row + rng.normal(0, .05, len(q)), .8, 1.6)][k])
    A = np.concatenate(out); T = np.c_[-A[:, 4], A[:, 3], 0 * A[:, 0]]; N = np.c_[A[:, 3:5], 0 * A[:, 0]]; Mx = np.stack([T, np.tile([0, 0, 1.0], (len(A), 1)), N], -1) @ rz(PI / 6); names = ['honey', 'cap', 'empty', 'seal', 'pollen']; pr = [to_mesh(W, f'cliff_{k}{j}', Geo(j).put(L6[k][j % len(L6[k])]), M) for k in names for j in (0, 1)]; W.instances('cliffs', pr, A[:, :3], A[:, 5], euler(Mx), A[:, 6].astype(int) * 2 + rng.integers(0, 2, len(A)), A[:, 7]); print('  cliff cells', len(A), flush=True)

def city(W, M, P, L, rng):
    make = dict(comb_h=[lambda s: block_comb(L, s, dict(honey=.55, seal=.33, empty=.12), .18)] * 4, comb_n=[lambda s: block_comb(L, s, dict(larva=.42, cap=.36, egg=.10, empty=.12), .45)] * 3, comb_c=[lambda s: block_comb(L, s, dict(cap=.93, empty=.07), .32, rise=.12), lambda s: block_comb(L, s, dict(seal=.9, honey=.1), .05, rise=.10)] * 2, comb_p=[lambda s: block_comb(L, s, dict(pollen=.78, empty=.14, honey=.08), .28)] * 3,
                keep=[lambda s: tower(s, 0)] * 3, spire=[lambda s: tower(s, 1)] * 3, tank=[lambda s: tower(s, 2)] * 2, pipes=[lambda s: pipes(s, L)] * 3, hall=[hall] * 2, market=[market] * 3, village=[village] * 4, works=[lambda s: works(s, L)] * 2, dance=[dance], vat=[vat] * 2)
    for n, (k, fs) in enumerate(make.items()):
        pr = [to_mesh(W, f'{k}{v}', f(n * 10 + v), M) for v, f in enumerate(fs)]; m = P.kind == k
        if m.any(): W.instances(k, pr, P.pos[m], P.sc[m], P.rot[m], rng.integers(0, len(pr), m.sum()), P.tint[m])
    pl = [to_mesh(W, f'plinth{v}', plinth(v, L, True), M) for v in range(2)]; W.instances('plinths', pl, P.pos, P.sc, P.rot, rng.integers(0, 2, len(P.pos)), rng.normal(1.0, .06, len(P.pos)) + np.array([P.wards[w]['age'] for w in P.bw]))
    # wards of one piece
    mw = [d for d in P.wards.values() if d['kind'] == 'meadow']; g = [meadow(v, L) for v in range(2)]; G = Geo(8)
    for n, d in enumerate(mw): q = Geo(n).put(g[n % 2]); q.warp(lambda V, d=d: wrapped(V, d['ic'], d['jc'], d['z'])); G.many(q, [[0, 0, 0]], da=[[.8 * d['age'], 0, 0]])
    if mw: to_mesh(W, 'meadows', G, M, 38, False)
    cw = [d for d in P.wards.values() if d['kind'] == 'cathedral']; pr = [to_mesh(W, f'cathedral{v}', cathedral(v), M) for v in range(2)]
    if cw: W.instances('cathedrals', pr, [[*xy(d['lr'], d['th']), d['z'] - .06 * RHO * d['r']] for d in cw], [RHO * d['r'] * .92 for d in cw], np.array([d['th'] for d in cw]), np.arange(len(cw)) % 2, np.array([1 + d['age'] for d in cw]))
    # bridges over the canals, some with a gate
    br, ga, seen = [], [], {}
    for (i, j), n in P.idx.items():
        for di, dj in ((1, 0), (0, 1), (-1, 1)):
            m = P.idx.get(((i + di) % (7 * NB), j + dj))
            if m is None or P.bw[m] == P.bw[n]: continue
            a, b = P.pos[n], P.pos[m]; key = tuple(sorted((P.bw[n], P.bw[m]))); gap = np.linalg.norm((b - a)[:2]); r = (P.br[n] + P.br[m]) / 2
            if abs(b[2] - a[2]) > .09 * r or seen.get(key, 0) >= 1 or rng.random() > .62: continue
            seen[key] = 1; c = (a + b) / 2; c[2] = max(a[2], b[2]) - .02 * RHO * r; ang = math.atan2(*(b - a)[[1, 0]]); tilt = math.atan2(b[2] - a[2], gap); br.append((c, r * RHO * .98, (0, -tilt, ang)))
            if rng.random() < .5: e = a + (b - a) * .29; ga.append((np.r_[e[:2], a[2]], r * RHO * .95, ang))
    P.bridges, P.gates = br, ga
    if br: W.instances('bridges', [to_mesh(W, f'bridge{v}', bridge(v), M) for v in range(2)], [b[0] for b in br], [b[1] for b in br], np.array([b[2] for b in br]), rng.integers(0, 2, len(br)))
    if ga: W.instances('gates', [to_mesh(W, f'gate{v}', gate(v), M) for v in range(2)], [b[0] for b in ga], [b[1] for b in ga], np.array([b[2] for b in ga]), rng.integers(0, 2, len(ga)))

# ==================================================================== the dais and the queen
def dais(W, M, L, rng):
    g = Geo(11); P = dense(ngon(6, RD), 18); n = len(P); rr = lambda o: P * (1 - o / np.linalg.norm(P, axis=1)[:, None]); z = floor(*(P + C0).T); pr = [(-.10, None, (.8, 0, 0)), (-.05, -.42, (.5, 0, 0)), (0, -.10, (.25, .3, 0)), (-.03, -.02, (.1, .8, 0)), (-.01, .035, (0, 1, 0)), (.05, .045, (0, 1, 0)), (.10, .01, (.1, .6, 0)), (.13, -.06, (.4, 0, 0))]
    R_ = np.array([np.c_[rr(o) + C0, np.full(n, MOAT - .3) if h is None else floor(*(rr(o) + C0).T) + h] for o, h, _ in pr]); R_ += wob3(R_, .012, 2.2, 6); g.add(grid(R_, wrap_v=True), 'wax', rnd=.5, a=np.repeat([q for _, _, q in pr], n, 0)); V, F = fan_top(rr(.12) + C0, 0, 14); V[:, 2] = floor(V[:, 0], V[:, 1]) - .055; g.add((V, F), 'wax_old', rnd=.5)
    for k, (c, A) in enumerate(faces6(RD * 1.012)):      # its sides are comb
        a = .072; p = hexgrid(a, 2.2, PI / 6); p = p[(np.abs(p[:, 0]) < RD / 2 - a * 1.2)]; q = p @ A[:, :2].T + c + [*C0, 0]; zt = floor(q[:, 0], q[:, 1]); q[:, 2] = p[:, 1] - .75; m = (q[:, 2] < zt - .17) & (q[:, 2] > MOAT - .05)
        if m.any(): v = Wob(60 + k)(q[m], 1.0) + rng.normal(0, .3, m.sum()); comb(g, L, p[m], a, np.where(v > .7, 'honey', np.where(v > -.3, 'seal', np.where(v > -1, 'empty', 'cap'))), rng, A, c + [*C0, -.75], PI / 6, age=.22 + .1 * v, wob=.15)
    for q in ngon(6, RD - .06): e = q + C0; g.add(lathe([(.11, -.3), (.095, .18), (.125, .22), (.115, .27), (.07, .33), (.035, .46), (.05, .48), (.001, .56)], 6), 'wax_new', t=(*e, floor(*e)), rnd=.5, a=(.05, .5, 0))
    for a in rng.uniform(PI, TAU, 14): u = np.array([math.cos(a), math.sin(a)]); q = u * RD * .995 * hexr(np.array([a]))[0] + C0; drip(g, (*q, floor(*q) + .02), rng.uniform(.12, .42), .022, 'honey')
    to_mesh(W, 'dais', g, M, 38, False)
    # its top: one sheet of comb whose cells shrink towards the queen; pale sealed honey draws the big hexagons, brood fills them
    s = S1 / 7; c = np.array([.85, .50]); j = np.arange(int(math.log(.22) / (s * S3 / 2)), int(math.log(4.6) / (s * S3 / 2))); I, J = np.meshgrid(np.arange(49 * NB), j, indexing='ij'); lr, th = s * S3 / 2 * J.ravel(), s * (I.ravel() + J.ravel() / 2); p = xy(lr, th) + c; m = in_hex(p - C0, RD - .17); p, lr, th = p[m], lr[m], th[m]; a, b = nearest(lr, th, S1, 0.0); u = (np.sin(a % 35 * 17.13 + b * 41.7) * 9182.7) % 1; bl, bt = S1 * S3 / 2 * b, S1 * (a + b / 2); e = np.zeros(len(p))
    for k in range(6): q = k * PI / 3; e = np.maximum(e, (lr - bl) * math.sin(q) + (th - bt) * math.cos(q))
    edge = e > S1 / 2 - s * .56; rad = np.hypot(*(p - c).T); v = rng.random(len(p)); k = np.where(edge, 'seal', np.where(u < .62, 'cap', np.where(u < .74, 'honey', np.where(u < .82, 'pollen', np.where(u < .90, 'larva', 'empty'))))); k = np.where((k == 'cap') & (v < .035), 'empty', k); k = np.where((np.hypot(p[:, 0], p[:, 1]) < .9) & (k != 'seal'), np.where(v < .06, 'honey', 'cap'), k)
    z = floor(p[:, 0], p[:, 1]) - .012 + .010 * Wob(64)(np.c_[p, 0 * v], 1.4); sc = RHO / 7 * rad * 1.005; W.dais_cells = len(p)
    q = hexgrid(.0095, .228) + c; n = len(q); W.instances('dais_middle', [to_mesh(W, f'dm_{i}', Geo(i).put(x), M) for i, x in enumerate(L['cap'])], np.c_[q, floor(q[:, 0], q[:, 1]) - .015 + rng.normal(0, .0006, n)], np.full(n, .0095 * 1.005), np.zeros(n), rng.integers(0, len(L['cap']), n), rng.normal(1.2, .06, n))      # the lattice never reaches the point it shrinks to, so brood fills the middle, under the queen
    for q in np.unique(k): i = np.flatnonzero(k == q); pro = [to_mesh(W, f'dc_{q}{n}', Geo(n).put(x), M) for n, x in enumerate(L[q])]; W.instances(f'dais_{q}', pro, np.c_[p[i], z[i] + sc[i] * rng.normal(0, .07, len(i))], sc[i], th[i], rng.integers(0, len(pro), len(i)), 1.27 + .30 * (u[i] - .5) + rng.normal(0, .05, len(i)) + (.0 if q != 'seal' else -.04))

def along(pts, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; x = np.linspace(0, d[-1], n); return np.stack([np.interp(x, d, pts[:, i]) for i in range(pts.shape[1])], -1)
def throne(W, M, rng):
    body, hair, Q = queen(W.path[-1], floor); W.lit = bpy.data.collections.new('W7_lit'); obs = [to_mesh(W, 'queen', body, M, 50, False), to_hair(W, 'queen_coat', hair, M), to_mesh(W, 'queen_wings', Q['wings'], M, 60, False)]; W.Q = Q
    ants = []
    for nm, sg in (('antL', 1), ('antR', -1)):
        g, h, p = Q[nm]; e = W.empty(nm); e.location = p; a, b = to_mesh(W, nm, g, M, 50, False), to_hair(W, nm + '_hair', h, M); a.parent = b.parent = e; obs += [a, b]; ants.append((e, sg))
    up = Q['Rh'] @ np.array([1.0, 0, 0])      # they nod about the line across her face, and give a small start on the beat
    def nod(fr):
        for e, sg in ants: t = fr['t'] * 1.35 + sg; q = .050 * math.sin(t) + .030 * math.sin(t * 2.3 + 1) + .035 * fr['beat'] * sg * .6; e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = mathutils.Quaternion(up.tolist(), q)
    W.movers.append(nod)
    # grains of pollen caught in her coat, spiny like the real thing
    g = Geo(); V, F = ball(1.0, 10, 7); g.add((V, F), 'pollen', rnd=.1); D = unit(np.random.default_rng(2).normal(size=(34, 3))); g.many(Geo().add(lathe([(.16, .9), (.001, 1.38)], 4), 'pollen', rnd=.1), 0 * D, np.array([facing(d) for d in D])); grain = to_mesh(W, 'grain', g, M); hv, hn = Q['head']; tv, tn = Q['thorax']; n = 520; a = rng.integers(0, len(hv), n); b = rng.integers(0, len(tv), n); P = np.r_[hv[a] + hn[a] * rng.uniform(.002, .035, (n, 1)), tv[b] + tn[b] * rng.uniform(.02, .10, (n, 1))]; el = P @ unit(W.path[-1]); far = np.linalg.norm(P, axis=1) > .19; P = P[far]; obs.append(W.instances('grains', [grain], P, rng.uniform(.0028, .0052, len(P)), rng.uniform(0, TAU, (len(P), 3)), None, rng.uniform(.8, 1.2, len(P))))
    for o in obs: W.lit.objects.link(o)
    groomers(W, *court(W, M, rng, Q), Q, rng)

def court(W, M, rng, Q):
    """Workers in a ring, every one of them turned to her: feeding, licking, combing, waiting their turn."""
    poses = ['groom', 'reach', 'groom', 'stand', 'walk', 'stand', 'walk', 'fan']; made = [worker(500 + k, p, True, load=(None if p == 'walk' else 0)) for k, p in enumerate(poses)]; body = [to_mesh(W, f'court{k}', g, M, 50) for k, (g, h) in enumerate(made)]; coat = [to_hair(W, f'court{k}_coat', h.thin(.42, 1.48, k), M, True) for k, (g, h) in enumerate(made)]
    f = Q['Rh'] @ np.array([0, 1.0, 0]); mouth = Q['mouth']; sp = np.r_[[np.array([-.18, -.05, 0])], [Q['neck']], Q['belly'][::10]][:, :2]; sp = along(sp, 40); t = unit(np.gradient(sp, axis=0)); nr = np.c_[-t[:, 1], t[:, 0]]; out = []      # (x, y, size, heading, pose)
    fh = unit(f[:2]); q = mouth[:2] + fh * .30; out.append((*q, .44, math.atan2(*(mouth[:2] - q)[::-1]), 0))
    for a, dst, size, k in ((-.62, .47, .40, 2), (.58, .50, .42, 1), (-1.15, .62, .45, 1), (1.12, .66, .46, 2)): v = rz(a)[:2, :2] @ fh; q = mouth[:2] * .75 + v * dst; tgt = np.array([-.12, -.02]); out.append((*q, size, math.atan2(*(tgt - q)[::-1]), k))
    wide = np.interp(np.linspace(0, 1, 40), [0, .12, .3, .6, 1], [.50, .66, .78, .80, .52])
    for side in (-1, 1):
        x = 5.0 + side * .9
        while x < 39: i = int(x); sz = .42 + .006 * x + rng.uniform(-.02, .04); q = sp[i] + nr[i] * side * (wide[i] + sz * .30 + rng.uniform(-.02, .07)); d = sp[min(39, max(0, i + rng.integers(-2, 3)))] - q; out.append((*q, sz, math.atan2(d[1], d[0]), int(rng.choice([0, 1, 1, 2, 3, 3])))); x += (sz * .56 + .05) / (np.linalg.norm(sp[1] - sp[0]) + 1e-9)
    n1 = len(out); tries = 0
    while len(out) < n1 + 26 and tries < 6000:      # the second ring: looser, some coming and going with loads
        tries += 1; q = C0 + rng.uniform(-RD, RD, 2); sz = rng.uniform(.46, .60)
        if not in_hex((q - C0)[None], RD - .45)[0]: continue
        d = np.linalg.norm(sp - q, axis=1); k = d.argmin()
        if d[k] < 1.18 or any(math.hypot(q[0] - o[0], q[1] - o[1]) < (sz + o[2]) * .50 for o in out): continue
        h = math.atan2(*(sp[k] - q)[::-1]); p = int(rng.choice([3, 4, 5, 6, 4, 7], p=[.24, .2, .2, .2, .1, .06])); out.append((*q, sz, h + (rng.normal(0, .35) if p not in (4, 6) or rng.random() < .6 else PI + rng.normal(0, .5)), p))
    A = np.array(out); sl = .15 * (A[:, 1] > 0); z = floor(A[:, 0], A[:, 1]) + .004; hd = A[:, 3]; F = np.c_[np.cos(hd), np.sin(hd), np.sin(hd) * sl]; N = np.tile([0, 0, 1.0], (len(A), 1)); N[:, 1] = -sl; Mx = np.array([fwd_up(a, b) for a, b in zip(F, N)]); pos = np.c_[A[:, :2], z]; bad = W.clear(pos + N * A[:, 2:3] * .28, A[:, 2] * .30); A, pos, Mx, F = A[~bad], pos[~bad], Mx[~bad], F[~bad]; print('  court', len(A), 'in the way', int(bad.sum()), flush=True)
    pk = A[:, 4].astype(int); ti = rng.uniform(.85, 1.15, len(A)); a = W.instances('court', body, pos, A[:, 2], euler(Mx), pk, ti); b = W.instances('court_coat', coat, pos, A[:, 2], euler(Mx), pk, ti); W.court = pos, A
    for o in (a, b): W.lit.objects.link(o)
    ph = rng.uniform(0, TAU, len(A)); sp2 = rng.uniform(1.2, 2.6, len(A))
    def sway(fr):      # a lean towards her and back; all of them dip a little on the beat
        k = np.sin(fr['t'] * sp2 + ph) * .018 + .012 * fr['beat']; p = pos + F * (k * A[:, 2])[:, None]; M2 = np.array([m @ rx(-x * 1.4) for m, x in zip(Mx, k)]); e = euler(M2)
        for o in (a, b): o.data.vertices.foreach_set('co', p.astype('f4').ravel()); o.data.attributes['i_rot'].data.foreach_set('vector', e.astype('f4').ravel()); o.data.update()
    W.movers.append(sway)
    # offerings on the floor, and the smallest citizens combing her hair
    g = [Geo(k) for k in range(5)]; bowl(g[0], (0, 0, 0), 1, rng, 'royal', .6, 'wax_new'); bowl(g[1], (0, 0, 0), 1, rng, 'honey', .6, 'wax'); bowl(g[2], (0, 0, 0), 1, rng, 'pollen', .5, 'wax', .05); heap(g[3], (0, 0, 0), 1, rng, .02, 60); heap(g[4], (0, 0, 0), 1, rng, .62, 60); pr = [to_mesh(W, f'gift{k}', x, M) for k, x in enumerate(g)]; G = []
    for _ in range(900):
        q = C0 + rng.uniform(-RD, RD, 2); r = rng.uniform(.045, .10) * (.7 + .25 * np.hypot(*q))
        if len(G) < 26 and in_hex((q - C0)[None], RD - .35)[0] and np.linalg.norm(sp - q, axis=1).min() > .85 and all(math.hypot(q[0] - o[0], q[1] - o[1]) > o[2] * .42 + r for o in A) and all(math.hypot(q[0] - o[0], q[1] - o[1]) > o[2] + r for o in G): G.append((*q, r))
    G = np.array(G); W.lit.objects.link(W.instances('gifts', pr, np.c_[G[:, :2], floor(G[:, 0], G[:, 1]) - .005], G[:, 2], rng.uniform(0, TAU, len(G)), rng.integers(0, 5, len(G)))); return body, coat

def groomers(W, body, coat, Q, rng):
    """The smallest citizens, at work on the queen herself: combing her brow, polishing the edge of the socket, riding on her back."""
    E = unit(W.path[-1]); Rh = Q['Rh']; hv, hn = Q['head']; tv, tn = Q['thorax']; B, ct = Q['B'], Q['ct']; jobs = []
    for q, s, k, turn in (((-.085, .16, .255), .082, 0, .6), ((.05, .12, .31), .074, 1, 2.2), ((-.31, .10, -.195), .066, 1, 1.2), ((.16, .20, .16), .070, 2, -1.0), ((-.10, .20, -.10), .060, 2, 2.6)): p = place_head(Rh, q); i = np.argmin(np.linalg.norm(hv - p, axis=1)); jobs.append((hv[i], hn[i], s, k, turn))
    for q, s, k, turn in (((-.10, .05, .42), .105, 3, .4), ((.10, -.10, .42), .100, 4, 2.0), ((-.34, .18, .28), .090, 0, 1.0)): p = ct + B @ np.array(q); i = np.argmin(np.linalg.norm(tv - p, axis=1)); jobs.append((tv[i], tn[i], s, k, turn))
    P, M_, S_, K = [], [], [], []
    for p, n, s, k, turn in jobs:
        al = p @ E; side = np.linalg.norm(p - al * E)
        if side < .165 + .55 * s and al > 0: print('  groomer left out', np.round(p, 2)); continue
        t = unit(np.cross(n, [0, 0, 1.0]) + 1e-3); f = math.cos(turn) * t + math.sin(turn) * np.cross(n, t); P.append(p + n * .010); M_.append(fwd_up(f, n)); S_.append(s); K.append(k)
    for pr, nm in ((body, 'groomers'), (coat, 'groomers_coat')): W.lit.objects.link(W.instances(nm, pr, P, S_, euler(np.array(M_)), K, np.full(len(P), 1.0)))

# ==================================================================== combs overhead
ARCHES = [(5.7, .25, .62, .80), (11.6, -.9, .64, .84), (23.0, 1.2, .62, .80)]      # distance behind her, sideways shift, half width and height as shares of the distance
def arch_path(Y, cx, hw, ht, n=73):
    z0 = float(plateau(math.log(Y), PI / 2)) - .10 * Y; p = along(arch_pts(2 * hw * Y, ht * Y - z0, 16, .22), n); return np.c_[cx + p[:, 0], np.full(n, Y), z0 + p[:, 1]]
def combs(W, M, L6, rng):
    pro, inf = zip(*[hanging(k, L6, a, tall, False) for k, (a, tall) in enumerate(((.0150, 1.15), (.0165, .95), (.0150, 1.40), (.0180, .80)))]); pro = [to_mesh(W, f'comb{k}', g, M, 38) for k, g in enumerate(pro)]; g = Geo(21); H = []
    for n, (Y, cx, hw, ht) in enumerate(ARCHES):
        p = arch_path(Y, cx, hw, ht); w = wob3(p / Y, .011 * Y, 2.2, 70 + n); e_ = np.abs(np.linspace(-1, 1, len(p))); r = Y * (.026 + .030 * e_ ** 5) * (1 + .07 * np.sin(np.arange(len(p)) * 1.3) + .05 * np.sin(np.arange(len(p)) * .47 + n))
        for o, k in ((-.055, 1.0), (.055, .85)): q = p + w * (1 if o < 0 else -1) + [0, o * Y, 0]; g.add(tube(q, r * k, 12, flat=.8), 'wax_old' if o > 0 else 'wax', rnd=.5, a=.36)
        for sd in (0, -1):      # roots that grip the terrace, and pinnacles along the crest
            b_ = p[sd]; [g.add(tube(curve([b_ + [0, 0, .20 * Y], b_ + [.030 * Y * math.cos(q), .030 * Y * math.sin(q), .09 * Y], b_ + [.085 * Y * math.cos(q), .085 * Y * math.sin(q), .0]], 8), Y * np.linspace(.020, .013, 8), 7), 'wax_old', rnd=.5, a=.25) for q in np.arange(7) * TAU / 7 + .3]
        for i in range(13, len(p) - 13, 4): c = p[i] + w[i]; h_ = Y * (.045 + .030 * (i == len(p) // 2) + .012 * ((i // 4) % 2)); g.add(lathe([(h_ * .30, -h_ * .3), (h_ * .24, h_ * .35), (h_ * .31, h_ * .42), (h_ * .13, h_ * .75), (h_ * .03, h_ * 1.3), (.001, h_ * 1.4)], 6), 'wax_new', t=c + [0, 0, r[i] * .8], rnd=.5, a=(.18, .3, 0))
        q = p + w + [0, -.055 * Y, 0]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; a = .0125 * Y; m = int(d[-1] / (S3 * a)); x_ = (np.arange(m) + .5) * S3 * a; tg = unit(np.gradient(q, axis=0))
        for row in (-1, 0, 1):
            u = x_ + (row % 2) * S3 * a / 2; u = u[u < d[-1]]; c = np.stack([np.interp(u, d, q[:, e]) for e in range(3)], -1); T_ = unit(np.stack([np.interp(u, d, tg[:, e]) for e in range(3)], -1)); rr = np.interp(u, d, r); up = unit(np.cross(T_, [0, 1.0, 0])); up = up * np.sign(up[:, 2:] + 1e-9); ang = row * 1.5 * a / rr * 1.12; nn = unit(np.array([0, -1.0, 0]) * .80 * np.cos(ang)[:, None] + up * np.sin(ang)[:, None]); pp = c + np.array([0, -1.0, 0]) * (rr * .80 * np.cos(ang))[:, None] + up * (rr * np.sin(ang))[:, None]; Mz = np.stack([np.cross(T_, nn) * 1.0, T_, nn], -1); Mz[:, :, 0] = unit(np.cross(Mz[:, :, 1], nn)); kd = rng.choice(['seal', 'cap', 'honey', 'empty'], len(u), p=[.45, .25, .18, .12])
            for k_ in np.unique(kd): z_ = kd == k_; g.many(L6[k_][0], pp[z_] + nn[z_] * a * .12, Mz[z_], a * .99, rnd=rng.random(z_.sum()), da=np.c_[rng.uniform(.0, .25, z_.sum()), 0 * u[z_], 0 * u[z_]])
        for i in range(4, len(p) - 4, 3): c = p[i]; g.add(tube([c + w[i] - [0, .055 * Y, 0], c + [0, 0, .012 * Y], c - w[i] + [0, .055 * Y, 0]], Y * .012, 6), 'propolis', rnd=.5)
        for x, s, k, dy, yaw in ((-.40, .30, 0, .0, .22), (-.135, .27, 1, .02, -.08), (.115, .25, 3, -.02, .10), (.375, .34, 2, .0, -.20)):
            x = (x + rng.uniform(-.02, .02)) * Y * (hw / .62) + cx; z = np.interp(x, p[:, 0], p[:, 2]) - .012 * Y; s = s * Y * rng.uniform(.95, 1.06); H.append((x, Y + dy * Y, z, s, yaw + rng.uniform(-.05, .05), (k + n) % 4)); u = np.linspace(-.46, .46, 9) * s      # the comb is glued on with a beard of wax and propolis
            for q in u: c = np.array([x + q * math.cos(yaw), Y + dy * Y + q * math.sin(yaw), 0]); g.add(tube([[c[0], c[1], np.interp(c[0], p[:, 0], p[:, 2])], [c[0], c[1], z - .02 * s]], np.array([.030, .045]) * s * rng.uniform(.7, 1.2), 6), 'propolis' if rng.random() < .35 else 'wax', rnd=.5, a=.4)
    for x, y, z, s, yaw, k in ((-17, 27, 22.0, 13.0, .5, 2), (4, 30.5, 22.5, 12.5, .0, 0), (19, 24.5, 23.0, 14.5, -.55, 1), (-21.5, 20, 23.0, 12.5, .9, 0), (28.5, 9, 24.0, 12.0, -1.2, 3)):      # the old combs of the roof
        x, y, z = .93 * x, .93 * y, .93 * z; H.append((x, y, z, s, yaw, k)); e = np.array([x, y, z]); f = e * 37.2 / np.linalg.norm(e); f[2] = min(f[2], z + 8)
        for q in np.linspace(-.42, .42, 7): c = e + np.array([math.cos(yaw), math.sin(yaw), 0]) * q * s; t = c + [0, 0, 9]; t *= min(1, 37.6 / np.linalg.norm(t)); c *= min(1, 37.6 / np.linalg.norm(c)); g.add(tube(curve([c - [0, 0, .04 * s], (c + t) / 2 + rng.normal(0, .2, 3), t], 7), s * .032 * np.array([1.5, 1.1, .8, .7, .8, 1.0, 1.4]), 8), 'wax_old', rnd=.5, a=.3)
    W.arch_ob = to_mesh(W, 'arches', g, M, 50, False); H = np.array(H); W.hang_ob = W.instances('hanging', pro, H[:, :3], H[:, 3], H[:, 4], H[:, 5].astype(int), rng.uniform(.9, 1.1, len(H))); W.hang = H, inf

# ==================================================================== the wall of the hive, the flower behind it, and the outside of the globe
def merc(am, v0, v1): p = hexgrid(am, 4.6, 0.0); p = p[(np.abs(p[:, 0]) < PI + am * .5) & (p[:, 1] > v0) & (p[:, 1] < v1)]; return p[:, 0], 2 * np.arctan(np.exp(p[:, 1])) - PI / 2
def sph(az, el, r): return np.stack([r * np.cos(el) * np.sin(az), r * np.cos(el) * np.cos(az), r * np.sin(el)], -1)      # az 0 = straight behind her
def hive_wall(W, M, L6, rng):
    E6 = cam_dir(8, 26); n = 18; am = TAU / (3 * n); az, el = merc(am, -.10, 2.4); D = sph(az, el, 1.0); m = (D @ E6 < .12) & (az > -PI) & (az <= PI - .001) & (36.6 * D[:, 2] > 2.2); az, el, D = az[m], el[m], D[m]; v = Wob(80)(D, 2.6) + .9 * ss(.5, -.1, el) - .35 * ss(.6, .2, np.abs(az)) * (el > .25); kd = np.where(v > .55, 1, np.where(v > .10, 2, 0))
    pro = [to_mesh(W, f'light{k}', frame6(k, L6, f), M, 40) for k, f in enumerate((None, 'comb', 'half', None, 'comb', 'half'))]; Mx = np.array([facing(-d) for d in D]); W.wall_ob = W.instances('hive_wall', pro, D * 36.6, 36.6 * am * np.cos(el) * 1.02, euler(Mx), kd + 3 * rng.integers(0, 2, len(kd)), rng.uniform(.82, 1.14, len(kd))); W.wall_ob.visible_shadow = False      # its light falls through the openings cut in the 'gobo'
    g = Geo(31); N = 15      # the petals stand tall behind the city and open low towards the camera, two rings deep
    for k in range(2 * N):
        ring = k // N; a0 = ((k % N) + .5 * ring) / N * TAU - PI + rng.uniform(-.05, .05); a0 = (a0 + PI) % TAU - PI; far = ss(.75, 2.75, abs(a0)); w = rng.uniform(.225, .262); top = (1.24 - .10 * ring) * (1 - far) + (.07 + .13 * ring) * far + rng.uniform(-.07, .07); low = -.50 - .22 * ring
        u, t = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 34), indexing='ij'); prof = (.42 + .58 * ss(.0, .55, t)) * np.sqrt(np.clip(1 - (np.clip(t - .46, 0, 1) / .54) ** 2.4, 0, 1)) + .006; e = low + t * (top - low) - .035 * np.abs(u) ** 3 * t + .012 * np.sin(t * 17 + k) * np.abs(u) ** 2
        r = 39.5 - .62 * ring - .55 * u ** 2 * (1 - .4 * far) - .45 * np.exp(-(u / .10) ** 2) * (1 - t) + .16 * np.sin(t * 23 + 2.1 * k) * np.abs(u) ** 3 - .9 * ss(.82, 1.0, t) * (1 - far); P = sph(a0 + u * w * prof / np.maximum(np.cos(e), .34) * .92 + .05 * np.sin(t * 2.5 + k) * t, e, np.minimum(r, 39.62)); V, F = grid(P); g.add((V, F), 'sky_petal', a=np.c_[(u.ravel() + 1) / 2, t.ravel(), 0 * u.ravel()], rnd=rng.random())
    o = to_mesh(W, 'petals', g, M, 180, False); o.visible_shadow = False
    # below the floor, seen only from outside: the round underside of the comb, and a lip with honey running off it
    n = 42; am = TAU / (3 * n); az, el = merc(am, -2.2, .06); D = sph(az, el, 1.0); m = (az <= PI - .001) & (D @ E6 > -.15); az, el, D = az[m], el[m], D[m]; v = Wob(81)(D, 3.0) + rng.normal(0, .25, len(D)); names = ['seal', 'cap', 'honey', 'empty']; pr = [to_mesh(W, f'under_{q}', Geo().put(L6[q][0]), M) for q in names]; W.instances('underside', pr, D * 38.9, 38.9 * am * np.cos(el) * 1.02, euler(np.array([facing(d) for d in D])), np.where(v > .7, 2, np.where(v > -.2, 0, np.where(v > -1, 1, 3))), rng.uniform(.8, 1.15, len(D)))
    g = Geo(33); a = np.linspace(0, TAU, 181)[:-1]; zz = plateau(np.full(180, math.log(37.0)), a - 0.0) - .2; rr = np.sqrt(38.6 ** 2 - zz ** 2); w = Wob(82)(np.c_[np.cos(a), np.sin(a), 0 * a], 5); P = np.c_[rr * np.cos(a), rr * np.sin(a), zz + .25 * w]; P = np.r_[P, P[:1]]; g.add(tube(P, .62 + .12 * np.r_[w, w[:1]], 10), 'wax', rnd=.5, a=.25)
    for k in range(44): q = rng.uniform(PI * 1.05, TAU * .98); i = int(q / TAU * 180) % 180; L_ = rng.uniform(1.2, 5.5); t = np.linspace(0, 1, 9); d = P[i] + np.outer(t, [0, 0, -L_]); d = d / np.linalg.norm(d, axis=1)[:, None] * 38.95; g.add(tube(d, rng.uniform(.20, .38) * np.array([1.6, 1.1, .8, .7, .65, .7, .9, 1.0, .2]), 8, True), 'honey' if k % 3 else 'wax_new', rnd=rng.random())
    to_mesh(W, 'lip', g, M, 60, False)

# ==================================================================== citizens
def bees(W, M, P, rng):
    spec = [('walk', None), ('walk', 0), ('walk', None), ('walk', 0), ('stand', 0), ('stand', None), ('reach', 0), ('reach', 0), ('fan', 0), ('groom', 0), ('dance', 0), ('fly', None), ('fly', 0), ('fly', None)]; pr = [to_mesh(W, f'bee{k}', worker(600 + k, p, False, l_)[0], M, 50) for k, (p, l_) in enumerate(spec)]; S_, walkers = [], []      # S_: pos, size, matrix, pose
    up = np.array([0, 0, 1.0]); add = lambda p, s, h, k: S_.append((np.asarray(p, float), s, fwd_up([math.cos(h), math.sin(h), 0]), k))
    for k, c, s, r0 in zip(P.kind, P.pos, P.sc, P.rot):
        n = {'comb_h': 2, 'comb_n': 4, 'comb_c': 1, 'comb_p': 2, 'market': 7, 'village': 4, 'works': 4, 'dance': 0, 'vat': 0}.get(k, 0); sz = .47 * s; used = []
        for _ in range(n):
            a = rng.uniform(0, TAU); q = rng.uniform(.18, .70) if k != 'village' else rng.uniform(.72, .82); p = c + np.array([math.cos(a) * q, math.sin(a) * q, .012]) * s
            if any(np.linalg.norm(p - x) < sz * .62 for x in used): continue
            used.append(p); add(p, sz * rng.uniform(.9, 1.1), rng.uniform(0, TAU), int(rng.choice([6, 7, 4, 5, 9] if k == 'comb_n' else [0, 1, 2, 3, 4, 5, 6])))
        if k == 'vat':
            for a in rng.uniform(0, TAU, 2): add(c + np.array([math.cos(a) * .80, math.sin(a) * .80, .345]) * s, sz * .95, a + PI + rng.uniform(-.4, .4), 6)
        if k == 'dance':
            for j in range(13): a = j * TAU / 13 + rng.uniform(-.1, .1); q = .655 + .075 * (j % 3); add(c + np.array([math.cos(a) * q, math.sin(a) * q, .065 + .045 * ((j % 3))]) * s, sz * .9, a + PI + rng.uniform(-.15, .15), int(rng.choice([4, 5, 9])))
            walkers.append((len(S_), 'dance', c + [0, 0, .03 * s], s, r0, rng.uniform(0, TAU))); add(c, sz, 0, 10)
    for c, s, ro in P.bridges:
        if rng.random() < .75: walkers.append((len(S_), 'bridge', c, s, ro[2], rng.uniform(0, TAU))); add(c + [0, 0, .16 * s], .42 * s, ro[2], int(rng.choice([0, 1, 2, 3])))
    for c, s, a in P.gates: e = np.array([-math.sin(a), math.cos(a), 0]); d = np.array([math.cos(a), math.sin(a), 0]); [add(c + e * q * s * .46 + d * .10 * s, .44 * s, a + rng.uniform(-.3, .3), 9 if q > 0 else 4) for q in (-1, 1)]
    for d in P.wards.values():      # a few on the sealed meadows, along the quays and by the lakes
        if d['kind'] == 'meadow':
            for _ in range(7): a = rng.uniform(0, TAU); q = rng.uniform(.2, 1.9); v = wrapped(np.array([[q * math.cos(a), q * math.sin(a), .34 * (1 - (q / 2.6) ** 2) + .05]]), d['ic'], d['jc'], d['z'])[0]; add(v, .45 * RHO * d['r'], rng.uniform(0, TAU), int(rng.choice([0, 1, 4, 6, 7])))
        if d['kind'] == 'lake':
            Q = shrink(ward_outline(), .18)
            for k in rng.choice(len(Q), 5, False): v = wrapped(np.array([[*(Q[k] * .5 + Q[(k + 1) % len(Q)] * .5), .12]]), d['ic'], d['jc'], d['z'])[0]; c = xy(d['lr'], d['th']); add(v, .45 * RHO * d['r'], math.atan2(c[1] - v[1], c[0] - v[0]) + rng.uniform(-.3, .3), int(rng.choice([6, 7, 4])))
    H, inf = W.hang      # crowds on the hanging combs, thickest over the brood and at the growing edge
    for (x, y, z, s, yaw, k) in H:
        I = inf[int(k)]; p = I['p']; m = 46 if s < 5 else 70; q = p[rng.integers(0, len(p), m * 3)]; w = np.exp(-((q[:, 0] * 1.5) ** 2 + (q[:, 1] + .50) ** 2) * 5) + .12; q = q[rng.random(len(q)) < w][:m]; A = rz(yaw); bl = .060
        for X, Z in q: a = rng.uniform(0, TAU); n_ = A @ np.array([0, -1.0, 0]); f = A @ np.array([math.cos(a), 0, math.sin(a)]); S_.append((np.array([x, y, z]) + A @ np.array([X, I['y'](X, Z) - .004, Z]) * s, bl * s * rng.uniform(.9, 1.1), fwd_up(f, n_), int(rng.choice([0, 1, 3, 4, 6, 7]))))
    C = W.path[-40:]; pos = np.array([q[0] for q in S_]); sz = np.array([q[1] for q in S_]); Mx = np.array([q[2] for q in S_]); pk = np.array([q[3] for q in S_]); bad = W.clear(pos, sz * .5) | (np.linalg.norm(pos, axis=1) > 38); sz = np.where(bad, 1e-5, sz); ob = W.instances('bees', pr, pos, sz, euler(Mx), pk, rng.uniform(.8, 1.2, len(pos))); print('  bees', len(pos), flush=True)
    # fliers: every one keeps to its own ring round the throne
    n = 250; r = np.exp(rng.uniform(math.log(3.2), math.log(31), n)); a = rng.uniform(0, TAU, n); hz = plateau(np.log(r), a) + r * (.13 + .40 * rng.random(n) ** 1.6); sf = .052 * r * rng.uniform(.75, 1.15, n); dr = np.where(rng.random(n) < .7, 1, -1); w = dr * rng.uniform(.05, .11, n); fp = rng.uniform(0, TAU, n); A_ = np.linspace(0, TAU, 181); ok = np.ones(n, bool); fk = rng.integers(11, 14, n)
    FRM = [FR[f]['t'] for f in (1290, 1420, 1500, 1570)]
    def where(t): q = a + w * (t - 47); rr = r * (1 + .035 * np.sin(t * .9 + fp)); z = hz + r * .020 * np.sin(t * 1.7 + fp * 2); return np.c_[rr * np.cos(q), rr * np.sin(q), z], q
    for t in np.linspace(43, 53, 21): ok &= ~W.clear(where(t)[0], sf * .8, cone=.17)
    r, a, hz, sf, dr, w, fp, fk = [q[ok] for q in (r, a, hz, sf, dr, w, fp, fk)]
    def fposes(t): p, q = where(t); h = q + dr * PI / 2; b = .22 * np.sin(t * 1.3 + fp); F = np.c_[np.cos(h), np.sin(h), .10 + 0 * h]; U = np.c_[-np.cos(q) * .25 + .1 * b, -np.sin(q) * .25, np.ones(len(q))]; x = unit(np.cross(F, U)); F = unit(F); return p, euler(np.stack([x, F, np.cross(x, F)], -1))
    p, e = fposes(47.0); fo = W.instances('fliers', pr, p, sf, e, fk, rng.uniform(.8, 1.2, len(p))); print('  fliers', len(p), flush=True)
    still = np.array([x[0] for x in walkers] or [0], int); wm = np.isin(pk, (0, 1, 2, 3)) & ~np.isin(np.arange(len(pk)), still) & ~bad & (np.abs(Mx[:, 2, 2]) > .9); wi = np.flatnonzero(wm); wa = rng.uniform(0, TAU, len(wi)); ws = rng.choice((-1, 1), len(wi)) * rng.uniform(.25, .6, len(wi)); e0 = euler(Mx); co = pos.copy()
    def go(fr):
        t = fr['t']; p, e = fposes(t); me = fo.data; me.vertices.foreach_set('co', p.astype('f4').ravel()); me.attributes['i_rot'].data.foreach_set('vector', e.astype('f4').ravel()); me.update()
        c, e = co.copy(), e0.copy(); q = wa + ws * t; rr = sz[wi] * .55; c[wi] = co[wi] + np.c_[np.cos(q) * rr, np.sin(q) * rr, 0 * q]; e[wi, 2] = q + np.sign(ws) * PI / 2 - PI / 2
        for i, kd, o, s, ro, f in walkers:
            if kd == 'dance': u = t * 1.5 + f; v = np.array([.16 * math.sin(2 * u), .33 * math.sin(u), 0]); dv = np.array([.32 * math.cos(2 * u), .33 * math.cos(u), 0]); B = rz(ro); v, dv = B @ v, B @ dv; wg = .30 * math.sin(t * 38) * ss(.75, 1, abs(math.cos(u))); c[i] = o + v * s; e[i] = (0, 0, math.atan2(dv[1], dv[0]) - PI / 2 + wg)
            else: u = .52 * math.sin(t * .35 + f); d = ss(.24, -.24, math.cos(t * .35 + f)); c[i] = o + np.array([math.cos(ro) * u, math.sin(ro) * u, .165 * math.cos(u * 2.45)]) * s; e[i] = (0, 0, ro - PI / 2 + PI * float(d))      # they turn round at the ends, not flip
        me = ob.data; me.vertices.foreach_set('co', c.astype('f4').ravel()); me.attributes['i_rot'].data.foreach_set('vector', e.astype('f4').ravel()); me.update()
    W.movers.append(go)

# ==================================================================== light
def pools(p):
    """Where the sun gets through the hive wall, on the floor: six-sided patches in a broken pattern, and always on the queen."""
    r = np.hypot(*p.T); lr, th = np.log(np.maximum(r, .05)), np.arctan2(p[:, 1], p[:, 0]); s = TAU / 13; i, j = nearest(lr, th, s, .31); cl, ct = s * S3 / 2 * j, s * (i + j / 2) + .31; e = np.zeros(len(p)); dt = (th - ct + PI) % TAU - PI
    for k in range(6): q = k * PI / 3; e = np.maximum(e, np.abs((lr - cl) * math.sin(q) + dt * math.cos(q)))
    v = Wob(91, 8)(np.c_[cl * 1.5, np.cos(ct) * 1.5, np.sin(ct) * 1.5], 1.0); on = (v > .06 + .30 * ss(11, 20, r)) & (e < s / 2 * .91) & (r > 4.4); return on | in_hex(p - np.array([.75, .35]), 2.35) | in_hex(p - np.array([-1.75, -3.95]), .95)
def suns(W):
    """Every object belongs to exactly one light group. An object in two overlapping groups lost all its sunlight in some Blender processes and not in others.
    So the one sun is three lamps that are alike, one for each group: the queen with her court (who also get W7_key), the hanging combs (who also get W7_glow), and all the rest. The whole world throws shadows for all three.
    The shared sun that World.finish makes is left at zero."""
    rest = bpy.data.collections.new('W7_rest'); groups = (W.lit, W.comb_lit, rest); W.groups = groups
    for nm, c in zip(('W7_queensun', 'W7_combsun', 'W7_mainsun'), groups): o = W.link(bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN'))); o.data.color, o.data.energy, o.data.angle = W.sun, W.sun_w, math.radians(.35); o.rotation_euler = (math.radians(W.sun_dir[0]), 0, math.radians(W.sun_dir[1])); o.light_linking.receiver_collection = c; o.light_linking.blocker_collection = W.col
    W.sun_w = 0.0; own = {o.name for c in groups[:2] for o in c.objects}
    def fill(fr):      # the sky dome and the next world's globe exist only after build(), so the rest is gathered here
        for o in W.col.objects:
            if o.type != 'LIGHT' and o.name not in own and o.name not in rest.objects: rest.objects.link(o)
        c = bpy.data.collections.get(f'Shell{W.k + 2}')
        if c is not None and c.name not in rest.children: rest.children.link(c)
    W.movers.append(fill)
def light(W, M, rng):
    nr, nt = 260, 420; lr = np.linspace(math.log(.5), math.log(39), nr); th = np.linspace(0, TAU, nt + 1); A, B = np.meshgrid(lr, th, indexing='ij'); p = xy(A, B).reshape(-1, 2); z = np.where(in_hex(p - C0, RD + .4), floor(p[:, 0], p[:, 1]), plateau(A.ravel(), B.ravel())); Q = np.c_[p, z]; b = Q @ SUN; Q = Q * np.minimum(1, 39.4 / np.linalg.norm(Q, axis=1))[:, None]; b = Q @ SUN; T = Q + SUN * (-b + np.sqrt(np.maximum(b * b - (Q * Q).sum(1) + 39.55 ** 2, 0)))[:, None]; F = grid(T.reshape(nr, nt + 1, 3))[1][0]; mid = p[F].mean(1); F = F[~pools(mid)]; o = to_mesh(W, 'gobo', Geo().add((T, F), 'gobo', rnd=.5), M, 0, False)
    for q in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'): setattr(o, q, False)
    ld = bpy.data.lights.new('W7_key', 'SUN'); ld.color = (1, .85, .62); ld.energy = 1.9; ld.angle = math.radians(14); k = W.key = W.link(bpy.data.objects.new('W7_key', ld)); k.rotation_mode = 'QUATERNION'; k.rotation_quaternion = mathutils.Vector((-KEY).tolist()).to_track_quat('-Z', 'Y'); k.light_linking.receiver_collection = W.lit; k.light_linking.blocker_collection = W.lit      # light thrown back on her from the bright wall at the left
    cb = W.comb_lit = bpy.data.collections.new('W7_combs'); [cb.objects.link(o) for o in (W.hang_ob, W.arch_ob, W.wall_ob)]; ld = bpy.data.lights.new('W7_glow', 'SUN'); ld.color = (1, .97, .72); ld.energy = 4.2; ld.angle = math.radians(5); k = W.link(bpy.data.objects.new('W7_glow', ld)); k.rotation_mode = 'QUATERNION'; k.rotation_quaternion = mathutils.Vector((-unit([-.30, .85, .42])).tolist()).to_track_quat('-Z', 'Y'); k.light_linking.receiver_collection = cb; k.light_linking.blocker_collection = cb      # the sunlit flower behind the combs shines through them
    g = Geo(41); V = cam_dir(-6, 28); sd = unit(np.cross(SUN, V))      # beams, turned to the camera
    for (x, y), w, st in (((.75, .4), 2.1, .85), ((-9, 13), 3.2, 1.0), ((4.5, 19), 4.0, 1.0), ((-3.5, 7.8), 1.7, .8), ((15, 12), 3.6, .7), ((9, 5.5), 2.0, .6)):
        e = np.array([x, y, floor(x, y) if math.hypot(x, y) < 3 else float(plateau(math.log(math.hypot(x, y)), math.atan2(y, x)))]); t = -(e @ SUN) + math.sqrt((e @ SUN) ** 2 - e @ e + 36.0 ** 2); n = 12; q = np.linspace(0, 1, n); c = e + np.outer((1 - q) * t, SUN); P = np.stack([c - sd * w * (.55 + .45 * q)[:, None], c + sd * w * (.55 + .45 * q)[:, None]], 1); v, F = grid(P); g.add((v, F), 'shaft', a=np.stack([np.tile([0., 1.], n), q.repeat(2), np.full(2 * n, st)], 1), rnd=.5)
    o = to_mesh(W, 'shafts', g, M, 180, False); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    suns(W)
