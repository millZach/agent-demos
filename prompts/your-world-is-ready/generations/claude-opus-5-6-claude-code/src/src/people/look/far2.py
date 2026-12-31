"""second round for the far walkers: nobody through anybody.  People of the far pavements moved a little (x lane, y along), smallest change first; also against the near people.  far2.py [write]"""
import os, sys, json, time
os.environ["OPENBLAS_NUM_THREADS"] = "1"
_h = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, _h); sys.path.append("/root/worlds/src")
import numpy as np
from people import crowd
t0 = time.time(); T = np.round(np.arange(-3.05, 8.3, .1), 2)
S = np.load("/root/worlds/cache/city/standing.npy", allow_pickle=True).item()
HARD = ("hydrant", "post", "lamp", "bollard", "barrier", "bin", "newsbox", "steam pipe", "cone", "rack", "bicycle", "fence", "souvenir_cart", "pretzel_cart", "bags", "scaffold", "shelter", "table", "chair")
ok = np.array([n.split(".")[0] in HARD for n in S["names"]]); X = S["X"][ok[S["who"]]]; X = X[X[:, 1] > -30]
g = .04; O = np.array([-60., -35.]); N = (3000, 6200); D = np.full(N[0] * N[1], .8, "f4"); U = np.unique(np.floor((X - O) / g).astype(int), axis=0); U = U[((U > 20) & (U < np.array(N) - 20)).all(1)]
r = np.arange(-12, 13)
for a in r:
    for b in r:
        if np.hypot(a, b) * g < .48: np.minimum.at(D, (U[:, 0] + a) * N[1] + U[:, 1] + b, np.hypot(a, b) * g)
def hard(p):
    k = np.floor((p - O) / g).astype(int); m = ((k >= 0) & (k < np.array(N))).all(1); k = k[m]; return float(D[k[:, 0] * N[1] + k[:, 1]].min()) if m.any() else .8
from common import plan
def path(p):
    s = p["v"] * p["scale"] * T * (1 if p["h"] == 0 else -1); return np.array([plan.bend(p["side"], p["x"], p["y"] + q)[:2] for q in s])
F = crowd.FAR; n = len(F); P = np.stack([path(p) for p in F])
R = []
for p in crowd.PEOPLE:
    w = crowd.track(p); q = np.stack([np.interp(T, crowd.TS, w[:, k]) for k in (0, 1)], 1)
    if q[:, 1].max() > -14 or abs(q[:, 0]).max() > 19: R.append(q)
R = np.stack(R)
UMB = np.array([p["id"] in crowd.UMB for p in F])
def close(i, q):
    a = np.linalg.norm(P - q[None], axis=2).min(1); a[i] = 9; return a, np.linalg.norm(R - q[None], axis=2).min(1)
def cost(i, q):                                                              # what is wrong with this way: 0 = nobody nearer than .46 m
    a, b = close(i, q); a = a[a < .46]; b = b[b < .46]; return ((.46 - a) ** 1).sum() + .3 * len(a) + ((.46 - b)).sum() + .3 * len(b)
base = [(p["x"], p["y"]) for p in F]; now = np.array([[p["x"], p["y"]] for p in F]); C = np.array([cost(i, P[i]) for i in range(n)])
print("before: pairs nearer than .25 / .46 m:", *[sum(int((close(i, P[i])[0][i + 1:] < w).sum() + (close(i, P[i])[1] < w).sum()) for i in range(n)) for w in (.25, .46)], "%.0f s" % (time.time() - t0), flush=True)
lim = lambda p: ((22.2, 26.4) if p["side"] == "R" else (-26.4, -22.2)) if abs(p["x"]) > 15 else ((9.4, 11.8) if p["x"] > 0 else (-11.8, -9.4))
cand = sorted(((abs(dx) + .45 * abs(dy), dx, dy) for dx in np.arange(-3.9, 3.91, .15) for dy in np.arange(-13.5, 13.6, .75)))
for rnd in range(4):
    for i in np.argsort(-C):
        c0 = cost(i, P[i])
        if c0 == 0 or time.time() - t0 > 50: continue
        p = F[i]; a, b = lim(p); best = (c0 * 6, None)
        for c, dx, dy in cand:
            if c >= best[0]: break
            x, y = now[i] + (dx, dy)
            if not a <= x <= b or y < 1: continue
            q = path(dict(p, x=x, y=y))
            if hard(q) < .34: continue
            k = cost(i, q) * 6 + c
            if k < best[0]: best = (k, (x, y), q)
        if best[1]: now[i] = best[1]; P[i] = best[2]
    C = np.array([cost(i, P[i]) for i in range(n)]); print("round", rnd + 1, "still wrong:", int((C > 0).sum()), "%.0f s" % (time.time() - t0), flush=True)
    if not (C > 0).any() or time.time() - t0 > 50: break
print("after: pairs nearer than .25 / .46 m:", *[sum(int((close(i, P[i])[0][i + 1:] < w).sum() + (close(i, P[i])[1] < w).sum()) for i in range(n)) for w in (.25, .46)], "; hard things nearest %.2f" % min(hard(q) for q in P))
for i in range(n):
    a, b = close(i, P[i])
    for j in np.flatnonzero(a < .46):
        if j > i: print("  left: far", i, F[i]["id"], "- far", j, F[j]["id"], "%.2f" % a[j], "at", T[np.linalg.norm(P[i] - P[j], axis=1).argmin()], "place", now[i].round(1))
    for j in np.flatnonzero(b < .46): print("  left: far", i, F[i]["id"], "- near one", "%.2f" % b[j], "at", T[np.linalg.norm(P[i] - R[j], axis=1).argmin()], "place", P[i][np.linalg.norm(P[i] - R[j], axis=1).argmin()].round(1))
old = json.load(open(crowd.FARSET)) if os.path.exists(crowd.FARSET) else {}; new = {}
for i in range(n):
    a, b = old.get(str(i), (0, 0)); a, b = a + now[i][0] - base[i][0], b + now[i][1] - base[i][1]
    if abs(a) + abs(b) > .01: new[str(i)] = [round(float(a), 2), round(float(b), 2)]
json.dump(new, open(crowd.FARSET if "write" in sys.argv else "/tmp/people_far2.json", "w")); m = np.abs(now - np.array(base)); print(len(new), "entries; moved in this round", int((m.sum(1) > .01).sum()), "sideways middle %.1f, along middle %.1f most %.1f" % (np.median(m[m.sum(1) > .01, 0]), np.median(m[m.sum(1) > .01, 1]), m[:, 1].max()))
