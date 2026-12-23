"""Finds the height of the eye for the last lean to the water with the calmest picture: our own late face grows evenly and comes to rest softly, and the eye itself has no jerk.   python take/plunge_fit.py"""
import pathlib, sys, time
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize
from concurrent.futures import ProcessPoolExecutor
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "take"), str(R / "src")]; import path, plan
T = path.T; OLD = path.knots(plan.HEIGHT, T); REST = path.Z - OLD - plan.WATER; dt = 1 / 120; t = np.arange(21.5, 24.98, dt); base = np.interp(t, T, REST); early = np.interp(t, T, OLD); TT = np.arange(20.0, 24.98, dt); BB = np.interp(TT, T, REST); EE = np.interp(TT, T, OLD)
def height(p, t0, X):
    k = np.array([t0, *X, 24.30, 24.62, 25.2]); h0 = float(np.interp(t0, T, OLD)); s0 = float(np.interp(t0 + .01, T, OLD) - np.interp(t0 - .01, T, OLD)) / .02; y = np.array([h0, *p, -.365, -.352, -.354]); return CubicSpline(k, y, bc_type=((1, s0), (1, 0.0)))
def rate(H):          # H on TT
    d = np.maximum(BB + H, .06); D = 2 * np.interp(t, TT, d)
    for _ in range(14): D = np.interp(t, TT, d) + np.interp(t - D / 4, TT, d)
    return D, -np.gradient(np.log(D), t) * 100, np.gradient(H, TT)
def cost(p, t0, X, w):
    if not np.isfinite(p).all() or np.abs(p).max() > 3: return 1e6 + 1e3 * float(np.nan_to_num(np.abs(p)).sum())
    H = np.where(TT < t0, EE, height(p, t0, X)(TT)); D, r, v = rate(H); m = t > t0 - .05; j = np.gradient(r[m], t[m]); a = np.gradient(v, TT)[TT > t0 - .05]; top = np.maximum(r[m] - w[2], 0); return (j ** 2).mean() / 1e5 + w[0] * (a ** 2).mean() + w[1] * (top ** 2).mean() / 100 + 50 * np.maximum(np.diff(H[(TT > t0) & (TT < 24.25)]), 0).sum()
def fit(a):
    t0, w = a; X = np.linspace(t0, 24.30, 8)[1:-1]; p = np.interp(X, T, OLD); p = p + (np.interp(X, [t0, 24.3], [float(np.interp(t0, T, OLD)), -.365]) - p) * .3
    for _ in range(3): q = minimize(cost, p, (t0, X, w), method="Nelder-Mead", options=dict(maxiter=420, xatol=1e-4, fatol=1e-6, initial_simplex=np.vstack([p, p + .03 * np.eye(len(p)) * np.where(np.arange(len(p)) % 2, 1, -1)]))); p = q.x
    H = np.where(TT < t0, EE, height(p, t0, X)(TT)); D, r, v = rate(H); m = t > 22.6; j = np.gradient(r, t) / 15; ac = np.gradient(v, TT); return a, X, p, q.fun, r[m].max(), t[m][r[m].argmax()], np.abs(j[m]).max(), t[m][np.abs(j[m]).argmax()], -v[TT > 23].min(), np.abs(ac[TT > t0]).max(), H, r, D
if __name__ == "__main__":
    c0 = time.time(); J = [(t0, (w0, w1, top)) for t0 in (22.6, 22.8, 23.0) for w0 in (.02, .1) for w1 in (.05, .4) for top in (150, 175)]
    with ProcessPoolExecutor(24) as ex: S = sorted(ex.map(fit, J), key=lambda s: s[6] + .3 * s[4])
    for s in S[:8]: print(f"from {s[0][0]} {s[0][1]}: grows at most {s[4]:.0f} %/s at {s[5]:.2f}, changes by {s[6]:.0f} per fifteenth at {s[7]:.2f}, eye {s[8]:.2f} m/s, {s[9]:.1f} m/s2")
    s = S[0]; print("heights", [(round(float(a), 3), round(float(b), 4)) for a, b in zip([s[0][0], *s[1], 24.30, 24.62], [np.interp(s[0][0], T, OLD), *s[2], -.365, -.352])])
    for x in np.arange(22.6, 24.95, .1): print(f"   {x:5.2f} s  height {np.interp(x, TT, s[10]):+.3f} (now {np.interp(x, T, OLD):+.3f}), image {np.interp(x, t, s[12]):.2f} m, grows {np.interp(x, t, s[11]):4.0f} %/s")
    print(f"{time.time() - c0:.0f} s")
