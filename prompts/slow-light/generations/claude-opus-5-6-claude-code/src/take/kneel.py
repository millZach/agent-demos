"""Going down on the knees at the pool, 20.5 to 23.3 s: speed and pull of the eye, now and with a gentler HEIGHT. Prints only.   python take/kneel.py"""
import pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "take"), str(R / "src")]; import path, plan
T = path.T; t = np.arange(19.4, 23.4, 1 / 60); L = plan.LAST_LEAN
def look(n, K, S=None):
    H = path.knots(K, T); H = np.where(T < (S or L)[0][0], H, path.spline(S or L, T)); h = np.interp(t, T, H); v = np.gradient(h, t); a = np.gradient(v, t); d = np.interp(np.arange(19, 25, 1 / 120), T, path.Z - path.RISE - plan.WATER + H); q = np.arange(19, 25, 1 / 120); D = 2 * d
    for _ in range(40): D = d + np.interp(q - D / 4, q, d)
    r = -np.gradient(np.log(D), q) * 100; j = np.gradient(r, q) / 15; m = (q > 21) & (q < 23.6); k = (t > 20.6) & (t < 23.2)
    print(f"{n}: down at most {-v[k].min():.2f} m/s at {t[k][v[k].argmin()]:.2f} s, pull at most {np.abs(a[k]).max():.1f} m/s2 at {t[k][np.abs(a[k]).argmax()]:.2f} s; our face grows at most {r[m].max():.0f} %/s at {q[m][r[m].argmax()]:.2f}, changes by {np.abs(j[m]).max():.0f} per fifteenth at {q[m][np.abs(j[m]).argmax()]:.2f};  height at 21.0 .. 22.8:", [round(float(np.interp(x, t, h)), 2) for x in np.arange(21, 22.9, .2)])
look("now     ", plan.HEIGHT)
E = L[1:]
for n, A in {"A": [(21.0, 1.99, -.24), (21.4, 1.86), (21.8, 1.60), (22.2, 1.21), (22.6, .755), (23.0, .336)], "B": [(20.8, 2.045, -.33), (21.2, 1.90), (21.6, 1.67), (22.0, 1.35), (22.4, .96), (22.7, .645), (23.0, .336)], "C": [(21.2, 1.95, -.12), (21.6, 1.79), (22.0, 1.44), (22.3, 1.10), (22.6, .755), (23.0, .336)]}.items(): look(n + "       ", plan.HEIGHT, A + E)
