"""Spine of a Purkinje neuron: all surfaces. 1 unit = 100 nm, z up. Usage: build.py web|fine [layer ...]
Writes tmp/<level>/<layer>.npz (v, t, n) and facts about each layer. Sizes: facts.md."""
import sys, os, json, time, numpy as np
from cellmesh import *
level = sys.argv[1]; only = set(sys.argv[2:]); web = level == 'web'
out = f'/root/work/insideyou/spine/tmp/{level}'; os.makedirs(out, exist_ok=True)
X = 7.5; Y = 12.0                       # flat ends of dendrite and fibre
WALL, WALL_ER, WALL_MITO = 0.075, 0.065, 0.065
rng = np.random.default_rng(11)

# ---------- dendrite and spines ----------
dend = curve([(-9.5, .3, -.3), (-6, -.1, .05), (-2, .15, .0), (2, -.1, .1), (6, .1, -.1), (9.5, -.2, .2)], [5.0, 5.15, 5.35, 5.2, 5.0, 5.3])
def axis_at(x): return np.array([x, 0, 0.])
# name, x, angle in degrees (90 = up), neck length, neck radius, head radius, lean along x, bend
SPINES = [
 ('hero', 0.1,  90, 6.5, 0.98, 2.80, -0.3, 0.5),
 ('a',  -4.0,  56, 8.8, 0.80, 2.25, -0.8, -0.8), ('b',   3.9, 126, 5.0, 1.05, 2.75, 0.6, 0.5),
 ('c',   4.2,  33, 3.0, 1.25, 2.95, 0.1, 0.3),  ('d',  -3.9, 148, 7.2, 0.90, 2.45, -0.8, 0.9),
 ('e',   0.4, 171, 5.2, 1.00, 2.60, 0.6, -0.6), ('f',  -1.2,   4, 6.8, 0.85, 2.50, -0.8, 0.7),
 ('g',   4.0, 204, 9.5, 0.72, 2.15, 1.0, 0.9),  ('h',  -4.2, 212, 2.2, 1.30, 2.70, -0.3, 0.2),
 ('i',   4.3, -27, 6.1, 0.95, 2.65, 0.3, -0.7), ('j',  -4.0, -34, 5.4, 1.10, 2.80, -0.5, 0.5),
 ('k',   0.4, -62, 7.8, 0.88, 2.40, 0.7, 0.8),  ('l',  -1.8, 243, 4.2, 1.15, 2.85, -0.9, 0.4),
 ('m',   3.3, 262, 6.3, 0.95, 2.55, 0.9, -0.5), ('n',  -4.3, 279, 8.0, 0.78, 2.35, -0.5, 0.8),
]
paths, cores = [dend], {}
def spine(name, x, ang, neck, rn, rh, lean, bend):
    a = np.radians(ang); d = np.array([0, np.cos(a), np.sin(a)]); s = np.array([0, -np.sin(a), np.cos(a)]); u = np.array([1., 0, 0])
    b = axis_at(x) + d * 4.7; L = neck + 0.5
    mid = b + d * L * .5 + s * bend + u * lean * .3; top = b + d * L + s * bend * .5 + u * lean
    paths.append(curve([b - d * 1.0, b + d * L * .18 + s * bend * .5, mid, top + d * .4], [rn * 1.7, rn * 1.12, rn * .93, rn * 1.15], 6))
    c = top + d * rh * .95
    h = np.random.default_rng(abs(hash(name)) % 1000 if False else sum(map(ord, name)) * 7)
    P = [c - d * rh * .28, c + d * rh * .12 + s * h.uniform(-.25, .25) * rh, c + d * rh * .22 + u * h.uniform(-.25, .25) * rh]
    if name == 'hero': P = [c - d * .75 + u * .25, c + d * .15 - s * .45, c + d * .30 + u * .42 + s * .25]
    paths.append(curve(P, [rh * .80, rh * .86, rh * .78], 4)); cores[name] = (b, mid, top, c, d, s, u, rh, rn)
