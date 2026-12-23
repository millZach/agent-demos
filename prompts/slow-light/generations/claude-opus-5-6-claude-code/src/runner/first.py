"""When does the runner appear? For every film frame: how much of it can be seen and how large it is on the screen.   python runner/first.py [t=15.2,15.7]"""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT / "src"), str(ROOT / "take")]; import api, plan
a = dict(t="15.2,15.7"); a.update(q.split("=", 1) for q in sys.argv[1:] if "=" in q); t0, t1 = (float(q) for q in a["t"].split(","))
for f in range(round(t0 * 30), round(t1 * 30) + 1):
    t = f / 30; e, yaw, tilt = plan.eye(t); y, g = math.radians(yaw), math.radians(tilt); d = np.array([math.sin(y) * math.cos(g), math.cos(y) * math.cos(g), -math.sin(g)]); r = np.cross(d, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, d); o = [f"picture {f + 1}  t {t:.3f}"]
    for im in ("backward", "forward"):
        P, seen = api.image(t, e, im)
        if not seen.any(): o.append(f"{im}: nothing"); continue
        P = P[seen] - np.asarray(e); z = P @ d; x, h = 960 + 960 * (P @ r) / z, 540 - 960 * (P @ u) / z; o.append(f"{im}: {seen.mean() * 100:5.1f} % seen, x {x.min():5.0f} to {x.max():5.0f}, y {h.min():4.0f} to {h.max():4.0f}")
    print("   ".join(o))
