"""How high we and the butterfly fly over the treetops between 29.6 and 34 s (numbers only)."""
import sys, types, numpy as np
sys.path[:0] = ["src", "space"]
for m in ("bpy", "mathutils", "parts"): sys.modules[m] = types.ModuleType(m)
class Any(types.ModuleType):
    def __getattr__(s, k): return lambda *a, **q: None
for m in ("spkit",): sys.modules[m] = Any(m)
sys.modules["bpy"].types = types.SimpleNamespace(); sys.modules["bpy"].data = types.SimpleNamespace()
import sppath as P, spearth as E, scene as S
def top(xy): xy = np.atleast_2d(xy); d = E.to_river(xy); return float(np.max(E.land(xy, d) + np.where(d > 2.5, np.clip(.55 + d / 40, .55, 1) * 15 + 7, 0)))        # an ordinary crown; the few giants stand 14 m higher
for t in np.arange(29.6, 34.05, .2):
    e = P._pos(t) + P.O; b = S.morpho_place(t)["pos"] + P.O; way = P.unit((P._pos(t + .01) - P._pos(t))[:2]); side = np.array([way[1], -way[0]]); near = [top(e[:2] + way * a + side * w) for a in (0, 40, 90) for w in (-30, 0, 30)]
    print(f"{t:.2f} we: height {e[2]:4.0f}, treetops round us {min(near):4.0f} to {max(near):4.0f}   butterfly: height {b[2]:4.0f}, treetop under it {top(b[:2]):4.0f}, {np.linalg.norm(b - e):4.0f} m from us")
