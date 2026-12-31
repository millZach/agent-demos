"""Numbers instead of looking: does anybody walk through somebody, a cart, a car or the bike; do feet slide.   python3 src/people/check.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import plan               # noqa: E402
from people import crowd, person      # noqa: E402

P = crowd.PEOPLE
TS = np.arange(-3, 8.3, .1)
X = np.array([[crowd.place(p, t)[:2] for t in TS] for p in P])
for i, p in enumerate(P):                                              # those who wait and then go carry their way in the stored person
    if p["kind"] == "walk":
        continue
    try:
        with np.load(person.path(p['id'])) as d:
            w, fps, t0 = d["way"], float(d["fps"]), float(d["take0"])
    except (OSError, KeyError):
        continue
    w = w[np.clip(((TS + 3 - t0 + p["off"]) * fps).round().astype(int), 0, len(w) - 1)] * p["scale"] * ((-1 if p.get("mirror") else 1), 1)
    h = np.radians(p["h"])
    X[i] += np.stack([w[:, 0] * np.cos(h) - w[:, 1] * np.sin(h), w[:, 0] * np.sin(h) + w[:, 1] * np.cos(h)], 1)
pairs = {("h01", "h02")}
n = late = 0
for a in range(len(P)):
    d = np.hypot(*(X[a + 1:] - X[a]).transpose(2, 0, 1))
    for b in np.flatnonzero(d.min(1) < .42):
        i, j = P[a]["id"], P[a + 1 + b]["id"]
        if (i, j) in pairs or (j, i) in pairs:
            continue
        k = d[b].argmin()
        n += 1
        if TS[d[b] < .42][0] > 4.6 and P[a]["kind"] == P[a + 1 + b]["kind"] == "go":
            late += 1
            continue
        print(f"{i} and {j}: {d[b, k]:.2f} m at t = {TS[k]:.1f}, {X[a, k].round(1)}")
print(len(P), "people,", n, "pairs nearer than .42 m, of them", late, "only after second 4.6 on the crossing")
r = plan.MARKS["rider"]
R = np.array([plan.lane(r["lane"], r["x_at_0"] + r["speed"] * t)[:2] for t in TS])
d = np.hypot(*(X - R[None]).transpose(2, 0, 1))
for a in np.flatnonzero(d.min(1) < .75):
    print("rider and", P[a]["id"], round(float(d[a].min()), 2), "at", round(float(TS[d[a].argmin()]), 1))
c = plan.MARKS["cab_hero"]
C = np.array([plan.lane(c["lane"], c["x_at_0"] + c["speed"] * t)[:2] for t in TS])
q = np.abs(X - C[None])
m = (q[..., 0] < 2.6) & (q[..., 1] < 1.25)
for a in np.flatnonzero(m.any(1)):
    print("cab and", P[a]["id"], "at", TS[m[a]].round(1)[:3], X[a, m[a]][0].round(1))
