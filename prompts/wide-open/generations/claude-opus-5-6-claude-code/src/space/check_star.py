"""Numbers only: the last star, frame by frame: how far open, radius in metres, how wide in the picture (1 = whole width), and by how much it grows from frame to frame.  python space/check_star.py [step]"""
import sys, types, math, numpy as np
from unittest.mock import MagicMock
for m in ("bpy", "mathutils", "look", "parts", "spkit"): sys.modules[m] = MagicMock()
sys.path[:0] = ["src", "space"]
import sppath as P, spflower as F
KN = [F._shape(k, 5, 9, 5, F.RINGS) for k in F.STEPS]; rad = [np.hypot(v[:, 0], v[:, 1]).max() for v in KN]
def wide(f):
    t = f / 60; op, sc = P.last_open(t), P.last_scale(t); d = np.linalg.norm(P.last_matrix()[:3, 3] - P.eye(t)["pos"]); r = sc * np.interp(op, F.STEPS, rad); return op, sc, d, r / d / math.tan(math.radians(P.eye(t)["hfov"]) / 2)
if __name__ == "__main__":
    st = int(sys.argv[1]) if len(sys.argv) > 1 else 4; last = None
    for f in range(2160, 2246, st):
        op, sc, d, w = wide(f); print(f, "open %.3f radius %5.2f far %4.0f wide %.3f" % (op, sc, d, w), "" if last is None else "grows %.1f %% a frame" % (100 * ((w / last) ** (1 / st) - 1))); last = w
