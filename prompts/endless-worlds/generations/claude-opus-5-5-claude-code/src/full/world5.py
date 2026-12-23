"""World 5: the Desert Mandala. Patterns in w5_girih / w5_plan, tiles and plaza in w5_tiles, materials in w5_mats, buildings in w5_kit, mount and people in w5_hero, ground in w5_land.
Debug switches (environment): W5_SKIP=town,desert,plaza,mount,life leaves parts out, W5_SET="sun_w=9,..." overrides the look, W5_CHECK=1 prints the geometry checks, W5_CAM=x,y,z,tx,ty,tz,fov moves the camera."""
from w5_land import *
from w1_props import stall, bush
from w5_tiles import plaza      # w1_kit has another one
import time as _time
ENV = os.environ.get; SKIP = set(ENV('W5_SKIP', '').split(','))
MT = .0055                                  # one town metre, as a share of the distance from the centre
WA = TAU / 8 / MT                           # width of one of the eight wedges, in town metres (143)
def mp(r): return .032 * r * (r / .3) ** -.5      # one metre on the plaza
def town_at(b, a, h=0.0):
    """b metres outwards from the plaza's edge, a metres round. Returns position, metre, angle that turns a front towards the centre."""
    b, a = np.broadcast_arrays(np.asarray(b, float), np.asarray(a, float)); r = RO * np.exp(b * MT); th = a * MT; m = MT * r; return np.stack([r * np.cos(th), r * np.sin(th), land_z(r * np.cos(th), r * np.sin(th)) + h * m], -1), m, th - math.pi / 2
def ring_at(r, th, h=0.0): r, th = np.broadcast_arrays(np.asarray(r, float), np.asarray(th, float)); m = mp(r); return np.stack([r * np.cos(th), r * np.sin(th), plaza_z(r) + h * m], -1), m, th - math.pi / 2

class Bag:
    """Collects placements per kind of part, then hands each kind to W.instances in one go."""
    def __init__(s): s.d = {}
    def put(s, kind, pos, scale, rot, pick=0, tint=1.0):
        pos = np.atleast_2d(pos); n = len(pos)
        if n: s.d.setdefault(kind, []).append((pos, np.broadcast_to(np.asarray(scale, float).reshape(-1, 1) if np.ndim(scale) < 2 else scale, (n, 3)), np.broadcast_to(rot, (n,)), np.broadcast_to(pick, (n,)), np.broadcast_to(tint, (n,))))
    def get(s, kind): return [np.concatenate([np.asarray(q[i], float) for q in s.d[kind]]) for i in range(5)]

# ---------------------------------------------------------------- parts
def shade(seed, w=7.5, d=5.4):
    """A sheet of cloth slung across a market street, on ropes."""
    rng = np.random.default_rng(seed); g = B(seed); u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 7)); sag = rng.uniform(.5, .9); z = 5.0 - sag * (1 - u ** 2) + .16 * np.cos(v * math.pi * 1.5) + .25 * u * rng.uniform(-1, 1); g.add(grid(np.stack([u * w / 2 * .92, v * d / 2 * (1 - .07 * np.abs(u)), z], -1)), 'cloth', rnd=rng.random() if seed % 2 else np.where(np.tile(np.arange(8) % 2, 6), rng.random(), .15))
    for a in (-1, 1):
        for b in (-1, 1): g.add(rod([a * w / 2 * .92, b * d / 2 * .93, 5.05], [a * w / 2 * 1.12, b * d / 2, 5.6], .03, 3), 'wood'); g.add(rod([a * w / 2 * 1.12, b * d / 2, 0], [a * w / 2 * 1.12, b * d / 2, 5.7], .07, 4), 'wood')
    return g
def jet(seed):
    """Fountain in the water ring; unit = the ring group's inner radius."""
    g = Geo(seed); t = np.linspace(0, 1, 7)
    for a in np.arange(7) * TAU / 7: g.add(tube(np.c_[.020 * t * math.cos(a), .020 * t * math.sin(a), .16 * t * (1 - t)], np.linspace(.0011, .0007, 7), 4), 'foam')
    g.add(tube(np.c_[0 * t, 0 * t, .055 * t], np.linspace(.0016, .0005, 7), 5), 'foam'); g.add(lathe([(.0062, -.004), (.0062, .0012), (.0035, .0030), (1e-4, .0032)], 12), 'mbrass'); return g
def banner(seed, H_=9.0):
    """Tall festival banner flying towards +x; waved every frame."""
    g = Geo(seed); rng = np.random.default_rng(seed); g.add(tube([[0, 0, -.5], [0, 0, H_]], [.10, .06], 6), 'wood'); g.add(ball(.2, 8, 5), 'gleaf', t=[0, 0, H_ + .12]); u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 8)); L = rng.uniform(2.6, 3.6); tail = .45 * u * (seed % 2); r = rng.random(); row = np.repeat(np.arange(7), 12); g.add(grid(np.stack([.06 + u * L, 0 * u, H_ - .3 - 3.0 * (.5 + (v - .5) * (1 - tail))], -1)), 'cloth', rnd=np.where((row == 0) | (row == 6), (r + .35) % 1, r)); return g
