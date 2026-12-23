"""The last lean to the water: how fast does our own face grow in the picture (its size, in per cent per second), and how evenly? The way before (plan.HEIGHT to its end) and now (plan.LAST_LEAN).
  python take/plunge.py            now, with --show: ten times a second"""
import pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "take"), str(R / "src")]; import path, plan
T = path.T; at = path.at; OLD = path.knots(plan.HEIGHT, T); K0 = [q for q in plan.HEIGHT if q[0] < 23.0]; K1 = [q for q in plan.HEIGHT if q[0] >= 24.6]
def look(name, H, show=False):
    Z = path.Z - path.RISE + H; d = Z - plan.WATER; t = np.arange(21.5, 25.0, 1 / 60); D = 2 * np.interp(t, T, d)
    for _ in range(30): D = np.interp(t, T, d) + np.interp(t - D / 4, T, d)
    size = np.log(1 / D); r = np.gradient(size, t) * 100; j = np.gradient(r, t) / 15; v = np.gradient(np.interp(t, T, H), t); a = np.gradient(v, t); m = (t > 22) & (t < 24.9)
    print(f"{name}: our face grows at most {r[m].max():.0f} % a second at {t[m][r[m].argmax()]:.2f} s; that changes by at most {np.abs(j[m]).max():.0f} within a fifteenth of a second, at {t[m][np.abs(j[m]).argmax()]:.2f} s; eye at most {-v[m].min():.2f} m/s at {t[m][v[m].argmin()]:.2f} s, {np.abs(a[m]).max():.1f} m/s2 at {t[m][np.abs(a[m]).argmax()]:.2f} s")
    if show: [print(f"   {x:5.2f} s  eye {np.interp(x, T, d):.3f} m over the water, image {np.interp(x, t, D):.2f} m away, grows {np.interp(x, t, r):4.0f} %/s, eye {np.interp(x, t, v):+.2f} m/s") for x in np.arange(22.2, 24.71, .1)]
    return r
look("before", OLD); look("now", path.RISE, "--show" in sys.argv)
