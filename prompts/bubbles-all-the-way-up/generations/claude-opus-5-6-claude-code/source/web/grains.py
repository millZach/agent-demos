"""Every galaxy of the web, on the same foam as the soap: sheets on its walls, threads along its seams, clusters on its corners. Millimetres, frame of the foam (still 1).
  PYTHONPATH=lib py/bin/python web/grains.py [millions=2.8]     -> out/web/grains.npz        about a minute
Each grain knows what it sits on (kind) and when the front reaches it (tau, film seconds). It follows the moving foam by its place in still 1 (web/front.py ride)."""
import os, sys, time, numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
import cam
MIL = float(sys.argv[1]) if __name__ == "__main__" and len(sys.argv) > 1 else 2.8; t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True); rng = np.random.default_rng(8); O = cam.POINT1 * 1e3; LOOK = -cam.STILL[:3, 2]; NT = int(os.environ.get("NUMBA_NUM_THREADS", 10)); os.makedirs("out/web", exist_ok=True)
@njit(inline="always")
def h3(i, j, k): n = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791); n = (n ^ (n >> 13)) * 1274126177; return ((n ^ (n >> 16)) & 0xffffff) / 16777215.
@njit(parallel=True, fastmath=True)
def noise(P, f, octs, seed):
    """0 to 1, the same as in lead/webgeo.py"""
    out = np.zeros(len(P), np.float32)
    for a in prange(len(P)):
        s = 0.; am = 1.; tot = 0.; q = f
        for o in range(octs):
            x, y, z = P[a, 0] * q + seed * 17.3 + o * 5.1, P[a, 1] * q + seed * 9.7, P[a, 2] * q - seed * 4.1; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); u, v, w = x - i, y - j, z - k; u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w); r = 0.
            for c in range(8): dx, dy, dz = c & 1, (c >> 1) & 1, c >> 2; r += h3(i + dx, j + dy, k + dz) * (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w)
            s += r * am; tot += am; am *= .55; q *= 2.03
        out[a] = s / tot
    return out
# ---------------------------------------------------------------- when the skin turns wet: the front crosses the picture like breath over a window
HEAD = np.array((.80, 0., -.52)); HEAD /= np.linalg.norm(HEAD)                                  # it comes from this side (as in still 5), towards the other
def arrival(P, ds=None):
    """film seconds at which the skin at P is wet through (54.28 at the latest: at 54.6 everything must be as in foam). ds = distance to the next seam: along the seams it runs ahead"""
    s = (P - O) @ HEAD; n = noise(P, .15, 3, 5) - .5; t = 53.36 - s / 11.2 + n * 1.4 + np.clip(P[:, 1], 0, 14) * .007
    if ds is not None: t = t - .16 * np.exp(-ds / .25) * np.clip(noise(P, .45, 2, 9) * 3 - .9, 0, 1)
    return np.clip(t, 52.35, 54.28).astype(np.float32)