for s in SPINES: spine(*s)
# one branched spine: a second small head without synapse on spine d
b, mid, top, c, d, s, u, rh, rn = cores['d']
paths.append(curve([mid, mid + d * 1.4 + u * 1.9 + s * .5, mid + d * 2.3 + u * 3.0 + s * .6], [.75, .68, .8], 5)); paths.append(curve([mid + d * 2.7 + u * 3.4 + s * .6, mid + d * 3.4 + u * 3.7 + s * .7], [1.35, 1.2], 4))
N0 = Tubes(paths, 0.42)
hc = cores['hero'][3]; TOP = np.array([hc[0], hc[1], hc[2] - 4.6]); RT = 6.75    # flat, slightly domed synaptic face of the hero spine
def neuron(P):
    f = N0(P) + rough(P, .34, 2.6, 1) + rough(P, .13, 0.95, 2) + rough(P, .045, .42, 3)
    near = (P[:, 2] > 10.0) & (np.hypot(P[:, 0] - TOP[0], P[:, 1] - TOP[1]) < 4.0)
    if near.any(): q = P[near]; f[near] = smax(f[near], np.linalg.norm(q - TOP, axis=1) - RT, .55)
    return f

# ---------- parallel fibre with its bouton ----------
z0 = TOP[2] + RT                                                       # height of the synapse
bc = np.array([hc[0] - .1, hc[1] + .3, z0 + 1.7])
fib = [curve([bc + (-1.5, -14.5, .9), bc + (-1.0, -9, .5), bc + (-.3, -5.6, .55), bc + (0, -3.2, .5)], [.95, .98, 1.02, 1.7], 8),
       curve([bc + (0, 3.2, .45), bc + (.4, 5.9, .75), bc + (1.0, 9, .2), bc + (1.7, 14.5, .6)], [1.7, 1.05, .95, 1.0], 8),
       curve([bc + (.1, -2.7, .45), bc + (0, -.6, .55), bc + (-.1, 1.2, .5), bc + (.05, 2.9, .4)], [2.35, 3.05, 3.1, 2.3], 5),
       curve([bc + (.9, -1.4, -.2), bc + (1.0, .9, -.3)], [2.25, 2.35], 3), curve([bc + (-1.0, -1.0, -.4), bc + (-1.0, 1.3, -.2)], [2.3, 2.25], 3)]
F0 = Tubes(fib, 0.38); nt = true(neuron); CLEFT = .24
def fibre_raw(P): return F0(P) + rough(P, .28, 2.2, 21) + rough(P, .10, .85, 22) + rough(P, .04, .4, 23)
def fibre(P):
    f = fibre_raw(P); m = f < 1.2
    if m.any(): f[m] = smax(f[m], CLEFT - nt(P[m]), .10)
    return f

# ---------- Bergmann glia ----------
ft = true(fibre)
def soft(P):
    """Distance to neuron and fibre without their fine roughness: the outer side of the glial sheet follows this."""
    def a(Q):
        f = N0(Q) + rough(Q, .34, 2.6, 1); near = (Q[:, 2] > 10.0) & (np.hypot(Q[:, 0] - TOP[0], Q[:, 1] - TOP[1]) < 4.0)
        if near.any(): f[near] = smax(f[near], np.linalg.norm(Q[near] - TOP, axis=1) - RT, .55)
        return smin(f, F0(Q) + rough(Q, .28, 2.2, 21), .35)
    return a(P)
