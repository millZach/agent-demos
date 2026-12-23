"""One single even movement from standing at the rim down to the water: finds the heights between t0 and 23.0 s that give the eye the least pull and let our late face grow most evenly. From 23.186 s on plan.LAST_LEAN stays.   python take/kneel_fit.py"""
import pathlib, sys, time
import numpy as np
from scipy.optimize import minimize
from concurrent.futures import ProcessPoolExecutor
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "take"), str(R / "src")]; import path, plan
dt = 1 / 120; TT = np.arange(19.0, 24.98, dt); H0 = path.knots(plan.HEIGHT, TT); BB = np.interp(TT, path.T, path.Z - path.RISE) - plan.WATER; t = np.arange(20.6, 24.9, dt); E = [q for q in plan.LAST_LEAN if q[0] > 23.1]
def curve(p, t0, X):
    s = float(path.knots(plan.HEIGHT, t0 + .01) - path.knots(plan.HEIGHT, t0 - .01)) / .02; K = [(t0, float(path.knots(plan.HEIGHT, t0)), s), *zip(X, p), *E]; return np.where(TT < t0, H0, path.spline(K, TT)), K
def measure(H):
    d = np.maximum(BB + H, .06); D = 2 * np.interp(t, TT, d)
    for _ in range(25): D = np.interp(t, TT, d) + np.interp(t - D / 4, TT, d)
    r = -np.gradient(np.log(D), t) * 100; v = np.gradient(H, TT); return r, np.gradient(r, t) / 15, v, np.gradient(v, TT)
def cost(p, t0, X, w):
    if not np.isfinite(p).all() or np.abs(p).max() > 3: return 1e6
    r, j, v, a = measure(curve(p, t0, X)[0]); m = (t > t0) & (t < 24.2); k = (TT > t0 - .1) & (TT < 24.2); return (j[m] ** 2).mean() / 100 * w + (a[k] ** 2).mean() + .02 * np.abs(a[k]).max() ** 2
def fit(q):
    t0, w = q; X = np.linspace(t0, 23.186, 7)[1:-1]; p = np.interp(X, [t0, 23.186], [float(path.knots(plan.HEIGHT, t0)), .17])
    for _ in range(3): s = minimize(cost, p, (t0, X, w), method="Nelder-Mead", options=dict(maxiter=500, xatol=1e-4, fatol=1e-6, initial_simplex=np.vstack([p, p + .05 * np.eye(len(p))]))); p = s.x
    H, K = curve(p, t0, X); r, j, v, a = measure(H); m = t < 24.2; k = (TT > 20.4) & (TT < 24.2); return q, K, r[m].max(), np.abs(j[m]).max(), t[m][np.abs(j[m]).argmax()], -v[k].min(), TT[k][v[k].argmin()], np.abs(a[k]).max(), TT[k][np.abs(a[k]).argmax()], H
if __name__ == "__main__":
    c = time.time()
    with ProcessPoolExecutor(24) as ex: S = list(ex.map(fit, [(t0, w) for t0 in (21.3,) for w in (.1,)]))
    r, j, v, a = measure(np.where(TT < 23.0, H0, path.spline(plan.LAST_LEAN, TT))); k = (TT > 20.4) & (TT < 24.2); print(f"now: grows {r.max():.0f}, changes {np.abs(j[t < 24.2]).max():.0f}, down {-v[k].min():.2f} m/s, pull {np.abs(a[k]).max():.1f} m/s2")
    for s in S: print(f"{s[0]}: grows {s[2]:.0f} %/s, changes {s[3]:.0f} per fifteenth at {s[4]:.2f}; down {s[5]:.2f} m/s at {s[6]:.2f}, pull {s[7]:.1f} m/s2 at {s[8]:.2f}; lower than now by at most {(np.where(TT < 23.0, H0, 9) - np.where(TT < 23, s[9], 9)).max() * 100:.0f} cm")
    for s in S:
        if 1: print([tuple(round(float(x), 4) for x in q) for q in s[1]])
    print(f"{time.time() - c:.0f} s")
