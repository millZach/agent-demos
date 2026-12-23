"""World 8 helper: ships, stations, docks, wheel habitats, the ring world and the half-built shell. Everything is built from w8_kit.P and returned as a part."""
from w8_kit import *

def hull(p, X, S, size, dens, seed, accent=None, h=(.015, .13), skip=.008, gr=.8, sides=None):
    """Plate a lofted hull and dress it. dens = small parts per unit of area."""
    X, S = np.asarray(X, float), np.asarray(S, float); L = p.loft(X, S); pans = []
    for j, Q in enumerate(L):
        ar = .5 * np.linalg.norm(np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]), axis=1); Q = Q[ar > 1e-4]; ar = ar[ar > 1e-4].sum()
        if not len(Q): continue
        pan = p.panels(Q, size * 1.35, 'hull', h, accent=accent, seed=seed * 50 + j, skip=skip); p.greeble(pan, ar * dens * .20, gr * .95, tall=.26, seed=seed * 50 + j + 25); pans.append(pan)
    p.caps(X, S); return pans

def skin(X, S, x, z):
    """Half width of a lofted hull at station x and height z."""
    i = int(np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2)); f = (x - X[i]) / (X[i + 1] - X[i]); Q = np.asarray(S[i]) * (1 - f) + np.asarray(S[i + 1]) * f; best = 0.0
    for a, b in zip(Q, np.roll(Q, -1, 0)):
        if min(a[1], b[1]) <= z <= max(a[1], b[1]) and abs(b[1] - a[1]) > 1e-6: best = max(best, a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
    return best
def belt(p, X, S, z, x0, x1, gap, w, hh, lit, off=.10):
    """Rows of windows lying on both sides of a lofted hull, following its taper."""
    cut = [x0] + [x for x in X if x0 < x < x1] + [x1]
    for a, b in zip(cut[:-1], cut[1:]):
        ya, yb = skin(X, S, a, z), skin(X, S, b, z); fz = (skin(X, S, a, z + .2) - skin(X, S, a, z - .2)) / .4; n = max(int((b - a) / gap), 1)
        for y in (-1, 1): N = unit(np.array([-(yb - ya) / (b - a), y, -fz])); p.windows(np.array([a, y * ya, z]) + N * off, np.array([b, y * yb, z]) + N * off, N, n, w, hh, lit)

def cruiser(seed=1, det=1.0):
    """Long armoured hull with an engine block, side pods, a bridge tower, turrets and an orange band: 100 long."""
    p = P(seed); r = np.random.default_rng(seed); acc = lambda C: ((np.abs(C[:, 2] - 1.3) < .75) & (C[:, 0] > -20) & (C[:, 0] < 38)) | ((np.abs(C[:, 0] - 26) < 1.6) & (C[:, 2] > 0))
    X = [-34, -30, -12, 10, 30, 43, 50]; S = [octo(15, 11), octo(16, 12), octo(15, 11.5), octo(13.5, 10), octo(10.5, 7.6, z=-.3), octo(6, 4.4, z=-.8), octo(2.6, 1.6, z=-1.2)]; hull(p, X, S, 2.6 / det, 1.5 * det, seed, acc)
    hull(p, [-50, -48, -36, -33], [octo(17, 13), octo(19, 15), octo(19, 15), octo(15, 11)], 2.4 / det, 1.5 * det, seed + 1)
    for x0, x1 in ((-29, -17.4), (-16.6, -4.4), (-3.6, 8.6), (9.4, 21.6), (22.4, 33.6)):      # a belt of great armour slabs down each flank, and a raised deck along the back
        for y in (-1, 1):
            a, b = skin(X, S, x0, .4), skin(X, S, x1, .4); A, B_ = np.array([x0, y * a, .35]), np.array([x1, y * b, .35]); u = unit(B_ - A); nrm = unit(np.cross([0, 0, 1.0], u) * 1.0); nrm = nrm if nrm[1] * y > 0 else -nrm; w = np.cross(nrm, u); p.boxes([(A + B_) / 2 + nrm * .20], (np.linalg.norm(B_ - A) / 2, 1.25, .34), 'hull', np.stack([u, w, nrm], -1), .93)
    for x0, x1, w, z in ((-9, 6, 2.7, 5.45), (7, 18, 2.2, 4.95), (19, 29, 1.7, 4.35)): p.boxes([[(x0 + x1) / 2, 0, z]], ((x1 - x0) / 2, w, .55), 'hull', None, .9)
    for y in (-1, 1):      # sponsons, hangar mouths, belt of windows
        hull(p, [-28, -24, 4, 12], [octo(3, 3, y=y * 8, z=-1), octo(5, 5.6, y=y * 9.5, z=-1), octo(5, 5.2, y=y * 9.0, z=-1), octo(2, 2.4, y=y * 7.2, z=-1)], 1.9 / det, 1.7 * det, seed + 3 + y)
        p.boxes([[-10, y * 11.7, -1.0]], (6.2, .5, 1.5), 'dark'); p.boxes([[-10, y * 12.0, .75], [-10, y * 12.0, -2.75], [-16.4, y * 12.0, -1], [-3.6, y * 12.0, -1]], [[6.8, .4, .25], [6.8, .4, .25], [.3, .4, 1.9], [.3, .4, 1.9]], 'hull'); p.windows([-15.6, y * 12.2, -1.6], [-4.4, y * 12.2, -1.6], [0, y, 0], 16, .42, .16, .5)
        if y > 0: [belt(p, X, S, z, x0, x1, 1.2, .5, .20, .34) for z, x0, x1 in ((2.2, -30, 8), (-2.6, 12, 34), (3.0, 12, 30))]
    hull(p, [-26, -24, -10, -2], [octo(5, 3, z=7), octo(8, 5, z=7.2), octo(7, 4.4, z=7), octo(3, 2, z=6)], 1.6 / det, 2.2 * det, seed + 7); hull(p, [-23, -22, -16, -14.5], [octo(3, 4, z=11), octo(4.6, 5.4, z=11.3), octo(4.2, 5, z=11.3), octo(2.8, 3.4, z=11)], 1.2 / det, 2.6 * det, seed + 8, gr=.5); hull(p, [-21.5, -20.8, -16.6, -15.6], [octo(7, 1.4, z=14.2), octo(9.5, 1.9, z=14.3), octo(9, 1.9, z=14.3), octo(6, 1.3, z=14.2)], 1.1 / det, 2.6 * det, seed + 9, gr=.4); p.windows([-15.55, -3.6, 14.35], [-15.55, 3.6, 14.35], [1, 0, .1], 14, .4, .3, .8)
    for x, y, hh in ((-19, 0, 9), (-20.5, 2.6, 6), (-20.5, -2.6, 7), (-8, 1, 5), (36, 0, 4)): p.antenna([x, y, 15 if x < -15 else 8.5 if x < 0 else 2.5], hh, .13)
    p.dish([-18, 0, 15.4], 1.5, (.5, -.6, .7)); p.dish([4, 3.2, 5.2], 1.3, (.3, .7, .8))
    for x, z in ((14, 5.1), (24, 4.2), (4, 5.6), (33, 3.2)):      # turrets
        p.lathe([(1.7, 0), (1.7, .5), (1.35, .5), (1.35, 1.2), (1.0, 1.5), (1e-3, 1.5)], 14, 'hull', t=(x, 0, z), smooth=False); p.boxes([[x + .2, 0, z + 1.5]], (1.2, .9, .5), 'hull', top=.75); p.bars([[x + 1, y, z + 1.6] for y in (-.4, .4)], [[x + 4.6, y, z + 1.9] for y in (-.4, .4)], .14, 'metal')
    for y, z in ((-5.6, 3.2), (0, 3.6), (5.6, 3.2), (-5.6, -3.4), (0, -3.8), (5.6, -3.4)): p.nozzle([-49.6, y, z], 2.5, 4.2)
    return p
def lancer(seed=2, det=1.0):
    """Broad bone-coloured wedge with stepped decks: 90 long."""
    p = P(seed); X = [-40, -36, -10, 20, 42, 50]; wd = [26, 30, 25, 15, 5, 1.2]; hh = [8, 9, 8, 5.4, 2.6, .8]; hull(p, X, [octo(w, h, .22, z=-.1 * h) for w, h in zip(wd, hh)], 2.8 / det, 1.1 * det, seed + 20, lambda C: (np.abs(C[:, 0] + 18) < 1.3) | (np.abs(np.abs(C[:, 1]) - 4.5) < .7) & (C[:, 0] > 6))
    for k, (x0, x1, w, z) in enumerate(((-34, 8, 14, 5.2), (-32, -6, 9, 8.0), (-30, -16, 5.4, 10.8))): hull(p, [x0, x0 + 2, x1 - 5, x1], [octo(w * .7, 2, z=z), octo(w, 3.2, z=z), octo(w * .9, 3, z=z), octo(w * .5, 1.5, z=z - .4)], 1.7 / det, 1.9 * det, seed + 30 + k, gr=.6); [p.windows([x0 + 3, y * w * .5, z + .2], [x1 - 6, y * w * .46, z + .2], [0, y, .2], int(22 * det), .45, .2, .4) for y in (-1, 1)]
    p.windows([-15.8, -2, 11.2], [-15.8, 2, 11.2], [1, 0, .2], 9, .36, .3, .9); p.antenna([-26, 0, 12.2], 8, .13); p.antenna([-22, 1.6, 12.2], 5, .1); p.dish([-27, -1.6, 12.4], 1.2, (-.3, -.5, .8))
    for y in (-10, -3.4, 3.4, 10): p.nozzle([-39.6, y, -.5], 2.7 if abs(y) < 5 else 2.0, 4.5)
    return p
CARGO = ['cargo0', 'cargo1', 'cargo2', 'cargo3']
def freighter(seed=3, det=1.0):
    """Spine ship: lattice keel, stacks of containers in clamps, crew module in front, engines behind. 110 long."""
    p = P(seed); r = np.random.default_rng(seed); p.truss([-40, 0, 0], [40, 0, 0], 3.2, 24, 'metal', .06, (0, 0, 1)); p.tube([[x, 1.0 * math.sin(x * .0) + 1.2, 1.5] for x in np.linspace(-40, 40, 12)], .35, 'hull'); p.tube([[x, -1.2, 1.5] for x in np.linspace(-40, 40, 12)], .28, 'metal')
    C, H, M = [], [], []; nx = 7
    for i in range(nx):
        x0 = -36 + i * 10.6
        p.bars([[x0 - .6, a * 8.6, b * 1.7] for a in (-1, 1) for b in (-1, 1)], [[x0 - .6, a * 1.5, b * 1.7] for a in (-1, 1) for b in (-1, 1)], .22, 'metal')
        for sy in (-1, 1):
            for sz in (-1, 1):
                full = r.random() > .12
                for a in range(2):
                    for b in range(3):
                        if full and r.random() > .05: C.append((x0 + 4.4, sy * (3.2 + b * 2.45), sz * (1.5 + a * 2.5) )); H.append((4.5, 1.14, 1.14)); M.append(r.integers(0, 4) if r.random() < .5 else int(i + sy + sz) % 4)
    C, H, M = np.array(C), np.array(H), np.array(M)
    for j in range(4): k = M == j; p.boxes(C[k], H[k], CARGO[j]); 
    u = np.linspace(-.88, .88, 9); rib = np.concatenate([C + [0, 0, 0] + np.array([x * 4.5, 0, 0]) for x in u]); p.boxes(rib, (.10, 1.2, 1.2), 'metal')
    hull(p, [40, 42, 50, 55, 57], [octo(6, 6), octo(9, 8), octo(9, 8), octo(6.5, 5.5), octo(3, 2.6)], 1.7 / det, 1.6 * det, seed + 40, lambda C: np.abs(C[:, 0] - 46) < .9, gr=.6); p.windows([55.6, -2, 1.6], [55.6, 2, 1.6], [1, 0, .3], 9, .36, .4, .9)
    for y in (-1, 1): p.windows([42.6, y * 4.5, 1], [50, y * 4.5, 1], [0, y, 0], 14, .34, .22, .45); p.windows([42.6, y * 4.5, -.6], [50, y * 4.5, -.6], [0, y, 0], 14, .34, .22, .3)
    hull(p, [-53, -51, -44, -40], [octo(10, 9), octo(12, 11), octo(11, 10), octo(5, 5)], 1.9 / det, 1.8 * det, seed + 41); p.antenna([47, 0, 4], 6, .12); p.dish([44, 1.5, 4.4], 1.3, (0, .4, 1))
    for y, z in ((-3, 2.6), (3, 2.6), (-3, -2.6), (3, -2.6)): p.nozzle([-52.6, y, z], 2.3, 4.0)
    for y in (-1, 1): p.boxes([[-46, y * 13, 0]], (5, 7, .12), 'panel'); p.bars([[-51, y * (6.2 + 3.4 * k), 0] for k in range(5)], [[-41, y * (6.2 + 3.4 * k), 0] for k in range(5)], .14, 'metal')
    return p
def hauler(seed=4, det=1.0):
    """Ice hauler: a cage of ice blocks behind a tug: 80 long."""
    p = P(seed); r = np.random.default_rng(seed); hull(p, [22, 25, 34, 39, 41], [octo(8, 8), octo(12, 10), octo(11, 9), octo(7, 6), octo(3, 2)], 1.8 / det, 1.7 * det, seed + 50, lambda C: np.abs(C[:, 0] - 30) < 1.1); p.windows([38.6, -2.4, 2], [38.6, 2.4, 2], [1, 0, .4], 9, .4, .4, .9); [p.windows([26, y * 6, 1.4], [33, y * 5.7, 1.4], [0, y, 0], 12, .34, .22, .5) for y in (-1, 1)]
    hull(p, [-40, -38, -32, -29], [octo(9, 9), octo(12, 11), octo(11, 10), octo(6, 6)], 1.9 / det, 1.8 * det, seed + 51); [p.nozzle([-39.6, y, z], 2.6, 4.4) for y, z in ((0, 3), (-3.2, -2), (3.2, -2))]
    w = 8.5; K = [(-w, -w), (w, -w), (w, w), (-w, w)]
    for i in range(4): a, b = K[i], K[(i + 1) % 4]; xs = np.linspace(-29, 22, 8); p.bars([[-29, *a]], [[22, *a]], .42, 'hull'); p.bars([[x, *a] for x in xs], [[x, *b] for x in xs], .30, 'metal'); p.bars([[x, *a] for x in xs[:-1]], [[x, *b] for x in xs[1:]], .12, 'metal')
    n = 46; c = np.c_[r.uniform(-25, 18, n), r.uniform(-5.2, 5.2, n), r.uniform(-5.2, 5.2, n)]; from_ = np.stack([frame(q) for q in unit(r.normal(size=(n, 3)))]); p.boxes(c, r.uniform(1.5, 3.6, (n, 3)), 'ice', from_, r.uniform(.55, 1, n)); p.antenna([30, 0, 5], 5, .12); return p
def liner(seed=5, det=1.0):
    """Passenger ship: long smooth hull with rows of windows and a turning ring: 90 long."""
    p = P(seed); X = [-40, -34, -10, 20, 36, 45]; hull(p, X, [octo(8, 7), octo(12, 10), octo(12.5, 10.5), octo(11, 9), octo(7, 5.6), octo(2, 1.4)], 3.4 / det, .5 * det, seed + 60, lambda C: np.abs(C[:, 2] - 2.4) < .5, h=(.02, .12))
    for z, y0 in ((1.2, 6.3), (-.2, 6.35), (-1.6, 6.2)): [p.windows([-34, y * y0, z], [20, y * (y0 - .6), z], [0, y, 0], int(60 * det), .5, .3, .42) for y in (-1, 1)]
    a = np.arange(48) * TAU / 48; T = np.c_[0 * a - 8, 15 * np.cos(a), 15 * np.sin(a)]; p.tube(T, 1.5, 'hull', 8, True); 
    for k, x in enumerate((-8.42, -7.58)):      # two rows of small windows round the turning ring
        b = (np.arange(132) + .5 * k) * TAU / 132; on = np.sin(b * 5 + k) + np.sin(b * 13) * .7 + np.random.default_rng(seed + k).normal(0, .5, 132) > .55; q = np.c_[0 * b + x, 16.42 * np.cos(b), 16.42 * np.sin(b)]; B = np.stack([rx(v) for v in b]); p.boxes(q[on], (.17, .08, .20), 'lit', B[on]); p.boxes(q[~on], (.17, .08, .20), 'glass', B[~on])
    p.bars(np.tile([-8.0, 0, 0], (6, 1)), T[::8], .5, 'metal'); [p.nozzle([-39.6, y, 0], 2.4, 4) for y in (-2.4, 2.4)]; p.antenna([10, 0, 4.6], 6, .12); return p
def shuttle(seed=6):
    """Small craft, 12 long."""
    p = P(seed); r = np.random.default_rng(seed); w = r.uniform(2.6, 4.4); hull(p, [-5, -4.4, 1, 4, 6], [octo(w * .8, 2), octo(w, 2.6), octo(w, 2.4), octo(w * .7, 1.6), octo(w * .3, .5)], 1.3, 1.4, seed + 70, (lambda C: np.abs(C[:, 0] - r.uniform(-2, 1)) < .5), h=(.02, .12), gr=.35); p.windows([4.4, -.6, .75], [4.4, .6, .75], [1, 0, .5], 3, .34, .3, .4)
    for y in (-1, 1): p.boxes([[-2, y * (w / 2 + .5), -.2]], (2.2, .45, .5), 'dark'); p.nozzle([-4.2, y * (w / 2 + .5), -.2], .55, 1.4, seg=10)
    if seed % 2: p.boxes([[-2.6, 0, 0]], (1.4, w + 1.6, .10), 'hull')
    else: p.boxes([[-1.5, 0, -2.0]], (2.4, 1.1, .9), CARGO[seed % 4])
    p.nozzle([-4.9, 0, 0], .8, 1.6, seg=12); return p

def solar(p, a, d, up, n, w, L):
    """A wing of solar panels: mast from a along d, n panels of size w x L on both sides."""
    d, up = unit(d), unit(up); s = unit(np.cross(d, up)); a = np.asarray(a, float); p.truss(a, a + d * n * w * 1.08, w * .16, n * 3, 'metal', .09, up); C = np.array([a + d * (i + .5) * w * 1.08 + s * k * (L / 2 + w * .14) for i in range(n) for k in (-1, 1)]); R = np.stack([s, d, np.cross(s, d)], 1); p.boxes(C, (L / 2, w * .46, w * .012), 'panel', R)
    e = s * L / 2; q = d * w * .47; A = np.concatenate([C - e - q, C - e + q]); p.bars(A, A + 2 * e, w * .018, 'metal', up); t = np.linspace(-1, 1, 6); [p.bars(C + e * k - q, C + e * k + q, w * .012, 'metal', up) for k in t]
def module(p, c, r, L, seed, d=(0, 0, 1), acc=False):
    """Pressurised drum, plated, with ribs and window rows, axis d."""
    R = frame(d); q = P(seed); a = np.arange(16) * TAU / 16; ring = np.c_[r * np.cos(a), r * np.sin(a)]; S = [ring * .8, ring, ring, ring * .8]; X = [-L / 2, -L / 2 + r * .25, L / 2 - r * .25, L / 2]
    hull(q, X, S, r * .42, 5 / r ** 2 * 1.2, seed, (lambda C: np.abs(C[:, 0]) < L * .07) if acc else None, h=(.01 * r, .05 * r), gr=r * .13); n = max(int(L / r * 3), 4)
    for x in (-.28, .22): [q.boxes(np.c_[np.full(16, x * L), ring * 1.045], (r * .05, r * .03, r * .10), 'lit' if (seed + i) % 3 == 0 else 'glass', np.stack([rx(v) @ np.eye(3) for v in a])) for i in range(1)]
    M = R @ np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]).T if False else np.c_[R[:, 2], R[:, 0], R[:, 1]]; return p.put(q, M, c)
