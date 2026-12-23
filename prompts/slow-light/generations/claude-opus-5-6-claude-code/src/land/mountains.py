"""The wall of splintered mountains, 3.4 to 9 km out, still in last night.  python land/mountains.py --px 1.0   writes tex/mesh_mountains_<px>.npz"""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import argparse, math, time
import numpy as np
from numba import njit, prange
import keep, shape as S, noise as N, mesh as M, thin
fbm, fbm3, smooth, F = N.fbm2, N.fbm3, S.smooth, 960.0
@njit(parallel=True, cache=True)
def blades(u, v, L, Lv, seed, lean):
    """Rock split into upright plates: each plate rises slowly on one side and drops off on the other. 0..1"""
    o = np.empty(u.size, np.float32)
    for q in prange(u.size):
        a = u[q] / L; i = int(math.floor(a)); best = 0.0
        for c in (i - 1, i, i + 1):
            j = (N.h2(c, 3, seed) & 0xFFFF) / 65536.0; w = .6 + 1.3 * (N.h2(c, 5, seed) & 0xFFFF) / 65536.0; t = (a - c - .5 * j + .15) / w
            if t < 0 or t > 1: continue
            h = (t / lean) if t < lean else (1 - t) / (1 - lean); b = v[q] / Lv + 9.7 * (N.h2(c, 7, seed) & 0xFFFF) / 65536.0; k = int(math.floor(b)); f = b - k; f = f * f * (3 - 2 * f); r0, r1 = (N.h2(c, k, seed + 1) & 0xFFFF) / 65536.0, (N.h2(c, k + 1, seed + 1) & 0xFFFF) / 65536.0
            best = max(best, h ** 1.25 * (.16 + .84 * (r0 * (1 - f) + r1 * f)))
        o[q] = best
    return o
GX, GY, GD, GW, GH = -6700., 1300., 11.0, 1219, 720        # the eroded map: left, near edge, cell, columns, rows
def shape(x, y):
    """The range before water and frost got at it: long broken crests that lean one way."""
    d, az = np.hypot(x, y), np.degrees(np.arctan2(x, y)); wx, wy = 300 * fbm(x, y, 1500., 6, 501, .55), 300 * fbm(x, y, 1500., 6, 502, .55); t = math.radians(24); u, v = (x + wx) * math.cos(t) - (y + wy) * math.sin(t), (x + wx) * math.sin(t) + (y + wy) * math.cos(t); s = x.shape; f = lambda L, Lv, sd, le: blades(u.ravel(), v.ravel(), L, Lv, sd, le).reshape(s)
    big, mid, small = f(1000., 1500., 511, .74), f(390., 760., 512, .74), f(150., 330., 513, .74); gap = 1 - .74 * np.exp(-((az - 6.6 + 3 * fbm(d, 0 * d, 2500., 2, 503)) / 6.2) ** 2); rise = smooth((d - 3300) / 2300) * (1 - .55 * smooth((d - 6900) / 2200)); side = .84 + .30 * smooth((np.abs(az - 6) - 14) / 30) + .16 * fbm(az, 0 * az, 17., 3, 504)
    k = .14 + big * .48 + mid * .38 * (.30 + big) + small * .13 * (.35 + big) + .16 * (fbm(x, y, 620., 7, 505, .56, 2.1, True) - .5) * (.4 + big); return 300 + rise * gap * side * 1700 * np.maximum(k, 0)
def carve():
    """Gullies and spurs: running water and falling stones on a map of 11 m cells."""
    y, x = np.meshgrid(GY + np.arange(GH) * GD, GX + np.arange(GW) * GD, indexing="ij"); z = shape(x, y); low = np.hypot(x, y) < 3350; e, A = N.erode(z, GD, 9, K=.028, m=.42, talus=1.45 + .5 * fbm(x, y, 420., 4, 506), fixed=low, slump=1, A0=3 * GD * GD); return e.astype("f4"), np.log1p(A).astype("f4")
_g = {}
def height(x, y):
    import cv2
    if not _g: _g["z"], _g["a"] = carve()
    p = lambda I, m: cv2.remap(I, ((x - GX) / GD).astype("f4"), ((y - GY) / GD).astype("f4"), m, borderMode=cv2.BORDER_REPLICATE); z = p(_g["z"], cv2.INTER_CUBIC); s = x.shape; t = math.radians(24); wx, wy = 40 * fbm(x, y, 260., 4, 507), 40 * fbm(x, y, 260., 4, 508); u, v = (x + wx) * math.cos(t) - (y + wy) * math.sin(t), (x + wx) * math.sin(t) + (y + wy) * math.cos(t)
    high = smooth((z - 420) / 700); return z + high * (58 * blades(u.ravel(), v.ravel(), 74., 190., 514, .7).reshape(s) + 30 * (fbm(x, y, 95., 6, 509, .58, 2.1, True) - .5)) + 5 * fbm(x, y, 24., 4, 510)
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--px", type=float, default=2.5); a = a.parse_args(); t = time.time(); height(np.zeros((2, 2)), np.full((2, 2), 5000.)); print(f"carved {time.time() - t:.0f} s", flush=True); x, y = M.polar(3300, 9000, -66, 70, a.px, int(620 / a.px ** .8), hf=height); z = height(x, y); R = np.hypot(x, y); az = np.arctan2(x[0], y[0])
    e = np.arctan2(z, R); P = np.stack([x, y, z], -1); n = M.normals(P); Q = P.reshape(-1, 3).astype(float); rough = fbm3(Q, 160., 5, 521, .55, .6).reshape(z.shape); lay = fbm3(np.stack([Q[:, 0] * .15, Q[:, 1] * .15, Q[:, 2]], 1), 75., 4, 522, .6).reshape(z.shape)
    c = M.mix(np.array([.105, .095, .105]), np.array([.21, .185, .175]), smooth((lay + .25) / .5)) * (1 + .25 * rough)[..., None]; frost = np.clip(smooth((n[..., 2] - .40 + .42 * rough + .14 * lay) / .22) * .96 + .10 * smooth((lay - .05) / .3), 0, .96)
    i, j = thin.grid(P); g = np.ix_(i, j); P, c, frost, z = P[g], c[g], frost[g], z[g]
    f = S.ROOT / "tex" / f"mesh_mountains_{a.px:g}.npz"; keep.savez(f, co=P.astype("f4"), col=np.clip(c, .01, .9).astype("f4"), frost=frost.astype("f4"), wet=np.zeros(z.shape, "f4")); top = np.degrees(e.max(0)); g = np.degrees(az) if True else 0; print(f"{f.name}: {P.shape}, skyline in degrees", {int(q): round(float(np.interp(q, g, top)), 1) for q in (-45, -35, -25, -15, -5, 0, 3, 5, 7, 9, 12, 18, 25, 35, 45)}, f"{time.time() - t:.0f} s")