OPEN = np.radians(6.0); od = np.array([np.cos(OPEN), np.sin(OPEN)])          # side left open: about a third
trunk = Tubes([curve([(-9.8, 6.6, 9.0), (-7.0, 5.2, 9.6), (-4.6, 3.8, 10.4), (-3.2, 2.6, 11.4)], [1.35, 1.3, 1.1, .8], 8), curve([(-7.0, 5.2, 9.6), (-6.4, 4.6, 12.6), (-4.6, 3.4, 15.4)], [1.0, .8, .6], 8)], .7)
def glia(P):
    z = P[:, 2]; f = np.full(len(P), 5.0); m = (z > 5.5) & (z < 24.5) & (np.abs(P[:, 1]) < 9.5) & (P[:, 0] > -11.5) & (P[:, 0] < 7.5)
    if not m.any(): return f
    p = P[m]; us = soft(p); u = np.full(len(p), 9.); c = us < 1.0; u[c] = np.minimum(nt(p[c]), ft(p[c])); g = .20; th = np.maximum(.60 + rough(p, .55, 2.4, 31) + rough(p, .16, .9, 37), .36)
    sheet = np.abs(us - g - th / 2) - th / 2
    r = p[:, :2] - hc[:2]; open_ = r @ od - (1.75 + rough(p, 2.6, 6.0, 38) + rough(p, .7, 1.7, 32)); height = np.maximum(7.2 + rough(p, 2.4, 3.4, 33) - p[:, 2], p[:, 2] - (z0 + 3.9 + rough(p, 2.6, 4.6, 34) + rough(p, .7, 1.6, 39)))
    side = np.maximum(np.abs(p[:, 1]) - 5.9 - rough(p, 2.0, 4.0, 35), np.abs(p[:, 0] - hc[0]) - 5.4)
    mask = smax(smax(open_, height, .6), side, .6); s = smax(sheet, mask * .8, .40)
    s = smin(s, trunk(p) + rough(p, .35, 2.0, 36), .8)
    f[m] = smax(s, g - u, .16); return f

# ---------- mitochondria (simple; the detailed one is its own part) ----------
Md = Tubes([curve([(-9, 1.5, -1.9), (-4, 1.9, -1.6), (0, 1.55, -1.95), (4, 1.2, -1.7), (9, 1.6, -2.0)], [1.35, 1.5, 1.4, 1.55, 1.4], 8)], .3)
Mb = Tubes([curve([bc + (-.55, 1.5, 1.05), bc + (-.2, 2.6, .95), bc + (.1, 4.0, .72)], [1.02, 1.0, .72], 6)], .3)
def mito(P): return np.minimum(Md(P), Mb(P)) + rough(P, .10, 1.1, 41)
mt_ = true(mito)
def mito_in(P):
    """Inner space with folds: the outer body less two membranes and a gap, cut by thin plates."""
    f = mt_(P) + WALL_MITO + .10
    x = np.where(P[:, 2] > 10, P[:, 1] * 1.0, P[:, 0]) + rough(P, .55, 1.3, 42); per = .78; k = np.floor(x / per); c = np.abs(x - (k + .5) * per)
    side = np.where(k.astype(int) % 2 == 0, 1, -1) * np.where(P[:, 2] > 10, P[:, 0] - bc[0], P[:, 1] - 1.6) * .6 + .55 * np.sin(k * 2.4) * (P[:, 2] - np.where(P[:, 2] > 10, bc[2] + 1, -1.8))
    plate = smax(c - .115, -(side + .75), .15)                              # a fold comes in from one side
    # at the flat ends of the dendrite: no fold in the plane of the cut, two folds along the axis instead
    low = P[:, 2] < 10; ax = np.abs(P[:, 0]); q = P[:, 1] - 1.6 + .30 * np.sin(1.6 * (P[:, 2] + 2)) + rough(P, .10, .8, 43); e = np.minimum(smax(np.abs(q - .42) - .11, -(P[:, 2] + 2.55), .12), smax(np.abs(q + .36) - .11, P[:, 2] + 1.35, .12))
    plate = np.where(low, np.minimum(smax(plate, ax - 6.45, .12), smax(e, 6.75 - ax, .12)), plate)
    return smax(f, -plate, .10)

# ---------- microtubules ----------
def microtubules():
    r = np.random.default_rng(5); P = []
    for tries in range(4000):
        y, z = r.uniform(-4.3, 4.3, 2)
        if y * y + z * z > 4.25 ** 2 or np.hypot(y - 1.55, z + 1.8) < 2.28: continue
        if all((y - a) ** 2 + (z - b) ** 2 > .98 ** 2 for a, b in P): P.append((y, z))
        if len(P) == 44: break
    out = []
    for i, (y, z) in enumerate(P):
        k = np.linspace(-X - .35, X + .35, 9); q = np.random.default_rng(100 + i); w = lambda: np.cumsum(q.normal(0, .035, 9)) - .1 * 0
        out.append((np.c_[k, y + w(), z + w()], q.uniform(0, 6.28)))
    return out
MT = microtubules(); mts = Tubes([curve(p, .125, 4) for p, _ in MT], .02)
def mt_far(P): return tubes(P, mts.S, mts.start, 1e-3)

