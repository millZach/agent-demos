"""Where the green kneecap faces while the robot looks at it. python src/knee_check.py"""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton as S, camera as C
M = np.load(C.CACHE + "motion.npz")["M"].astype(float); c = np.load(C.CACHE + "camera.npz"); i = S.INDEX["shin_R"]
for t in (31.5, 32.5, 33.5, 34.5, 35.0):
    f = int(t * 30); A, p = M[f, i, :, :3], M[f, i, :, 3]; k = A @ np.array([.006, .042, -.045]) + p; n = A @ np.array([0, 1.0, 0]); v = c["pos"][f] - k; d = np.linalg.norm(v); print(t, "cap", k.round(3), "faces", n.round(2), "phone", c["pos"][f].round(3), "distance", round(d, 2), "angle off face-on", round(float(np.degrees(np.arccos(n @ v / d)))), "finger", (M[f, S.INDEX["index3_R"], :, 3]).round(3), "head", M[f, S.INDEX["head"], :, 3].round(2))