def oasis(seed, P):
    """A pond with reeds, palms and a well-sweep; about 24 m across."""
    rng = np.random.default_rng(seed); g = B(seed); a = np.linspace(0, TAU, 41)[:-1]; r = 6.5 * (1 + .18 * np.sin(a * 2 + seed) + .10 * np.sin(a * 5 + 2 * seed)); g.add(prism(np.c_[r * np.cos(a) * 1.3, r * np.sin(a)], -1.2, .10), 'pool'); g.add((np.c_[np.r_[r, r * 1.35] * np.cos(np.r_[a, a]) * 1.3, np.r_[r, r * 1.35] * np.sin(np.r_[a, a]), np.r_[0 * r + .14, 0 * r - .6]], [np.c_[np.arange(40), np.arange(40) + 40, (np.arange(40) + 1) % 40 + 40, (np.arange(40) + 1) % 40]]), 'lawn')
    for i in range(16): b = rng.uniform(0, TAU); q = rng.uniform(1.15, 1.9) * 6.5; g.put(tree('palm', 10 + i % 2), np.eye(3) * rng.uniform(.8, 1.3), [q * 1.3 * math.cos(b), q * math.sin(b), 0], rshift=rng.random())
    for i in range(26): b = rng.uniform(0, TAU); leaves(g, [8.4 * math.cos(b) * 1.1, 6.9 * math.sin(b), .5], (.8, .8, .7), 22, .28, str(rng.choice(['olive', 'leaf'])), rng, .9)
    for i in range(7): b = rng.uniform(0, TAU); g.put(P[rng.integers(len(P))], rotz(rng.uniform(0, 6)) * 1.2, [11 * math.cos(b), 9 * math.sin(b), 0], rshift=rng.random())
    return g
def card(mat): return Geo(0).add(grid(np.stack(np.meshgrid(np.linspace(-1, 1, 3), [0.0], np.linspace(0, 1, 4), indexing='ij'), -1)[:, 0].transpose(1, 0, 2)), mat, rnd=.5)
SIZES = [(11, 11), (12, 14), (14, 12), (13, 16), (16, 13), (10, 13), (13, 10), (15, 15), (11, 16), (16, 11), (9, 11), (12, 12)]
def library(W, M):
    P = [person(i, p) for i, p in enumerate(['stand', 'walk', 'stand', 'walk', 'carry', 'stand', 'walk', 'stand', 'carry', 'walk'])]; F = [figure(i, q) for i, q in enumerate(['walk', 'walk', 'stand', 'walk', 'carry', 'walk', 'walk', 'stand', 'carry', 'walk'])]; cam = [camel(i, None, i != 2) for i in range(4)]
    for q in P + F + cam: q.keep = True
    units = [block_pyramid(i) for i in range(3)]; fine = [block_pyramid(10 + i, 4, 2, .016) for i in range(3)]
    G = dict(person=P, figure=F, camel=cam + [camel(10 + i, sit(60 + i), i % 2 == 0) for i in range(2)])
    G['dar'] = [dar(100 + 20 * j + i, w, d, P) for j in range(2) for i, (w, d) in enumerate(SIZES)]; G['bay'] = [bay(i, F) for i in range(8)]; G['vault'] = [vault(i) for i in range(6)]
    G['mosque'] = [mosque(1, 'dturq', P, 0, 'fstar'), mosque(2, 'drib', P, 40, 'fstar2'), mosque(3, 'dcream', P, 0, 'fstar')]; G['wall'] = [wall(0, False), wall(1, True)]; G['gate'] = [gate(5)]; G['canal'] = [canal(0), canal(1)]; G['serai'] = [serai(1, P, cam), serai(2, P, cam)]; G['garden'] = [garden(1, P), garden(2, P)]
    G['tree'] = [cypress(i) for i in range(3)] + [tree('palm', 10 + i) for i in range(2)] + [tree('olive', 30 + i) for i in range(2)]; G['bush'] = [bush(i, 'olive') for i in range(3)]; G['shade'] = [shade(i) for i in range(6)]; G['stall'] = [stall(i, P) for i in range(8)]; G['crowd'] = [crowd(i, 8, 2.6, P) for i in range(6)]
    G['pyr'] = [sierpinski(1, 3, units), sierpinski(2, 4, fine), sierpinski(3, 4, fine, True)]; G['giant'] = [sierpinski(4, 5, fine, True)]; G['mesa'] = [mesa(i) for i in range(5)]; G['tent'] = [tent(i) for i in range(4)]; G['oasis'] = [oasis(i, P) for i in range(3)]
    G['setters'] = [setters(i) for i in range(5)]; G['cutter'] = [cutter(i) for i in range(4)]; G['potter'] = [potter(i, F) for i in range(3)]; G['washers'] = [washers(i, F) for i in range(4)]; G['band'] = [band_(i) for i in range(2)]; G['seated'] = [seated(i) for i in range(4)]; G['dervish'] = [dervish(i) for i in range(5)]; G['dancer'] = [dancer(i) for i in range(12)]
    G['smoke'], G['dust'] = [card('smoke')], [card('dust')]; G['lantern'] = [lantern(0)]; G['jet'] = [jet(0)]; G['banner'] = [banner(i) for i in range(6)]; G['bird'] = [bird(0)]; G['kite'] = [kite(i) for i in range(6)]
    W.size = {k: np.array([g.size for g in G[k]]) for k in ('dar',)}; obs = {k: [(obj5(W, f'{k}{i}', g, M) if isinstance(g, B) else to_mesh(W, f'{k}{i}', g, M)) for i, g in enumerate(v)] for k, v in G.items()}; W.heavy = sorted(((sum(len(o.data.polygons) for o in v), k) for k, v in obs.items()), reverse=True); return obs, {k: len(v) for k, v in G.items()}

