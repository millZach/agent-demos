"""The giant butterfly in the picture: top, bottom, left, right of its wings (0..1), and how far the tail end and the hind wings are over the water in metres (numbers only).  python space/check_wings.py [t0 t1 step]"""
import sys, types, math, numpy as np
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spflower"): sys.modules[m] = types.ModuleType(m)
sys.path[:0] = ["src", "space"]; sys.modules["spkit"].N = None
import sppath as P, scene as S, spwing
for t in np.arange(*(float(v) for v in (sys.argv[1:4] or (34.0, 37.2, .1)))):
    p = S.morpho_place(t); x = np.cross(p["ahead"], p["up"]); w = p["span"]; ph = math.radians(spwing.stroke(t)["phi"]); pts = {}
    for sd in (-1, 1):
        for n, r, a in (("tip", .5, .22), ("mid", .45, .05), ("hind", .32, -.27)): pts[n, sd] = p["pos"] + (x * sd * r * math.cos(ph) + p["up"] * r * math.sin(ph) + p["ahead"] * a) * w
    pts["tail", 0] = p["pos"] - p["ahead"] * .2 * w; q = np.array([P.project(t, v)[:2] for v in pts.values()]); s = P.along(t); g = s + np.arange(0, 400, 2.0); at = np.array([P.at(k) for k in g])
    def over(v): k = g[np.argmin(np.linalg.norm(at - v, axis=1))]; M = P.frame_on_river(k); return float((v - M[:3, 3]) @ M[:3, 2])
    print(f"{t * 60:6.0f} {t:.2f} phi {math.degrees(ph):4.0f}  x {q[:, 0].min():.2f}..{q[:, 0].max():.2f}  y {q[:, 1].min():.2f}..{q[:, 1].max():.2f}  body {over(p['pos']):5.1f}  tail {over(pts['tail', 0]):5.1f}  hind {min(over(pts['hind', s]) for s in (-1, 1)):5.1f}  far {np.linalg.norm(p['pos'] - P.eye(t)['pos']):.0f}")