# ---------- endoplasmic reticulum ----------
def er_paths():
    r = np.random.default_rng(8); P = []; cols = []
    for y, z in [(-2.9, 1.9), (-.4, 3.4), (2.9, 1.9), (-3.0, -1.6), (.1, -4.0), (3.6, -1.7), (-.6, .4)]:       # long tubules
        k = np.linspace(-9, 9, 10); w = lambda a: a + np.cumsum(r.normal(0, .22, 10)) * .8; q = np.c_[k, np.clip(w(y), -4.1, 4.1), np.clip(w(z), -4.1, 4.1)]
        cols.append(q); P.append(curve(q, r.uniform(.24, .40, 10), 5))
        if r.random() < .6: P.append(curve(q + (0, .32, .28), r.uniform(.2, .32, 10), 5))                  # wider, flat stretch
    for i in range(26):                                                                                        # cross links
        a, b = r.choice(len(cols), 2, replace=False); j = r.integers(1, 8); p, q = cols[a][j], cols[b][min(9, j + r.integers(0, 2))]
        if np.linalg.norm(p - q) < 5.2: P.append(curve([p, (p + q) / 2 + r.normal(0, .4, 3), q], [.27, .23, .27], 6))
    for i in range(16):                                                                                        # flat cisterns under the membrane
        a = r.uniform(0, 6.28); x = r.uniform(-7, 7); q = []
        for t in np.linspace(0, 1, 5): q.append((x + t * r.uniform(1, 3), 4.55 * np.cos(a + t * .5), 4.55 * np.sin(a + t * .5)))
        for o in (-.28, 0, .28): P.append(curve(np.array(q) + (o, 0, 0), .23, 4))
        c = min(cols, key=lambda k: np.min(np.linalg.norm(k - q[2], axis=1))); P.append(curve([q[2], c[np.argmin(np.linalg.norm(c - q[2], axis=1))]], .22, 4))
    for name, (b, mid, top, c, d, s, u, rh, rn) in cores.items():                                             # one branch into every spine
        g = b - d * .9; col = min(cols, key=lambda k: np.min(np.linalg.norm(k - g, axis=1))); st = col[np.argmin(np.linalg.norm(col - g, axis=1))]
        P.append(curve([st, g, b + d * .8 + s * (cores[name][1] - b) @ s * .3, mid, top, c - d * rh * .35], [.3, .32, .30, .30, .31, .36], 6))
        q = np.random.default_rng(sum(map(ord, name)) + 3); e = c - d * rh * .35; ends = []
        for j in range(5 if name != 'hero' else 7):
            v = q.normal(0, 1, 3); v -= (v @ d) * d; v = v / np.linalg.norm(v); hgt = q.uniform(-.35, .42)
            p = c + v * rh * q.uniform(.42, .62) + d * rh * hgt; ends.append(p); rad = q.uniform(.24, .34)
            P.append(curve([e, (e + p) / 2 + v * rh * .12, p], [.31, rad, rad], 5))
            if j: P.append(curve([ends[-2], (ends[-2] + p) / 2 + q.normal(0, .25, 3), p], [rad, rad * .9, rad], 5))
    return P
er0 = Tubes(er_paths(), .16)
def er(P):
    f = er0(P) + rough(P, .10, .7, 51); m = f < .8
    if m.any():
        p = P[m]; u = np.clip((p[:, 2] - z0 + 2.2) * 2, 0, 1); u[u > 0] *= np.clip(1 - (disc(p[u > 0]) - .1) / .5, 0, 1); g = smax(f[m], nt(p) + WALL + .13 + .30 * u, .12)
        d = np.abs(p[:, 2]) < 6
        if d.any(): e = p[d]; g[d] = smax(smax(g[d], .17 - mt_far(e), .08), .22 - mt_(e), .10)
        f[m] = g
    return f

