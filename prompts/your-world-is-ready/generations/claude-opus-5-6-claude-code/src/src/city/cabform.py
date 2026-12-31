"""Finer nets of taxi, sedan and suv (edges of 9 mm instead of 18, laid exactly on the form, so that the creases shine in one line) and clean edges of the windows.
    ./W -f -p -m 2 -t 2 src/city/cabform.py          -> cache/city/cars/<kind>.npz, the pictures beside it are links to cache/people/cars"""
import glob
import os
import sys

sys.path[:0] = ["/root/worlds/cache/people/dev", "/root/worlds/src"]
import numpy as np

from people import body, carform

IN, OUT = carform.OUT, "/root/worlds/cache/city/cars"
PANE = {"taxi": ((.98, 1.045), (.40, .080), -.24, -1.16, (-1.78, 1.12)), "sedan": ((.86, .985), (.22, .080), -.36, -1.22, (-1.40, 1.02)), "suv": ((1.02, 1.17), (.46, .10), -.28, -1.30, (-2.12, 1.19))}      # as in carform.paint


def refine(D, f, m=2):
    V, Q, uv = D["V"].astype(float), D["Q"].astype(int), D["uv"].astype(float)
    a = np.linspace(0, 1, m + 1)
    u, v = [x.ravel() for x in np.meshgrid(a, a, indexing="ij")]
    w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
    P, T = np.einsum("kc,fcd->fkd", w, V[Q]).reshape(-1, 3), np.einsum("kc,fcd->fkd", w, uv)
    i, j = [x.ravel() for x in np.meshgrid(np.arange(m), np.arange(m), indexing="ij")]
    q = np.stack([i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1], 1)
    F = (q[None] + (np.arange(len(Q)) * (m + 1) ** 2)[:, None, None]).reshape(-1, 4)
    T = T[:, q].reshape(-1, 4, 2)
    _, first, inv = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[F]
    ok = (F[:, 0] != F[:, 2]) & (F[:, 1] != F[:, 3])
    P = P[first]
    for _ in range(2):                                                    # evens out the steps of the first net, then back on the form
        E = np.concatenate([F[ok][:, [i, (i + 1) % 4]] for i in range(4)])
        E = np.concatenate([E, E[:, ::-1]])
        n = np.bincount(E[:, 0], minlength=len(P))
        P = .5 * P + .5 * np.stack([np.bincount(E[:, 0], P[E[:, 1], c], minlength=len(P)) for c in range(3)], 1) / np.maximum(n, 1)[:, None]
        P = body.onto(f, P, 2, .009)
    N = body.grad(f, P)
    return P, F[ok], N / np.linalg.norm(N, axis=1)[:, None], T[ok]


def convex(P, X, k):
    """distance to a convex window with round corners"""
    P = np.asarray(P, float)
    c = P.mean(0)
    d = None
    for i in range(len(P)):
        a, e = P[i], P[(i + 1) % len(P)] - P[i]
        n = np.array([e[1], -e[0]]) / np.hypot(*e)
        n = n if (c - a) @ n < 0 else -n
        q = (X - a) @ n
        d = q if d is None else np.maximum(d, q) + np.maximum(k - np.abs(d - q), 0) ** 2 / (4 * k)
    return d


def panes(kind, V, N):
    """(distance to the nearest pane, 1 where this counts, 0)"""
    c = carform.CARS[kind]
    b = c["belt"]
    (y0, z0), (y1, gap), ym, yr, (ye, ze) = PANE[kind]
    top = lambda y: float(np.interp(y, *np.array(sorted([(p[0], p[1]) for p in c["side"] if p[1] > b], key=lambda q: q[0])).T))
    t = lambda y: top(y) - gap - .012
    X = V[:, 1:]
    L = [[(y0, z0), (y1 - .02, t(y1)), (ym + .03, t(ym)), (ym + .03, b + .015), (y0 - .2, b + .015)],
         [(ym - .035, b + .015), (ym - .035, t(ym)), (yr + .10, t(yr + .1)), (yr - .03, b + .10), (yr - .02, b + .02)]]
    if kind != "sedan":
        L.append([(yr - .09, b + .03), (yr + .03, t(yr + .03) - .01), (yr * .4 + ye * .6, t(yr * .4 + ye * .6) - .03), (ye + .03, ze + .02), (ye, ze)])
    d = np.full(len(V), .2)
    side = (np.abs(V[:, 0]) > c["W"] * .24) & (np.abs(N[:, 0]) > .30)
    for P in L:
        d = np.where(side, np.minimum(d, convex(P, X, .035)), d)
    ok = side & (np.abs(N[:, 0]) > .42) & (V[:, 2] > b - .06) & (V[:, 1] < y0 + .03)
    if kind != "sedan":
        zt, zl = dict(taxi=1.47, suv=1.66)[kind], dict(taxi=1.10, suv=1.20)[kind]
        rear = (V[:, 1] < -1.45) & (N[:, 1] < -.10)
        r = convex([(-.66, zl), (.66, zl), (.57, zt), (-.57, zt)], V[:, [0, 2]], .06)
        d = np.where(rear, np.minimum(d, r), d)
        ok |= rear & (V[:, 2] > zl - .08) & (np.abs(N[:, 0]) < .97)
    return np.stack([np.clip(d, -.2, .2), ok.astype(float), 0 * d], 1)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(IN + "/*"):
        t = f"{OUT}/{os.path.basename(f)}"
        if os.path.basename(f)[:-4] not in PANE and not os.path.lexists(t):
            os.symlink(f, t)
    for k in PANE:
        D = dict(np.load(f"{IN}/{k}.npz"))
        for fine in (False, True):                                          # coarse for all, fine only for those who drive past in front (cab.FRONT)
            if fine and k == "sedan":
                continue
            if fine:
                f, _ = carform.field(k)
                V, Q, N, uv = refine(D, f)
                D.update(V=V.astype("f4"), Q=Q.astype("i4"), N=N.astype("f4"), uv=uv.astype("f4"))
            D["pane"] = panes(k, D["V"].astype(float), D["N"].astype(float)).astype("f4")
            n = k + ("_fine" if fine else "")
            np.savez(f"{OUT}/{n}.tmp.npz", **D)
            os.replace(f"{OUT}/{n}.tmp.npz", f"{OUT}/{n}.npz")
            print(n, len(D["V"]), "points", flush=True)
