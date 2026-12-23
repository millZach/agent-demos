"""Is a mist table blended from its neighbours as good as one made for the frame itself?  python take/misttest.py [frame] [raw picture] [folder of tables]
Lays both over the same raw picture, finishes both, and compares them in levels of 255."""
import math, pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / q) for q in ("src", "take", "finish", "land")]
import airlight as T, finish as FI, mist
from scipy.ndimage import map_coordinates
f = int(sys.argv[1]) if len(sys.argv) > 1 else 200; raw = sys.argv[2] if len(sys.argv) > 2 else "out/clay/raw/0199.npz"; folder = sys.argv[3] if len(sys.argv) > 3 else "out/air/film"
z = np.load(R / raw); rgb, pos, dirs, eye, t = z["rgb"].astype("f4"), z["pos"], z["dirs"].astype(float), z["eye"], float(z["time"]); far = T.distances()
def lay(tab):
    t4 = np.moveaxis(tab.reshape(T.NS, T.NE, T.NA, 4), 0, 2); d = np.linalg.norm(pos - eye, axis=-1); d = np.where(np.abs(pos).sum(-1) < 1e-6, 1e5, d); D = dirs; u = np.clip((np.arctan2(D[..., 0], D[..., 1]) - T.A0) / (T.A1 - T.A0), 0, 1) * (T.NA - 1); e = (D[..., 2] - T.E0) / (T.E1 - T.E0) * (T.NE - 1); s = np.clip(np.log(np.maximum(d, 1) / T.D0) / math.log(T.D1 / T.D0), 0, 1) * (T.NS - 1); c = np.stack([np.clip(e, 0, T.NE - 1).ravel(), u.ravel(), s.ravel()]); ok = ((e > 0) & (e < T.NE - 1))[..., None]; q = np.stack([map_coordinates(t4[..., i], c, order=1, mode="nearest") for i in range(4)], -1).reshape(rgb.shape[:2] + (4,)); return np.where(ok, rgb * q[..., 3:] + q[..., :3], rgb)
fin = lambda x: FI.finish(x.astype("f4"), pos, dirs.astype("f4"), eye, t, ev=float(z["ev"]) if "ev" in z.files else -.05, air=False, w=rgb.shape[1]).astype(float)
own = np.load(R / folder / f"{f:04d}.npy").astype("f4"); nxt = np.load(R / folder / f"{f + 1:04d}.npy").astype("f4"); none = own * 0 + np.array([0, 0, 0, 1], "f4")
def fine(tab, n=8):
    """The finished picture in fractions of a level: the brightness is moved by tiny known amounts, and the rounded pictures are averaged."""
    x = lay(tab); return np.mean([fin(x * (1 + (k + .5) / n * .02 - .01)) for k in range(n)], 0)
A = fine(own); print(f"frame {f}: the mist itself changes the picture by up to {np.abs(A - fine(none)).max():.0f} levels, from this frame to the next by up to {np.abs(A - fine(nxt)).max():.2f}")
for name, sm in (("straight line, two tables", False), ("smooth curve, four tables", True)): d = np.abs(A - fine(mist.between(R / folder, f, sm))).max(-1); print(f"  {name}: largest difference {d.max():.2f} levels, 99.9 of 100 pixels under {np.percentile(d, 99.9):.2f}, mean {d.mean():.4f}")
