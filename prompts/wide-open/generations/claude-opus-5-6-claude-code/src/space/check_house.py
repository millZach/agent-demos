"""Numbers only: which trees still stand before the open roof, in the picture, while it lies below us."""
import sys, os, math, types
from unittest.mock import MagicMock
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../src"]
for m in ("bpy", "mathutils"): sys.modules[m] = MagicMock()
import sppath as P, spkit as kit, spearth as E
got = {}
kit.mesh = lambda *a, **k: MagicMock(); kit.hidden = lambda *a, **k: None; kit.material = lambda *a, **k: None; E.crown = E.palm = lambda *a: ([], None, None, None)
def scatter(name, src, p, r, s, kind, **k): got[name] = (p, s, kind); return MagicMock()
kit.scatter = scatter; E.trees(None, "final"); p, s, kind = got["space forest"]; sc = s[:, 0]; up = np.array([6.5, 6.5, 9, 9, 4.5, 5, 7, 4, 4])[kind] * sc; wide = np.array([7.5, 7.5, 10, 5.5, 9, 6.5, 15, 4.3, 4.3])[kind] * sc
for f in range(1872, 1960, 8):
    t = f / 60; e = P.eye(t); m = e["m"][:3, :3]; o = e["pos"] + P.O; k = 1 / math.tan(math.radians(e["hfov"]) / 2)
    def pr(q): v = (q - o) @ m; return .5 + .5 * k * v[:, 0] / -v[:, 2], .5 - .5 * k * v[:, 1] / -v[:, 2] * 16 / 9, -v[:, 2]
    a = np.linspace(0, 6.28, 40); ring = np.concatenate([np.c_[r * np.cos(a), r * np.sin(a), a * 0 + z] for r, z in ((8.2, 2.1), (6, 5), (3, 8.4))]); x, y, d = pr(ring); box = (x.min(), x.max(), y.min(), y.max())
    top = p + np.c_[p[:, :2] * 0, up + 6]; tx, ty, td = pr(top); bx, by, _ = pr(p - np.c_[p[:, :2] * 0, up]); w = .5 * k * wide / np.maximum(td, 1)
    hit = (td > 1) & (td < d.min() - 2) & (tx + w > box[0]) & (tx - w < box[1]) & (ty < box[3]) & (by > box[2]); i = np.where(hit)[0]
    print(f, "house x %.2f-%.2f y %.2f-%.2f" % box, "far", round(float(d.mean())), "| trees before it", len(i), [(tuple(np.round(p[j]).astype(int)), round(float(sc[j]), 2)) for j in i[np.argsort(-w[i])][:6]])