def station(seed=7, det=1.0):
    """Great orbital station: a tall stacked core, a ring of docks on spokes, farms under glass, solar wings, booms with moored ships. About 100 across."""
    p = P(seed); r = np.random.default_rng(seed); prof = [(.5, -44), (3, -42), (5, -38), (5, -30), (8, -28), (8, -20), (4.6, -18), (4.6, -10), (11, -7), (12.5, -3), (12.5, 3), (11, 7), (5.4, 10), (5.4, 18), (8.5, 20), (8.5, 25), (4, 27), (4, 34), (2, 37), (.4, 46)]; n = 20; a = np.arange(n) * TAU / n
    Z = [z for _, z in prof]; S = [np.c_[q * np.cos(a), q * np.sin(a)] for q, _ in prof]; core = P(seed + 1); hull(core, Z, S, 1.9 / det, 1.5 * det, seed + 1, lambda C: (np.abs(C[:, 0] - 5) < .7) | (np.abs(C[:, 0] + 24) < .8), gr=.65); up = np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]])
    for z, q in ((-34, 5.2), (-25, 8.25), (-22.4, 8.25), (-14, 4.8), (-1.4, 12.75), (1.4, 12.75), (14, 5.6), (22.5, 8.75), (30, 4.2)):
        m = int(q * 7); b = np.arange(m) * TAU / m; f = np.sin(b * 3 + z) + r.normal(0, .5, m); on = f > .75; W = np.c_[np.full(m, z), q * np.cos(b), q * np.sin(b)]; B = np.stack([rx(v) for v in b]); core.boxes(W[on], (.24, .10, .28), 'lit', B[on]); core.boxes(W[~on], (.24, .08, .28), 'glass', B[~on])
    p.put(core, up.T @ np.diag([1.0, 1, 1]) if False else np.array([[0, 0, 1.0], [0, 1, 0], [1, 0, 0]]) * [[1, 1, 1], [1, 1, 1], [1, 1, 1]])
    # dock ring: plated box girder on six spokes
    RR = 33; m = 72; b = np.arange(m + 1) * TAU / m; sec = np.array([(-2.2, -1.7), (2.2, -1.7), (2.6, 0), (2.2, 1.7), (-2.2, 1.7), (-2.6, 0)]); V = np.stack([np.c_[(RR + s[0]) * np.cos(b), (RR + s[0]) * np.sin(b), np.full(m + 1, s[1])] for s in sec], 1)
    for j in range(6): A, B = V[:, j], V[:, (j + 1) % 6]; Q = np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1); pan = p.panels(Q, 1.5 / det, 'hull', (.02, .22), seed=seed * 9 + j, accent=(lambda C: np.mod(np.arctan2(C[:, 1], C[:, 0]), TAU / 6) < .05)); p.greeble(pan, 330 * det, .50, tall=.45, seed=seed * 9 + j + 6)
    nb = 200; c = (np.arange(nb) + .5) * TAU / nb; on = (np.sin(c * 7) + r.normal(0, .6, nb)) > .8; W = np.c_[(RR + 2.7) * np.cos(c), (RR + 2.7) * np.sin(c), 0 * c]; B = np.stack([rz(v) for v in c]); p.boxes(W[on], (.12, .30, .18), 'lit', B[on]); p.boxes(W[~on], (.10, .30, .18), 'glass', B[~on])
    for k in range(6):
        v = k * TAU / 6 + .26; d = np.array([math.cos(v), math.sin(v), 0]); p.truss(d * 12, d * (RR - 2), 2.6, 9, 'metal', .07); p.tube([d * 12 + [0, 0, 0], d * (RR - 2)], .7, 'hull', 8); module(p, d * 21 + [0, 0, 0], 1.9, 6, seed + 80 + k, d, True)
    for k in range(12):      # piers outside the ring
        v = k * TAU / 12 + .52; d = np.array([math.cos(v), math.sin(v), 0]); p.truss(d * (RR + 2), d * (RR + 13), 1.1, 9, 'metal', .09); t = np.array([-d[1], d[0], 0]); p.boxes([d * (RR + 13)], (.9, 1.6, .9), 'hull', np.c_[d, t, [0, 0, 1]]); p.boxes([d * (RR + 13) + [0, 0, 1.0]], (.2, .2, .2), 'lit')
        if k % 3 != 1: s = [shuttle(60 + k), shuttle(61 + k)][k % 2].without('plume', 'halo', remap={'throat': 'dark'}); [p.put(s, np.c_[t, -d, [0, 0, 1]], d * (RR + 4 + 3.4 * q) + t * side * 4.2, .62) for q in range(3) for side in (-1, 1) if r.random() > .25]
    for v in (.9, .9 + math.pi): d = np.array([math.cos(v), math.sin(v), 0]); solar(p, d * 9 + [0, 0, -24], d, (0, 0, 1), 5, 6.6, 15); solar(p, d * 8 + [0, 0, 22], d, (0, 0, 1), 3, 5.4, 12)
    for v in (2.4, 5.5): d = np.array([math.cos(v), math.sin(v), 0]); c = d * 11 + [0, 0, -14]; p.truss(d * 4, c, 1.2, 5, 'metal'); p.ball(c + d * 5, 5.2, 'dome', 28, 12); p.lathe([(5.6, -.7), (5.6, .7), (5.0, .9), (5.0, -.9), (5.6, -.7)], 32, 'hull', t=c + d * 5, smooth=False); p.lathe([(5.1, 0), (1e-3, .05)], 28, 'garden', t=c + d * 5)
    for q, hh in (((1.4, 0, 33), 10), ((-1.2, 1, 33), 7), ((0, -1.5, 33), 8)): p.antenna(q, hh, .14)
    p.dish([6, 5, 25.6], 3.0, (.3, .4, 1)); p.dish([-7, 3, 25.4], 2.2, (-.6, .3, .8)); p.dish([0, 8.6, -18], 2.4, (0, 1, .2)); return p