# ---------- dense layer under the synapse, and the release zone opposite ----------
RP = 2.17                                                                     # radius of the 0.15 um2 synaptic disc
def disc(P): q = P[:, :2] - hc[:2]; return np.hypot(q[:, 0] * 1.04, q[:, 1] * .96) - RP + rough(np.c_[q, np.zeros(len(q))], .55, 1.5, 61)
def grains(P, s, l): return rough(P, 1, l, s) + .5 * rough(P, 1, l * .5, s + 1)
FINE = 0 if web else 1
def psd(P):
    f = np.full(len(P), 1.0); m = (P[:, 2] > z0 - 3.3) & (P[:, 2] < z0 + .6) & (np.hypot(P[:, 0] - hc[0], P[:, 1] - hc[1]) < 3.3)
    if m.any():
        p = P[m]; a = nt(p) + WALL; c = -a - .160                                # depth measured from the inside of the membrane
        body = smax(smax(np.abs(c) - .145, disc(p), .12), z0 - 1.15 - p[:, 2], .15)
        f[m] = smax(body, .055 * (-.14 - grains(p, 62, .17) - FINE * .42 * rough(p, 1, .048, 68) + 2.6 * np.clip(c - .02, 0, .2) + .35 * rough(p, 1, .8, 64)), .03); f[m] = smax(f[m], a + .012, .02)
    return f
ZN = [(np.cos(a) * r + hc[0], np.sin(a) * r + hc[1]) for a, r in [(4.71, .22), (0.95, 1.30), (2.25, 1.30), (3.2, 1.05), (4.05, 1.30), (5.35, 1.25), (.05, 1.05)]]
def zone(P):
    """Small dense tufts on the inside of the bouton membrane."""
    f = np.full(len(P), 1.0); m = (np.abs(P[:, 2] - z0 - .5) < 1.2) & (np.hypot(P[:, 0] - hc[0], P[:, 1] - hc[1]) < 2.6)
    if m.any():
        p = P[m]; a = -(ft(p) + WALL); s = np.full(len(p), 9.)
        for x, y in ZN: s = np.minimum(s, np.hypot(p[:, 0] - x, p[:, 1] - y) - .30 + a * .30)
        f[m] = smax(smax(smax(s, a - .42, .1), .012 - a, .02), .05 * (-.15 - 1.1 * grains(p, 71, .15) - FINE * .30 * rough(p, 1, .06, 78)), .05)
    return f

# ---------- write ----------
P_ENDS, F_ENDS = [(0, -X), (0, X)], [(1, -Y), (1, Y)]
def cut(v, t, ends):
    for a, at in ends: v, t = clip(v, t, a, at, np.sign(at))
    return v, t
log = []
def save(name, v, t, n, **k):
    np.savez_compressed(f'{out}/{name}.npz', v=v.astype(np.float32), t=t.astype(np.int32), n=n.astype(np.float32)); r = report(name, v, t); r.update(k); json.dump(r, open(f'{out}/{name}.json', 'w')); log.append(r); print(r, flush=True)
