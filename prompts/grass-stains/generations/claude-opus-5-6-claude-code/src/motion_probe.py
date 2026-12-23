"""Small probe: left leg height over the soil while lying, and distances to the phone at the pass."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_lib import *
import terrain as TR
from motion_check import cap_points
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "motion_new.npz"); M = z["M"]
print("lowest skin over soil, cm")
for p in ("thigh_L", "shin_L", "foot_L", "toes_L", "thigh_R", "shin_R", "foot_R", "toes_R", "hand_L", "hand_R"):
    o = []
    for f in (660, 675, 690, 720, 735, 740, 745, 750, 765, 780, 810, 840, 860, 880, 895):
        q, r, _ = cap_points(M[f:f + 1], p); q = q[0]; h = q[:, 2] - TR.height(q[:, 0], q[:, 1]) - r
        o.append(round(float(h.min()) * 100, 1))
    print(p, o)
pp = phone_path(.02)[::SUB]
for f in range(1230, 1266, 3):
    d = {p: M[f, S.INDEX[p], :, 3] - pp[f] for p in ("head", "chest", "upperarm_R", "forearm_R", "hand_R")}
    print(f, round(f / 30, 2), {k: (round(float(np.linalg.norm(v)), 3), [round(float(x), 2) for x in v]) for k, v in d.items()})
