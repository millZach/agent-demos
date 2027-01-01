"""rain water in the hollows of the fine trail; joins both parts to lib/trail30.npz:  python flood30.py A &  python flood30.py B &  wait; python flood30.py join"""
import sys, time, heapq, numpy as np
from scipy import ndimage as nd
T0 = time.time(); k = sys.argv[1]; cd = "/root/collie/cache/"
if k == "join":
    out = {}
    for q in "AB":
        z = np.load(cd + "trail30_%s.npz" % q); d = np.load(cd + "trail30w_%s.npy" % q); out.update({a + q: z[a].astype(np.float32) for a in ("S", "U", "WR", "WL", "Z", "G", "E")}); out["D" + q] = d.astype(np.float32); out["LIFT"] = z["LIFT"]; out["PAN"] = z["PAN"]
    np.savez("/root/collie/lib/trail30.npz", **out); print({a: v.shape for a, v in out.items()}); sys.exit()
z = np.load(cd + "trail30_%s.npz" % k); Zg = z["Z"]; E = z["E"]; ns, nc = Zg.shape; n = ns * nc; F = np.full((ns, nc), np.inf); H = []
for i in range(ns):
    for j in (0, nc - 1): F[i, j] = Zg[i, j]; H.append((Zg[i, j], i * nc + j))
for j in range(1, nc - 1):
    for i in (0, ns - 1): F[i, j] = Zg[i, j]; H.append((Zg[i, j], i * nc + j))
heapq.heapify(H); fl = F.ravel().tolist(); zl = Zg.ravel().tolist(); pop, push = heapq.heappop, heapq.heappush; inf = float("inf")
while H:
    h, i = pop(H); c = i % nc
    for j in (i - nc, i + nc, i - 1, i + 1):
        if j < 0 or j >= n or (j == i - 1 and c == 0) or (j == i + 1 and c == nc - 1) or fl[j] != inf: continue
        v = zl[j]; v = h if h > v else v; fl[j] = v; push(H, (v, j))
F = np.array(fl).reshape(ns, nc); dep = F - Zg; seep = .0040 if k == "A" else .0085; dep[E > .04] = 0; dep[z["PUD"] < .16] = 0; lev = np.where(dep > seep + .001, F - seep, np.nan); lab, nl = nd.label(np.isfinite(lev)); ix = np.arange(nl + 1); siz = nd.sum(np.ones(lab.shape), lab, ix); top = nd.maximum(dep, lab, ix); keep = (siz >= 14) & (top > .0065); keep[0] = False; lev[~keep[lab]] = np.nan
le = np.where(np.isfinite(lev), lev, -np.inf)
for _ in range(7): le = np.maximum(le, np.where(np.isfinite(lev), lev, nd.maximum_filter(le, 3)))
D = np.where(np.isfinite(lev), lev - Zg, np.minimum(le - Zg, -.0004)); D = np.maximum(D, -.2); np.save(cd + "trail30w_%s.npy" % k, D); on = E < 0; S = z["S"]
print(k, "water on %.1f %% of the surface, %d places, deepest %.1f cm, %.0f s" % (100 * (D[on] > 0).mean(), keep.sum(), 100 * D[on].max(), time.time() - T0)); print(" share per 20 m:", " ".join("%d:%.0f" % (a, 100 * (D[(S >= a) & (S < a + 20)][on[(S >= a) & (S < a + 20)]] > 0).mean()) for a in range(int(S[0]), int(S[-1]) - 5, 20)))
