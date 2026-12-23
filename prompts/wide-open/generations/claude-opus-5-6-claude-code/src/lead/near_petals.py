"""Which petals of the stream at the birth (time/tm_us.py) come so near to our eyes that they cover the picture.
  blender -b --factory-startup -P lead/near_petals.py -- 2540 2640     (counts only, draws nothing)
One line for each film picture and petal that covers more than 2 % of it, as a round disc."""
import math, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/time", "/root/work/wideopen/worlds"]
import numpy as np, film, tm_path, tm_us
a, b = (int(x) for x in sys.argv[sys.argv.index("--") + 1:][:2]); r = np.random.default_rng(8); N = 640
for k in range(11): r.normal(0, 2.6, 3); r.normal(0, .34, 3)                     # the ribbons take their numbers first
z = r.normal(0, 1, (N, 3)); z /= np.linalg.norm(z, axis=1)[:, None]; tau = r.uniform(37.00, 38.30, N); A = r.normal(0, 3.2, (N, 3)); B = z * (.75 + r.random((N, 1)) ** 1.4 * 2.3); rn = r.random(N); sz = .055 + .13 * r.random(N) ** 2.5; idx = r.choice(4, N, p=[.24, .26, .2, .3])
TO = tm_us.place(0.0)[0] + [0, 0, .45]; C = np.array([float(x) for x in tm_us.CROWN]); step = lambda e0, e1, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - e0) / (e1 - e0), 0, 1))
def at(t):
    e = (t - tau) / .62; k = np.maximum(e, 0)[:, None]; p = C + A + (TO + B - C - A) * k + np.stack([np.sin(t * 5 + rn * 40) * .15, np.sin(t * 4 + rn * 71) * .15, np.sin(k[:, 0] * 3.1416) * 1.3], 1); return p, sz * step(.02, .25, e) * step(2.3, 1.7, e)
gx, gy = np.meshgrid((np.arange(48) + .5) / 24 - 1, ((np.arange(27) + .5) / 13.5 - 1) * 9 / 16)
for F in range(a, b + 1):
    u = film.own("time", F); w = film.rate(F); sum_ = {}; near = {}
    for d in np.linspace(-.25, .25, 41):                                          # while the shutter is open
        t = (u + d * w) / 60; e = tm_path.path(t); m = np.asarray(e["m"]); p, s = at(t); q = (p - m[:3, 3]) @ m[:3, :3]; dist = np.linalg.norm(q, axis=1); half = math.tan(math.radians(e["hfov"]) / 2)
        for i in np.where((s > .001) & (dist < 2.0) & (q[:, 2] < -.004))[0]:
            h = -q[i, 2] * half; c = ((gx - q[i, 0] / h) ** 2 + (gy - q[i, 1] / h) ** 2 < (s[i] / h) ** 2).mean(); sum_[i] = sum_.get(i, 0) + c / 41; near[i] = min(near.get(i, 9), dist[i])
    for i, c in sorted(sum_.items(), key=lambda x: -x[1]):
        if c > .02: print(f"picture {F}  petal {i:3d} kind {idx[i]}  nearest {near[i]:.2f} m, radius {sz[i]:.3f}, covers {100 * c:.0f} % of the picture on average while the shutter is open")
if "near" in sys.argv:
    for F in range(a, b + 1):
        t = film.own("time", F) / 60; e = tm_path.path(t); m = np.asarray(e["m"]); p, s = at(t); q = (p - m[:3, 3]) @ m[:3, :3]; dist = np.linalg.norm(q, axis=1); o = np.argsort(np.where(s > .001, dist, 99))[:4]; print(F, f"t {t:.4f}", m[:3, 3].round(2), " | ".join(f"{i} {dist[i]:.2f} m r {s[i]:.3f} ({q[i, 0]:+.2f} {q[i, 1]:+.2f} ahead {-q[i, 2]:+.2f})" for i in o))
