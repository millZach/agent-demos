"""Numbers only: in which frames does our arm (sleeve, wrist, hand) reach into the picture, and how near does it pass the lens?  python space/check_arm.py [from to]"""
import sys, types, math, numpy as np
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spflower"): sys.modules[m] = types.ModuleType(m)
sys.path[:0] = ["src", "space"]; sys.modules["spkit"].N = None
import sppath as P, scene as S
a, b = (int(v) for v in (sys.argv[1:3] or (2030, 2242))); runs = {}
for f in range(a, b):
    t = f / 60; e = P.eye(t); m = e["m"]; h = math.tan(math.radians(e["hfov"]) / 2); v = h * 9 / 16; M = S.wrist(t); w = M[:3, 3]; sh = S.shoulder(t); el = (sh + w) / 2 + M[:3, 0] * .06 - M[:3, 2] * .10; c = [(sh, .075), (el, .06), (w, .04), (w + M[:3, 1] * .10, .045), (w + M[:3, 1] * .17, .03)]; near = 9
    for (p, r), (q, s), n in zip(c, c[1:], ("upper arm", "forearm", "hand", "fingers")):
        inside = False
        for k in np.linspace(0, 1, 25):
            x, y, z = m[:3, :3].T @ (p + (q - p) * k - m[:3, 3]); R = r + (s - r) * k; z = -z
            if z + R < .01: continue
            D = max((abs(x) - h * z) / math.hypot(1, h), (abs(y) - v * z) / math.hypot(1, v)); near = min(near, math.sqrt(x * x + y * y + z * z) - R)
            if D < R: inside = True
        if inside: runs.setdefault(n, []).append(f)
    if near < .05: runs.setdefault("nearer than 5 cm to the lens", []).append(f)
for n, F in runs.items():
    cut = [0] + [i for i in range(1, len(F)) if F[i] != F[i - 1] + 1] + [len(F)]; print(n, ", ".join(f"{F[i]}-{F[j - 1]}" for i, j in zip(cut, cut[1:])))
