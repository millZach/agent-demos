"""from where we see his face in the dance, in the space of his head. py/bin/python face/_probe3.py"""
import sys, math, types
for m in ("bpy", "mathutils", "look", "build"): sys.modules[m] = types.ModuleType(m)
sys.modules["build"].G = sys.modules["build"].material = None
sys.path[:0] = ["/root/work/wideopen/face", "/root/work/wideopen/src"]
import numpy as np, eyes, manbody
for t in np.r_[np.arange(59.0, 63.6, .25), 64, 65, 66.4, 68, 4.3]:
    M = manbody.frame(t); e = eyes.eye(t); p = np.linalg.inv(M) @ np.r_[e["pos"], 1]; k = .5 / math.tan(math.radians(e["hfov"] / 2)); q = np.linalg.inv(e["m"]) @ np.r_[M[:3, 3], 1]
    print("%.2f f%d  we are %4.0f deg to his right, %4.0f deg up (- = we look from below), %.2f m, head %3.0f px high at 2560, u %.2f v %.2f" % (t, t * 60, math.degrees(math.atan2(p[0], p[1])), math.degrees(math.atan2(p[2], math.hypot(p[0], p[1]))), np.linalg.norm(p[:3]), .24 * k * 2560 / -q[2], .5 + k * q[0] / -q[2], .5 - k * 16 / 9 * q[1] / -q[2]))
