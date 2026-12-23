"""Where the butterfly and the hand are in the picture (numbers only; bpy is not needed)."""
import sys, types, numpy as np
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spflower"): sys.modules[m] = types.ModuleType(m)
sys.modules["spkit"].N = None
import sppath as P, scene as S
for t in np.arange(*(float(v) for v in (sys.argv[1:4] or (31.0, 37.3, .2)))):
    p = S.morpho_place(t); c = P.project(t, p["pos"]); x = np.cross(p["ahead"], p["up"]); a = P.project(t, p["pos"] - x * p["span"] / 2); b = P.project(t, p["pos"] + x * p["span"] / 2); h = P.project(t, P.hand_matrix(t)[:3, 3]); s = np.linalg.norm(S.shoulder(t) - S.wrist(t)[:3, 3]); q = P.along(t) + 62; water = P.project(t, P.at(q))
    print(f"{t:.2f} morpho {c[0]:.2f} {c[1]:.2f} wings {a[0]:.2f}..{b[0]:.2f}  water there {water[0]:.2f} {water[1]:.2f}  palm {h[0]:.2f} {h[1]:.2f}  shoulder to wrist {s:.2f}")