def outpost(seed=8):
    """Small station for the necklaces round moons: drum cluster with wings, 20 across."""
    p = P(seed); module(p, (0, 0, 0), 2.6, 9, seed, (0, 0, 1), True); [module(p, (x * 4.6, 0, z), 1.5, 5, seed + 3 + z, (1, 0, 0)) for x, z in ((-1, 1), (1, -1))]; [solar(p, (0, y * 2.6, 2.6), (0, y, 0), (0, 0, 1), 3, 2.2, 5) for y in (-1, 1)]; p.dish([0, 0, 5], 1.6, (.4, -.4, 1)); p.antenna([.8, .4, 4.5], 4, .1); p.boxes([[0, 0, -4.8]], (.4, .4, .3), 'lit'); return p

def yard(seed=9, det=1.0):
    """Building dock: a long lattice cage round a half-plated hull, cranes, floodlights, stacked plates. 100 long."""
    p = P(seed); r = np.random.default_rng(seed); w, h, L = 19, 17, 50; K = [(-w, -h), (w, -h), (w, h), (-w, h)]
    for i in range(4): a, b = K[i], K[(i + 1) % 4]; p.truss([-L, *a], [L, *a], 2.6, 34, 'hull', .07); [p.truss([x, *a], [x, *b], 1.9, 14, 'metal', .07, (1, 0, 0)) for x in np.linspace(-L, L, 8)]; p.bars([[x, *a] for x in np.linspace(-L, L, 8)[:-1]], [[x, *b] for x in np.linspace(-L, L, 8)[1:]], .16, 'metal')
    X = np.linspace(-38, 42, 33); W = 15 * np.clip(1.25 - ((X - 2) / 48) ** 2, .2, 1) ; S = [octo(a, a * .72) for a in W]; frames = [np.c_[np.full(10, x), s] for x, s in zip(X, S)]; A = np.concatenate(frames); B = np.concatenate([np.roll(f, -1, 0) for f in frames]); p.bars(A, B, .24, 'primer', (1, 0, 0)); F = np.array(frames); p.bars(F[:-1].reshape(-1, 3), F[1:].reshape(-1, 3), .14, 'primer')
    Lf = p.loft(X, np.array(S)); [p.greeble(p.panels(Q[(X[:-1] < r.uniform(-14, 16))], 2.2 / det, 'hull', (.02, .2), seed=seed * 7 + j, skip=.10, accent=lambda C: C[:, 0] * 0 + r.random(len(C)) < .16), 130 * det, .7) for j, Q in enumerate(Lf)]; [p.nozzle([-38.4, y, 0], 2.4, 4) for y in (-3, 3)]; p.boxes(np.c_[r.uniform(-30, 30, 60), r.uniform(-3, 3, (60, 2))], r.uniform(.5, 2.2, (60, 3)), 'metal')
    for x in (-22, 12, 34):      # gantry cranes on the top rails
        p.truss([x, -w, h + 2], [x, w, h + 2], 2.2, 12, 'accent', .09, (1, 0, 0)); c = r.uniform(-10, 10); p.boxes([[x, c, h + .6]], (1.8, 1.8, 1.2), 'accent'); p.bars([[x, c + q, h] for q in (-.8, .8)], [[x, c + q, h - 8] for q in (-.8, .8)], .06, 'metal'); p.boxes([[x, c, h - 8.6]], (2.4, 2.0, .35), 'hull')
    for s in (-1, 1): q = P(seed + s); module(p, (20, s * (w + 5), 4), 3.2, 16, seed + 20 + s, (1, 0, 0), True); module(p, (-16, s * (w + 5), -4), 3.0, 13, seed + 24 + s, (1, 0, 0)); p.truss([20, s * w, 4], [20, s * (w + 3), 4], 1.5, 2, 'metal'); p.truss([-16, s * w, -4], [-16, s * (w + 3), -4], 1.5, 2, 'metal')
    n = 26; t = np.linspace(-L, L, n // 2); p.boxes([[x, s * (w - 1.8), h - 1.8] for x in t for s in (-1, 1)], (.45, .45, .2), 'flood', rx(.5)); [p.boxes([[x, w + 3, -h + 1 + k * .5]], (4, 2.4, .16), 'hull') for x in (-38, 2) for k in range(6)]; return p.without('plume', 'halo', remap={'throat': 'dark'})      # nothing here has lit its engines yet

def wheel(seed=10, det=1.0, lakes=.0):
    """Turning wheel habitat of radius 50, axis +z: land and lakes on the inside of the rim under a glass roof, plated outside, spokes, hub, docks."""
    p = P(seed); r = np.random.default_rng(seed); Ro, w, m = 50, 11, 120; b = np.arange(m + 1) * TAU / m; cs = np.c_[np.cos(b), np.sin(b)]; nv = 10; v = np.linspace(-1, 1, nv + 1); V = np.stack([np.c_[cs * (Ro - 1.6 - 2.4 * abs(q) ** 4), np.full(m + 1, q * w * .86)] for q in v], 1); uv = np.stack([np.c_[b / TAU, np.full(m + 1, (q + 1) / 2), 0 * b] for q in v], 1); i, j = np.meshgrid(np.arange(m), np.arange(nv), indexing='ij'); i, j = i.ravel(), j.ravel(); k = nv + 1; p.add(V.reshape(-1, 3), np.c_[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], 'land', True, 0.0, uv.reshape(-1, 3))
    sec = np.array([(Ro - 5, -w), (Ro + .6, -w * 1.02), (Ro + 2.6, -w * .72), (Ro + 2.6, w * .72), (Ro + .6, w * 1.02), (Ro - 5, w)]); W = np.stack([np.c_[cs * s[0], np.full(m + 1, s[1])] for s in sec], 1)
    for j in range(5): A, B = W[:, j], W[:, j + 1]; Q = np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1)[:, [1, 0, 3, 2]] if False else np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1); p.greeble(p.panels(Q, 2.6 / det, 'hull', (.03, .35), seed=seed * 11 + j, accent=lambda C: np.mod(np.arctan2(C[:, 1], C[:, 0]), TAU / 8) < .035), 420 * det, .75, tall=.42, seed=seed * 11 + j + 5)
    for s in (-1, 1):      # inner walls with a lit promenade, roof rails
        q = np.stack([np.c_[cs * (Ro - 5), np.full(m + 1, s * w)], np.c_[cs * (Ro - 4.2), np.full(m + 1, s * w * .86)]], 1); p.add(q.reshape(-1, 3), np.c_[np.arange(m) * 2, np.arange(m) * 2 + 1, np.arange(m) * 2 + 3, np.arange(m) * 2 + 2], 'hull'); p.tube(np.c_[cs[:-1] * (Ro - 5.2), np.full(m, s * w)], .42, 'metal', 6, True)
        n = 220; c = (np.arange(n) + .5) * TAU / n; on = np.sin(c * 5 + s) + r.normal(0, .6, n) > .7; X = np.c_[(Ro + .3) * np.cos(c), (Ro + .3) * np.sin(c), np.full(n, s * w * 1.045)]; p.boxes(X[on], (.30, .5, .10), 'lit', np.stack([rz(q) for q in c])[on]); p.boxes(X[~on], (.30, .5, .08), 'glass', np.stack([rz(q) for q in c])[~on])
    n = 60; c = np.arange(n) * TAU / n; e = np.c_[np.cos(c), np.sin(c), 0 * c] * (Ro - 5.4); p.bars(e - [0, 0, w], e + [0, 0, w], .16, 'metal', (1, 0, 0))
    nt = int(1500 * det); c = r.uniform(0, TAU, nt); z = r.normal(0, .42, nt).clip(-.8, .8) * w; hh = r.lognormal(-1.1, .6, nt).clip(.1, 2.4); cl = np.sin(c * 9) + np.sin(c * 4 + 1) > .7; e = np.c_[np.cos(c), np.sin(c), 0 * c]; B = np.stack([-e, np.c_[-e[:, 1], e[:, 0], 0 * c], np.tile([0, 0, 1.0], (nt, 1))], -1)[:, :, [1, 2, 0]]; p.boxes((e * (Ro - 1.7 - hh)[:, None] + np.c_[0 * c, 0 * c, z])[cl], np.c_[r.uniform(.14, .42, nt), r.uniform(.14, .42, nt), hh][cl], 'town', B[cl])
    for q in range(6): v = q * TAU / 6; d = np.array([math.cos(v), math.sin(v), 0]); p.tube([d * 7, d * (Ro - 5)], 1.25, 'hull', 10); p.truss(d * 7 + [0, 0, 2.2], d * (Ro - 5) + [0, 0, 2.2], 1.4, 20, 'metal', .09); [p.lathe([(1.25, -1), (1.7, -.8), (1.7, .8), (1.25, 1)], 12, 'accent' if g == 2 else 'hull', frame(d), d * (14 + 8 * g), False) for g in range(4)]; p.windows(d * 10 + np.cross(d, [0, 0, 1]) * 1.3, d * 42 + np.cross(d, [0, 0, 1]) * 1.3, np.cross(d, [0, 0, 1]), 26, .3, .3, .35)
    module(p, (0, 0, 0), 7.5, 17, seed + 40, (0, 0, 1), True); module(p, (0, 0, 14), 4.2, 12, seed + 41, (0, 0, 1)); module(p, (0, 0, -14), 4.2, 12, seed + 42, (0, 0, 1)); p.lathe([(4.6, 20), (6.4, 21), (6.4, 23), (3.4, 23.4), (3.4, 21)], 24, 'hull', smooth=False); p.lathe([(3.3, 21.4), (1e-3, 21.4)], 24, 'lit'); p.antenna([0, 0, 23], 9, .2); return p