# ---------------------------------------------------------------- layout
def lots(rng, r, out):
    b0, b1, a0, a1 = r; h, w = b1 - b0, a1 - a0
    if max(w, h) < 17.5 and (w * h < 235 or rng.random() < .25): out.append(r); return
    c = rng.uniform(.40, .60); gap = rng.choice([.55, .9, 1.5]) if max(w, h) < 45 else 1.8
    if h > w * rng.uniform(.85, 1.15): m = b0 + h * c; lots(rng, (b0, m - gap, a0, a1), out); lots(rng, (m + gap, b1, a0, a1), out)
    else: m = a0 + w * c; lots(rng, (b0, b1, a0, m - gap), out); lots(rng, (b0, b1, m + gap, a1), out)
def quarter(a, b):
    """Neighbours share a plaster: brown, clay, ochre, sand or whitewash, in patches a few streets wide."""
    q = vnoise(a * .030 + 3, b * .034 + 5, 9) + .25 * (vnoise(a * .11, b * .11, 4) - .5); e = np.quantile(q, (.22, .46, .68, .85)); return np.array([.06, .30, .52, .72, .93])[np.searchsorted(e, q)]
M_MOSQ = .0385; AV = 12.5                   # unit per mosque metre; half width of an avenue
def town(W, Bg, N):
    rng = np.random.default_rng(55); L = []; R0 = rng.uniform
    def put(kind, b, a, s=1.0, rot=0.0, pick=None, h=0.0, tint=1.0): p, m, t = town_at(b, a, h); n = len(np.atleast_1d(m)); Bg.put(kind, p, np.atleast_1d(m)[:, None] * (np.ones(3) * np.asarray(s, float).reshape(-1, 1) if np.ndim(s) < 2 else s), np.atleast_1d(t) + rot, rng.integers(0, N[kind], n) if pick is None else pick, tint)
    def folk(b0, b1, a0, a1, n, s=1.25): put('person', R0(b0, b1, n), R0(min(a0, a1), max(a0, a1), n), R0(1.0, 1.15, n) * s, R0(0, TAU, n))
    for k in range(8):
        a0 = k * WA; mid = a0 + WA / 2; lo, hi = a0 + AV, a0 + WA - AV; sl, sr = (lo + mid - 24) / 2, (hi + mid + 24) / 2
        # on the plaza's edge: the mosque, and shops under a double row of arches
        th = mid * MT; r = RO + .085; Bg.put('mosque', [r * math.cos(th), r * math.sin(th), Z_TOWN], M_MOSQ, th - math.pi / 2, [0, 1, 2, 1][k % 4] if k != 1 else 0); n = 5; e = mid - 23.5 - (mid - 23.5 - (a0 + 11.5)) * (np.arange(n) + .5) / n; st = (mid - 23.5 - a0 - 11.5) / n / 6.6
        for q in (e, 2 * mid - e): put('bay', np.full(n, 2.2), q, np.c_[np.full(n, st), np.ones(n), np.full(n, 1.12)])
        # quarters
        for b0, b1, c in ((12, 73, 34), (85.5, 140, 23), (151, 213, 24)):
            for s, x0, x1 in ((sl, lo, mid - c), (sr, mid + c, hi)):
                if b0 > 80: lots(rng, (b0, b1, x0, s - 3.6), L); lots(rng, (b0, b1, s + 3.6, x1), L); v = np.arange(b0 + 3, b1 - 2, 5.6); put('shade', v, np.full(len(v), s), 1.0); v = np.arange(b0 + 2, b1 - 1, 4.6); [put('stall', v + R0(-.5, .5, len(v)), np.full(len(v), s + q * 2.5), .82, q * math.pi / 2) for q in (-1, 1)]; folk(b0, b1, s - 1.4, s + 1.4, 60)
                else: lots(rng, (b0, b1, x0, x1), L)
        v = np.array([62.0, 100, 128, 170, 200]); put('dust', v, a0 + R0(-3, 3, 5), np.c_[R0(9, 15, 5), np.ones(5), R0(5, 9, 5)]); put('smoke', R0(90, 205, 4), R0(lo, hi, 4), np.c_[np.full(4, 2.6), np.ones(4), R0(9, 15, 4)], h=6.0)
        put(('garden', 'serai')[k % 2], 112.7, mid, 1.0, 0.0, (k // 2) % 2); g = 182.0; p, m, t = town_at(g, mid); Bg.put('pyr', p - [0, 0, .02], 2.75, t, [2, 1][k % 2])
        for q in np.arange(16) * TAU / 16: put('tree', g + 23.5 * math.cos(q) * min(1, 1 / max(abs(math.cos(q)), abs(math.sin(q)))) * .98, mid + 23.0 * math.sin(q) * min(1, 1 / max(abs(math.cos(q)), abs(math.sin(q)))) * .98, R0(.8, 1.1), 0, 3 + int(q * 9) % 2)
        folk(g - 24, g + 24, mid - 24, mid + 24, 70); [put('tent', g + dx, mid + dy, .9, R0(0, 6)) for dx, dy in ((-21.5, -14), (-21.5, 12))]
        # covered market rings (the inner one leaves room for the domed hall), the two streets beside them, the great avenues with their water
        v = np.arange(lo + 3.5, hi - 3, 7.02); v1 = v[np.abs(v - mid) > 17.5]; [put('vault', np.full(len(q), b), q) for b, q in ((79.5, v1), (145.5, v))]; [folk(b, b + 2.0, lo, hi, 60) for b in (73.6, 83.4, 140.3, 149.4)]
        v = np.arange(14.0, 213, 12.0); put('canal', v, np.full(len(v), a0), 1.0, 0.0, (np.arange(len(v)) % 3 == 1).astype(int)); v = np.arange(12.5, 214, 6.0); [put('tree', v, a0 + s * 8.9, R0(.85, 1.1, len(v)), R0(0, 6, len(v)), np.where(np.arange(len(v)) % 2, 3 + rng.integers(0, 2, len(v)), rng.integers(0, 3, len(v)))) for s in (-1, 1)]; [folk(10, 214, a0 + s * 5.6, a0 + s * 7.6, 90) for s in (-1, 1)]; [folk(10, 214, a0 + s * 10.2, a0 + s * 12, 60) for s in (-1, 1)]; folk(8.5, 12, lo, hi, 10); v = np.arange(22, 210, 24.0); [put('banner', v, a0 + s * 10.4, 1.0, 0.0) for s in (-1, 1)]
        # city wall
        ws = (WA - 21) / 9; e = a0 + 10.5 + ws * (np.arange(9) + .5); put('wall', np.full(9, 218.5), e, np.c_[np.full(9, ws / 14.2), np.ones(9), np.full(9, 1.1)], 0.0, np.arange(9) % 2); put('gate', 214.5, a0, 1.0); folk(225, 240, a0 - 14, a0 + 14, 40)
    L = np.array(L); h, w = L[:, 1] - L[:, 0], L[:, 3] - L[:, 2]; b, a = (L[:, 0] + L[:, 1]) / 2, (L[:, 2] + L[:, 3]) / 2; D = W.size['dar']; small = np.minimum(h, w) < 6.8; C = np.abs(np.log(w[:, None] / D[None, :, 0])) + np.abs(np.log(h[:, None] / D[None, :, 1])); C2 = np.abs(np.log(h[:, None] / D[None, :, 0])) + np.abs(np.log(w[:, None] / D[None, :, 1])); C = np.stack([C, C2], -1) + .35 * rng.random((len(L), len(D), 2)); q = C.reshape(len(L), -1).argmin(1); pk, turn = q // 2, q % 2
    sx, sy = np.where(turn, h, w) / D[pk, 0], np.where(turn, w, h) / D[pk, 1]; big = ~small; put('dar', b[big], a[big], np.c_[sx, sy, np.clip(np.sqrt(sx * sy), .8, 1.1) * R0(.95, 1.35, len(L))][big], (turn * math.pi / 2 + math.pi * rng.integers(0, 2, len(L)))[big], pk[big], tint=quarter(a, b)[big]); put('tree', b[small], a[small], R0(.8, 1.15, small.sum()), R0(0, 6, small.sum()), rng.integers(3, 7, small.sum())); W.n_houses = int(big.sum())

def desert(W, Bg, N, M, obs):
    rng = np.random.default_rng(77); R0 = rng.uniform
    for i, (r, deg, base) in enumerate(SITES): th = math.radians(deg); x, y = r * math.cos(th), r * math.sin(th); Bg.put('giant' if i == 0 else 'pyr', [x, y, float(land_z(x, y)) - .012 * base], base, 0.0 if i == 0 else R0(-.25, .25), 0 if i == 0 else [1, 1, 2, 1, 0][i % 5] if i < 9 else [0, 1][i % 2])
    far = lambda x, y, pad: np.min([np.hypot(x - r * math.cos(math.radians(d)), y - r * math.sin(math.radians(d))) / (b * .72) for r, d, b in SITES], 0) > pad
    for i, d in enumerate((-35, -80, -100, -148, 3, 30, 178, 152, 70, 110)):      # water, palms, a few houses and the tents of those passing through
        r = (17.2, 16.8, 24.5, 17.0, 22.5, 24.0, 23.5, 24.5, 15.9, 15.9)[i]; th = math.radians(d); x, y = r * math.cos(th), r * math.sin(th); m = MT * r; Bg.put('oasis', spot(x, y, .012 * m), m, R0(0, 6), i % N['oasis'])
        for j in range(7): q = R0(0, TAU); e = R0(19, 30) * m; px, py = x + e * math.cos(q), y + e * math.sin(q); (far(px, py, 1.0) and math.hypot(px, py) > 15.4) and Bg.put('dar' if j < 4 else 'tent', spot(px, py, -.3 * m if j < 4 else 0), m * R0(.9, 1.2), q + math.pi / 2 * rng.integers(0, 4), rng.integers(0, N['dar' if j < 4 else 'tent']))
    n = 900; r = 15.2 * (38 / 15.2) ** rng.random(n); th = R0(0, TAU, n); x, y = r * np.cos(th), r * np.sin(th); _, c = land_z(x, y, True); k = (vnoise(x * .5 + 50, y * .5 + 50, 7) > .52) & (c < .35) & far(x, y, 1.1); Bg.put('bush', spot(x[k], y[k]), (MT * r * R0(.5, 1.2, n))[k], R0(0, 6, k.sum()), rng.integers(0, N['bush'], k.sum()))
    for d in np.linspace(-22, 202, 17): d = math.radians(d + R0(-3, 3)); s = R0(2.6, 4.2); r = 38.9 - .70 * s; x, y = r * math.cos(d), r * math.sin(d); far(x, y, 1.0) and Bg.put('mesa', [x, y, float(land_z(x, y)) - .10 * s], [[s, s, s * R0(.9, 1.7)]], R0(0, 6), rng.integers(0, N['mesa']))
    # caravans: long files that leave by the gates and follow the hollows between the dunes
    W.files = [(*f, rng.integers(0, N['camel'], f[5])) for f in FILES]
    W.file_of = np.repeat(np.arange(len(FILES)), [f[5] for f in FILES]); W.in_file = np.concatenate([np.arange(f[5]) for f in FILES]); P, s, rot = caravan(W, 0.0); W.cv = W.instances('caravan', obs['camel'], P, s, rot, np.concatenate([f[6] for f in W.files]))
SITES = [(26, 90, 18), (20.5, 50, 6.4), (20.2, 131, 6.0), (18.6, 14, 5.0), (19.2, 168, 5.4), (18.8, -22, 4.8), (19.2, -160, 5.0), (20.5, -58, 4.4), (20.5, -124, 4.6), (29, 43, 8.4), (29.5, 139, 9.0), (27.5, 18, 7.0), (28.5, 161, 7.4), (28.5, -8, 6.6), (28.5, -173, 6.8), (29.5, -40, 6.2), (29.5, -141, 6.2), (34.2, 61, 6.6), (34.2, 121, 6.4)]
# gate, bend, wobble, phase, start, camels: routes searched to stay clear of pyramids, ponds and each other for the whole shot
FILES = [(1, -1.091, .067, 3.3, 15.51, 12), (3, .789, .049, 5.09, 15.81, 13), (4, .654, .095, 2.25, 17.73, 19), (0, -.734, .058, 5.73, 15.77, 19), (7, -1.099, .093, 2.42, 18.63, 19), (5, .338, .086, 2.09, 18.52, 19), (6, -.382, .097, .14, 18.51, 19), (6, -.763, .057, 1.8, 16.56, 19)]
def caravan(W, t):
    """Camels in file, the leader furthest out. One value per camel: place, metre, heading."""
    g, bend, amp, ph, r0, n = (np.array([f[q] for f in W.files], float)[W.file_of] for q in range(6)); r = r0 * np.exp(.027 * (t * .40 + n - 1 - W.in_file)); f = lambda r: g * TAU / 8 + bend * np.log(r / 15) + amp * (np.sin(np.log(r / 15) * 9 + ph) - np.sin(ph)); xy = lambda r: np.c_[r * np.cos(f(r)), r * np.sin(f(r))]; a = xy(r); d = xy(r * 1.01) - a; return spot(a[:, 0], a[:, 1]), MT * r * 1.22, np.arctan2(d[:, 1], d[:, 0]) + math.pi / 2

def life(W, Bg, N, obs):
    """People of the plaza, ring by ring. Every quiet ring has one thing going on, so each distance has its own picture."""
    rng = np.random.default_rng(66); R0 = rng.uniform; mid_ = lambda k, f=.5: RI * GQ ** k * math.exp(U_C[0] + (U_C[1] - U_C[0]) * f)
    def put(kind, r, th, s=1.0, rot=0.0, pick=None, h=0.0): p, m, t = ring_at(r, th, h); n = len(np.atleast_1d(m)); Bg.put(kind, p, np.atleast_1d(m * s), np.atleast_1d(t + rot), rng.integers(0, N[kind], n) if pick is None else pick)
    def folk(r0, r1, n, s=1.2, a0=0.0, a1=TAU): put('figure', R0(r0, r1, n), R0(a0, a1, n), R0(.95, 1.1, n) * s, R0(0, TAU, n))
    for i, (g, h) in enumerate(GAPS):      # beside the mount: the last tiles going in
        for j, q in enumerate((-.56, .56) if h > .16 else (0,)): th = g + q * h * 1.1; r = .279; p = [r * math.cos(th), r * math.sin(th), ZF + .0004]; Bg.put('setters', p, mp(r) * 1.42, th - math.pi / 2, (2 * i + j) % N['setters'])
    a = np.arange(12) * TAU / 12 + .13; put('cutter', mid_(0, .62), a[::2], 1.1); put('setters', mid_(0, .45), a[1::4], 1.0, math.pi / 2); folk(mid_(0, .1), mid_(0, .9), 16)
    n = 48; a = np.arange(n) * TAU / n; k = np.arange(n) % 12 == 5; put('band', mid_(1, .60), a[k], 1.25); W.dv = dict(p=ring_at(mid_(1, .42), a[~k])[0], s=mp(mid_(1)) * 1.6, n=(~k).sum()); W.dv['ob'] = W.instances('dervishes', obs['dervish'], W.dv['p'], W.dv['s'], a[~k], rng.integers(0, N['dervish'], W.dv['n'])); e = (np.arange(24) + .5) * TAU / 24; put('seated', mid_(1, .93), e, 1.1); folk(mid_(1, .9), mid_(1, 1.0), 20)
    a = np.arange(24) * TAU / 24 + .07; put('washers', mid_(2, .5), a[::4], 1.05); put('potter', mid_(2, .5), a[2::4], 1.1); p, m, t = ring_at(mid_(2, .5), a[2::4]); m = m * 1.1; q = np.c_[2.0 * np.cos(t) - .9 * np.sin(t), 2.0 * np.sin(t) + .9 * np.cos(t), 0 * t + 1.6] * m[:, None]; Bg.put('smoke', p + q, np.c_[m * 2.0, m, m * 8.0], 0.0); put('cutter', mid_(2, .5), a[1::4], 1.15); put('washers', mid_(2, .5), a[3::8], 1.05); put('seated', mid_(2, .5), a[7::8], 1.1); folk(mid_(2, .05), mid_(2, .95), 60)
    W.dance = []
    for f, sg in ((.34, 1), (.70, -1)): r = mid_(3, f); s = mp(r) * 1.28; n = int(TAU * r / (s * 1.55)); W.dance.append(dict(r=r, s=s, n=n, w=sg * .085, z=float(plaza_z(r)), ob=W.instances(f'dance{sg}', obs['dancer'], np.zeros((n, 3)), s, np.zeros(n), rng.integers(0, N['dancer'], n))))
    a = (np.arange(8) + .5) * TAU / 8; put('band', mid_(3, 1.0), a, 1.2); folk(mid_(3, 1.02), mid_(3, 1.12), 110); folk(mid_(3, -.12), mid_(3, 0), 60)
    n = 44; r = mid_(4, .22); W.parade = dict(r=r, n=n, s=mp(r) * 1.05, z=float(plaza_z(r)), a=np.arange(n) * TAU / n + .03 * rng.normal(0, 1, n)); W.parade['ob'] = W.instances('parade', obs['camel'], np.zeros((n, 3)), W.parade['s'], np.zeros(n), rng.choice([0, 1, 4, 5, 3], n)); a = np.arange(48) * TAU / 48; k = np.arange(48) % 6 < 4; a = a[k] + R0(-.01, .01, k.sum()); put('stall', mid_(4, .78), a, 1.12, math.pi); folk(mid_(4, .42), mid_(4, .66), 240); put('crowd', mid_(4, .55), R0(0, TAU, 26), 1.15, R0(0, 6, 26)); folk(mid_(4, 1.1), 4.25, 160); a = (np.arange(48) + .5) * TAU / 48; put('banner', np.full(48, 4.22), a, .95, -(a - math.pi / 2))
    J = []      # fountains
    for k in range(1, NG): a = np.arange(NS) * SA; r = RI * GQ ** k * math.exp(U_W[0] + .42 * (U_W[1] - U_W[0])); J.append(np.c_[r * np.cos(a), r * np.sin(a), np.full(NS, floor_of(k) - .003 * RI * GQ ** k), np.full(NS, RI * GQ ** k), np.full(NS, k)])
    J = np.concatenate(J); W.jets = dict(s=J[:, 3], k=J[:, 4], ob=W.instances('jets', obs['jet'], J[:, :3], J[:, 3], np.zeros(len(J))))

def footprint(ob):
    """Centre and half size of a part on the ground (below head height), in its own metres."""
    v = np.empty(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v = v[v[:, 2] < 1.9][:, :2]; return np.r_[(v.min(0) + v.max(0)) / 2, (v.max(0) - v.min(0)) / 2]
def settle(W, Bg, obs):
    """Nobody stands inside a stall, a drum carpet or a neighbour: whoever does walks round the ring to a free place."""
    rng = np.random.default_rng(67); F = {}; wet = [RI * GQ ** k * math.exp(u) for k in range(NG) for u in (U_W[0] - .004, U_W[1] + .004)]; fp = lambda k: F.setdefault(k, np.array([footprint(o) for o in obs[k]]))
    def rects(p, s, r, f): c, q = np.cos(r), np.sin(r); return np.c_[p[:, 0] + s * (c * f[:, 0] - q * f[:, 1]), p[:, 1] + s * (q * f[:, 0] + c * f[:, 1]), s * f[:, 2], s * f[:, 3], c, q]
    R_ = []
    for k in Bg.d:
        if k in ('figure', 'crowd', 'smoke', 'dust', 'banner'): continue
        p, s, r, pk, _ = Bg.get(k); i = np.hypot(p[:, 0], p[:, 1]) < 4.29; i.any() and R_.append(rects(p[i], s[i, 0], r[i], fp(k)[pk[i].astype(int)]))
    d = W.dv; R_.append(np.c_[d['p'][:, :2], np.full((d['n'], 2), .95 * d['s']), np.ones(d['n']), np.zeros(d['n'])]); R_ = np.concatenate(R_); par = W.parade['r'], W.parade['s'] * 1.1; moved = lost = 0
    for kind, pad in (('crowd', .25), ('figure', .12)):
        p, s, r, pk, ti = [a.copy() for a in Bg.get(kind)]; f = fp(kind)[pk.astype(int)]; ok = np.ones(len(p), bool); rad = s[:, 0] * (np.hypot(f[:, 2], f[:, 3]) if kind == 'crowd' else np.minimum(np.maximum(f[:, 2], f[:, 3]), .42)); q = np.c_[np.hypot(p[:, 0], p[:, 1]), np.arctan2(p[:, 1], p[:, 0])]
        for i in range(len(p)):
            rh, th = q[i]; m = s[i, 0]; th0 = th
            for t in range(60):
                x, y = rh * math.cos(th), rh * math.sin(th); dx, dy = x - R_[:, 0], y - R_[:, 1]; a = np.abs(dx * R_[:, 4] + dy * R_[:, 5]) - R_[:, 2]; b = np.abs(dy * R_[:, 4] - dx * R_[:, 5]) - R_[:, 3]; gap = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0); free = gap.min() > rad[i] + pad * m and abs(rh - par[0]) > par[1] + rad[i] and not any(wet[j] - rad[i] < rh < wet[j + 1] + rad[i] for j in range(0, 2 * NG, 2))
                if free: break
                th = th0 + rng.normal(0, .02 + .05 * t); rh = q[i, 0] * math.exp(rng.normal(0, .004 * min(t, 8)))
            if not free: ok[i] = False; lost += 1; continue
            moved += t > 0; p[i, :2] = x, y; p[i, 2] = plaza_z(rh); R_ = np.r_[R_, [[x, y, rad[i] * .8, rad[i] * .8, 1, 0]]]
        Bg.d[kind] = [(p[ok], s[ok], r[ok], pk[ok], ti[ok])]
    return f'moved {moved}, no room for {lost}'

def air(W, N, obs):
    """Hawks turning over the town, kites from the roofs; none of them ever in front of the tile."""
    rng = np.random.default_rng(88); R0 = rng.uniform; n = 60; r = 1.4 * (30 / 1.4) ** rng.random(n); th = R0(0, TAU, n); h = r * R0(.10, .26, n) + .16; p = np.c_[r * np.cos(th), r * np.sin(th), h]; ok = ~W.clear(p, r * .05, .16); p, r = p[ok], r[ok]; n = len(p); W.kites = dict(p=p, s=MT * r * R0(1.5, 2.2, n) * np.where(r < 4.3, 2.2, 1), a=R0(0, 6, n)); tilt = np.c_[np.full(n, -.9), R0(-.3, .3, n), np.full(n, -math.pi / 2) + R0(-.4, .4, n)]; W.kites['ob'] = W.instances('kites', obs['kite'], p, W.kites['s'], tilt, rng.integers(0, N['kite'], n))
    n = 46; r = 1.8 * (30 / 1.8) ** rng.random(n); th = R0(0, TAU, n); c = np.c_[r * np.cos(th), r * np.sin(th), r * R0(.14, .34, n) + .16]; ok = ~W.clear(c, r * .09, .16); c, r = c[ok], r[ok]; n = len(c); W.hawks = dict(c=c, r=r * R0(.03, .07, n), s=MT * r * R0(1.7, 2.4, n) * np.where(r < 4.3, 2.0, 1), a=R0(0, 6, n), w=R0(.35, .6, n) * rng.choice([-1, 1], n)); W.hawks['ob'] = W.instances('hawks', obs['bird'], c, W.hawks['s'], np.zeros((n, 3)))

# ---------------------------------------------------------------- movement
def move(ob, P=None, rot=None, sc=None):
    me = ob.data
    if P is not None: me.vertices.foreach_set('co', np.asarray(P, 'f4').ravel())
    if rot is not None: rot = np.asarray(rot, 'f4'); rot = np.c_[np.zeros((len(rot), 2), 'f4'), rot] if rot.ndim == 1 else rot; me.attributes['i_rot'].data.foreach_set('vector', rot.astype('f4').ravel())
    if sc is not None: me.attributes['i_scale'].data.foreach_set('vector', np.asarray(sc, 'f4').ravel())
    me.update()
def waver(obs):
    out = []
    for i, o in enumerate(obs): q = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', q); out.append((o.data, q.reshape(-1, 3), i * 1.7))
    return out
def pulse(b):
    """0 to 1 on the beat, but swelling over a fifth of it and sinking slowly: the raw beat value jumps in one frame."""
    out = 0.0
    for j in range(5): x = b % 1 + j; s = min(1.0, x / .24); out += s * s * (3 - 2 * s) * math.exp(-1.9 * max(x - .24, 0))
    return min(1.0, out / 1.18)
def make_tick(W, obs):
    fl = waver(obs['banner'])
    def tick(fr, u):
        t = fr['t'] - 30.0; bt = fr['beats']
        for v in W.times: v.outputs[0].default_value = t
        for v in getattr(W, 'opens', []): v.outputs[0].default_value = 0.0
        for me, q, ph in fl:
            x = np.clip(q[:, 0] - .12, 0, None); w = q.copy(); w[:, 1] += .15 * x * np.sin(2.1 * q[:, 0] - 7.5 * t + ph) + .05 * x * np.sin(4.7 * q[:, 0] - 11 * t + 2 * ph + q[:, 2]); w[:, 2] -= .05 * x * x + .04 * x * np.sin(1.9 * q[:, 0] - 7.5 * t + ph + 1); me.vertices.foreach_set('co', w.ravel()); me.update()
        if hasattr(W, 'dv'): d = W.dv; n = d['n']; move(d['ob'], rot=np.arange(n) * 2.4 + t * TAU * .50)
        for d in getattr(W, 'dance', []): a = np.arange(d['n']) * TAU / d['n'] + d['w'] * t; hop = np.abs(np.sin(math.pi * (bt + .5 * (np.arange(d['n']) % 2)))) * .13 * d['s']; move(d['ob'], np.c_[d['r'] * np.cos(a), d['r'] * np.sin(a), d['z'] + hop], a - math.pi / 2)
        if hasattr(W, 'parade'): d = W.parade; a = d['a'] + .030 * t; move(d['ob'], np.c_[d['r'] * np.cos(a), d['r'] * np.sin(a), d['z'] + .012 * d['s'] * np.sin(t * 5 + d['a'] * 31)], a + math.pi)
        if hasattr(W, 'jets'): d = W.jets; k = .78 + .40 * pulse(bt) + .06 * np.sin(t * 3 + d['k'] * 2); move(d['ob'], sc=np.c_[d['s'], d['s'], d['s'] * k])
        if hasattr(W, 'cv'): P, s, r = caravan(W, t); move(W.cv, P, r)
        if hasattr(W, 'kites'): d = W.kites; s = d['s'][:, None]; move(d['ob'], d['p'] + s * np.c_[1.6 * np.sin(t * .9 + d['a']), 2.2 * np.sin(t * .7 + 2 * d['a']), 1.2 * np.sin(t * 1.3 + 3 * d['a'])])
        if hasattr(W, 'hawks'): d = W.hawks; a = d['a'] + d['w'] * t; move(d['ob'], d['c'] + np.c_[d['r'] * np.cos(a), d['r'] * np.sin(a), .1 * d['r'] * np.sin(a * 2)], np.c_[0 * a, -.35 * np.sign(d['w']), a + np.where(d['w'] > 0, math.pi, 0)])
        if ENV('W5_CAM'): cam_override(W)
    return tick
def cam_override(W):
    q = [float(a) for a in ENV('W5_CAM').split(',')]; p, t = np.array(q[:3]), np.array(q[3:6]); f = (t - p) / np.linalg.norm(t - p); rt = np.cross(f, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, f); c = bpy.context.scene.camera; c.matrix_world = mathutils.Matrix.Translation(p) @ mathutils.Matrix(np.c_[rt, up, -f].tolist()).to_4x4(); c.data.angle = math.radians(q[6]); c.data.dof.use_dof = False; c.data.clip_start = np.linalg.norm(t - p) * .01

# ---------------------------------------------------------------- build
TALL = dict(mosque=44, gate=26, wall=14, vault=8, dar=14, bay=12, garden=12, serai=14, tree=11, banner=9.5, pyr=.82, giant=.82, mesa=.6, oasis=12); WIDE = dict(mosque=24, gate=12, wall=7, dar=8, garden=20, serai=20, pyr=.62, giant=.62, mesa=.6, oasis=13, canal=6)
def keep(W, kind, p, s):
    H, rad = TALL.get(kind, 2.6), WIDE.get(kind, 2.0); m = s[:, 0]; top = p + np.c_[0 * m, 0 * m, s[:, 2] * H]; ok = (np.linalg.norm(p, axis=1) < 39.3) & (np.linalg.norm(top, axis=1) < 39.3)
    for h in (.1, .55, 1): ok &= ~W.clear(p + (top - p) * h, np.minimum(rad * m, .10 * np.hypot(p[:, 0], p[:, 1])), .04)
    return ok
def build():
    t0 = _time.time(); say = lambda *a: print('  w5', *a, f'{_time.time() - t0:.1f}s', flush=True)
    look = dict(horizon='d8b98a', haze_len=150, haze_max=.38, sky='clear', sky_rot=3.14, sky_strength=.56, sky_tint=(.80, .99, 1.16), sun_dir=(61, -70), sun=(1, .83, .55), sun_w=11.5, aperture=.0005, exposure=-.02); look.update(eval(f"dict({ENV('W5_SET', '')})")); W = World(4, 'Desert mandala', **look); import w5_land; w5_land.PADS[:] = [(r * math.cos(math.radians(d)), r * math.sin(math.radians(d)), b) for r, d, b in SITES]
    M = make5(W); say('materials'); obs, N = library(W, M); say('library', [(k, n) for n, k in W.heavy[:9]], 'all', sum(n for n, _ in W.heavy)); Bg = Bag()
    if 'plaza' not in SKIP: plaza(W, M); say('plaza')
    if 'mount' not in SKIP:
        ob = to_mesh(W, 'mount', mount(), M, 40, proto=False); ob.scale = (U5,) * 3; T = star_band(); lr = math.log(RI); T.P = [p - [lr, 0] for p in T.P]
        for q in range(4): pr = tile_mesh(W, f'band{q}', T, M, seed=90 + q, keep=lambda c, q=q: not unfinished((c[0] + lr, c[1] + q * TAU / 4)), grout=(STAR_U[0] - lr, STAR_U[1] - lr + .002, 0, TAU / 4, -.0030)); W.instances(f'bandq{q}', [pr], [[0, 0, ZF]], RI, [q * TAU / 4])
        say('mount')
    ground(W, M); say('ground')
    if 'town' not in SKIP: town(W, Bg, N); say('town', W.n_houses)
    if 'desert' not in SKIP: desert(W, Bg, N, M, obs); say('desert')
    if 'life' not in SKIP: life(W, Bg, N, obs); say('crowd', settle(W, Bg, obs)); air(W, N, obs)
    tot = 0
    for kind in Bg.d:
        p, s, r, k, ti = Bg.get(kind); ok = keep(W, kind, p, s); tot += int(ok.sum()); lost = len(ok) - int(ok.sum())
        if kind == 'banner': r = .25 * np.sin(p[:, 0] * 9 + p[:, 1] * 5)      # cloth flies with the wind, whichever way the pole faces
        if kind in ('smoke', 'dust'): r = np.c_[np.full(len(p), math.radians(-36)), 0 * r, np.full(len(p), math.radians(-12))]      # cards lean back to face the camera
        if lost and kind in ('mosque', 'pyr', 'giant', 'gate', 'garden', 'serai'): print('  w5 dropped for the camera:', kind, lost)
        ok.any() and W.instances(kind, obs[kind], p[ok], s[ok], r[ok], k[ok].astype(int), ti[ok])
    W.tick.append(make_tick(W, obs)); say('instances', tot)
    if ENV('W5_CHECK'): import w5_check; W.tick[-1](FR[1030], .5); w5_check.run(W)
    return W
