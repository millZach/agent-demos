"""How fast face and head move from frame to frame: biggest steps, morning and dance.   FACE_TRY=_v py/bin/python face/_smooth.py"""
import sys, math, types
sys.path[:0] = ["face", "src"]
import numpy as np
for m in ("bpy", "mathutils", "look", "build"): sys.modules[m] = types.ModuleType(m)
sys.modules["build"].G = sys.modules["build"].material = None
import manbody, acting
for a, b in ((3.4, 5.5), (57.5, 63.6), (63.6, 70.2)):
    T = np.arange(a, b, 1 / 60); V = [acting.face("stranger", t) for t in T]; M = np.stack([manbody.frame(t)[:3, :3] for t in T]); w = np.array([math.degrees(math.acos(min(1, (np.trace(M[i].T @ M[i + 1]) - 1) / 2))) for i in range(len(T) - 1)]); ac = np.abs(np.diff(w))
    print(f"{a}-{b}: head turns at most {w.max():.2f} deg a frame at {T[w.argmax()]:.2f} s, biggest change of speed {ac.max():.2f} at {T[ac.argmax()]:.2f}")
    for k in ("jaw", "smile_r", "squint", "brow_r", "joy", "wide", "cheek_r"):
        x = np.array([v.get(k, 0) for v in V]); d = np.abs(np.diff(x)); print(f"   {k:8s} from {x.min():.2f} to {x.max():.2f}, biggest step {d.max():.3f} at {T[d.argmax()]:.2f} s")
