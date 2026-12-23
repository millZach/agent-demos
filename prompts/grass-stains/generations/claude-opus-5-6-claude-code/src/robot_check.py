"""Builds the robot without a graphics card and checks it. Fast."""
import sys, os, time, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robot, skeleton as S
t = time.time(); R = robot.Robot(density=float(sys.argv[-1]), ears=20); print("build", round(time.time() - t, 1), "s")
for o in R.objects:
    d = o.data; n = len(d.points) if hasattr(d, "points") else len(d.vertices); co = np.empty(n * 3, "f4"); (d.attributes["position"].data if hasattr(d, "points") else d.vertices).foreach_get("vector" if hasattr(d, "points") else "co", co); co = co.reshape(-1, 3)
    if not np.isfinite(co).all(): print("NOT FINITE", o.name)
    if np.abs(co).max() > 2: print("BIG", o.name, np.abs(co).max())
print("points", sum(len(o.data.points) if hasattr(o.data, "points") else len(o.data.vertices) for o in R.objects), "hairs", sum(c.n for c in R.coats.values()))
t = time.time(); R.pose(S.rest(), np.zeros((2, 3)), np.array([.5, .5]), np.zeros(2)); print("pose", round(time.time() - t, 2), "s")
