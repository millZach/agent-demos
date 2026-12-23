"""Finds worlds/ease.json: how much narrower, further tilted and turned each petal must be on its way down so that it does not go through its neighbours or the next ring. Laptop, no Blender.
python worlds/fit.py 0 = improves ring 0 while rings next to it stay as they are in ease.json (about 1 min; writes out/fit0.json). `python worlds/fit.py join 0 2` takes those results over. Even rings together, then odd rings."""
import sys, os, math, time, json
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/worlds"]; os.environ["PETALS"] = "1"
import numpy as np; np.seterr(all="ignore")
import pierce; from pierce import F, B, drawcam, W, HH
org = F.petal_matrix; EPS = .004; EJ = H + "/worlds/ease.json"; F.BUMP.clear(); RINGS = 4


def pm(p, t, q):
    F.EASE[f"{p['ring']}_{p['i']}"] = q; return np.asarray(org(p, t))


def dep(p, q, T, cams):
    F.EASE[f"{p['ring']}_{p['i']}"] = q; return np.stack([pierce.depth(p, t, *c) for t, c in zip(T, cams)]).astype(np.float32)


def seen(X, m1, a1, m2, n):
    """Visible points where this petal and the frontmost of the others stand in each other, summed over pictures and neighbours."""
    f = np.arange(len(X))[:, None] * n + a1; u, v = X < m1 - EPS, (X > m1 + EPS) & (X < m2) & np.isfinite(m1); return int(np.minimum(np.bincount(f[u], minlength=len(X) * n), np.bincount(f[v], minlength=len(X) * n)).sum())


def ring(j):
    E = json.load(open(EJ)); a, d = B.OPEN[j]; T = [f / 60 for f in range(a + 16, min(a + d + 38, 2600), 4)]; cams = []; t0 = time.time()
    for t in T:
        g, hf = drawcam.cam(t); cams.append((g, W / 2 / math.tan(math.radians(hf) / 2)))
    PL = [p for p in F.petal_list() if j - 1 <= p["ring"] <= min(j + 2, 6)]; D = {(p["ring"], p["i"]): dep(p, E.get(f"{p['ring']}_{p['i']}", (0, 0, 0)), T, cams) for p in PL}
    mine = [p for p in PL if p["ring"] == j]; K = list(D); A = np.stack([D[k] for k in K]); n = len(K)
    def others(i):
        Z = A[[k for k in range(n) if k != i]]; o = np.argpartition(Z, 1, 0)[:2]; z = np.take_along_axis(Z, o, 0); f = z[0] <= z[1]; return np.where(f, z[0], z[1]), np.where(f, o[0], o[1]), np.where(f, z[1], z[0])
    tot = lambda: sum(seen(A[K.index((j, p["i"]))], *others(K.index((j, p["i"]))), n) for p in mine); was = tot()
    for b_, c_, a_ in ((.05, .04, .06), (.03, .02, .04)):
        for p in mine:
            i0 = K.index((j, p["i"])); O = others(i0); q0 = tuple(E.get(f"{j}_{p['i']}", (0, 0, 0))); c = lambda X, q: seen(X, *O, n) + 25 * (6 * q[0] ** 2 + 6 * q[1] ** 2 + 10 * q[2] ** 2); best = c(A[i0], q0)
            for u, h in ((1, b_), (2, c_), (0, a_)):
                for sg in (1, -1):
                    hit = False
                    for z in range(4):
                        q = list(q0); q[u] = round(q[u] + sg * h, 3)
                        if not (0 <= q[0] <= .26 and abs(q[1]) <= .26 and abs(q[2]) <= .17): break
                        X = dep(p, q, T, cams); v = c(X, q)
                        if v >= best - 1: break
                        best, q0, hit = v, tuple(q), True; A[i0] = X
                    if hit: break
            E[f"{j}_{p['i']}"] = q0
        print("ring", j, "was", was, "now", tot(), round(time.time() - t0), "s", flush=True)
        json.dump({f"{j}_{p['i']}": E[f"{j}_{p['i']}"] for p in mine}, open(H + f"/out/fit{j}.json", "w"))
        if time.time() - t0 > 40: break


if __name__ == "__main__":
    if sys.argv[1] == "join":
        E = json.load(open(EJ)); [E.update(json.load(open(H + f"/out/fit{j}.json"))) for j in sys.argv[2:]]; json.dump(E, open(EJ, "w"))
    else: ring(int(sys.argv[1]))
