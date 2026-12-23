"""where he is in our picture, where his face and eyes point. py/bin/python face/_probe.py"""
import sys, math, types
for m in ("bpy", "mathutils", "look", "build"): sys.modules[m] = types.ModuleType(m)
sys.modules["build"].G = sys.modules["build"].material = None
sys.path[:0] = ["/root/work/wideopen/face", "/root/work/wideopen/src"]
import numpy as np, eyes, manbody, acting
deg = lambda a, b: math.degrees(math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))
def row(t):
    M = manbody.frame(t); e = eyes.eye(t); q = np.linalg.inv(e["m"]) @ np.r_[M[:3, 3], 1]; f = .5 / math.tan(math.radians(e["hfov"] / 2)); u = (.5 + f * q[0] / -q[2], .5 - f * 16 / 9 * q[1] / -q[2]) if q[2] < 0 else (9, 9); p = np.array(acting.target(t)) - M[:3, 3]; loc = M[:3, :3].T @ p; v = acting.face("stranger", t)
    print("%.2f  u %.2f v %.2f | face to us %3.0f deg, eyes in the head %3.0f side %3.0f up, eyes to us %3.0f | smile %.2f teeth %.2f jaw %.2f blink %.2f nod %.1f" % (t, *u, deg(M[:3, 1], e["pos"] - M[:3, 3]), math.degrees(math.atan2(loc[0], loc[1])), math.degrees(math.atan2(loc[2], math.hypot(loc[0], loc[1]))), deg(p, e["pos"] - M[:3, 3]), v["smile_r"], v.get("teeth", 0), v["jaw"], v["blink"], acting.nod(t)))
for t in (3.4, 3.6, 3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 5.0, 5.2, 5.4): row(t)
print()
for t in (65.4, 65.8, 66.0, 66.2, 66.35, 66.5, 66.7, 66.9, 67.1, 67.3, 67.5, 67.7, 68.0, 68.3, 68.6, 68.8, 69.0, 69.2, 69.4, 69.7, 70.0, 70.2, 71.0): row(t)
T = np.arange(3.0, 5.6, 1 / 60); P = np.stack([manbody.frame(t) for t in T]); a = np.array([deg(P[i][:3, 1], P[i + 1][:3, 1]) for i in range(len(T) - 1)]) * 60; print("morning: fastest turn of his head %.0f deg/s at %.2f, from 4.2 to 5.1 s %.0f" % (a.max(), T[a.argmax()], a[(T[:-1] > 4.2) & (T[:-1] < 5.1)].max()))
T = np.arange(62.6, 71.1, 1 / 60); P = np.stack([manbody.frame(t) for t in T]); a = np.array([deg(P[i][:3, 1], P[i + 1][:3, 1]) for i in range(len(T) - 1)]) * 60; print("fastest turn of his head after 66 s: %.0f deg/s at %.2f; around the join at 67.3 s %.0f deg/s, %.3f m/s" % (a[T[:-1] > 66].max(), T[:-1][T[:-1] > 66][a[T[:-1] > 66].argmax()], a[np.abs(T[:-1] - 67.3) < .1].max(), np.linalg.norm(np.diff(P[:, :3, 3], axis=0), axis=1)[np.abs(T[:-1] - 67.3) < .1].max() * 60))
