"""check_poles.py [t0 t1]: does anybody walk or stand in a pole, chair, barrier, bin or bollard?  needs cache/people/ground.npz of obstacles.py.   ./W -p -m 1 -t 2 src/people/check_poles.py 0 5
measured from the middle of the body: nearer than 17 cm = the thing is inside the body, up to 26 cm = it touches coat or arm"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

from common import film
from people import crowd

a = [float(x) for x in sys.argv[1:] if x.replace(".", "").replace("-", "").isdigit()]
T0, T1 = (a + [0, 5])[:2] if len(a) > 1 else (0.0, 5.0)
G = np.load("/root/worlds/cache/people/ground.npz")
C, I, N = (G["c"] + .5) * .05, G["i"], G["names"]
ts = np.arange(T0, T1 + .01, .1)
cams = np.array([film.cam("city", t % film.END)[0] for t in ts])
bad = []
for p in crowd.PEOPLE:
    T = np.stack([np.interp(ts, crowd.TS, crowd.track(p)[:, k]) for k in (0, 1)], 1)
    see = (T[:, 1] > cams[:, 1] + .5) & (np.abs(T[:, 0]) < (T[:, 1] - cams[:, 1]) * film.HALF * 1.05 + .5)
    if not see.any():
        continue
    T, tt = T[see], ts[see]
    k = ((C > T.min(0) - .4) & (C < T.max(0) + .4)).all(1)
    if not k.any():
        continue
    d = np.linalg.norm(T[:, None] - C[k][None], axis=2)
    f, j = np.unravel_index(d.argmin(), d.shape)
    if d[f, j] < .26:
        bad.append((d[f, j], p["id"], p["kind"], round(p["x"], 2), round(p["y"], 2), round(p["h"]), round(tt[f], 1), T[f].round(2).tolist(), str(N[I[k][j]])))
bad.sort()
print(f"{sum(b[0] < .17 for b in bad)} people have something inside the body, {len(bad)} touch something")
for b in bad:
    print("  %.2f m  %s %s from %.2f %.2f heading %d: at %.1f s at %s in %s" % b)
