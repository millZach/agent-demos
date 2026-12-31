"""Where every wafer of the universe floats, and which wires tie them.   ./W -m 4 -t 4 src/cosmos/universe.py [sim] [knot=3] [pull=.5] [field=.008] [tag=_a]
   (sim: the gravity part again; without it the kept result cache/cosmos/grown.npy is used)

1. a small gravity simulation (particle mesh, 3.7 million particles in the block, periodic): knots, threads and voids grow by themselves
2. wafers are put where matter is, never closer than a few diameters; the origin is moved to a small knot
3. neighbours are tied with wires (relative neighbours + the cheapest tree). How much hangs behind a wire tells how thick its bundle is.
Unit: one diameter of our wafer. Writes cache/cosmos/universe.npz.
"""
import os
import sys
import time

import numpy as np

ROOT = os.environ.get("WORLDS", "/root/worlds")
OUT = ROOT + "/cache/cosmos"
os.makedirs(OUT, exist_ok=True)
L = 783.0
BOX = np.array([L, .62 * L, .35 * L])
LO = np.array([-.42, -.38, -.30]) * L                              # the block reaches from LO to LO + BOX, the origin lies .05 under its upper face
N = (256, 160, 90)
CELL = BOX / N
rng = np.random.default_rng(41)
T0 = time.time()


def say(*a):
    print(f"[{time.time() - T0:5.0f} s]", *a, flush=True)


