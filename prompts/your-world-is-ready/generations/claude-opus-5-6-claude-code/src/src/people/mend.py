"""mend.py: finds places and straight lines for everybody who would walk or stand in a chair, pole, bin or barrier (ground.npz of obstacles.py) -> mend.json, read by crowd.py
    CROWD_MEND=0 ./W -p -m 1 -t 2 src/people/mend.py          as little change as possible; who walks side by side moves together; nobody gets a curve (feet would slide)"""
import json
import os
import sys

os.environ["CROWD_MEND"] = "0"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

from common import film
from people import crowd

G = np.load("/root/worlds/cache/people/ground.npz")
X0, Y0, NX, NY = -30.0, -75.0, 1200, 1600
base = np.zeros((NX, NY), bool)
c = G["c"] - np.floor(np.array([X0, Y0]) / .05).astype(int)
c = c[((c >= 0) & (c < (NX, NY))).all(1)]


def wide(r):
    m = np.zeros((NX, NY), bool)
    k = int(np.ceil(r / .05))
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            if np.hypot(i, j) * .05 <= r:
                q = c + (i, j)
                q = q[((q >= 0) & (q < (NX, NY))).all(1)]
                m[q[:, 0], q[:, 1]] = True
    return m


MAP = dict(walk=wide(.36), stand=wide(.31), go=wide(.31))
CLOSE = wide(.29)
ts = np.arange(-3, 8.26, .1)
cams = np.array([film.cam("city", t % film.END)[0] for t in ts])


def hits(p, m=None):
    T = np.stack([np.interp(ts, crowd.TS, p["T"][:, k]) for k in (0, 1)], 1)
    see = (T[:, 1] > cams[:, 1] + .3) & (np.abs(T[:, 0]) < (T[:, 1] - cams[:, 1]) * film.HALF * 1.1 + 1)
    q = np.floor((T[see] - (X0, Y0)) / .05).astype(int)
    q = q[((q >= 0) & (q < (NX, NY))).all(1)]
    return bool((MAP[p["kind"]] if m is None else m)[q[:, 0], q[:, 1]].any())


L = crowd.PEOPLE
index = {id(p): n for n, p in enumerate(L)}
out, lost, seen, far = [], [], set(), []
for p in list(L):
    if id(p) in seen or not hits(p) or p["id"] in ("n27", "n30") and abs(p["y"] + 19.7) < .9 and p["h"] > 170:           # the two who sell stand where they are
        continue
    pals = [q for q in L if q is not p and p["kind"] == q["kind"] == "walk" and np.hypot(q["x"] - p["x"], q["y"] - p["y"]) < 1.05 and abs(q["h"] - p["h"]) < 3 and abs(q["v"] - p["v"]) < .06]
    B = [p] + pals
    seen |= {id(q) for q in B}
    old = [(q["x"], q["y"], q["h"]) for q in B]
    walk = p["kind"] == "walk"
    a = np.radians(p["h"])
    def order(S):
        return sorted(S, key=lambda s: abs(s[0]) + .5 * abs(s[1]) + .06 * abs(s[2]) if walk else np.hypot(s[0], s[1]))
    side = np.arange(-3, 3.01, .15)
    S = [(s, None) for s in order([(s, l, dh) for s in side for l in ((0, -1, 1, -2, 2) if walk else np.arange(-1.5, 1.51, .15)) for dh in ((0, -4, 4, -8, 8, -13, 13) if walk else (0,))])]
    if walk:                                                            # nothing free nearby: another direction, and a little closer past the thing
        S += [(s, CLOSE) for s in order([(s, l, dh) for s in np.arange(-2.4, 2.41, .3) for l in (0, -1, 1, -2, 2) for dh in range(-70, 71, 7)])]
    for q in B:
        L.remove(q)
    ok = False
    for (s, l, dh), m_ in S:
        for q, (x, y, h) in zip(B, old):
            ux, uy = x - old[0][0], y - old[0][1]
            r = np.radians(dh)
            q["x"] = old[0][0] + ux * np.cos(r) - uy * np.sin(r) + s * np.cos(a) - l * np.sin(a)
            q["y"] = old[0][1] + ux * np.sin(r) + uy * np.cos(r) + s * np.sin(a) + l * np.cos(a)
            q["h"] = h + dh
            q["T"] = crowd.track(q)
        if any(hits(q, m_) for q in B) or any(crowd.headless(q) for q in B):
            continue
        if all(crowd.fits(q, .97 if walk and m_ is None else .9) for q in B):
            ok = True
            break
    for q, (x, y, h) in zip(B, old):
        n = index[id(q)]
        if ok:
            out.append(dict(n=n, id=q["id"], x=round(q["x"], 3), y=round(q["y"], 3), h=round(q["h"], 2)))
            far.append(np.hypot(q["x"] - x, q["y"] - y))
        else:
            out.append(dict(n=n, id=q["id"], gone=True))
            lost.append((q["id"], q["kind"], round(x, 1), round(y, 1)))
    if ok:
        L.extend(B)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mend.json"), "w") as f:
    json.dump(out, f)
print(f"{len(out)} people mended, moved by {np.median(far):.2f} m in the middle, {max(far):.2f} at most; no free line for {len(lost)}:", lost)