def hoop(seed=11, det=1.0):
    """Ring world of radius 1, axis +z, width .20: sea and land on the inside, machinery outside. A stretch of it is still an open frame."""
    p = P(seed); r = np.random.default_rng(seed); m, w = 360, .115; gap0, gap1 = 2.05, 2.75; b = np.linspace(gap1, gap0 + TAU, m + 1); cs = np.c_[np.cos(b), np.sin(b)]; nv = 8; v = np.linspace(-1, 1, nv + 1); V = np.stack([np.c_[cs * (1 - .012 * abs(q) ** 6), np.full(m + 1, q * w * .94)] for q in v], 1); uv = np.stack([np.c_[b / TAU * 2.0, np.full(m + 1, (q + 1) / 2), 0 * b] for q in v], 1)
    i, j = np.meshgrid(np.arange(m), np.arange(nv), indexing='ij'); i, j = i.ravel(), j.ravel(); k = nv + 1; p.add(V.reshape(-1, 3), np.c_[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], 'land', True, 0.0, uv.reshape(-1, 3))
    sec = np.array([(.972, -w), (1.016, -w * 1.02), (1.030, -w * .8), (1.030, w * .8), (1.016, w * 1.02), (.972, w)]); W = np.stack([np.c_[cs * s[0], np.full(m + 1, s[1])] for s in sec], 1)
    for j in range(5): A, B = W[:, j], W[:, j + 1]; Q = np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1); p.greeble(p.panels(Q, .022 / det, 'hull', (.0004, .005), gap=.0007, cham=.0012, seed=seed * 13 + j, accent=lambda C: np.mod(np.arctan2(C[:, 1], C[:, 0]), TAU / 12) < .012), 800 * det, .0085, tall=.40, seed=seed * 13 + j + 5)
    for s in (-1, 1): q = np.stack([np.c_[cs * .972, np.full(m + 1, s * w)], np.c_[cs * .984, np.full(m + 1, s * w * .94)]], 1); p.add(q.reshape(-1, 3), np.c_[np.arange(m) * 2, np.arange(m) * 2 + 1, np.arange(m) * 2 + 3, np.arange(m) * 2 + 2], 'hull')
    def on(c): return np.stack([rz(q) for q in np.atleast_1d(c)])      # x outwards, y along the ring, z across it
    def out(c, rad, z): c = np.atleast_1d(c); return np.c_[rad * np.cos(c), rad * np.sin(c), np.broadcast_to(z, c.shape)]
    rb = np.arange(gap1 + .03, gap0 + TAU - .02, TAU / 44); heavy = np.arange(len(rb)) % 4 == 0      # great ribs across the back, every fourth one a bulkhead with a spine block
    p.boxes(out(rb, 1.037, 0), np.c_[np.where(heavy, .016, .009), np.where(heavy, .011, .005), np.full(len(rb), w * 1.0)], 'hull', on(rb)); p.boxes(out(rb[heavy], 1.058, 0), (.010, .020, w * .34), 'hull', on(rb[heavy]), .8); p.boxes(out(rb[heavy], 1.070, 0), (.004, .006, w * .12), 'accent', on(rb[heavy]))
    for z in (-.60, -.22, .22, .60): c = np.linspace(gap1 + .01, gap0 + TAU - .01, 170); p.bars(out(c[:-1], 1.038, z * w), out(c[1:], 1.038, z * w), .0026 if abs(z) > .5 else .0040, 'metal')      # pipes and girders along it
    nb = 130; c = r.uniform(gap1 + .04, gap0 + TAU - .04, nb); z = r.choice([-.41, 0, .41, -.80, .80], nb) * w; h = .004 + .016 * r.random(nb) ** 2.5; p.boxes(out(c, 1.030 + h, z), np.c_[h, r.uniform(.005, .026, nb), r.uniform(.005, .015, nb)], 'hull', on(c), r.choice([1, .85, .7], nb)); k = r.random(nb) < .4; p.boxes(out(c[k], 1.0315 + 2 * h[k], z[k]), np.c_[np.full(k.sum(), .0015), np.full(k.sum(), .004), np.full(k.sum(), .004)], 'metal', on(c[k]))
    for j in range(9):      # piers with ships hanging off the back
        q = r.uniform(gap1 + .2, gap0 + TAU - .2); zz = r.uniform(-.5, .5) * w; a0, a1 = out(q, 1.03, zz)[0], out(q, 1.115, zz)[0]; p.truss(a0, a1, .010, 9, 'metal', .09); B = rz(q); p.boxes([a1], (.006, .012, .012), 'hull', B); s = [freighter(50 + j, .5), hauler(50 + j, .5), shuttle(50 + j)][j % 3].without('plume', 'halo', remap={'throat': 'dark'}); p.put(s, np.c_[B[:, 1], -B[:, 0], B[:, 2]], a1 * .985 + B[:, 2] * .016, (.00052, .00060, .0022)[j % 3])
    for z in (-.91, -.32, .31, .90):      # bands of windows, lit in stretches
        n = 900; c = np.linspace(gap1 + .02, gap0 + TAU - .02, n); f = np.sin(c * 11 + z * 9) + np.sin(c * 29 + z) * .6 + r.normal(0, .45, n); k = f > 1.05; p.boxes(out(c[k], 1.0345, z * w), (.0006, .0016, .0011), 'lit', on(c[k])); k2 = ~k & (np.arange(n) % 3 == 0); p.boxes(out(c[k2], 1.0343, z * w), (.0005, .0016, .0011), 'glass', on(c[k2]))
    g = np.linspace(gap0 - .02, gap1 + .02, 34); G = np.c_[np.cos(g), np.sin(g)]      # the unfinished stretch: ribs, rails, loose plates, cranes
    for s in sec[1:5]: p.bars(np.c_[G[:-1] * s[0], np.full(33, s[1])], np.c_[G[1:] * s[0], np.full(33, s[1])], .0030, 'primer')
    for a_, b_ in zip(sec[:-1], sec[1:]): p.bars(np.c_[G * a_[0], np.full(34, a_[1])], np.c_[G * b_[0], np.full(34, b_[1])], .0022, 'primer'); p.bars(np.c_[G[:-1] * a_[0], np.full(33, a_[1])], np.c_[G[1:] * b_[0], np.full(33, b_[1])], .0012, 'metal')
    ok = r.random(33 * 6) < .42; c = np.tile((g[:-1] + g[1:]) / 2, 6); z = np.repeat(np.linspace(-.82, .82, 6), 33) * w; e = np.c_[np.cos(c), np.sin(c), 0 * c]; p.boxes((e * 1.028 + np.c_[0 * c, 0 * c, z])[ok], (.0022, .0088, .016), 'hull', np.stack([rz(q) for q in c])[ok]); ok2 = r.random(len(c)) < .3; p.boxes((e * 1.002 + np.c_[0 * c, 0 * c, z])[ok2], (.0015, .0088, .016), 'primer', np.stack([rz(q) for q in c])[ok2])
    return p

