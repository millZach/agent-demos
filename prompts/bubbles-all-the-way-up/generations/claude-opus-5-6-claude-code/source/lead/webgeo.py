"""Every galaxy there is, on the same foam: clusters on its corners, threads along its seams, thin sheets on its walls. Where the skin closes they get finer and denser and then melt into it.
PYTHONPATH=lib py/bin/python lead/webgeo.py foam [behind] [millions]  -> out/web_<foam>.npz (metres)"""
import sys, time, numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
name = sys.argv[1]; back = sys.argv[2] if len(sys.argv) > 2 else ""; MIL = float(sys.argv[3]) if len(sys.argv) > 3 else 4.; t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True); rng = np.random.default_rng(8)
@njit(inline="always")
def h3(i, j, k): n = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791); n = (n ^ (n >> 13)) * 1274126177; return ((n ^ (n >> 16)) & 0xffffff) / 16777215.
@njit(parallel=True, fastmath=True)
def noise(P, f, octs, seed):
    out = np.zeros(len(P))
    for a in prange(len(P)):
        s = 0.; am = 1.; tot = 0.; q = f
        for o in range(octs):
            x, y, z = P[a, 0] * q + seed * 17.3 + o * 5.1, P[a, 1] * q + seed * 9.7, P[a, 2] * q - seed * 4.1; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); u, v, w = x - i, y - j, z - k; u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w); r = 0.
            for c in range(8): dx, dy, dz = c & 1, (c >> 1) & 1, c >> 2; r += h3(i + dx, j + dy, k + dz) * (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w)
            s += r * am; tot += am; am *= .55; q *= 2.03
        out[a] = s / tot
    return out
def front(P):
    """0 = still universe, 1 = wet foam (mm)"""
    n = noise(P, .16, 3, 5); return np.clip(((P[:, 0] * .80 - P[:, 2] * .52) / 7.5 + (n - .5) * 2.6 + .54) / 1.0, -1.5, 2.5)
def web(V, Q, seam, deg, n_total, near, box, sheets=1.):
    """-> position, radius, brightness, warmth"""
    q = V[Q]; c = q.mean(1); k = ((c > box[:, 0]) & (c < box[:, 1])).all(1); q = q[k]; nr = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); ar = np.linalg.norm(nr, axis=1) / 2; nr /= 2 * ar[:, None] + 1e-12
    e = V[seam]; ks = ((e.mean(1) > box[:, 0]) & (e.mean(1) < box[:, 1])).all(1); e = e[ks]; el = np.linalg.norm(e[:, 1] - e[:, 0], axis=1); tree = cKDTree(e.mean(1)); P = []
    m = int(n_total * 3.0); i = np.searchsorted(np.cumsum(ar) / ar.sum(), rng.random(m)); i = np.minimum(i, len(q) - 1); u, v = rng.random((2, m, 1)); p = q[i, 0] * (1 - u) * (1 - v) + q[i, 1] * u * (1 - v) + q[i, 2] * u * v + q[i, 3] * (1 - u) * v; ds, _ = tree.query(p, workers=32); lum = noise(p, .55, 4, 1); fine = noise(p, 3.1, 3, 2); f = front(p); clos = np.exp(-((f - .62) / .42) ** 2)
    dens = (.045 + .75 * np.exp(-ds / .20)) * np.clip(lum * 3.6 - 1.35, .02, 1.6) * np.clip(fine * 3.0 - .95, .04, 1.5) * sheets; dens = dens * (1 - clos) + clos * 1.3; dens *= np.clip((1.25 - f) / .45, 0, 1); keep = rng.random(m) < dens / 1.6; p, i, clos, ds = p[keep], i[keep], clos[keep], ds[keep]; p = p + nr[i] * (rng.standard_normal(len(p)) * (.085 * (1 - .93 * clos)))[:, None]; b = np.exp(rng.normal(-.35, .95, len(p))) * (1 - .75 * clos); r = .0062 * np.exp(rng.normal(0, .30, len(p))) * (1 - .45 * clos); P.append((p, r, b, np.clip(rng.normal(.34, .22, len(p)) + .35 * np.exp(-ds / .25), 0, 1))); say("sheets", len(p))
    m = int(n_total * .9); i = np.searchsorted(np.cumsum(el) / el.sum(), rng.random(m)); i = np.minimum(i, len(e) - 1); u = rng.random((m, 1)); p = e[i, 0] * (1 - u) + e[i, 1] * u; cl = np.clip(noise(p, .9, 4, 3) * 4.2 - 1.5, .06, 2.2); f = front(p); clos = np.exp(-((f - .62) / .42) ** 2); keep = rng.random(m) < cl / 2.2 * np.clip((1.3 - f) / .4, 0, 1); p, cl, clos = p[keep], cl[keep], clos[keep]; g = rng.standard_normal((len(p), 3)); g *= (np.abs(rng.standard_normal(len(p))) ** .9 * .056)[:, None]; p = p + g; P.append((p, .0066 * np.exp(rng.normal(0, .32, len(p))), np.exp(rng.normal(-.05, .95, len(p))) * (1 - .55 * clos), np.clip(rng.normal(.52, .24, len(p)), 0, 1))); say("threads", len(p))
    cn = V[deg >= 4]; cn = cn[((cn > box[:, 0]) & (cn < box[:, 1])).all(1)]; t = cKDTree(cn); grp = t.query_ball_point(cn, .35); seen = np.zeros(len(cn), bool); mid = []
    for a, g in enumerate(grp):
        if not seen[a]: seen[g] = True; mid.append(cn[g].mean(0))
    mid = np.array(mid); f = front(mid); mass = np.exp(rng.normal(0, 1.25, len(mid))) * np.clip((1.25 - f) / .4, 0, 1); num = (mass / mass.sum() * n_total * .26).astype(int); i = np.repeat(np.arange(len(mid)), num); g = rng.standard_normal((len(i), 3)); g /= np.linalg.norm(g, axis=1)[:, None]; rad = .115 * (mass[i] ** .36) * np.abs(rng.standard_normal(len(i))) ** 1.7 + .01; p = mid[i] + g * rad[:, None] * rng.uniform(.75, 1.25, (len(i), 1)); P.append((p, .0068 * np.exp(rng.normal(0, .34, len(i))), np.exp(rng.normal(-.25, 1., len(i))), np.clip(rng.normal(.80, .16, len(i)), 0, 1))); say("clusters", len(mid), len(i)); return [np.concatenate(x) for x in zip(*P)], mid, e, mass
