"""Two things for the feet, both worked out by design B, made ready for Blender (which has neither numba nor scipy):    python giant/softfeet.py      (farm, system Python; again only after a new body)      -> giant/cache/softfeet.npz
rows_*, W_*, w_*: softer weights at wrist and toes (designb/footskin.py) for the points of body_near, body_mid and body_far that change;   low, mid (4 feet, points of the cage): how much a point follows its ankle's moment, and the points that tell this moment (designb/feet_time.py)."""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT / "designb"), str(ROOT)]
import feet_time, footskin
from reacher import Reacher
R, out = Reacher(), {}
for n in ("near", "mid", "far"):
    z = np.load(HERE / "cache" / f"body_{n}.npz", allow_pickle=True); names = [str(b) for b in z["bones"]]; w = np.where(z["w"] < .004, 0, z["w"]); w = (w / w.sum(1, keepdims=True)).astype(np.float32); W2, w2 = footskin.soft_feet(z["V"], z["W"], w, names, R)
    A, B = np.zeros((len(w), len(names)), np.float32), np.zeros((len(w), len(names)), np.float32); r = np.arange(len(w))[:, None]; np.add.at(A, (r, z["W"].astype(int)), w); np.add.at(B, (r, W2.astype(int)), w2); rows = np.flatnonzero(np.abs(A - B).max(1) > 1e-4); out.update({f"rows_{n}": rows.astype(np.int32), f"W_{n}": W2[rows].astype(np.int16), f"w_{n}": w2[rows].astype(np.float32), f"n_{n}": len(w)}); print(n, len(w), "points,", len(rows), "with softer weights")
    if n == "far": W, w = z["W"].astype(int).copy(), w.copy(); W[rows], w[rows] = W2[rows], w2[rows]; s = feet_time.shares(z["V"], W, w, names, R); out.update(low=np.array([a for a, _ in s], np.float32), mid=np.array([b for _, b in s], np.float32)); print("feet seen as one:", [int((a > .5).sum()) for a, _ in s], "points of the cage")
np.savez(HERE / "cache" / "softfeet.npz", **out)