# ------------------------------------------------------------------ gravity
kx, ky, kz = [2 * np.pi * np.fft.fftfreq(n, c) for n, c in zip(N, CELL)]
kz = kz[:N[2] // 2 + 1].copy()
kz[-1] = abs(kz[-1])
KX, KY, KZ = [a.astype(np.float32) for a in np.meshgrid(kx, ky, kz, indexing="ij")]
K2 = KX ** 2 + KY ** 2 + KZ ** 2
K2[0, 0, 0] = 1
K = np.sqrt(K2)


def grad_inv(dk):
    """- grad of the potential whose laplacian is d"""
    p = dk / -K2
    p[0, 0, 0] = 0
    return [np.fft.irfftn(-1j * k * p, s=N).astype(np.float32) for k in (KX, KY, KZ)]


def weights(x):
    g = x / CELL.astype(np.float32)
    i = np.floor(g).astype(np.int32)
    return i, (g - i).astype(np.float32)


def corners(i, f):
    for a in (0, 1):
        wa = f[:, 0] if a else 1 - f[:, 0]
        ia = (i[:, 0] + a) % N[0]
        for b in (0, 1):
            wb = wa * (f[:, 1] if b else 1 - f[:, 1])
            ib = (i[:, 1] + b) % N[1]
            for c in (0, 1):
                yield (ia * N[1] + ib) * N[2] + (i[:, 2] + c) % N[2], wb * (f[:, 2] if c else 1 - f[:, 2])


def density(x):
    i, f = weights(x)
    d = np.zeros(np.prod(N))
    for j, w in corners(i, f):
        d += np.bincount(j, w, d.size)
    return (d / (len(x) / d.size)).reshape(N).astype(np.float32)


def sample(fields, x):
    i, f = weights(x)
    out = np.zeros((len(x), len(fields)), np.float32)
    flat = [a.ravel() for a in fields]
    for j, w in corners(i, f):
        for k, a in enumerate(flat):
            out[:, k] += a[j] * w
    return out


ARG = [w for w in sys.argv[1:] if w != "--"]
KNOT = int(([w[5:] for w in ARG if w.startswith("knot=")] or [0])[0])
if "sim" in ARG or not os.path.exists(OUT + "/grown.npy"):
    k0 = 2 * np.pi / 190
    P = K / (1 + (K / k0) ** 2) ** 1.55 * np.exp(-(K * 2.6) ** 2)
    P[0, 0, 0] = 0
    wn = np.fft.rfftn(rng.standard_normal(N).astype(np.float32))
    d1 = wn * np.sqrt(P)
    f = np.fft.irfftn(d1 * np.exp(-(K * 10) ** 2 / 2), s=N)
    d1 /= f.std() / 2.1                                                # strength of the lumps of size 10 at the end
    s = np.stack([a.ravel() for a in grad_inv(d1)], 1)
    q = np.stack(np.meshgrid(*[(np.arange(n) + .5) * c for n, c in zip(N, CELL)], indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    a0, steps = .12, 34
    box = BOX.astype(np.float32)
    x = np.mod(q + a0 * s, box)
    p = a0 ** 1.5 * s
    aa = np.geomspace(a0, 1.0, steps + 1)
    say("start", len(x), "particles")
    for n in range(steps):
        a, b = float(aa[n]), float(aa[n + 1])
        m = float(np.sqrt(a * b))
        x = np.mod(x + p * m ** -1.5 * (m - a), box)
        g = grad_inv(np.fft.rfftn(density(x) - 1))
        p += sample(g, x) * (1.5 * m ** -.5 * (b - a))
        x = np.mod(x + p * m ** -1.5 * (b - m), box)
    np.save(OUT + "/grown.npy", x.astype(np.float32))
x = np.load(OUT + "/grown.npy").astype(np.float32)
box = BOX.astype(np.float32)
D = density(x)
say("grown, densest cell", D.max())

# ------------------------------------------------------------------ the origin goes to a knot
S = np.fft.irfftn(np.fft.rfftn(D) * np.exp(-(K * 5) ** 2 / 2), s=N)
big = np.fft.irfftn(np.fft.rfftn(D) * np.exp(-(K * 22) ** 2 / 2), s=N)
score = np.minimum(S, 14) - 1.2 * np.abs(big - 2.2) * 3
best = np.unravel_index(np.argsort(-score.ravel())[KNOT], N)
knot = (np.array(best) + .5) * CELL
say("knot", knot, "density", S[best], big[best])
shift = -LO - knot
x = np.mod(x + shift.astype(np.float32), box)
D = np.roll(D, np.round(shift / CELL).astype(int), (0, 1, 2))
np.save(OUT + "/web_density.npy", D.astype(np.float16))

# ------------------------------------------------------------------ wafers
# threads are drawn together: every particle climbs a little towards the middle of its own thread
OPT = dict(w.split('=') for w in ARG if '=' in w)
PULL, FIELD, TAG = float(OPT.get('pull', .5)), float(OPT.get('field', .008)), OPT.get('tag', '')
for R in (5.0, 4.0):
    dk = np.fft.rfftn(density(x)) * np.exp(-(K * R) ** 2 / 2)
    ds = np.fft.irfftn(dk, s=N) + .15
    g = sample([(np.fft.irfftn(1j * k * dk, s=N) / ds).astype(np.float32) for k in (KX, KY, KZ)], x)
    step = g * R * R * PULL
    step *= np.minimum(1, 5 / (np.linalg.norm(step, axis=1) + 1e-6))[:, None]
    x = np.clip(x + step, 0, box - .01)
rho = sample([density(x)], x)[:, 0]
say("density where matter is", np.percentile(rho, [5, 25, 50, 75, 95]).round(1))
# fine dust along the threads: many small points of light for the time when the web is seen from afar
r3 = np.random.default_rng(6)
w = np.clip(rho, .3, None) ** -.42 * (rho > 1.5)
pick = r3.random(len(x)) < w * (520000 / w.sum())
dust, drho = x[pick] + r3.normal(0, .5, (int(pick.sum()), 3)), rho[pick]
np.savez(OUT + "/dust.npz", x=(dust + LO).astype(np.float32), rho=drho.astype(np.float32), rnd=r3.random(len(dust)).astype(np.float32))
say("dust", len(dust))
keep = rng.random(len(x)) < np.clip((rho / 20) ** 1.1, FIELD, .5)
x, rho = x[keep], rho[keep]
# at most one in each little cell, before the slow part
cell = np.floor(x / 1.3).astype(np.int64)
_, one = np.unique((cell[:, 0] * 4000 + cell[:, 1]) * 4000 + cell[:, 2], return_index=True)
x, rho = x[one], rho[one]
say("candidates", len(x))
# sizes: many small ones, few large. Our own has size 1.
size = np.clip(np.exp(rng.normal(-.90, .55, len(x))), .12, 1.9).astype(np.float32)
order = np.argsort(-size + rng.normal(0, .15, len(x)))
x, rho, size = x[order], rho[order], size[order]


def pairs(x, r):
    """all pairs closer than r (not periodic)"""
    g = np.floor(x / r).astype(np.int64) + 1
    dim = g.max(0) + 2
    key = (g[:, 0] * dim[1] + g[:, 1]) * dim[2] + g[:, 2]
    o = np.argsort(key, kind="stable")
    ks = key[o]
    I, J = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k2 = key + (dx * dim[1] + dy) * dim[2] + dz
                lo, hi = np.searchsorted(ks, k2, "left"), np.searchsorted(ks, k2, "right")
                n = hi - lo
                i = np.repeat(np.arange(len(x)), n)
                off = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
                j = o[np.repeat(lo, n) + off]
                m = i < j
                i, j = i[m], j[m]
                d = np.linalg.norm(x[i] - x[j], axis=1)
                m = d < r
                I.append(i[m]), J.append(j[m])
    return np.concatenate(I), np.concatenate(J)


# larger ones were put first; a later one that comes too close to an earlier one goes
alive = np.ones(len(x), bool)
for r in (2.0, 3.0, 4.0, 5.0):
    idx = np.nonzero(alive)[0]
    i, j = pairs(x[idx], r)
    d = np.linalg.norm(x[idx][i] - x[idx][j], axis=1)
    need = .9 + 1.45 * (size[idx][i] + size[idx][j])                # distance grows with both sizes
    m = d < need
    i, j = i[m], j[m]
    o = np.argsort(i, kind="stable")
    ok = np.ones(len(idx), bool)
    for a, b in zip(i[o].tolist(), j[o].tolist()):
        if ok[a]:
            ok[b] = False
    alive[idx[~ok]] = False
    say("distance", r, alive.sum())
x, rho, size = x[alive], rho[alive], size[alive]
x = x + LO.astype(np.float32)
# a margin to the faces, and room round our own wafer
m = np.all((x > LO + 1.0) & (x < LO + BOX - 1.0), 1) & (np.linalg.norm(x, axis=1) > 3.2)
x, rho, size = np.concatenate([[[0, 0, 0]], x[m]]).astype(np.float32), np.concatenate([[8], rho[m]]), np.concatenate([[1.0], size[m]]).astype(np.float32)
n = len(x)
say("wafers", n, "size", np.percentile(size, [5, 50, 95]).round(2))

# ------------------------------------------------------------------ wires
KN = 9
try:
    from scipy.spatial import cKDTree
    dd, nb = cKDTree(x).query(x, KN + 1)
    dd, nb = dd[:, 1:].astype(np.float32), nb[:, 1:].astype(np.int32)
except ImportError:
    from mathutils import kdtree
    kd = kdtree.KDTree(n)
    for i, c in enumerate(x.tolist()):
        kd.insert(c, i)
    kd.balance()
    nb = np.zeros((n, KN), np.int32)
    dd = np.zeros((n, KN), np.float32)
    for i, c in enumerate(x.tolist()):
        r = [q for q in kd.find_n(c, KN + 1) if q[1] != i][:KN]
        nb[i] = [q[1] for q in r]
        dd[i] = [q[2] for q in r]
say("neighbours", np.percentile(dd[:, 0], [5, 50, 95]).round(2))
i = np.repeat(np.arange(n), KN)
j, d = nb.ravel(), dd.ravel()
a, b = np.minimum(i, j), np.maximum(i, j)
_, u = np.unique(a.astype(np.int64) * n + b, return_index=True)
a, b, d = a[u], b[u], d[u]
o = np.argsort(d)
a, b, d = a[o], b[o], d[o]
par = list(range(n))


def find(i):
    while par[i] != i:
        par[i] = par[par[i]]
        i = par[i]
    return i


tree = np.zeros(len(a), bool)
for e, (i, j) in enumerate(zip(a.tolist(), b.tolist())):
    i, j = find(i), find(j)
    if i != j:
        par[i] = j
        tree[e] = True
say("tree", tree.sum())
# relative neighbours: no third one nearer to both
rel = np.ones(len(a), bool)
for k in range(6):
    c = nb[a, k]
    m = (np.linalg.norm(x[c] - x[a], axis=1) < d) & (np.linalg.norm(x[c] - x[b], axis=1) < d) & (c != b)
    rel &= ~m
rel &= d < 26
use = tree | rel
# how much hangs behind each wire of the tree
adj = [[] for _ in range(n)]
for e in np.nonzero(tree)[0].tolist():
    adj[a[e]].append((int(b[e]), e))
    adj[b[e]].append((int(a[e]), e))
flow = np.ones(len(a))
seen = np.zeros(n, bool)
for root in range(n):
    if seen[root]:
        continue
    st, seq = [(root, -1, -1)], []
    seen[root] = True
    while st:
        i, up, e = st.pop()
        seq.append((i, up, e))
        for j, e2 in adj[i]:
            if not seen[j]:
                seen[j] = True
                st.append((j, i, e2))
    w = {i: 1 for i, _, _ in seq}
    tot = len(seq)
    for i, up, e in reversed(seq):
        if up >= 0:
            w[up] += w[i]
            flow[e] = min(w[i], tot - w[i])
a, b, d, flow = a[use], b[use], d[use], flow[use]
say("wires", len(a), "flow", np.percentile(flow, [50, 90, 99, 99.9]))

# ------------------------------------------------------------------ how each wafer stands and what it is
nrm = rng.standard_normal((n, 3))
nrm /= np.linalg.norm(nrm, axis=1)[:, None]
to = np.array([0, -.80, .60])                                         # the camera comes from there: most show their front
back = (nrm @ to) < 0
turn = back & (rng.random(n) < .88)
nrm[turn] *= -1
h = rng.standard_normal((n, 3))
tx = np.cross(h, nrm)
tx /= np.linalg.norm(tx, axis=1)[:, None]
nrm[0], tx[0] = (0, 0, 1), (1, 0, 0)
np.savez(OUT + f"/universe{TAG}.npz", x=x, size=size, rho=rho.astype(np.float32), n=nrm.astype(np.float32), tx=tx.astype(np.float32),
         rnd=rng.random((n, 8)).astype(np.float32), a=a.astype(np.int32), b=b.astype(np.int32), d=d, flow=flow.astype(np.float32),
         rw=rng.random((len(a), 4)).astype(np.float32), lo=LO, box=BOX)
say("written")

# pictures to look at
sys.path.insert(0, ROOT + "/src")
from cosmos import exr                                                # noqa: E402
P = OUT + "/../../out/cosmos/web"
os.makedirs(P, exist_ok=True)
im = np.zeros((620, 1000))
g = ((x - LO) / L * 1000).astype(int)
np.add.at(im, (619 - np.clip(g[:, 1], 0, 619), np.clip(g[:, 0], 0, 999)), size ** 2)
exr.png(P + f"/top_all{TAG}.png", np.repeat((1 - np.exp(-im * 1.2))[..., None], 3, 2))
im[:] = 0
m = np.abs(x[:, 2]) < 25
np.add.at(im, (619 - np.clip(g[m, 1], 0, 619), np.clip(g[m, 0], 0, 999)), size[m] ** 2)
exr.png(P + f"/top_slice{TAG}.png", np.repeat((1 - np.exp(-im * 2))[..., None], 3, 2))
