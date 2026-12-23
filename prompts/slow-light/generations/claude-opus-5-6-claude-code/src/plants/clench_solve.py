"""Works out how the fingers of each clencher lie when open and how they pack when it clenches (system Python, needs numba).
Every finger is a chain of balls that wants to follow its own joint angles but may not pass through other fingers, the crown or the ground.
No two fingers are alike: length and thickness differ up to 2 to 1, some fork, and each plays its own part in the fist:
  fold   straight pieces and hard knuckles, in over the middle       cross  long and late, lies over the others
  stray  never gets in: its tip stays outside and curls              dead   dry, does not move
The fist leans to one side and pulls itself into the ground (sink).
python plants/clench_solve.py   ->  plants/cache/clench.npz with, per clump: lines (stage, finger, ball, 3), r0, L, dead, par (the finger a fork grows from, or -1), node (which ball of it), sink, way"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np, numba as nb
from plants.geo import n1, ss
NS, STAGES, SWELL = 15, np.array([0, .2, .4, .6, .8, 1.0]), .08
# whorls from the outside in: (how many, length m, thickness m, ring radius as part of the crown, tilt when open, tilt when shut). lean in degrees
CLUMPS = [
    dict(seed=11, rc=.056, lean=20, cross=2, stray=2, wh=[(8, .172, .0150, .95, 86, 40), (5, .125, .0140, .58, 64, 26), (3, .080, .0115, .20, 36, 10)]),
    dict(seed=12, rc=.066, lean=14, cross=2, stray=3, wh=[(9, .155, .0140, .97, 88, 44), (7, .125, .0135, .62, 68, 30), (4, .080, .0115, .26, 42, 12)]),
    dict(seed=13, rc=.044, lean=25, cross=1, stray=2, wh=[(6, .132, .0122, .93, 84, 36), (5, .095, .0110, .46, 56, 18)]),
    dict(seed=14, rc=.076, lean=17, cross=3, stray=3, wh=[(9, .205, .0170, .97, 88, 44), (7, .165, .0155, .64, 70, 30), (4, .110, .0130, .28, 44, 14)]),
    dict(seed=15, rc=.038, lean=22, cross=1, stray=2, wh=[(6, .092, .0102, .92, 82, 34), (4, .066, .0092, .42, 52, 14)]),
    dict(seed=16, rc=.060, lean=28, cross=2, stray=2, wh=[(8, .150, .0140, .95, 85, 42), (6, .140, .0130, .56, 62, 24), (3, .085, .0112, .20, 36, 8)], lop=.35),
    dict(seed=17, rc=.054, lean=18, cross=2, stray=3, wh=[(7, .195, .0148, .95, 89, 42), (6, .130, .0130, .52, 64, 22), (2, .075, .0108, .15, 30, 6)], lop=-.28),
    dict(seed=18, rc=.029, lean=24, cross=1, stray=1, wh=[(6, .064, .0084, .90, 80, 32), (3, .046, .0074, .34, 44, 10)]),
]

@nb.njit(cache=True, fastmath=True)
def relax(X, G, R, seg, live, k, iters, rc, hc, sq, cx, cy, floor, par, node):
    """live: how strongly each finger is drawn into the fist (0 not at all). floor: how far the ground stands above the foot of the crown."""
    nf, ns = X.shape[0], X.shape[1]
    for it in range(iters):
        for f in range(nf):
            for i in range(2, ns):
                for d in range(3): X[f, i, d] += k[f] * (G[f, i, d] - X[f, i, d])
        if sq > 0:                                  # shut: everything is drawn towards the heart of the fist and packs until it touches
            for f in range(nf):
                for i in range(3, ns):
                    w = live[f] * sq * min(1.0, (i - 2) / 5.0); X[f, i, 0] -= w * (X[f, i, 0] - cx); X[f, i, 1] -= w * (X[f, i, 1] - cy); X[f, i, 2] -= w * (X[f, i, 2] - hc * 1.25)
        for f in range(nf):
            for i in range(1, ns):
                for g in range(f, nf):
                    for j in range(1, ns):
                        if g == f and j - i < 5: continue
                        if par[g] == f and j < 7 and i > node[g] - 4: continue
                        if par[g] >= 0 and par[g] == par[f] and i < 6 and j < 6: continue
                        a = X[g, j, 0] - X[f, i, 0]; b = X[g, j, 1] - X[f, i, 1]; c = X[g, j, 2] - X[f, i, 2]; w = (R[f, i] + R[g, j]) * 1.06; q = a * a + b * b + c * c
                        if q < w * w and q > 1e-12:
                            q = np.sqrt(q); m = .42 * (w - q) / q; wi = 0. if i < 2 else 1.; wj = 0. if j < 2 else 1.; t = wi + wj
                            if t == 0: continue
                            m = m * 2 / t; X[f, i, 0] -= a * m * wi; X[f, i, 1] -= b * m * wi; X[f, i, 2] -= c * m * wi; X[g, j, 0] += a * m * wj; X[g, j, 1] += b * m * wj; X[g, j, 2] += c * m * wj
        for f in range(nf):
            for i in range(2, ns):
                h = np.hypot(X[f, i, 0], X[f, i, 1]); lo = R[f, i] * .85 + floor * min(max((h / rc - 1.0) / .5, 0.), 1.)
                if X[f, i, 2] < lo: X[f, i, 2] = lo
                s = 1 - (h / (rc * 1.05)) ** 2      # crown dome
                if s > 0:
                    z = hc * np.sqrt(s) + R[f, i] * .8
                    if X[f, i, 2] < z: X[f, i, 2] += .6 * (z - X[f, i, 2])
        for _ in range(3):
            for f in range(nf):
                for i in range(1, ns):
                    a = X[f, i, 0] - X[f, i - 1, 0]; b = X[f, i, 1] - X[f, i - 1, 1]; c = X[f, i, 2] - X[f, i - 1, 2]; q = np.sqrt(a * a + b * b + c * c) + 1e-12; m = (q - seg[f]) / q; w0 = 0. if i - 1 < 2 else .5; w1 = 0. if i < 2 else 1 - w0
                    X[f, i - 1, 0] += a * m * w0; X[f, i - 1, 1] += b * m * w0; X[f, i - 1, 2] += c * m * w0; X[f, i, 0] -= a * m * w1; X[f, i, 1] -= b * m * w1; X[f, i, 2] -= c * m * w1

def swell(q, dead):
    """Fingers grow a little thicker as they shut, like a flexed arm. clencher.py draws them with the same number."""
    return np.where(dead, 1.0, 1 + SWELL * q ** 1.5)[:, None]
def turned(way, a):
    """Tilt by a radians towards the azimuth way."""
    x, y = -np.sin(way), np.cos(way); c, s = np.cos(a), np.sin(a); K = np.array([[0, 0, y], [0, 0, -x], [-y, x, 0.]]); return np.eye(3) * c + s * K + (1 - c) * np.outer([x, y, 0], [x, y, 0])
def clump(c):
    r = np.random.default_rng(c["seed"] * 101); F = []; swirl = r.choice([-1, 1]) * r.uniform(16, 34); lop = c.get("lop", 0); hc = c["rc"] * .42; way = r.uniform(0, 6.283); lean = np.radians(c["lean"]); sink = c["rc"] * r.uniform(.24, .38)
    for w, (n, L, rad, ring, to, tc) in enumerate(c["wh"]):
        gap = .55 + r.gamma(1.6, .45, n); az = r.uniform(0, 6.28) + np.cumsum(gap) / gap.sum() * 2 * np.pi          # crowded here, a hole there
        for i in range(n):
            a = az[i]; big = float(np.clip(np.exp(r.normal(0, .30)), .58, 1.42)); thick = float(np.clip(big ** .55 * np.exp(r.normal(0, .20)), .66, 1.36)); dead = w == 0 and r.random() < .15; ll = L * (1 + lop * np.cos(a - 1.0)) * big * (.60 if dead else 1); nj = int(np.clip(round(ll / .036), 3, 5)); J = (np.arange(nj) + .85) / (nj + .55) + np.r_[0, r.normal(0, .028, nj - 1)]; share = r.uniform(.45, 1.65, nj); share[0] *= .55; share *= nj / share.sum()
            F.append(dict(az=a, L=ll, r=.93 * rad * thick * (.62 if dead else 1), ring=ring * c["rc"] * r.uniform(.86, 1.05), to=to + r.normal(0, 8), tc=tc + r.normal(0, 7), dead=dead, w=w, sw=swirl * r.uniform(.1, 2.0), nj=nj, J=J, lazy=r.uniform(0, 1), lz=.25 * r.uniform(0, 1), j=r.normal(0, 1, 14), ac=-(205 - 24 * w) * r.uniform(.74, 1.12) / nj * share, pull=1.0, part="dead" if dead else "fold", par=-1, node=0, off=0.0))
    alive = [f for f in F if not f["dead"]]; order = sorted(alive, key=lambda f: -f["L"] * r.uniform(.75, 1.25))
    for f in order[:c["cross"]]:                            # over the others, last
        s = -np.sign(swirl); f |= dict(part="cross", L=f["L"] * 1.12, r=f["r"] * 1.06, lz=r.uniform(.50, .62), tc=r.uniform(18, 34), sw=s * r.uniform(45, 80), pull=.8); f["ac"] = np.array([-r.uniform(20, 40)] + [-r.uniform(38, 70) for _ in range(f["nj"] - 1)])
    rest = [f for f in order[c["cross"]:] if f["w"] < 2]
    for f in [rest[i] for i in r.choice(len(rest), c["stray"], replace=False)]:              # the tip stays outside and curls
        nj = f["nj"]; hook = r.choice([-1, 1], p=[.62, .38]); f |= dict(part="stray", r=f["r"] * r.uniform(.74, .95), tc=r.uniform(40, 66), sw=r.choice([-1, 1]) * r.uniform(25, 75), pull=0.0, lz=r.uniform(.05, .3)); f["ac"] = np.array([r.uniform(-30, 5) for _ in range(nj - 2)] + [hook * r.uniform(55, 95), hook * r.uniform(65, 120)])
    for f in [f for f in alive if f["L"] > .075 and f["w"] < 2 and r.random() < (.62 if f["part"] == "stray" else .36)]:        # forked ends
        m = int(r.integers(7, 10)); F.append(dict(f, par=F.index(f), node=m, L=f["L"] * (1 - m / (NS - 1)) * r.uniform(.70, .98), r=f["r"] * r.uniform(.58, .74), off=r.choice([-1, 1]) * r.uniform(.34, .52), pull=f["pull"], j=r.normal(0, 1, 14)))
    nf = len(F); s = np.linspace(0, 1, NS); L = np.array([f["L"] for f in F]); r0 = np.array([f["r"] for f in F]); par, node = np.array([f["par"] for f in F]), np.array([f["node"] for f in F]); taper = np.where((par >= 0)[:, None], np.interp(s, [0, .4, 1], [1.0, .80, .46])[None], np.interp(s, [0, .3, .6, .85, 1], [1.02, .92, .75, .56, .42])[None]); R = r0[:, None] * taper; seg = L / (NS - 1); dead = np.array([f["dead"] for f in F]); pull = np.array([f["pull"] * (not f["dead"]) for f in F])
    split = {F[i]["par"]: (F[i]["node"], F[i]["off"]) for i in range(nf) if par[i] >= 0}; joints = [f["J"] if f["par"] < 0 else np.array([.42, .74])[: 1 + (f["L"] > .05)] for f in F]
    def goal(q):
        G = np.zeros((nf, NS, 3)); T = turned(way, lean * q ** 1.3); m = 8; t = np.linspace(0, 1, (NS - 1) * m + 1); fine = {}
        for i, f in enumerate(F):
            if f["par"] >= 0:                               # a fork follows the finger it grows from and spreads sideways
                P, W = fine[f["par"]]; u = f["node"] / (NS - 1) + t * f["L"] / F[f["par"]]["L"]; x = np.linspace(0, 1, len(P)); at = lambda A: np.stack([np.interp(u, x, A[:, d]) for d in range(3)], -1); spread = f["off"] * f["L"] * (1.25 * t - .55 * t * t) * (1 - .45 * q); G[i] = (at(P) + at(W) * spread[:, None] + np.array([0, 0, .10 * f["L"] * f["j"][0]]) * t[:, None] ** 2)[::m]; continue
            lz = f["lz"]; e = q * .12 if f["dead"] else float(ss(0, 1, np.clip((q * (1 + lz) - lz) if lz > .4 else np.clip(q * (1 + lz) - lz * (1 - q) * (q > 0), 0, 1), 0, 1)) * .35 + .65 * np.clip((q - lz) / (1 - lz) if lz > .4 else q, 0, 1)); J, nj = f["J"], f["nj"]
            # open: an open hand, flat out with the tips turned up, a few drooping. shut: every joint folds inwards
            up = 16 if f["w"] == 0 else 9; ao = np.array([7 + 6 * f["j"][0]] + [(-up if f["lazy"] < .72 else 12) + 9 * f["j"][k + 1] for k in range(nj - 1)]) if not f["dead"] else 14 * f["j"][:nj]; th = np.radians((f["to"] * (1 - e) + f["tc"] * e) + sum(((1 - e) * ao[k] + e * f["ac"][k]) * ss(-1, 1, (t - J[k]) / .034) for k in range(nj)))
            az = f["az"] + np.radians((1 - e) * (13 * n1(t * 1.7, c["seed"] * 40 + i) * t ** .7 * 1.6) + e * f["sw"] * t); d = np.stack([np.sin(th) * np.cos(az), np.sin(th) * np.sin(az), np.cos(th)], -1); W = np.stack([-np.sin(az), np.cos(az), 0 * az], -1)
            if not f["dead"]: d, W = d @ T.T, W @ T.T
            h = min(f["ring"] / (c["rc"] * 1.05), .995); tight = 1 - .20 * (0 if f["dead"] else q); base = np.array([f["ring"] * tight * np.cos(f["az"]), f["ring"] * tight * np.sin(f["az"]), hc * np.sqrt(1 - h * h) * .8 + .002]); P = base + np.concatenate([[[0, 0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, 0) * f["L"] / (len(t) - 1)])
            if i in split: n_, o_ = split[i]; u = np.clip((t - n_ / (NS - 1)) / (1 - n_ / (NS - 1)), 0, 1); P = P - W * (o_ * .55 * f["L"] * (1 - n_ / (NS - 1)) * (1.25 * u - .55 * u * u) * (1 - .45 * q))[:, None]
            fine[i] = P, W; G[i] = P[::m]
        return G
    def tie(X, G):
        """Forks start where the finger they grow from is now."""
        for i in np.flatnonzero(par >= 0): G[i] = G[i] + (X[par[i], node[i]] - G[i, 0]); X[i, :2] = G[i, :2]
        return G
    k = np.where(dead, .5, .16); G = goal(0.0); X = G.copy(); [relax(X, tie(X, G), R, seg, pull, k, 40, c["rc"], hc, 0.0, 0.0, 0.0, 0.0, par, node) for _ in range(4)]; out = []; q0 = 0.0; heart = lambda q: tuple(np.array([np.cos(way), np.sin(way)]) * c["rc"] * .50 * q)
    for st in STAGES:
        n = max(1, int(round((st - q0) * 60)))
        for j in range(1, n + 1): q = q0 + (st - q0) * j / n; G = tie(X, goal(q)); root = par < 0; X[root, :2] = G[root, :2]; relax(X, G, R * swell(q, dead), seg, pull, k * (1 - .40 * q), 10, c["rc"], hc, .036 * float(ss(.35, 1, q)), *heart(q), sink * q, par, node)
        for _ in range(6): relax(X, tie(X, goal(st)), R * swell(st, dead), seg, pull, k * (1 - .40 * st), 10, c["rc"], hc, .036 * float(ss(.35, 1, st)), *heart(st), sink * st, par, node)
        q0 = st; Y = X.copy()
        for _ in range(1): Y[:, 2:-1] = Y[:, 2:-1] * .5 + (Y[:, 1:-2] + Y[:, 3:]) * .25          # the balls leave bumps; a finger bends smoothly
        for i in np.flatnonzero(par >= 0): Y[i] += (Y[par[i], node[i]] - Y[i, 0]) * np.linspace(1, .3, NS)[:, None]
        Y[:, :, 2] -= np.where(dead, 1.0, 1.0)[:, None] * sink * st; out.append(Y)
    part = np.array([("fold", "cross", "stray", "dead").index(f["part"]) for f in F])
    return dict(lines=np.array(out), r0=r0, L=L, dead=dead, stub=np.zeros(nf, bool), whorl=np.array([f["w"] for f in F]), rc=c["rc"], hc=hc, joints=np.array([np.pad(j, (0, 6 - len(j)), constant_values=-1) for j in joints]), par=par, node=node, sink=sink, way=way, part=part)

if __name__ == "__main__":
    import time; t = time.time(); out = {}
    for i, c in enumerate(CLUMPS):
        d = clump(c); out |= {f"{i}_{k}": v for k, v in d.items()}; X = d["lines"]; H = np.hypot(X[..., 0], X[..., 1]); print(i, X.shape, "forks", int((d["par"] >= 0).sum()), "height open/shut", X[0, ..., 2].max().round(3), X[-1, ..., 2].max().round(3), "radius", H[0].max().round(3), np.percentile(H[-1], 90).round(3), "thickness mm", (d["r0"].min() * 1e3).round(1), (d["r0"].max() * 1e3).round(1), "length", d["L"].min().round(3), d["L"].max().round(3), "stretch", np.abs(np.linalg.norm(np.diff(X[-1], axis=1), axis=-1) / (d["L"][:, None] / (NS - 1)) - 1).max().round(3), f"{time.time() - t:.0f} s", flush=True)
    p = pathlib.Path(__file__).parent / "cache"; p.mkdir(exist_ok=True); np.savez_compressed(p / "clench.npz", n=len(CLUMPS), stages=STAGES, **out)
