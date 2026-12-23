"""Our whole flight in numbers: place, speed, where the house is in the picture, and the river's direction. python space/check_way.py [step]"""
import sys; sys.path[:0]=["src","space"]
import numpy as np, sppath as P, math
P._free(30); print("curve longer than the speed curve by", round(P._wy["more"], 1), "m"); st = float(sys.argv[1]) if len(sys.argv) > 1 else .2
for t in np.arange(29.3, 37.4, st):
    v = (P._pos(t + 1/240) - P._pos(t - 1/240)) * 120; p = P._pos(t) + P.O; n = np.linalg.norm(v); h = P.project(t, P.EARTH + (0, 0, 2)); a = "house %.2f %.2f, %.0f m" % h if h[2] > 0 and t < 33 else ""
    f, u = P.river_basis(max(t, 30.5)); r0 = np.array([f[1], -f[0], 0]); r0 /= np.linalg.norm(r0); m = P.eye(t)["m"]; d = -m[:3, 2]
    print("%.2f" % t, np.round(p).astype(int), "v %4.0f" % n, "goes el %3.0f az %4.0f" % (math.degrees(math.asin(v[2] / n)), math.degrees(math.atan2(v[0], v[1]))), "river %5.0f" % (P.along(t) - P.R.lift), "its el %3.0f az %4.0f roll %3.0f" % (math.degrees(math.asin(f[2])), math.degrees(math.atan2(f[0], f[1])), math.degrees(math.atan2(-(u @ r0), u @ np.cross(r0, f)))), "gaze el %3.0f az %4.0f" % (math.degrees(math.asin(d[2])), math.degrees(math.atan2(d[0], d[1]))), a)
