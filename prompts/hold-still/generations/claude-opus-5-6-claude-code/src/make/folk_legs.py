"""widths of the horse at many heights (cm): front view (x) and side view (y) of every leg, neck, belly"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, folk_horse as FH
b = FH.base(); v, W, h, F = b["v"], b["W"], b["h"], b["F"]; print("points", len(v), "size", np.round(v.min(0), 2), np.round(v.max(0), 2))
for l, n in FH.LEG.items():
    if l[1] == "R": continue
    print(l, "joints", [(x, np.round(h[FH.B[x]], 2).tolist()) for x in n]); w = W[:, [FH.B[x] for x in n]].sum(1) > .5; out = []
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = E[w[E].all(1)]
    for z in list(np.arange(.02, .30, .04)) + list(np.arange(.30, .95, .05)):
        a, c = v[E[:, 0]], v[E[:, 1]]; m = (a[:, 2] - z) * (c[:, 2] - z) < 0; t = (z - a[m, 2]) / (c[m, 2] - a[m, 2]); p = a[m] + (c[m] - a[m]) * t[:, None]
        if len(p): out.append("%.2f: x %.1f y %.1f (y %.2f)" % (z, np.ptp(p[:, 0]) * 100, np.ptp(p[:, 1]) * 100, p[:, 1].mean()))
    print("  ", "\n   ".join(out))
print("neck joints", [(i, np.round(h[i], 2).tolist()) for i in (18, 19, 20, 21, 22)], "trunk", [(i, np.round(h[i], 2).tolist()) for i in (3, 4, 5, 6)])
for y in np.arange(-.7, 1.0, .1):
    m = (np.abs(v[:, 1] - y) < .02) & (W[:, [3, 4, 5, 0, 1, 2]].sum(1) > .4)
    if m.any(): print("trunk y %.1f: width %.2f belly %.2f back %.2f" % (y, np.ptp(v[m, 0]), v[m, 2].min(), v[m, 2].max()))
nk = W[:, 18:22].sum(1) > .6
for i, j in ((18, 19), (19, 20), (20, 21), (21, 22)):
    a, c = h[i], h[j]; ax = (c - a) / np.linalg.norm(c - a); t = (v - (a + c) / 2) @ ax; m = nk & (np.abs(t) < .02); up = np.cross(ax, [1., 0, 0]); print("neck", i, "wide %.2f deep %.2f" % (np.ptp(v[m, 0]), np.ptp(v[m] @ up)))
