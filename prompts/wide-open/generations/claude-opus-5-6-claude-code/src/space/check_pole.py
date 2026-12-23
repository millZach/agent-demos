"""Numbers only: where the river of stars stands overhead against the belt of the room's sky (river/env.py), and the plane it runs through."""
import sys, os, math
import numpy as np
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
import sppath as P
R = P.R; u = P.unit(R.p[int(R.fly) + 200::50] - R.p[int(R.fly)]); pole = np.linalg.svd(u)[2][2]; print("lift", R.lift, "fly", R.fly, "end", R.s[-1], "O", np.round(P.O, 2), "pole", np.round(pole, 4), "flower", round(P.FLOWER_S - R.fly, 2))
belt = np.array((.986, .131, .105)); belt /= np.linalg.norm(belt); e = P.eye(29.8); 
for s in range(int(R.fly) - 300, len(R.s), 200):
    d = P.unit(R.p[s] - e["pos"]); print(s - int(R.fly), np.round(R.p[s] + P.O), "elevation", round(math.degrees(math.asin(d[2]))), "y/z", round(d[1] / d[2], 2), "from the belt", round(math.degrees(math.asin(d @ belt)), 1), "deg")
for t in (29.6, 29.8, 30.0, 30.5, 31.0, 31.3):
    m = P.eye(t)["m"][:3, :3]; k = math.tan(math.radians(P.eye(t)["hfov"] / 2)); print(t, "elevation of the lower edge", [round(math.degrees(math.asin(P.unit(m @ np.array([x * k, -k * 9 / 16, -1]))[2]))) for x in (-1, 0, 1)])