if __name__ == "__main__":
    out = {k: [] for k in ("base", "off", "r", "b", "w", "kind", "parent", "uv", "foam")}
    def put(kind, foam, base, off, r, b, w, parent, uv): [out[k].append(np.asarray(v, t)) for k, v, t in (("base", base, np.float32), ("off", off, np.float32), ("r", r, np.float32), ("b", b, np.float32), ("w", w, np.float32), ("kind", np.full(len(base), kind), np.int8), ("parent", parent, np.int32), ("uv", uv, np.float32), ("foam", np.full(len(base), foam), np.int8))]
    def web(V, Q, seam, deg, n_total, box, foam, sheets=1.):
        q = V[Q]; c = q.mean(1); kq = np.nonzero(((c > box[:, 0]) & (c < box[:, 1])).all(1))[0]; q = q[kq]; nr = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); ar = np.linalg.norm(nr, axis=1) / 2; nr /= 2 * ar[:, None] + 1e-12; e = V[seam]; ks = np.nonzero(((e.mean(1) > box[:, 0]) & (e.mean(1) < box[:, 1])).all(1))[0]; e = e[ks]; el = np.linalg.norm(e[:, 1] - e[:, 0], axis=1); tree = cKDTree(e.mean(1)); say("area mm2", ar.sum().round(), "seams mm", el.sum().round())
        m = int(n_total * 3.0); i = np.minimum(np.searchsorted(np.cumsum(ar) / ar.sum(), rng.random(m)), len(q) - 1); uv = rng.random((m, 2)); u, v = uv[:, :1], uv[:, 1:]; p = q[i, 0] * (1 - u) * (1 - v) + q[i, 1] * u * (1 - v) + q[i, 2] * u * v + q[i, 3] * (1 - u) * v; ds, _ = tree.query(p.astype(np.float32), workers=NT); lum = noise(p, .55, 4, 1); fine = noise(p, 3.1, 3, 2)
        dens = (.045 + .75 * np.exp(-ds / .20)) * np.clip(lum * 3.6 - 1.35, .02, 1.6) * np.clip(fine * 3.0 - .95, .04, 1.5) * sheets; keep = rng.random(m) < dens / 1.6; p, i, ds, uv = p[keep], i[keep], ds[keep], uv[keep]; n = len(p); put(0, foam, p, nr[i] * (rng.standard_normal(n) * .085)[:, None], .0062 * np.exp(rng.normal(0, .30, n)), np.exp(rng.normal(-.35, .95, n)), np.clip(rng.normal(.34, .22, n) + .35 * np.exp(-ds / .25), 0, 1), kq[i], uv); say("sheets", n)
        m = int(n_total * .9); i = np.minimum(np.searchsorted(np.cumsum(el) / el.sum(), rng.random(m)), len(e) - 1); u = rng.random((m, 1)); p = e[i, 0] * (1 - u) + e[i, 1] * u; cl = np.clip(noise(p, .9, 4, 3) * 4.0 - 1.35, .10, 1.7); keep = rng.random(m) < cl / 2.2; p, i, u = p[keep], i[keep], u[keep]; n = len(p); g = rng.standard_normal((n, 3)) * (np.abs(rng.standard_normal(n)) ** .9 * .056)[:, None]; tg = e[i, 1] - e[i, 0]; tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12; along = np.abs(tg @ LOOK); put(1, foam, p, g, .0066 * np.exp(rng.normal(0, .32, n)), np.exp(rng.normal(-.05, .95, n)) * np.maximum(1 - along ** 2, .02) ** .5, np.clip(rng.normal(.52, .24, n), 0, 1), ks[i], np.c_[u, u]); say("threads", n)
        ci = np.nonzero(deg >= 4)[0]; cn = V[ci]; k = ((cn > box[:, 0]) & (cn < box[:, 1])).all(1); ci, cn = ci[k], cn[k]; grp = cKDTree(cn).query_ball_point(cn, .35); seen = np.zeros(len(cn), bool); mid, mi = [], []
        for a, g in enumerate(grp):
            if not seen[a]: seen[g] = True; mid.append(cn[g].mean(0)); mi.append(ci[a])
        mid, mi = np.array(mid), np.array(mi); mass = np.exp(rng.normal(0, 1.25, len(mid))); near = np.linalg.norm(mid - cam.HOME * 1e3, axis=1)
        if foam == 0: h = int(np.argmin(near)); mass[h] = np.sort(mass)[-4]; say("the knot in the middle", mid[h].round(3), "mass", mass[h].round(2)); out["home"] = mid[h]
        num = (mass / mass.sum() * n_total * .26).astype(int); i = np.repeat(np.arange(len(mid)), num); n = len(i); g = rng.standard_normal((n, 3)); g /= np.linalg.norm(g, axis=1)[:, None]; rad = .115 * (mass[i] ** .36) * np.abs(rng.standard_normal(n)) ** 1.7 + .01; put(2, foam, mid[i], g * rad[:, None] * rng.uniform(.75, 1.25, (n, 1)), .0068 * np.exp(rng.normal(0, .34, n)), np.exp(rng.normal(-.25, 1., n)), np.clip(rng.normal(.80, .16, n), 0, 1), mi[i], np.zeros((n, 2))); say("clusters", len(mid), n)
        return q, kq, nr, ar, e, tree
    z = np.load("out/foam_d.npz"); V = z["V"].astype(np.float64) * 1e3; box = np.array([[O[0] - 15.5, O[0] + 15.5], [-1.5, 12.8], [O[2] - 15.5, O[2] + 15.5]]); q, kq, nr, ar, e, tree = web(V, z["Q"], z["seam"], z["deg"], MIL * 1e6, box, 0)
    # the fine ones that close the sheets into a skin, only awake when the front is near
    m = int(MIL * .75e6); i = np.minimum(np.searchsorted(np.cumsum(ar) / ar.sum(), rng.random(m)), len(q) - 1); uv = rng.random((m, 2)); u, v = uv[:, :1], uv[:, 1:]; p = q[i, 0] * (1 - u) * (1 - v) + q[i, 1] * u * (1 - v) + q[i, 2] * u * v + q[i, 3] * (1 - u) * v; put(3, 0, p, nr[i] * (rng.standard_normal(m) * .006)[:, None], .0040 * np.exp(rng.normal(0, .30, m)), .42 * np.exp(rng.normal(-.35, .95, m)), np.clip(rng.normal(.30, .2, m), 0, 1), kq[i], uv); say("closing", m)
    # round the point we back away from: loose groups at every size (a walk with steps of all lengths), so the first seconds are not empty; and a loose field in front of the foam that passes us. All of them fall into the threads later
    sp = e.mean(1); L = []
    for w_ in range(26):
        st = .006 * (1 - rng.random(900)) ** (-1 / 1.45); d = rng.standard_normal((900, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; x = np.cumsum(d * np.minimum(st, 1.2)[:, None], 0); L.append(x[np.linalg.norm(x, axis=1) < 2.6])
    L = np.concatenate(L); L = L[np.linalg.norm(L, axis=1) > .012]; n = len(L); say("near ones", n, "nearer than .05 .2 .8 mm:", [(np.linalg.norm(L, axis=1) < x).sum() for x in (.05, .2, .8)])
    m = 260000; f = np.stack([rng.uniform(-9, 9, m), -rng.uniform(.2, 15.5, m), rng.uniform(-9, 9, m)], 1); c_ = noise(f + 40, .42, 4, 21); f = f[rng.random(m) < np.clip(c_ * 5 - 2.45, .02, 1)]; f[:, 0] += O[0]; f[:, 2] += O[2]; f[:, 1] -= .9; say("field in front", len(f)); a = np.r_[L + cam.HOME * 1e3, f]; far = np.r_[np.zeros(n), np.ones(len(f))]; front = sp[:, 1] < 3.5; ti = np.nonzero(front)[0]; _, j = cKDTree(sp[ti]).query(a * (1, .25, 1), k=6, workers=NT); j = ti[j[np.arange(len(a)), rng.integers(0, 6, len(a))]]; n = len(a)
    put(4, 0, a, rng.standard_normal((n, 3)) * .05, .0066 * np.exp(rng.normal(0, .34, n)), np.exp(rng.normal(-.05, .9, n)), np.clip(rng.normal(.55, .26, n), 0, 1), j, np.zeros((n, 2))); u = np.random.default_rng(81).random((n, 1)); goal = e[j, 0] * (1 - u) + e[j, 1] * u          # anywhere on a piece of thread, not on its middle: that gave strings of equal beads
    y = np.load("out/foam_b.npz"); V2 = y["V"].astype(np.float64) * 1e3; V2[:, 1] += 12.5; bx = np.array([[O[0] - 27, O[0] + 27], [12.5, 47], [O[2] - 27, O[2] + 27.]]); k0 = len(np.concatenate(out["r"])); web(V2, y["Q"], y["seam"], y["deg"], MIL * .8e6, bx, 1, .8)
    home = out.pop("home"); G = {k: np.concatenate(v) for k, v in out.items()}; b1 = G["foam"] == 1; dp = G["base"][b1, 1] - 12.5; G["r"][b1] *= 1 + .012 * dp; G["b"][b1] *= .62 * np.exp(-dp / 22.); G["w"][b1] = np.clip(G["w"][b1] + .12, 0, 1)
    P = G["base"].astype(np.float64); ds, _ = tree.query(P.astype(np.float32), distance_upper_bound=1.5, workers=NT); G["tau"] = arrival(P, np.minimum(ds, 1.5)); k4 = G["kind"] == 4; G["tau"][k4] = arrival(goal); say("front")
    # where a grain comes from before the web has formed: a slow, smooth drift, and thicker threads
    G["drift"] = np.stack([noise(P + s, .33, 3, s) - .5 for s in (31, 47, 63)], 1).astype(np.float32) * 5.2; g_ = np.zeros((len(P), 3), np.float32); G["drift"] -= np.array([noise(home[None] + s, .33, 3, s)[0] - .5 for s in (31, 47, 63)], np.float32) * 5.2; G["drift"][k4] = (a - goal).astype(np.float32); G["base"][k4] = goal.astype(np.float32)
    o = rng.permutation(len(P)); np.savez("out/web/grains_part.npz", home=home, **{k: v[o] for k, v in G.items() if k not in ("parent", "uv", "foam")}); os.replace("out/web/grains_part.npz", "out/web/grains.npz"); say("saved", len(P), "grains", {int(k): int((G["kind"] == k).sum()) for k in np.unique(G["kind"])}, "tau", np.percentile(G["tau"], [1, 25, 50, 75, 99]).round(2))
