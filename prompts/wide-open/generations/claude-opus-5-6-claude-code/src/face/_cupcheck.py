"""Old against new in the cup, frame by frame, numbers only: what is the same before 3318, how straight she looks, how fast it moves.   py/bin/python face/_cupcheck.py [new file]"""
import sys; new = sys.argv[1] if len(sys.argv) > 1 else "eye/cup.py"; sys.argv = sys.argv[:1]; sys.path[:0] = ["face"]
from _gaze import *
s = open(new, encoding="utf8").read(); g["in_cup"] = path.cup; g["RB"] = path.RB
for n in ("quiet_smile", "meets", "lens", "seen", "goal", "lids"):
    i = s.index(f"def {n}("); exec(s[i:s.index("\n\n\n", i)], g)
g["UPPER"], g["LOWER"] = [float(x.split("#")[0]) for x in s[s.index("UPPER, LOWER = ") + 15:].split("\n")[0].split("#")[0].split(",")]
sf = lambda a, m: soft(a, m)
def state(t, new):
    tip = acting.tip(t); v = g["quiet_smile"](t, acting.face("us", t)); k = g["meets"](t) if new else 0; tar = g["goal"](t, tip) if new else path.CUP + np.array([0, .002, -.060]); v = g["lids"](t, dict(v), tip) if new else v
    p = (np.linalg.inv(np.array(g["head"](t))) @ np.r_[tar, 1])[:3]; p = p + acting.flick(t, "us") * max(.1, np.linalg.norm(p)) * (1 - .7 * k); o = []
    for e in E:
        a, b = [math.radians(x) for x in ang(p, e)]; o += [math.degrees(sf(a, .55 * (1 + k))), math.degrees(sf(b, .70 * (1 + k)))]
    return np.array(o), v
d = 0
for f in range(3140, 3320):
    a, v = state(f / 60, False); b, w = state(f / 60, True); d = max(d, np.abs(a - b).max(), max(abs(v[k] - w.get(k, 0)) for k in v))
print("frames 3140 to 3319: biggest difference", d); F = range(3316, 3411); R = [state(f / 60, True) for f in F]; miss = []
for f, (a, v) in zip(F, R):
    t = f / 60; H = np.array(g["head"](t)) @ acting.tip(t); n = [ang((np.linalg.inv(H) @ np.r_[g["lens"](t, H[:3, 3]), 1])[:3], e) for e in E]; miss.append(max(abs(a[0] - n[0][0]), abs(a[1] - n[0][1]), abs(a[2] - n[1][0]), abs(a[3] - n[1][1])))
i = [f - 3316 for f in range(3344, 3410)]; print("3344 to 3409: she looks past the lens by at most %.2f degrees" % max(miss[j] for j in i))
A = np.array([r[0] for r in R]); print("eyes: biggest step a frame %.2f degrees at %d" % (np.abs(np.diff(A, axis=0)).max(), 3316 + np.abs(np.diff(A, axis=0)).max(1).argmax()))
for k in ("down", "wide", "squint", "smile_r", "brow_r"):
    x = np.array([r[1].get(k, 0) for r in R]); q = np.abs(np.diff(x)); print(f"{k:8s} {x.min():.2f} to {x.max():.2f}, biggest step {q.max():.3f} at {3316 + q.argmax()} | up to 3395: {q[:79].max():.3f}")
