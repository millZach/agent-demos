"""Where the ear tips, eyes, knee, hands and feet are in the picture (2560x1440), each half second of a range. python src/frame_check.py <from s> <to s> [step s]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camera as C, skeleton as S
from timeline import FPS
a, b = float(sys.argv[1]), float(sys.argv[2]); st = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5; M = np.load(C.CACHE + "motion.npz")["M"].astype(float); c = np.load(C.CACHE + "camera.npz"); c = {k: c[k].astype(float) for k in c.files}
pt = lambda n, o: np.einsum("fij,j->fi", M[:, S.INDEX[n], :, :3], np.array(o, float)) + M[:, S.INDEX[n], :, 3]
Q = {"ear R up": pt("head", (.09, 0, .46)), "ear L up": pt("head", (-.09, 0, .46)), "eyes": pt("head", (0, .08, .09)), "chest": pt("chest", (0, 0, .1)), "knee": pt("shin_R", (0, .04, -.03)), "finger": pt("index3_R", (0, 0, -.015)), "foot R": pt("foot_R", (0, .05, -.03)), "foot L": pt("foot_L", (0, .05, -.03))}
print("  t   " + "  ".join(f"{k:>11}" for k in Q) + "   (x, y; * outside)")
for t in np.arange(a, b, st):
    f = min(int(round(t * FPS)), 1439); r = []
    for k, X in Q.items(): x, y, z = C.project(c, X)[f]; r.append(f"{x:5.0f},{y:5.0f}{'*' if x < 0 or x > 2560 or y < 0 or y > 1440 or z < 0 else ' '}")
    print(f"{t:5.1f} " + " ".join(r))
