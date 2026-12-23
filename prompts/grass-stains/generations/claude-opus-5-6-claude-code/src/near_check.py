"""Distance from the phone to its right eye, the phone's own speed, and the closest any joint comes to the phone. python src/near_check.py"""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton as S, camera as C
M = np.load(C.CACHE + "motion.npz")["M"].astype(float); c = np.load(C.CACHE + "camera.npz"); i = S.INDEX["head"]; e = M[:, i, :, :3] @ np.array([.045, .08, .09]) + M[:, i, :, 3]
d = np.linalg.norm(e - c["pos"], axis=1); v = np.linalg.norm(np.diff(c["pos"], axis=0), axis=1) * 30
print("t: eye distance m, phone speed m/s"); print({t: (round(float(d[int(t * 30)]), 2), round(float(v[int(t * 30)]), 2)) for t in (34, 35, 36, 36.5, 37, 37.5, 38, 38.5, 39, 39.5, 40)})
print("nearest joint to the phone 35 to 43 s:", min((round(float(np.linalg.norm(M[f, :, :, 3] - c["pos"][f], axis=1).min()), 3), round(f / 30, 2), S.PARTS[int(np.linalg.norm(M[f, :, :, 3] - c["pos"][f], axis=1).argmin())]) for f in range(1050, 1290)))
