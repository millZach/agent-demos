"""shoulder.py: while the arms go up before her face (8.55 to 9.4) the simulated cloth lies on the right shoulder like a balloon. A thick jersey does not: it is pulled from the armpit towards the neck in slanting folds and pushed together on top of the shoulder.
These folds are laid into the finished hoodie here, drawn on the cut pieces (metres of the cloth), so they travel with it; they grow and go one after the other and are gone at 9.45, the approved picture.  Runs once after sleeve.py; what was there before is kept in shoulder_before.npy.
  ./W -p -m 1 -t 2 src/woman/shoulder.py"""
import os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np, scipy.sparse as sp
D = f"{env.CACHE}/take"; T0, T1 = 8.50, 9.44
LEN, SLOPE, TIP, AH, NECK = .640, .045, .262, .235, .090


def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def seam(u): return LEN - SLOPE * np.clip((np.abs(u) - NECK) / (TIP - NECK), 0, 1.3)                       # height of the shoulder seam on the cut piece
# folds on the back piece: three points (u to her right, v up), height and half width in mm, seconds in which it grows and goes
FOLDS = [((.296, .368), (.212, .468), (.118, .556), 13.0, 11.0, 8.60, 8.82, 9.10, 9.34), ((.286, .418), (.226, .506), (.152, .580), 14.0, 10.0, 8.56, 8.78, 9.12, 9.36), ((.276, .470), (.238, .540), (.186, .606), 11.0, 9.5, 8.54, 8.74, 9.08, 9.32),
         ((.284, .325), (.190, .408), (.066, .474), 9.5, 13., 8.66, 8.88, 9.08, 9.30), ((.264, .528), (.244, .585), (.216, .662), 7.0, 10., 8.54, 8.72, 9.05, 9.30), ((.204, .535), (.166, .596), (.138, .676), 6.5, 11., 8.62, 8.80, 9.10, 9.34),
         ((.258, .285), (.160, .336), (.026, .378), 7.0, 15., 8.70, 8.90, 9.06, 9.28)]


def ridge(P, a, b, c, w):
    """height 0..1 of a fold along a bent line: round on top, steeper on its lower side, a shallow valley beside it, running out at both ends"""
    s = np.linspace(0, 1, 60)[:, None]; L = (1 - s) ** 2 * np.array(a) + 2 * s * (1 - s) * (2 * np.array(b) - .5 * np.array(a) - .5 * np.array(c)) + s ** 2 * np.array(c); d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1)
    q = P[:, None] - L[None]; r = (q ** 2).sum(2); j = r.argmin(1); i = np.arange(len(P)); x = (q[i, j] * N[j]).sum(1); along = s[j, 0]; end = np.linalg.norm(q[i, j] - x[:, None] * N[j], axis=1); w = w * .001 * (.75 + .5 * along); x = x + .0025 * np.sin(along * 7 + a[0] * 90)
    h = np.exp(-.5 * (x / np.where(x > 0, w * .78, w * 1.15)) ** 2) - .30 * np.exp(-.5 * ((np.abs(x) - 2.1 * w) / (w * .9)) ** 2); return h * ss(0, .22, along + .02) * ss(1.0, .70, along) * np.exp(-.5 * (end / .012) ** 2)


class Shape:
    def __init__(s, F, C, names):
        n = int(F.max()) + 1; pan = C[:, 0, 5].astype(int); P = np.zeros((n, 2)); c = np.zeros(n); s.F, s.n = F, n
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1.; s.W = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        for k in ("B", "F"):                                              # the front piece is folded over the shoulder seam: the same sheet goes on
            m = pan == names.index(k); u, v = C[m][:, :, 0].ravel(), C[m][:, :, 1].ravel(); v = 2 * seam(u) - v if k == "F" else v; j = F[m].ravel(); P += np.stack([np.bincount(j, u, n), np.bincount(j, v, n)], 1); c += np.bincount(j, minlength=n)
        i = np.flatnonzero(c); P = P[i] / c[i, None]; ok = (P[:, 0] > -.05) & (P[:, 1] > .24) & (P[:, 1] < .75); i, P = i[ok], P[ok]; keep = ss(-.05, .06, P[:, 0]) * ss(.75, .69, P[:, 1]) * ss(.24, .30, P[:, 1])
        Z = np.zeros((n, len(FOLDS) + 1)); Z[i, :-1] = np.stack([f[3] * .001 * ridge(P, *f[:3], f[4]) for f in FOLDS], 1) * keep[:, None]; Z[i, -1] = -.024 * np.exp(-.5 * (((P[:, 0] - .210) / .058) ** 2 + ((P[:, 1] - .625) / .055) ** 2)) * keep
        sl = np.zeros(n, bool); sl[F[pan == names.index("SR")].ravel()] = True; o = np.flatnonzero(sl & (c == 0)); G = Z          # beyond the seam the sleeve goes along and forgets it within 4 cm: no step at the seam
        for _ in range(30): G[o] = .955 * (s.W[o] @ G)
        for _ in range(1): G = .5 * G + .5 * (s.W @ G)
        s.i = np.flatnonzero(np.abs(G).max(1) > 2e-5); s.H, s.ball = G[s.i, :-1], G[s.i, -1]
    def __call__(s, X, t, *_):
        a = np.array([ss(f[5], f[6], t) * (1 - ss(f[7], f[8], t)) for f in FOLDS]); b = ss(8.52, 8.80, t) * (1 - ss(9.08, 9.42, t))
        if a.max() < 1e-4 and b < 1e-4: return X
        S = X
        for _ in range(8): S = s.W @ S                                   # a calm normal: folds stand up from the large shape, not from each other
        q = S[s.F]; g = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = np.stack([np.bincount(s.F.ravel(), np.repeat(g[:, k], 3), s.n) for k in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        Y = X.copy(); Y[s.i] += N[s.i] * (s.H @ a + s.ball * b)[:, None]; return Y


def main():
    t0 = time.time(); O = np.load(f"{D}/hoodie_take.npz"); p, keep = f"{D}/hoodie_take.npy", f"{D}/shoulder_before.npy"; Q = np.load(p); a, unit, mid = int(O["first"]), float(O["unit"]), O["mid"]; k0, k1 = int(T0 * 60) - a, int(T1 * 60) + 2 - a
    if os.path.exists(keep) and os.path.getmtime(keep) >= os.path.getmtime(f"{D}/hoodie_take.npz"): Q[k0:k1] = np.load(keep)                                 # a second run starts from the simulation again
    else: np.save(keep, Q[k0:k1])
    S = Shape(O["f"], O["c"], [str(x) for x in O["names"]]); far = 0
    for k in range(k0, k1): X = Q[k].astype(float) * unit + mid; Y = S(X, (k + a) / 60); far = max(far, float(np.linalg.norm(Y - X, axis=1).max())); Q[k] = np.round((Y - mid) / unit).clip(-32767, 32767)
    np.save(f"{D}/part_{os.getpid()}.npy", Q); os.replace(f"{D}/part_{os.getpid()}.npy", p); print(f"shoulder: {len(S.i)} points, moved at most {far * 1000:.1f} mm, {time.time() - t0:.0f} s")


if __name__ == "__main__": main()
