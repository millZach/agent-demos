"""Numbers only: how far the blue upper side of the butterfly's wings faces us (1 = full, below 0 = we see the brown side), left and right wing, and where it is in the picture."""
import sys, types, math, numpy as np
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spflower"): sys.modules[m] = types.ModuleType(m)
sys.path[:0] = ["src", "space"]; sys.modules["spkit"].N = None
import sppath as P, scene as S, spwing
last = None
for f in range(*(int(v) for v in sys.argv[1:4]) if len(sys.argv) > 3 else (1786, 2046, 4)):
    t = f / 60; p = S.morpho_place(t); e = P.eye(t)["pos"]; to = P.unit(e - p["pos"]); x = np.cross(p["ahead"], p["up"]); ph = math.radians(spwing.stroke(t)["phi"]); wing = [p["up"] * math.cos(ph) - x * sd * math.sin(ph) for sd in (-1, 1)]; q = P.project(t, p["pos"]); A = np.stack([x, p["ahead"], p["up"]], 1); turn = 0 if last is None else math.degrees(math.acos(max(-1, min(1, (np.trace(last.T @ A) - 1) / 2)))) * 15; last = A; m = P.eye(t)["m"][:3, :3]; h = p["ahead"] @ m
    print(f, "phi %4.0f" % math.degrees(ph), "blue %5.2f %5.2f" % tuple(w @ to for w in wing), "at %.2f %.2f" % q[:2], "wide %.3f" % (p["span"] / q[2] / 1.56), "far %3.0f" % q[2], "head points in the picture %4.0f" % math.degrees(math.atan2(h[0], h[1])), "turns %4.0f deg/s" % turn)
