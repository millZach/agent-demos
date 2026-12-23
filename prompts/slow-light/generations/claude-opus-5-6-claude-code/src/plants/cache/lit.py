"""Where does the sun reach the ground round our feet at the stop? Reads finished film pictures and draws a map: light at each place, every clencher as a ring.   python plants/cache/lit.py out.jpg frame.png:number ..."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent.parent; [sys.path.insert(0, str(q)) for q in (ROOT / "src", ROOT, ROOT / "take")]
import numpy as np, plan, cv2
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from plants import outline as O
z = np.load(ROOT / "tex" / "plants.npz"); feet = np.concatenate([z[k + "_at"].astype(float) for k in ("clencher", "knee", "litter")]); q = np.hypot(feet[:, 0] - .3, feet[:, 1] - 20.5) < 9; feet = feet[q]; F = NearestNDInterpolator(feet[:, :2], feet[:, 2]); G = LinearNDInterpolator(feet[:, :2], feet[:, 2])
X, Y = np.meshgrid(np.arange(-6, 7, .025), np.arange(17.4, 26, .025)); Z = G(X, Y); Z = np.where(np.isnan(Z), F(X, Y), Z); at, size = z["clencher_at"].astype(float), z["clencher_size"].astype(float); rows = []
for a in sys.argv[2:]:
    f, n = a.rsplit(":", 1); t = (int(n) - 1) / 30; im = cv2.imread(f); s = im.shape[1] / 1920; g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 2.5 * s).astype(float); cam = O.camera(t)
    c = O.onto(np.stack([X, Y, Z], -1), cam); u, v = c[..., 0] * s, c[..., 1] * s; ok = (c[..., 2] > .3) & (u > 1) & (u < im.shape[1] - 2) & (v > 1) & (v < im.shape[0] - 2); m = np.full(X.shape, 40.0); m[ok] = g[v[ok].astype(int), u[ok].astype(int)]
    pic = np.repeat(np.clip(m, 0, 255).astype(np.uint8)[::-1, :, None], 3, 2); pic[~ok[::-1]] = (90, 40, 40); pic = cv2.resize(pic, None, fx=1.8, fy=1.8, interpolation=cv2.INTER_NEAREST); K = 1.8 / .025
    for i in np.flatnonzero((at[:, 0] > -6) & (at[:, 0] < 7) & (at[:, 1] > 17.4) & (at[:, 1] < 26)): p = (int((at[i, 0] + 6) * K), int((26 - at[i, 1]) * K)); cv2.circle(pic, p, max(2, int(.13 * size[i] * K)), (0, 140, 255), 1, cv2.LINE_AA)
    cv2.putText(pic, f"{t:.2f} s", (8, 22), 0, .7, (0, 255, 255), 2); [cv2.putText(pic, str(k), (int((k + 6) * K), pic.shape[0] - 6), 0, .4, (0, 255, 0), 1) for k in range(-6, 7)]; [cv2.putText(pic, str(k), (2, int((26 - k) * K)), 0, .4, (0, 255, 0), 1) for k in range(18, 26)]; cv2.drawMarker(pic, (int((plan.STAND[0] + 6) * K), int((26 - plan.STAND[1]) * K)), (0, 0, 255), 0, 16, 2); rows.append(pic)
h, w = rows[0].shape[:2]; k = 2; sheet = np.zeros((h * ((len(rows) + 1) // k), w * k, 3), np.uint8)
for j, p in enumerate(rows): sheet[(j // k) * h:(j // k) * h + h, (j % k) * w:(j % k) * w + w] = p
cv2.imwrite(sys.argv[1], sheet, [1, 90]); print(sheet.shape)
