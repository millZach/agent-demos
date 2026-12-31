"""palp.py [from to] [root]: every point of the left (and right) front leg, skin and hair, against palps, eyes, head skin and chest skin, picture by picture. Skin against skin, - means through.
palp fur: distance to the outer edge of the palp's fur (its hair points), - inside the fur"""
import sys, os
from stage import *
from multiprocessing import get_context
from scipy.spatial import cKDTree
import motion as mo, animal as an
from kit import resample, catmull
PL = {s: resample(catmull([(.018 * s, .040, -.040), (.021 * s, .072, -.056), (.019 * s, .096, -.046), (.017 * s, .110, -.032)], 8), 60) for s in (-1, 1)}
PR = np.interp(np.linspace(0, 1, 60), [0, .4, .75, 1], [.008, .010, .008, .004])
FUR = .0125                                                 # so far the palp's hair stands over its middle line (measured: 90 percent of the hair points)
def palp(t, s):
    M, c = an.head_at(t); return PL[s] * an.HS @ M.T + c
def tube(P, L, r):
    d = np.linalg.norm(P[:, None] - L[None], axis=2) - r[None]; return d.min(1)
def one(t):
    b = an.state(t); W = b["W"]; Mh, ch = an.head_at(t); r = {}
    for leg in ("fl", "fr"):
        P = world(BY[f"leg {leg}"], t); hip = an.leg_at(leg, t)["hip"]; far = np.linalg.norm(P - hip, axis=1) > .07
        for s in (-1, 1): r[leg, f"palp {'LR'[s > 0]} skin"] = tube(P, palp(t, s), PR * an.HS).min(); r[leg, f"palp {'LR'[s > 0]} fur"] = tube(P, palp(t, s), PR * 0 + FUR * an.HS).min()
        q = (P - ch) @ np.linalg.inv(Mh).T / an.HS
        for i, s in ((0, -1), (1, 1)): r[leg, "eye " + "LR"[i]] = ((np.linalg.norm((q - (.044 * s, .019, -.004)) / (.0455, .0565, .0605), axis=1) - 1) * .05 * an.HS).min()
        r[leg, "head"] = ((np.linalg.norm(q / (.060, .058, .058), axis=1) - 1) * .058 * an.HS).min()
        Q = W.back(P[far]); r[leg, "chest skin"] = -max(loft_depth(b["thorax"], Q).max(), loft_depth(b["abd"], Q).max())
    return t, r
from check import loft_depth
BY = {}
if __name__ == "__main__":
    a, b = (float(x) for x in (sys.argv[1:3] or (11.4, 12.9))); setup("move", 11.0)
    for o in OBS: BY.setdefault(o.name, o)
    h = world(BY["palp -1"], 12.); d = tube(h, palp(12., -1), PR * 0) / an.HS; print("hair points over the middle line, 50 90 100 percent:", np.percentile(d, [50, 90, 100]).round(4), "size", round(an.HS, 3))
    with get_context("fork").Pool(12) as p: R = p.map(one, np.arange(round(a * 60), round(b * 60) + 1) / 60, 3)
    ks = list(R[0][1]); 
    for k in ks:
        v = [(r[k] * 1000, t) for t, r in R]; m = min(v); bad = [round(t, 2) for x, t in v if x < 0]; print(f"{k[0]} {k[1]:14s} smallest {m[0]:7.1f} mm at {m[1]:.2f}" + (f"   THROUGH {bad[0]}..{bad[-1]} ({len(bad)} of {len(v)})" if bad else ""))
    if "-v" in sys.argv: print(" ".join(f"{t:.2f}:{r['fl', 'palp L skin'] * 1000:.0f}/{r['fl', 'palp L fur'] * 1000:.0f}" for t, r in R[::2]))
