"""How the falling drops point at every moment, and how fast they turn. Laptop, no Blender."""
import sys, math, numpy as np
from unittest.mock import MagicMock
sys.path[:0] = ["src", "eye"]
for n in ("bpy", "mathutils", "bmesh", "bpy_extras", "mathutils.bvhtree", "mathutils.noise"): sys.modules[n] = MagicMock()
import look
if type(getattr(look, "noise", None)).__name__ != "function": look.noise = lambda p, o=1: np.sin(p).sum(1) * .2
import pour
R = np.random.default_rng(8); TT = np.arange(3417, 3516) / 60; H = []
for i in range(260):
    H.append((R.uniform(56.8, 58.72), R.uniform(0, math.tau), float(np.exp(R.uniform(math.log(.34), math.log(2.8)))), R.uniform(.45, .8), R.uniform(-2, 2)))
D = np.array([[pour._fly(t + .1, *h) - pour._fly(t - .1, *h) for t in TT] for h in H]); L = np.linalg.norm(D, axis=2); D = D / L[..., None]
print("least way in .2 s:", L.min().round(3), " parts of the direction, 5 50 95 %:", *[np.percentile(D[..., k], (5, 50, 95)).round(2) for k in range(3)])
A = np.degrees(np.arccos(np.clip((D[:, 1:] * D[:, :-1]).sum(2), -1, 1))); print("turn per own frame, degrees: median, 95 %, most:", np.percentile(A, (50, 95, 100)).round(2))
for k in range(3): print("xyz"[k], "changes sides in", int((np.diff(np.sign(D[..., k]), axis=1) != 0).any(1).sum()), "of 260 drops; least |part|", np.abs(D[..., k]).min().round(3))
if hasattr(pour, "_along"):
    q = np.array([[pour._along(d) for d in x] for x in D]); w, x, y, z = np.moveaxis(q, 2, 0); Z = np.stack([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)], -1); print("long axis against the way (1 = right):", np.abs((Z * D).sum(2)).min().round(4), " quaternion length", np.linalg.norm(q, axis=2).min().round(4), " biggest step", np.abs(np.diff(q, axis=1)).max().round(3))
i, j = np.unravel_index(np.argsort(-A, axis=None)[:200], A.shape); print("fastest turns at own frames", sorted(set((3417 + j).tolist()))[:20], "drops", len(set(i.tolist())), " over 2 degrees:", int((A > 2).sum()), "over 1:", int((A > 1).sum()), "of", A.size)