def shell(seed=12, det=1.0, share=.56):
    """Half-built shell round a star, radius 1: hexagonal plates on a frame, growing from one side."""
    p = P(seed); r = np.random.default_rng(seed); n = 900; i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** .5) * i; C = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
    from itertools import combinations
    D = C @ C.T; nb = np.argsort(-D, axis=1)[:, 1:7]; way = C @ unit([.55, .55, -.25]); rag = way + .26 * np.sin(C[:, 0] * 6 + 1) * np.sin(C[:, 2] * 7) + r.normal(0, .07, n); on = rag > np.quantile(rag, 1 - share); near = rag > np.quantile(rag, 1 - share - .17)
    rad = 1.02 * math.sqrt(4 * math.pi / n / 2.598); T = np.stack([frame(c) for c in C])
    for k in np.where(on)[0]:
        c, R = C[k], T[k]; d = C[nb[k]] - c; a0 = math.atan2(d[0] @ R[:, 1], d[0] @ R[:, 0]); a = a0 + math.pi / 6 + np.arange(6) * TAU / 6; hx = np.c_[np.cos(a), np.sin(a)] * rad * .93; o = r.uniform(1.0, 1.012); top = c * o + hx @ R[:, :2].T; mid = c * (o + .004); Q = np.stack([top[[0, 1, 2, 3]], top[[3, 4, 5, 0]]]); p.panels(Q, .030 / det, 'hull', (.0006, .008), gap=.0010, cham=.0016, seed=int(seed * 1000 + k), accent=(lambda C, z=r.random() < .07: np.full(len(C), z)), base='dark'); low = c * (o - .016) + hx @ R[:, :2].T; f = np.arange(6); p.add(np.r_[top, low], np.r_[np.c_[f, (f + 1) % 6, 6 + (f + 1) % 6, 6 + f][:, ::-1]], 'hull'); p.add(low, np.array([[3, 2, 1, 0], [0, 5, 4, 3]]), 'inner')
    A, B = [], []
    for k in np.where(near)[0]:
        for q in nb[k]:
            if q > k or not near[q]: A.append(C[k]); B.append(C[q])
    A, B = np.array(A), np.array(B); p.bars(A * .99, B * .99, .0042, 'metal'); p.bars(A * .955, B * .955, .0026, 'metal'); e = C[near]; p.bars(e * .955, e * .99, .0035, 'metal'); u = r.random(len(e)) < .16; p.boxes(e[u] * 1.02, (.010, .010, .012), 'hull', T[near][u]); p.boxes(e[u] * 1.035, (.003, .003, .004), 'lit', T[near][u]); return p

