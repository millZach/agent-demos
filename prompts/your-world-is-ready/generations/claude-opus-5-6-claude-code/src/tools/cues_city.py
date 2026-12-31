"""cues_city.py   when does what drive past the camera in Times Square?  For the sound (src/sound/mix.py). On the machine:  ./W -f -p -m 1 -t 1 tools/cues_city.py
Every car that comes nearer than 32 m between -3.1 s (37.4 of the film) and 3.75 s: second of its nearest point, metres from the camera there, how fast, from which side to which (pan -1 left, +1 right)."""
import math, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path[:0] = ["/root/worlds/src/city", "/root/worlds/src"]
import numpy as np
from common import plan, film
src = open("/root/worlds/src/people/cars.py").read()
CARS = dict(plan=plan, math=math, YEL=(.6, .3, .01))
exec("FLEET = [" + src[src.index("FLEET = [") + 9: src.index("\n]\n", src.index("FLEET = [")) + 2] + "\n" + src[src.index("def where(c, t):"): src.index("\n\n\n", src.index("def where(c, t):"))], CARS)
import traffic
traffic.change(CARS)
F, where = CARS["FLEET"], CARS["where"]
c = film.cam("city", 0.0)
print("cam() gives", type(c), str(c)[:300])
T = np.arange(-3.1, 3.76, .02)


def eye(t):
    c = film.cam("city", t if t >= 0 else t + 40.5)
    p = c["pos"] if isinstance(c, dict) else c[0]
    return np.array(p, float)


E = np.array([eye(t) for t in T]); print("camera at", *(f"{t:.1f}: {np.round(eye(t), 1)}" for t in (-3, -1.5, 0, 1.5, 3, 3.7)))
R = []
for i, k in enumerate(F):
    P = np.array([where(k, t)[:2] for t in T], float)
    d = np.linalg.norm(np.c_[P, np.full(len(T), 1.0)] - E, axis=1); j = int(d.argmin())
    v = np.linalg.norm(np.gradient(P, .02, axis=0), axis=1)
    if d[j] < 32 and v.max() > .5:
        a = lambda q: (P[q][0] - E[q][0]) / max(d[q], 1)
        R.append((T[j], d[j], i, k[0], k[1], v[j], a(max(0, j - 50)), a(j), a(min(len(T) - 1, j + 50)), v[0], v[-1]))
for r in sorted(R):
    print(f"nearest at {r[0]:5.2f} s  {r[1]:5.1f} m  car {r[2]:2d} {str(r[3]):6s} lane {r[4]:3s} {r[5]:4.1f} m/s there ({r[9]:.1f} -> {r[10]:.1f})  side 1 s before {r[6]:+.2f}, then {r[7]:+.2f}, 1 s after {r[8]:+.2f}")
