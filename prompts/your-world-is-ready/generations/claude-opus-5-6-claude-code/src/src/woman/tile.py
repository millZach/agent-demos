"""The knit of the hoodie as one small repeating picture, computed: smooth side of a single jersey, 8 stitches across, 11 rows. R height (0..1), G place inside the yarn (dark gaps), B a number for each stitch.
 -> cache/woman/jersey.exr is not needed: 16 bit PNG.  ./W -p -m 1 -t 1 src/woman/tile.py"""
import sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from PIL import Image
NX, NY, R = 8, 11, 1408          # stitches across, rows, picture points (128 a stitch, 128 a row)


def make(seed=2):
    rng = np.random.default_rng(seed); h = np.full((R, R // 11 * 8 * 11 // 11), -1.0); W = 1024; h = np.full((R, W), -1.0); g = np.zeros((R, W)); num = np.zeros((R, W)); y, x = np.mgrid[0:R, 0:W]; u, v = x / 128., y / 128.
    t = np.linspace(0, 1, 26); jx, jy, jw = rng.normal(0, .030, (NY, NX, 2)), rng.normal(0, .04, (NY, NX)), rng.normal(1, .07, (NY, NX))
    for r in range(NY):
        for c in range(NX):
            for s in (-1, 1):                                            # the two legs of a stitch: a V, thick in the middle, each foot dives under the row below
                cx = c + .5 + s * (.245 + .13 * np.sin((t - .42) * 3.0)) + jx[r, c, (s + 1) // 2]; cy = r + jy[r, c] - .42 + 1.62 * t; lift = np.sin(np.pi * np.clip(t * 1.04, 0, 1)) ** .75; w = (.265 + .035 * lift) * jw[r, c]
                for ox in (-NX, 0, NX):
                    for oy in (-NY, 0, NY):
                        X, Y = cx + ox, cy + oy
                        if X.max() < -.5 or X.min() > NX + .5 or Y.max() < -.5 or Y.min() > NY + .5: continue
                        i0, i1, k0, k1 = max(0, int((Y.min() - .4) * 128)), min(R, int((Y.max() + .4) * 128)), max(0, int((X.min() - .4) * 128)), min(W, int((X.max() + .4) * 128))
                        if i1 <= i0 or k1 <= k0: continue
                        U, V = u[i0:i1, k0:k1], v[i0:i1, k0:k1]; best = np.full(U.shape, 9.); at = np.zeros(U.shape); side = np.zeros(U.shape)
                        for a in range(len(t) - 1):
                            dx, dy = X[a + 1] - X[a], Y[a + 1] - Y[a]; q = np.clip(((U - X[a]) * dx + (V - Y[a]) * dy) / (dx * dx + dy * dy), 0, 1); ex, ey = U - X[a] - q * dx, V - Y[a] - q * dy; d = np.hypot(ex, ey); m = d < best; best[m] = d[m]; at[m] = (a + q[m]) / 25; side[m] = (np.sign(ex * dy - ey * dx) * d)[m]
                        ww = np.interp(at, t, w); round_ = np.sqrt(np.clip(1 - (best / ww) ** 2, 0, 1)); z = round_ * .62 + np.interp(at, t, lift) * .42 - .12 * (at < .2); z = z + .045 * np.sin((at * 9 + side / ww * 1.3) * 6.283) * round_; z[best > ww] = -1; H = h[i0:i1, k0:k1]; m = z > H; H[m] = z[m]; g[i0:i1, k0:k1][m] = round_[m]; num[i0:i1, k0:k1][m] = ((r * 37 + c * 17 + (s > 0) * 7) % 97) / 97.
    h = np.where(h < 0, 0, h); h = (h - h.min()) / (h.max() - h.min()); f = np.fft.rfft2(rng.normal(0, 1, h.shape)); fy, fx = np.fft.fftfreq(R)[:, None], np.fft.rfftfreq(W)[None]; k = np.hypot(fx, fy); fib = np.fft.irfft2(f * np.exp(-((k - .07) / .05) ** 2), h.shape); fib /= fib.std(); h = np.clip(h + .035 * fib, 0, 1); a = np.stack([h, g, num], -1)
    np.save(f"{env.CACHE}/jersey.npy", a.astype("f4")); Image.fromarray((a * 255).astype("uint8")).save(f"/root/worlds/out/woman/jersey.jpg", quality=92); print("tile", a.shape, a.mean((0, 1)))


if __name__ == "__main__": make()