if __name__ == '__main__':
    q = lambda a, b: a if web else b
    T = {}
    def want(k): return not only or k in only
    t0 = time.time()
    if want('neuron'):
        v, t = surface(neuron, (-8.4, -19.5, -20.5), (8.4, 19.5, z0 + .6), q(.13, .085), q(62000, 700000), 50); v, t = cut(v, t, P_ENDS); print('neuron', time.time() - t0)
        V, F, N, b = wall(v, t, neuron, WALL, P_ENDS); save('neuron_membrane', V, F, N, thin=b)
        save('neuron_cytosol', *filling(v, t, neuron, WALL + .008, P_ENDS, .05))
    if want('axon'):
        v, t = surface(fibre, (-6, -12.9, z0 - 3.2), (6, 12.9, z0 + 6), q(.11, .06), q(15000, 260000), 20); v, t = cut(v, t, F_ENDS)
        V, F, N, b = wall(v, t, fibre, WALL, F_ENDS); save('axon_membrane', V, F, N, thin=b); save('axon_cytosol', *filling(v, t, fibre, WALL + .008, F_ENDS, .05))
    if want('glia'):
        A, I = shell(glia, (-11.6, -9.6, 5), (7.6, 9.6, z0 + 6.5), q(.10, .06), q(28000, 360000), WALL); save('glia_membrane', *A); save('glia_cytosol', *filling(*I, glia, .008))
    if want('er'):
        A, I = shell(er, (-8.2, -18.5, -19.5), (8.2, 18.5, z0), q(.10, .07), q(44000, 400000), WALL_ER, P_ENDS); save('er_membrane', *A); save('er_lumen', *filling(*I, er, .008, P_ENDS, .04))
    if want('mito'):
        A, B = [], []
        for lo, hi, e in [((-8.2, -.6, -4), (8.2, 3.8, .4), P_ENDS), (tuple(bc + (-2.2, -.2, -.8)), tuple(bc + (1.8, 5.6, 2.8)), ())]:
            v, t = surface(mito, lo, hi, q(.09, .05), q(2200, 60000), .5); v, t = cut(v, t, e); V, F, N, b = wall(v, t, mito, WALL_MITO, e); A.append((V, F, N))
            W, I = shell(mito_in, lo, hi, q(.05, .035), q(13000 if e else 7000, 160000), .055, e, .3, .9); B.append(W + filling(*I, mito_in, .008, e, .04))
        def join(L, i): o = np.cumsum([0] + [len(x[i]) for x in L]); return np.vstack([x[i] for x in L]), np.vstack([x[i + 1] + a for x, a in zip(L, o)]), np.vstack([x[i + 2] for x in L])
        save('mito_outer', *join(A, 0)); save('mito_inner', *join(B, 0)); save('mito_matrix', *join(B, 3))
    if want('microtubules'):
        V, F, N = [], [], []; o = 0; S = 26; K = q(7, 60)
        for p, ph in MT:
            s = np.linspace(-X - .03, X + .03, K); y = np.interp(s, p[:, 0], p[:, 1]); z = np.interp(s, p[:, 0], p[:, 2])
            from scipy.interpolate import CubicSpline; c = CubicSpline(p[:, 0], p[:, 1:]); yz = c(s)
            a = np.linspace(0, 2 * np.pi, S, endpoint=False) + ph; ro = np.where(np.arange(S) % 2 == 0, .125, .109); ri = np.where(np.arange(S) % 2 == 0, .078, .086); tw = s[:, None] * .1
            for r, sg in ((ro, 1), (ri, -1)):
                an = a[None] + tw; V.append(np.stack([np.repeat(s[:, None], S, 1), yz[:, :1] + r * np.cos(an), yz[:, 1:] + r * np.sin(an)], -1).reshape(-1, 3)); N.append(sg * np.stack([0 * an, np.cos(an), np.sin(an)], -1).reshape(-1, 3))
            i, j = np.meshgrid(np.arange(K - 1), np.arange(S), indexing='ij'); A_ = (i * S + j).ravel(); B_ = (i * S + (j + 1) % S).ravel(); f = np.vstack([np.c_[A_, B_, B_ + S], np.c_[A_, B_ + S, A_ + S]]); M = K * S
            F += [f[:, ::-1] + o, f + o + M]; e = np.arange(S); g = (e + 1) % S; l = M - S
            F += [np.vstack([np.c_[e, g + M, g], np.c_[e, e + M, g + M]])[:, ::-1] + o, np.vstack([np.c_[e + l, g + l, g + M + l], np.c_[e + l, g + M + l, e + M + l]])[:, ::-1] + o]; o += 2 * M
        V, F, N = np.vstack(V), np.vstack(F), np.vstack(N)
        if vol(V, F) < 0: F = F[:, ::-1]
        save('microtubules', V, F, N)
    if want('synapse') or want('zone'):
        lo, hi = (hc[0] - 3.2, hc[1] - 3.2, z0 - 3.4), (hc[0] + 3.2, hc[1] + 3.2, z0 + .3)
        if want('synapse'): v, t = surface(psd, lo, hi, q(.032, .015), q(30000, 520000), .0008, 2); v = apart(v, t); save('psd', v, t, unit(grad(psd, v)))
        lo, hi = (hc[0] - 2.4, hc[1] - 2.4, z0 - .5), (hc[0] + 2.4, hc[1] + 2.4, z0 + 1.3)
        v, t = surface(zone, lo, hi, q(.035, .020), q(5000, 60000), .001, 2); v = apart(v, t); save('release_zone', v, t, unit(grad(zone, v)))
    print('seconds', round(time.time() - t0))