z = np.load(f"out/foam_{name}.npz"); V = z["V"].astype(np.float64) * 1e3; box = np.array([[-20, 20], [-1.5, 12.8], [-13, 13.]]); (p, r, b, w), mid, e, mass = web(V, z["Q"], z["seam"], z["deg"], int(MIL * 1e6), True, box)
if back:                                                                                          # the universe goes on behind
    y = np.load(f"out/foam_{back}.npz"); V2 = y["V"].astype(np.float64) * 1e3; V2[:, 1] += 12.5; bx = np.array([[-46, 46], [12.5, 47], [-29, 29.]]); (p2, r2, b2, w2), *_ = web(V2, y["Q"], y["seam"], y["deg"], int(MIL * .9e6), False, bx, .8); fade = np.exp(-(p2[:, 1] - 12.5) / 22.); p, r, b, w = np.r_[p, p2], np.r_[r, r2 * (1 + .012 * (p2[:, 1] - 12))], np.r_[b, b2 * .62 * fade], np.r_[w, np.clip(w2 + .12, 0, 1)]
# galaxies near enough to see their shape
ne = 9000; i = rng.integers(0, len(e), ne * 3 // 4); s = np.r_[e[i].mean(1) + rng.normal(0, .16, (len(i), 3)), mid[rng.choice(len(mid), ne // 4, p=mass / mass.sum())] + rng.normal(0, .22, (ne // 4, 3))]; f = front(s); s = s[rng.random(len(s)) < np.clip((1.0 - f) / .5, 0, 1)]; n = rng.standard_normal((len(s), 3)); n /= np.linalg.norm(n, axis=1)[:, None]; size = np.clip(.036 * np.exp(rng.normal(0, .60, len(s))), .014, .20)
big = 70; k = e[rng.choice(np.nonzero((e.mean(1)[:, 1] < 4.) & (np.abs(e.mean(1)[:, 0]) < 16) & (np.abs(e.mean(1)[:, 2]) < 9))[0], big)].mean(1) + rng.normal(0, .5, (big, 3)); k[:, 1] -= rng.uniform(0, 2.2, big); k = k[front(k) < .35]; nk = rng.standard_normal((len(k), 3)); nk /= np.linalg.norm(nk, axis=1)[:, None]; s = np.r_[s, k]; n = np.r_[n, nk]; size = np.r_[size, rng.uniform(.17, .40, len(k)) * rng.uniform(.75, 1.1, len(k))]; hero = len(k)                                # a few near ones that show their arms
np.savez(f"out/web_{name}.npz", p=(p * 1e-3).astype(np.float32), r=(r * 1e-3).astype(np.float32), b=b.astype(np.float32), w=w.astype(np.float32), s=(s * 1e-3).astype(np.float32), n=n.astype(np.float32), size=(size * 1e-3).astype(np.float32), sb=np.r_[1.5 * np.exp(rng.normal(0, .6, len(s) - hero)), rng.uniform(.8, 1.7, hero)].astype(np.float32), hero=hero, wetV=front(V).astype(np.float32), wetW=front(np.load(f"out/wet_{name}.npz")["W"].astype(np.float64) * 1e3).astype(np.float32)); say("saved", len(p), "points", len(s), "small galaxies")
