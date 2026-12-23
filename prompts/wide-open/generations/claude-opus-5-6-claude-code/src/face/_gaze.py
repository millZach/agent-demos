"""Our eyes in the cup against the film's camera during the laugh, numbers only.   py/bin/python face/_gaze.py [times]
down/side = degrees the eye has to turn in the head to look into the lens; now = what the film does; miss = by how much it looks past the lens (+ over it, towards our crown)"""
import sys, math, types
sys.path[:0] = ["face", "src", "eye"]
import numpy as np
bpy = types.ModuleType("bpy"); mu = types.ModuleType("mathutils")
def _rot(a, n, ax):
    c, s = math.cos(a), math.sin(a); R = np.eye(4); i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[ax]; R[i, i] = R[j, j] = c; R[i, j], R[j, i] = -s, s; return R
class Mx:
    @staticmethod
    def Translation(v): M = np.eye(4); M[:3, 3] = v; return M
    Rotation = staticmethod(_rot)
mu.Matrix = Mx
import path, acting, eyes
src = open("eye/cup.py", encoding="utf8").read(); g = dict(math=math, np=np, mathutils=mu, CUP=path.CUP)
g["ss"] = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))
for n in ("drink", "head"):
    i = src.index(f"def {n}("); exec(src[i:src.index("\ndef ", i + 5)], g)
    if n == "drink": g["EYE_H"], g["EYE_Y"] = [float(x) for x in src[src.index("EYE_H, EYE_Y = ") + 15:].split("  ")[0].split(",")]
s0 = src.index("def drink"); s1 = src.index("EYE_H, EYE_Y")
E = np.load("out/face/us.npz")["eyes"] / 1000
def soft(a, m): return m * math.tanh((a / m) ** 3) ** (1 / 3) if a > 0 else -m * math.tanh((-a / m) ** 3) ** (1 / 3)
def ang(p, e): d = p - e; return math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[0], d[1]))
if __name__ == "__main__":
    T = [float(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [f / 60 for f in (3318, 3330, 3336, 3342, 3354, 3366, 3380, 3390, 3398, 3404, 3408, 3412)]
    for t in T:
        H = g["head"](t); C = path.cup(t)["m"][:3, 3]; tar = path.CUP + np.array([0, .002, -.060]); full = H @ acting.tip(t); inv = lambda M, p: (np.linalg.inv(M) @ np.r_[p, 1])[:3]; row = f"{t * 60:6.0f} {t:.2f} lens under the brew {1000 * (path.CUP[2] - C[2]):3.0f} mm, {np.linalg.norm(inv(full, C)) * 1000:3.0f} mm from us |"
        p = inv(H, tar); p = p + acting.flick(t, "us") * max(.1, np.linalg.norm(p)); q = inv(full, C)
        for e, n in zip(E, "rl"):
            a, b = ang(p, e); a, b = [math.degrees(x) for x in (soft(math.radians(a), .55), soft(math.radians(b), .70))]; c, d = ang(q, e); row += f" eye {n}: needs {c:6.1f}/{d:5.1f}, has {a:6.1f}/{b:5.1f}, miss {a - c:5.1f}/{b - d:5.1f} |"
        v = acting.face("us", t); print(row, "squint %.2f wide %.2f down %.2f" % (v["squint"], v["wide"], v.get("down", 0)))