def rockbase(seed=13, det=1.0):
    """Mining town on an asteroid of radius 1: craters, terraces of buildings, domes, towers, a pier with ships and a conveyor of lights."""
    k = dict(crat=34, flat=2, rough=1.3); p = rock(seed, 440, **k); r = np.random.default_rng(seed); st = np.array([.8, .95, 1.2])[np.random.default_rng(seed).permutation(3)]
    def surf(d): d = unit(np.atleast_2d(d)); return d * rock_shape(d, seed, **k)[:, None] * st
    def spot(d):
        d = unit(np.atleast_2d(d)); e = np.array([frame(q) for q in d]); a, b, c = surf(d), surf(d + e[:, :, 0] * .03), surf(d + e[:, :, 1] * .03); n = unit(np.cross(b - a, c - a)); return a, np.where((n * d).sum(1)[:, None] < 0, -n, n)
    for cen, n, sp in (((-.2, -.75, .62), 520, .30), ((.62, -.6, .30), 260, .20), ((-.7, -.45, .2), 200, .17), ((.1, -.2, 1), 260, .22)):      # districts
        cu = unit(np.array(cen)); E = frame(cu, (.3, .2, 1)); st_ = .036; K = int(sp * 1.25 / st_) + 1; g = np.stack(np.meshgrid(np.arange(-K, K + 1), np.arange(-K, K + 1)), -1).reshape(-1, 2); g = g[(g[:, 0] % 4 != 0) & (g[:, 1] % 5 != 0)]; q = np.hypot(*g.T) * st_ / sp; g = g[(q < 1.2) & (r.random(len(g)) < 1.25 - .85 * q)] * st_; n = len(g)      # houses stand in blocks with streets between, one grid to a district, thinner at its edge
        d = unit(cu + g[:, :1] * E[:, 0] + g[:, 1:] * E[:, 1]); a, nn = spot(d); nn = unit(nn * .45 + cu * .55); R = np.array([frame(q, E[:, 0]) for q in nn]); near = np.exp(-np.linalg.norm(unit(d) - unit(np.array(cen)), axis=1) / sp * 1.3); h = .006 + .075 * near ** 1.5 * r.lognormal(0, .5, n); w = r.uniform(.0115, .0172, (n, 2)); p.boxes(a + nn * (h / 2)[:, None], np.c_[w, h * .5 + .006], 'cargo3', R, r.choice([1, 1, .8], n)); g = r.random(n) < .5; p.boxes(a[g] + nn[g] * (h[g] + .003)[:, None], np.c_[w[g] * .6, np.full(g.sum(), .005)], 'metal', R[g])
        for q in range(3): u = r.random(n) < .35; s = np.where(r.random(u.sum()) < .5, 1, -1); p.boxes(a[u] + nn[u] * (h[u] * r.uniform(.3, .9, u.sum()))[:, None] + R[u][:, :, 0] * (s * w[u, 0] * 1.02)[:, None], np.c_[np.full(u.sum(), .0006), w[u, 1] * .6, np.full(u.sum(), .0011)], 'lit' if q < 2 else 'glass', R[u])
    for d, s in (((-.45, -.8, .45), .085), ((-.1, -.95, .40), .060), ((.35, -.75, .62), .10), ((.05, -.6, .85), .055), ((.75, -.55, .15), .055)): a, nn = spot(d); R = frame(nn[0]); p.lathe([(s * 1.06, -.02), (s * 1.06, .008), (s, .012)], 32, 'hull', R, a[0], False); p.lathe([(s, .010), (1e-3, .011)], 28, 'garden', R, a[0]); q = np.linspace(0, math.pi / 2, 8); p.lathe(np.c_[s * np.cos(q), s * .7 * np.sin(q) + .01], 32, 'dome', R, a[0]); p.lathe([(s * .16, .012), (s * .10, .06 * s / .06 * .5), (1e-3, s * .55)], 10, 'hull', R, a[0], False)
    a, nn = spot((.15, -.95, .12)); z = nn[0]; R = frame(z); p.truss(a[0] - z * .02, a[0] + z * .55, .05, 22, 'hull', .08); p.boxes([a[0] + z * .56], (.05, .05, .02), 'hull', R); p.boxes([a[0] + z * .585], (.012, .012, .006), 'lit', R)
    for i, s in enumerate((freighter(30, .7), hauler(31, .7), shuttle(32), shuttle(33), freighter(34, .7))): s = s.without('plume', 'halo', remap={'throat': 'dark'}); e = R[:, 0] * (1 if i % 2 else -1); c = a[0] + z * (.16 + .095 * i) + e * .055; p.put(s, np.c_[np.cross(z, e), e, z], c, (.0028, .0030, .006, .006, .0026)[i])
    return p
