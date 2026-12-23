"""How calm the flight is, numbers only, runs on the laptop in a second: python worlds/glidecheck.py
Speed, change of speed, turning (degrees a second, whole camera: way + glances + breath) for every frame from the first world to the gold; and what happens at each gate."""
import math, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/worlds", H + "/worlds2", H + "/src"]
import numpy as np, flight, way, eyes
from glide import glide
W = {}
for n in (1, 2, 3):
    s = open(f"{H}/worlds/world{n}.py", encoding="utf8").read(); W[n] = [eval(re.search(rf"^{k} = (.+?)(?:\s+#.*)?$", s, re.M).group(1)) for k in ("PATH", "EXIT")]
W.update({4: [[(0, 0, 0), (0, 6, 0), (0, 12.2, 0)], (0, 0, 0)], 5: [glide(13.3, 0, -1.6), (0, 0, 0)], 6: [glide(15.2, 0, .2), (0, 0, 0)], 7: [glide(16.8, 0, .5), (0, 0, 0)]})
G = np.array(eval(re.search(r"^GLANCE = (\[.*?\])\s*$", open(H + "/worlds/scene.py", encoding="utf8").read(), re.M).group(1)), float); gl = [eyes._pchip(G[:, 0], G[:, j]) for j in (1, 2, 3)]


def rot(n, t):
    p, e = W[n]; m = np.array(flight.along(p, e, way.gone(n, t * 60) / way.length(n), n < 4))[:3, :3]; L = eyes.life(t); y, q, r = [float(g(t)) for g in gl]; return m @ flight.turn(y + L["yaw"], q + L["pitch"], r + L["roll"])


angle = lambda a, b: math.degrees(math.acos(min(1, max(-1, (np.trace(a.T @ b) - 1) / 2))))
if __name__ == "__main__":
    print(" n  s in world  m/s from..to   turning deg/s: mean, most (at)   at the gate out: before, after   m of path (built, wanted)")
    for n in range(1, 8):
        f = np.arange(math.ceil(way.ENTER[n]), math.floor(way.ENTER[n + 1]) + 1); R = [rot(n, x / 60) for x in f]; w = np.array([angle(a, b) * 60 for a, b in zip(R, R[1:])]); v = np.array([(way.gone(n, x + .4) - way.gone(n, x - .4)) / .8 * 60 for x in f[1:-1]]); e = flight.turn(*W[n][1]); k = way.ENTER[n + 1] / 60
        a = angle(rot(n, k - 1 / 60), rot(n, k - 1e-6)) * 60; b = angle(rot(n + 1, k + 1e-6), rot(n + 1, k + 1 / 60)) * 60 if n < 7 else 0; j = angle(e.T @ rot(n, k - 1e-6), rot(n + 1, k + 1e-6)) if n < 7 else 0
        print(f" {n}  {len(f) / 60:.2f}       {v.min():.1f}..{v.max():.1f}      {w.mean():.0f}, {w.max():.0f} ({f[w.argmax()]})      {a:.0f}, {b:.0f} jump {j:.2f} deg     {flight.line(*W[n])[3]:.2f}, {way.length(n):.2f}")
