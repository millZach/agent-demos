"""far walkers (crowd.FAR) round what stands on the pavements: smallest sidestep (x of the lane), else a bit further on (y), so that nothing is nearer than .36 m and nobody nearer than .5 m, film -3 .. 8.25 s.  far.py [write]  writes src/people/farset.json {number: [dx, dy]}, without "write" only /tmp/people_far.json. what stands about: cache/city/standing.npy"""
import os, sys, json, time
os.environ["OPENBLAS_NUM_THREADS"] = "1"
_h = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, _h); sys.path.append("/root/worlds/src")
import numpy as np
from people import crowd
OUT = crowd.FARSET if "write" in sys.argv else "/tmp/people_far.json"
BEFORE = json.load(open(crowd.FARSET)) if os.path.exists(crowd.FARSET) else {}
t0 = time.time()
S = np.load("/root/worlds/cache/city/standing.npy", allow_pickle=True).item()
HARD = ("hydrant", "post", "lamp", "bollard", "barrier", "bin", "newsbox", "steam pipe", "cone", "rack", "bicycle", "fence", "souvenir_cart", "pretzel_cart", "bags", "scaffold", "shelter", "table", "chair")
ok = np.array([n.split(".")[0] in HARD for n in S["names"]])
X = S["X"][ok[S["who"]]]; W = S["who"][ok[S["who"]]]
X = X[X[:, 1] > -26]
T = np.round(np.arange(-3, 8.26, .15), 2)
def path(p): return np.array([crowd.place(p, t)[:2] for t in T])
def near(p):
    if "side" in p: return path(p)
    w = crowd.track(p); return np.stack([np.interp(T, crowd.TS, w[:, k]) for k in (0, 1)], 1)
F = crowd.FAR; P = [path(p) for p in F]; Q = [q for q in map(near, crowd.PEOPLE) if q[:, 1].max() > -12]
print(len(F), "far,", len(Q), "near ones beside them,", len(X), "points,", "%.0f s" % (time.time() - t0), flush=True)
g = .04; O = np.array([-60., -30.]); N = (3000, 6000); D = np.full(N[0] * N[1], .8, "f4")
U = np.unique(np.floor((X - O) / g).astype(int), axis=0); U = U[((U > 20) & (U < np.array(N) - 20)).all(1)]
r = np.arange(-12, 13); ox, oy = [q.ravel() for q in np.meshgrid(r, r)]
for a, b in zip(ox, oy):
    d = np.hypot(a, b) * g
    if d < .48: np.minimum.at(D, (U[:, 0] + a) * N[1] + U[:, 1] + b, d)
def hard(p):
    k = np.floor((p - O) / g).astype(int); m = ((k >= 0) & (k < np.array(N))).all(1); k = k[m]; return float(D[k[:, 0] * N[1] + k[:, 1]].min()) if m.any() else .8
def people(i, p): return min([np.hypot(*(p - q).T).min() for j, q in enumerate(P) if j != i] + [np.hypot(*(p - q).T).min() for q in Q])
bad = [(hard(P[i]), i) for i in range(len(F))]; bad = sorted(b for b in bad if b[0] < .3)
print(len(bad), "go through or touch something", flush=True)
lim = {("R", 1): (22.2, 26.4), ("L", 1): (-26.4, -22.2), ("L", 0): (-11.8, -9.4), ("R", 0): (9.4, 11.8)}
out, left = {}, []
for d, i in bad:
    p = F[i]; a, b = lim[p["side"], int(abs(p["x"]) > 15)]; was = people(i, P[i]); best = None
    for dy in (0, .4, -.4, .8, -.8, 1.4, -1.4, 2.2, -2.2, 3.5, -3.5, 5, -5, 7, -7, 9, -9, 12, -12):
        for dx in np.arange(-3.6, 3.61, .15):
            c = abs(dx) + .6 * abs(dy)
            if not a <= p["x"] + dx <= b or best and c >= best[0] or p["y"] + dy < 1: continue
            q = path(dict(p, x=p["x"] + dx, y=p["y"] + dy))
            if hard(q) < .36 or people(i, q) < min(.5, was): continue
            best = (c, float(dx), float(dy), q)
    if best: P[i] = best[3]; out[i] = [round(best[1], 2), round(best[2], 2)]
    else: left.append(i)
    if time.time() - t0 > 52: print("time is up at", len(out)); break
for i, v in out.items():                                                 # a second run adds to the first
    a = BEFORE.get(str(i), (0, 0)); BEFORE[str(i)] = [round(v[0] + a[0], 2), round(v[1] + a[1], 2)]
json.dump(BEFORE, open(OUT, "w"))
if not out: print("nobody to move;", len(left), "left"); sys.exit()
print(len(out), "moved, sidestep middle %.2f most %.2f;" % (np.median([abs(v[0]) for v in out.values()]), max(abs(v[0]) for v in out.values())), sum(v[1] != 0 for v in out.values()), "also along; no place for", [(i, F[i]["id"], F[i]["side"], round(F[i]["x"], 1), round(F[i]["y"], 1)) for i in left], "%.0f s" % (time.time() - t0))
