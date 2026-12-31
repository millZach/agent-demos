"""cuffs.py: when she reaches for the lid (7.05 to 7.4) the simulated cuffs creep 37 mm down to the wrists, a real sleeve stays or slides back when the arm stretches. Here both cuffs stay up (and slide back a few mm more) until the simulation itself
pulls them higher, in the stretch (about 9.1); from 9.4 on nothing is changed. The sleeve is moved along the middle line of the arm, less and less up to 43 cm above the cuff; what is pushed together there stands up in soft slanting folds. Runs once after sleeve.py, shoulder.py, flat.py; what was there before is kept in cuffs_before.npz.
  ./W -p -m 2 -t 4 src/woman/cuffs.py [try]        try: only says what it would do"""
import os, sys, time
for _k in ("OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ.setdefault(_k, "1")
sys.path.insert(0, "/root/worlds/src")
from woman import env, take
import numpy as np, scipy.sparse as sp
D = f"{env.CACHE}/take"; T0, T1 = 6.90, 9.42; UP = .43; HOLD = dict(R=(.1172, .006), L=(.1156, .003))                     # where the cuff's edge stays (from the wrist, m), how much it slides back while she reaches


def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def line(J, s, n=181):
    """middle line of the arm from 6 cm before the wrist to the shoulder, soft at the elbow -> points, lengths from the wrist, frames that do not twist, thickness"""
    w, e, h = (np.asarray(J[k + s], float) for k in ("wr", "el", "sh")); a = np.linalg.norm(e - w); b = np.linalg.norm(h - e); L = np.linspace(-.06, a + b, n); P = np.where(L[:, None] < a, w + (e - w) * (L / a)[:, None], e + (h - e) * ((L - a) / b)[:, None]); st = L[1] - L[0]
    k = np.exp(-.5 * (np.arange(-24, 25) * st / .022) ** 2); k /= k.sum(); q = np.concatenate([P[0] + (P[1] - P[0]) * np.arange(-24, 0)[:, None], P, P[-1] + (P[-1] - P[-2]) * np.arange(1, 25)[:, None]]); C = np.stack([np.convolve(q[:, c], k, "valid") for c in range(3)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.empty_like(T); v = np.cross(T[0], [.3, .2, .9]); N[0] = v / np.linalg.norm(v)
    for i in range(1, n): v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = v / np.linalg.norm(v)
    return C, L, np.stack([T, N, np.cross(T, N)], 2), np.where(L < a, np.interp(L, [-.06, 0, .06, .12, .18, a], [.029, .029, .031, .036, .041, .044]), .048)


def slot(X, C, L, want):
    """nearest place on the line, as a broken index, only within 7 cm of where this part of the sleeve belongs: with the arm bent the upper arm lies near too"""
    d = ((X[:, None] - C[None]) ** 2).sum(2) + 9. * np.maximum(np.abs(L[None] - want[:, None]) - .07, 0); i = np.clip(d.argmin(1), 1, len(C) - 2); r = np.arange(len(X)); a, b, c = d[r, i - 1], d[r, i], d[r, i + 1]; return i + np.clip(.5 * (a - c) / (a - 2 * b + c + 1e-12), -.5, .5)


def at(A, x): i = np.clip(x.astype(int), 0, len(A) - 2); u = (x - i).reshape(-1, *[1] * (A.ndim - 1)); return A[i] * (1 - u) + A[i + 1] * u
def edge(X, c, J, s): w, e = np.asarray(J["wr" + s], float), np.asarray(J["el" + s], float); return float(((X[c] - w) @ (e - w)).mean() / np.linalg.norm(e - w))


def setup(s):
    O = np.load(f"{D}/hoodie_take.npz"); F, C, nm = O["f"], O["c"], [str(x) for x in O["names"]]; n = int(F.max()) + 1; pan = C[:, 0, 5].astype(int); v = np.full(n, 9.); u = np.zeros(n)
    for k, sh in (("S", 0.), ("C", -.06)): m = pan == nm.index(k + s); v[F[m].ravel()] = C[m][:, :, 1].ravel() + sh; u[F[m].ravel()] = C[m][:, :, 0].ravel()
    i = np.flatnonzero(v < UP); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()[i][:, i]; A.data[:] = 1.; return i, v[i], 2 * np.pi * u[i] / .477, np.flatnonzero(v < -.0595), O, sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def move(X, J, s, i, v, ph, d, p, W):
    """X with the sleeve pushed up by d metres at the cuff"""
    C, L, R, r = line(J, s); st = L[1] - L[0]; x = slot(X[i], C, L, p + .055 + v * (L[-1] - p - .055) / .475); w = 1 - ss(.0, UP, v); y = np.clip(x + d * w / st, 0, len(L) - 1.001); q = X[i] - at(C, x); o = np.einsum("nij,ni->nj", at(R, x), q); o[:, 1:] *= (at(r, y) / at(r, x))[:, None] ** .8
    f = at(R, y); f = f / np.linalg.norm(f, axis=1)[:, None]; Z = at(C, y) + np.einsum("nij,nj->ni", f, o) - X[i]; top = np.minimum(1, .010 / (np.linalg.norm(Z - W @ Z, axis=1) + 1e-9))[:, None]; Z = top * Z + (1 - top) * (W @ Z)
    for _ in range(40): Z = .4 * Z + .6 * (W @ Z)                                        # the way it is moved goes evenly over the cloth: its own folds stay as they are, nothing gets jagged
    n = np.einsum("nij,nj->ni", f, np.c_[np.zeros(len(i)), o[:, 1:] / (np.linalg.norm(o[:, 1:], axis=1)[:, None] + 1e-6)])
    fold = np.maximum(0, np.sin(2 * np.pi * (v / .068 + .46 * np.sin(ph + .6) + .22 * np.sin(2 * ph + 1.)))) ** 1.4 * (.55 + .45 * np.sin(ph + v * 21)) * ss(.012, .06, v) * ss(.26, .14, v) * .16 * abs(d); Y = X.copy(); Y[i] += Z + n * fold[:, None]; return Y


def piece(z):
    s, k0, k1 = z; i, v, ph, c, O, W = setup(s); Q = np.load(f"{D}/hoodie_take.npy", mmap_mode="r"); a, unit, mid = int(O["first"]), float(O["unit"]), O["mid"]; keep = f"{D}/cuffs_before.npz"; K = np.load(keep) if os.path.exists(keep) else None; out = []
    for k in range(k0, k1):
        t = (k + a) / 60; J = take.at(t); X = Q[k].astype(float) * unit + mid
        if K is not None: X[K["i"]] = K["q"][k - int(K["k0"])].astype(float) * unit + mid                                          # a second run starts from the simulation again
        p = edge(X, c, J, s); h = HOLD[s][0] + HOLD[s][1] * ss(7.08, 7.42, t); e = (h - p) * 1e3; d = 1.2 * np.logaddexp(0, e / 1.2) * 1e-3 * ss(T0, 7.08, t) * (1 - ss(9.22, T1, t)); Y = move(X, J, s, i, v, ph, d, p, W); out.append((X[i], Y[i], p, edge(Y, c, J, s), d))
    return s, k0, i, out


def main(trying):
    from multiprocessing import get_context
    t0 = time.time(); O = np.load(f"{D}/hoodie_take.npz"); p = f"{D}/hoodie_take.npy"; Q = np.load(p); a, unit, mid = int(O["first"]), float(O["unit"]), O["mid"]; k0, k1 = int(T0 * 60) - a, int(T1 * 60) + 2 - a; cut = np.linspace(k0, k1, 5).astype(int)
    with get_context("spawn").Pool(int(os.environ.get("CUT", 4))) as w: G = w.map(piece, [(s, x, y) for x, y in zip(cut[:-1], cut[1:]) for s in "RL"], 1)
    I, old, new = [], [], []
    for s in "RL":
        g = sorted((q for q in G if q[0] == s), key=lambda q: q[1]); r = [o for q in g for o in q[3]]; X, Y = np.array([o[0] for o in r]), np.array([o[1] for o in r]); I.append(g[0][2]); old.append(X); new.append(Y); j = range(0, len(r), 8)
        print(s, "cuff from the wrist in mm, before>after:", " ".join(f"{(k0 + a + q) / 60:.2f}:{r[q][2] * 1e3:.0f}>{r[q][3] * 1e3:.0f}" for q in j), "| fastest", f"{np.abs(np.diff([o[3] for o in r])).max() * 1e3:.1f} mm a picture | moved at most {np.linalg.norm(Y - X, axis=2).max() * 1e3:.0f} mm")
    if trying: return
    if os.path.exists(f"{D}/cuffs_before.npz"): k = np.load(f"{D}/cuffs_before.npz"); Q[int(k["k0"]):int(k["k0"]) + len(k["q"]), k["i"]] = k["q"]          # also what an earlier run had moved elsewhere goes back
    i = np.concatenate(I); q = lambda Z: np.round((np.concatenate(Z, 1) - mid) / unit).clip(-32767, 32767).astype(Q.dtype); np.savez(f"{D}/part_{os.getpid()}.npz", i=i, k0=k0, q=q(old)); os.replace(f"{D}/part_{os.getpid()}.npz", f"{D}/cuffs_before.npz"); Q[k0:k1, i] = q(new); np.save(f"{D}/part_{os.getpid()}.npy", Q); os.replace(f"{D}/part_{os.getpid()}.npy", p); print(f"written, {time.time() - t0:.0f} s")


if __name__ == "__main__": main("try" in sys.argv)
