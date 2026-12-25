"""python way_make.py: gives every drop its own room. Reads dump.npz (first places, written by shot_dump.py), writes ways_v1.npz, which the film reads"""
import numpy as np, math, plan as PL, way, time
from way_check import pairs, see
d = dict(np.load("dump.npz")); d["ONE"] = d["C0"] + [0, 0, .20]; rest, r0, air, r1 = (d[k].copy() for k in ("rest", "r0", "air", "r1")); N = len(rest); q = np.random.default_rng(5); FIX = 16; TR = d["TREES"]; HT, Z0 = float(d["HT"]), float(d["Z0"]); alive = np.ones(N, bool)
# ---- who goes where: neighbours on the ground stay neighbours in the air
cam = np.array([.0, 1.75, Z0 + .52]); n = np.array([.0, -4., Z0 + 1.10]) - cam; n /= np.linalg.norm(n); i = np.arange(FIX, N)
da = (air[i] - cam) @ n; dr = 1.75 - rest[i, 1]; ua = air[i, 0] / da; ur = rest[i, 0] / np.maximum(dr, .3); a = i[np.argsort(da + q.normal(0, .02, len(i)) * da)]; r = i[np.argsort(dr)]; C = 420; to = np.zeros(N, int)
for k in range(0, len(i), C): x, y = r[k:k + C], a[k:k + C]; to[x[np.argsort(rest[x, 0] / np.maximum(1.75 - rest[x, 1], .3))]] = y[np.argsort(air[y, 0])]
air[i], r1[i] = air[to[i]], r1[to[i]]
# ---- on the ground: none in a trunk, none touching
for x, y, w in TR: alive[FIX:] &= (np.hypot(rest[:, 0] - x, rest[:, 1] - y) > w * 1.02)[FIX:]
for _ in range(6):
    p, g = pairs(rest, np.where(alive, r0, 0)); g = g - .0002; m = g < 0; p, g = p[m], g[m]
    if not len(p): break
    s = np.where((r0[p[:, 0]] < r0[p[:, 1]]) & (p[:, 0] >= FIX) | (p[:, 1] < FIX), p[:, 0], p[:, 1]); np.add.at(r0, s, g); bad = np.unique(s[r0[s] < .0007]); alive[bad[bad >= FIX]] = False; r0 = np.maximum(r0, .0003)
print("ground: drops left", alive.sum(), "touching", len(p))
# ---- in the air: push the smaller one away until there is a gap as wide as a small drop
R = np.where(alive, r1, 0.)
for k in range(60):
    p, g = pairs(air, np.where(alive, r1 * 1.12 + .0012, 0.)); m = g < 0; p, g = p[m], g[m]
    if not len(p): break
    v = air[p[:, 1]] - air[p[:, 0]]; L = np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6); v = v / L; w = r1[p[:, 0]] ** 2 / (r1[p[:, 0]] ** 2 + r1[p[:, 1]] ** 2); w = np.where(p[:, 0] < FIX, 1., np.where(p[:, 1] < FIX, 0., w)); mv = np.zeros_like(air); np.add.at(mv, p[:, 1], v * (-g * w * .7)[:, None]); np.add.at(mv, p[:, 0], v * (g * (1 - w) * .7)[:, None]); air += mv
print("air: rounds", k, "still touching", len(p)); d.update(rest=rest, r0=r0, air=air, r1=r1)
# ---- on the way: starts are smooth, not by chance; whoever would still touch another drop or go through a trunk stays out
d["ls"] = PL.LIFT[0] + (PL.LIFT[1] - PL.LIFT[0] - 2.6) * np.clip(np.hypot(rest[:, 0], rest[:, 1]) / 11, 0, 1) ** .8 * q.uniform(.9, 1.05, N) + q.uniform(0, .30, N); d["ls"][0] = np.load("dump.npz")["ls"][0]; far = np.linalg.norm(air - d["ONE"], axis=1); k_ = np.argsort(np.argsort(far * q.uniform(.30, 1.7, N))) / N; d["fs"] = PL.FLOW[0] + (PL.FLOW[1] - PL.FLOW[0] - 2.3) * k_ ** .50; d["fs"][0] = np.load("dump.npz")["fs"][0]
src = open("shot_film.py", encoding="utf8").read(); from numpy import interp; exec(src[src.index("_ck = ["):src.index("# ---- the light of the film")]); eye_at = lambda t: cam_at(t)[:3]
t0 = time.time(); out1 = out2 = out3 = out4 = 0; old = None
for t in np.arange(25., 37.2, .05):
    P, R = way.places(t, d); R = np.where(alive, R, 0.); ok, px = see(P, R, t, d); ok &= px > 1.3; p, g = pairs(P, R); near = np.linalg.norm(P - d["ONE"], axis=1) < .30; m = (g < 0) & ok[p[:, 0]] & ok[p[:, 1]] & ~near[p[:, 0]] & (p[:, 0] > 0); p = p[m]; s = np.where((r1[p[:, 0]] < r1[p[:, 1]]) & (p[:, 0] >= FIX), p[:, 0], p[:, 1]); s = s[s >= FIX]; out1 += len(np.unique(s)); alive[s] = False
    e = eye_at(t); c = (np.linalg.norm(P - e, axis=1) < R + .30 + (.12 if t > 34 else 0)) & alive & (R > 0); c[:1] = False; out4 += c.sum(); alive[c] = False                       # too close to the lens
    b = np.zeros(N, bool)
    for x, y, w in TR: b |= np.hypot(P[:, 0] - x, P[:, 1] - y) < w * .98
    b &= ok & alive; b[:FIX] = False; out2 += b.sum(); alive[b] = False
    if old is not None: st = np.linalg.norm(P - old[0], axis=1) / .05; med = np.maximum(old[1] * 1.0, .35); c = (st > 4 * med + 1.2) & ok & alive & (old[1] > 0) & (t < 36.4); c[:FIX] = False; out3 += c.sum(); alive[c] = False      # a dash around the middle of a trunk
    old = (P, st if old is not None else np.zeros(N))
out5 = 0; old = None
for t in np.arange(25.2, 39.3, 1 / 30):                                                                                  # nobody darts across the picture
    P, R = way.places(t, d); c_ = cam_at(t); e, g_ = c_[:3], c_[3:6]; F = math.exp(c_[6]); n = (g_ - e) / np.linalg.norm(g_ - e); r = np.cross(n, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, n); v = P - e; z = np.maximum(v @ n, .02); s = F / 36 * 2560 / z; xy = np.stack([v @ r * s, v @ u * s], 1); ok = (v @ n > .05) & (np.abs(xy[:, 0]) < 1350) & (np.abs(xy[:, 1]) < 780) & (R * s > 2.5) & alive
    if old is not None: c = ok & old[1] & (np.linalg.norm(xy - old[0], axis=1) > (70 if t < 35 else 200 if t < 36.4 else 900)); c[:FIX] = False; out5 += c.sum(); alive[c] = False
    old = (xy, ok)
print("on the way: taken out for touching", out1, "for trunks", out2, "for dashes", out3, "for the lens", out4, "for darting", out5, "left", alive.sum(), round(time.time() - t0, 1), "s"); d["r0"] = np.where(alive, r0, 0.); d["r1"] = np.where(alive, r1, 0.); np.savez("ways_v1.npz", **{k: d[k] for k in ("rest", "r0", "air", "r1", "ls", "fs")}, alive=alive)
