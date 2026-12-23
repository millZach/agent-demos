"""The night sky over the mountains: tex/stars.exr, a patch 150 degrees wide and 64 degrees high (12.8 points per degree of the finished picture, twice over)."""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import cv2, math, numpy as np, time
from numba import njit
import shape as S, noise as N
AZ, E0, E1, PPD = 75.0, -2.0, 62.0, 30.0
@njit(cache=True)
def splat(I, x, y, b, c, sg):
    H, W = I.shape[:2]
    for q in range(len(x)):
        r = int(math.ceil(3 * sg[q])); i0, j0 = int(x[q]), int(y[q])
        for j in range(max(0, j0 - r), min(H, j0 + r + 1)):
            for i in range(max(0, i0 - r), min(W, i0 + r + 1)):
                w = math.exp(-.5 * ((i - x[q]) ** 2 + (j - y[q]) ** 2) / sg[q] ** 2) * b[q]
                for k in range(3): I[j, i, k] += w * c[q, k]
if __name__ == "__main__":
    t = time.time(); r = np.random.default_rng(4); W, H = int(2 * AZ * PPD), int((E1 - E0) * PPD); az, el = np.meshgrid(-AZ + (np.arange(W) + .5) / PPD, E1 - (np.arange(H) + .5) / PPD)
    # the band leans: it comes down from the upper left and passes behind the gap in the mountains
    def band(az, el): c, s = math.cos(math.radians(15)), math.sin(math.radians(15)); return (az - 7) * c - (el - 15.5) * s, (az - 7) * s + (el - 15.5) * c
    def dens(az, el):
        u, v = band(az, el); a, b = N.fbm2(u, v, 21., 6, 601), N.fbm2(u, v, 21., 6, 611); v2 = v + 2.6 * a; u2 = u + 4.0 * b; w = 4.6 + 2.6 * np.exp(-((u - 3) / 20) ** 2); core = np.exp(-(v2 / w) ** 2); wide = np.exp(-(v / (2.7 * w)) ** 2)
        lane = N.fbm2(u2 * .62, v2, 8.5, 8, 602, .60) + .42 * np.exp(-((v2 + .5 + 1.4 * N.fbm2(u2, 0 * u2, 14., 3, 604)) / 1.7) ** 2) + .25 * (N.fbm2(u2, v2, 3.2, 5, 605, .6, ridged=True) - .55); dust = S.smooth((lane - .06) / .34); clump = np.clip(.72 + 1.15 * N.fbm2(u2, v2, 6.5, 7, 603, .58), .08, 2); return core * clump, wide, dust
    core, wide, dust = dens(az, el); glow = (.030 * wide + .105 * np.clip(core, 0, 2)) * (1 - .88 * dust * np.clip(core * 1.4 + .2, 0, 1)); warm = np.array([1.0, .86, .72]); cool = np.array([.66, .80, 1.0]); mixw = np.clip(core * .9, 0, 1)[..., None]; I = (glow[..., None] * (cool * (1 - mixw) + warm * mixw)).astype("f4")
    n = 900000; a, e = r.uniform(-AZ, AZ, n), r.uniform(E0, E1, n); c, w, d = dens(a, e); keep = r.random(n) < (.16 + .30 * w + 1.0 * np.clip(c, 0, 1.2)) * (1 - .8 * d); a, e = a[keep], e[keep]; m = len(a); lum = .0075 * (r.random(m) + 1e-6) ** (-1 / 1.22); lum = np.minimum(lum, 26); T = r.normal(0, 1, m)[:, None]; col = np.where(T > .55, np.array([1.0, .74, .50]), np.where(T < -.3, np.array([.62, .78, 1.0]), np.array([1.0, .95, .88])))
    splat(I, (a + AZ) * PPD, (E1 - e) * PPD, lum, col, np.clip(.50 + .035 * np.log10(np.maximum(lum, .05) / .05), .50, .60)); I *= S.smooth((AZ - np.abs(az)) / 8)[..., None] * S.smooth((E1 - el) / 14)[..., None]; np.save(S.ROOT / "tex" / "stars.npy", I.astype("f2")); ok = "now run: python tools/blend.py --who far land/toexr.py -- tex/stars.npy tex/stars.exr"
    J = np.clip(I * 2.2, 0, 1) ** (1 / 2.2); cv2.imwrite(str(S.ROOT / "look/stars.jpg"), (cv2.resize(J, (W // 3, H // 3), interpolation=cv2.INTER_AREA)[..., ::-1] * 255).astype("u1")); print(ok, m, "stars", I.shape, f"{time.time() - t:.0f} s")