def pier(seed=14):
    """Dock on the ring's edge, 100 long along x, ring on the -y side: deck, cranes, tanks, berths on the +y side with three ships taking on ice."""
    p = P(seed); r = np.random.default_rng(seed); hull(p, [-50, -48, 48, 50], [octo(5, 4), octo(8, 6), octo(8, 6), octo(5, 4)], 1.7, 1.6, seed, lambda C: np.abs(np.mod(C[:, 0], 24) - 12) < .7, gr=.7); p.windows([-46, 4.1, .6], [46, 4.1, .6], [0, 1, 0], 90, .4, .3, .3); p.windows([-46, 2.6, 2.75], [46, 2.6, 2.75], [0, .8, .8], 70, .4, .3, .2)
    for x in (-40, -24, -8, 8, 24, 40): p.truss([x, -4, 0], [x, -19, 0], 1.6, 8, 'metal', .09); p.boxes([[x, -20, 0]], (3.0, 1.4, 2.2), 'hull', top=.8); p.boxes([[x, -20, 2.5]], (.35, .35, .3), 'lit')
    for x in (-30, 4, 34):
        p.truss([x, 4, 0], [x, 30, 0], 2.0, 12, 'hull', .09); p.boxes([[x, 31, 0]], (2.2, 2.0, 1.8), 'hull'); p.boxes([[x, 31, 2.1]], (.4, .4, .3), 'lit'); p.truss([x, 8, 1.5], [x, 8, 12], 1.4, 5, 'accent', .1); p.truss([x - 7, 8, 12], [x + 13, 8, 12], 1.3, 9, 'accent', .1); p.bars([[x + 11, 8, 12]], [[x + 11, 8, 5]], .12, 'metal'); p.boxes([[x + 11, 8, 4]], (1.4, 1.4, 1.0), 'ice', rz(.4))
    for x in (-44, -38, 16, 22, 46): p.ball([x, 0, 5.6], 2.5, 'hull', 18, 9); p.lathe([(2.54, -.22), (2.54, .22)], 18, 'accent', t=(x, 0, 5.6), smooth=False)
    for i, (x, f, kk) in enumerate(((-21.5, hauler, .34), (13, freighter, .30), (42.5, lancer, .26))): s = f(40 + i, .8).without('plume', 'halo', remap={'throat': 'dark'}); p.put(s, np.array([[0, -1.0, 0], [1, 0, 0], [0, 0, 1]]), (x, 22, 0), kk)
    p.antenna([0, 0, 3], 12, .2); p.antenna([-47, 0, 3], 7, .15); p.dish([30, 0, 3], 2.6, (.2, -.6, .8)); return p
