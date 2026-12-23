"""Do the veins of `time` run on over our first closed petal? Laptop, no Blender, 25 s: python worlds/joinlook.py out.jpg 2520 2521 2522 2524 2528 2536
Frames before 2522 are drawn with their petal and their camera, from 2522 on with our mesh and ours. Veins only, flat light."""
import os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/worlds"]
A = sys.argv[1:]; sys.argv = sys.argv[:1]
import joinuv as J, numpy as np, cv2
from scipy.interpolate import griddata
T = cv2.imread(H + "/assets/time/lotus.png")[..., ::-1].astype(np.float32) / 255; M = np.load(H + "/tex/worlds/cover_join.npy"); u, v = J.F.cover_grid(); W, HH = 1280, 720


def uvmap(f, mine=None):
    """Their (x, y in the texture) for a grid of points of the picture."""
    if mine is None: mine = f >= J.F0
    if mine:
        x, y, d = J.ours(f, u.ravel(), v.ravel()); a = M.reshape(-1, 2)
    else:
        x, y, d, U, Q = J.theirs(f, 0, 0, 241, 801); a = np.stack([U * .5 + .5, Q], -1).reshape(-1, 2); x, y, d = x.ravel(), y.ravel(), d.ravel()
    ok = (d > .05) & (abs(x) < 1.4) & (abs(y) < 1.0); gx, gy = np.meshgrid(np.arange(0, W, 4) + 2, np.arange(0, HH, 4) + 2); return griddata(((x[ok] + 1) / 2 * W, HH / 2 - y[ok] * W / 2), a[ok], (gx, gy))


def draw(f):
    m = cv2.resize(uvmap(f).astype(np.float32), (2 * W, 2 * HH)); bad = ~np.isfinite(m[..., 0]); m = np.nan_to_num(m); s = cv2.remap(T, m[..., 0] * 4095, (1 - m[..., 1]) * 2047, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); k = np.clip(s[..., :1] * 1.4 + .3 * s[..., 1:2], 0, 1); im = np.array([241, 208, 201]) * (1 - k) + np.array([190, 120, 125]) * k; im[bad] = 60; im = cv2.resize(im.astype(np.float32), (W, HH), interpolation=cv2.INTER_AREA).copy(); cv2.putText(im, str(f), (10, 30), 0, 1, (0, 0, 0), 2); return im


if __name__ == "__main__":
    a, b = uvmap(J.F0, False), uvmap(J.F0, True); g = np.abs(np.gradient(a[..., 0], axis=1)) / 4; e = np.abs(a[..., 0] - b[..., 0]) / g; e = e[np.isfinite(e)]; print(f"veins at {J.F0}: ours against theirs, sideways, in points of a 1280 picture: middle {np.median(e):.2f}, 99 % under {np.percentile(e, 99):.2f}, worst {e.max():.1f}; only one of the two there: {(np.isfinite(a[..., 0]) != np.isfinite(b[..., 0])).mean():.3%}")
    I = [draw(int(f)) for f in A[1:]]; I += [np.zeros_like(I[0])] * (len(I) % 2); cv2.imwrite(A[0], np.concatenate([np.concatenate(I[i:i + 2], 1) for i in range(0, len(I), 2)], 0)[..., ::-1], [1, 90])
