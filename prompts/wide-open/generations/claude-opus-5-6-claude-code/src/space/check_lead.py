"""Numbers only: the butterfly while it passes us: where in the picture, how far, how fast, its wings, and which part of its span and back we see.   python space/check_lead.py [FROM TO STEP]"""
import sys, types, math, numpy as np
from unittest.mock import MagicMock
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spcircle", "spflower", "sppetals", "sphand", "spwake"): sys.modules[m] = MagicMock()
sys.path[:0] = ["src", "space"]
import scene as S, sppath as P, spwing
a, b, st = (int(x) for x in sys.argv[1:4]) if len(sys.argv) > 3 else (1734, 1932, 6); last = None
for f in range(a, b, st):
    t = f / 60; e = P.eye(t); w = S.morpho_place(t); h = math.tan(math.radians(e["hfov"]) / 2); k = spwing.stroke(t); M = S.morpho_pose(t); pts = []
    for sg in (-1, 1):
        ph = math.radians(k["phi"]); tip = np.array([sg * .5 * math.cos(ph), .22, .5 * math.sin(ph)]) * w["span"]; low = np.array([sg * .25 * math.cos(ph), -.26, .25 * math.sin(ph)]) * w["span"]; pts += [M[:3, :3] @ tip + M[:3, 3], M[:3, :3] @ low + M[:3, 3]]
    Q = (np.array(pts) - e["pos"]) @ e["m"][:3, :3]; X = .5 + Q[:, 0] / -Q[:, 2] / 2 / h; Y = .5 - Q[:, 1] / -Q[:, 2] / 2 / h * 16 / 9; d = np.linalg.norm(w["pos"] - e["pos"]); v = 0 if last is None else np.linalg.norm(w["pos"] - last) * 60 / st; last = w["pos"]; back = float(w["up"] @ P.unit(e["pos"] - w["pos"])); turn = math.degrees(math.atan2(-(w["ahead"] @ e["m"][:3, 0]), w["ahead"] @ e["m"][:3, 1]))
    print(f"{f} {t:.2f} phi {k['phi']:4.0f} p {k['p']:.2f}  x {X.min():.2f}-{X.max():.2f} y {Y.min():.2f}-{Y.max():.2f}  far {d:4.0f} m  speed {v:4.0f}  back to us {back:.2f}  head turned {turn:4.0f}")
