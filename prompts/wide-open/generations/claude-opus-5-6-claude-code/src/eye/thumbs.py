"""Both hands round the outside of the cup as in frame 0; from inside only the two thumb tips show, resting on the rim at the chest side (lower left and lower right of the picture).
Starts from the hands builder's own frame-0 grips (hands/grips.json: right, left), turns them round the cup and lets the thumb bend over the rim. Writes eye/peer.json (cup frame, both as right hands).
Laptop, a few seconds:  python eye/thumbs.py"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(HERE), "hands")]
import numpy as np
from scipy.optimize import least_squares
import skel

H = skel.Hand(); RAD = dict(pp=.0098, mp=.0088, dp=.0078); TR = dict(pp=.0105, dp=.0092); F = (2, 3, 4, 5); G = json.load(open(os.path.join(HERE, "..", "hands", "grips.json")))
#        start grip, turn round the cup, thumb tip: azimuth, radius, height; which way the last bone points (inward, along the rim towards the chest's middle, up)
SIDES = dict(R=dict(start="right", turn=20, az=-41, r=.0490, z=.0142, way=(.50, .86, .10), roll=.86), L=dict(start="left", turn=14, az=-47, r=.0500, z=.0155, way=(.42, .90, .16), roll=.80))
D, FPX = .080, 640 / math.tan(math.radians(37.5))


def wood(p):                                                                  # hollow wall, rounded crest at z = .0038
    r, z = np.hypot(p[..., 0], p[..., 1]), p[..., 2]; return np.hypot(r - .0553, np.maximum(z + .0004, 0)) - .0040


def bone(w, b, k):
    return w[b][:3, 3] + w[b][:3, 1] * H.length[b] * np.asarray(k, float)[:, None]


def picture(p):
    """Where a point above flat brew shows in the 1280 x 720 picture, or None behind the rim."""
    r = math.hypot(p[0], p[1]); lo, hi = 0., .0708
    for _ in range(40):
        s = (lo + hi) / 2; reach = s + max(p[2], 0) * math.tan(math.asin(min(.99999, 1.33 * math.sin(math.atan(s / D))))); lo, hi = (s, hi) if reach < r else (lo, s)
    return None if s > .0502 else (640 - p[0] / r * s / D * FPX, 360 - p[1] / r * s / D * FPX)


def solve(side):
    C = SIDES[side]; g = G[C["start"]]; a = math.radians(C["turn"]); Z = np.eye(4); Z[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]; M0 = Z @ np.array(g["hand"]); P0 = {k: list(map(float, v)) for k, v in g["pose"].items()}; t = math.radians(C["az"]); er = np.array([math.cos(t), math.sin(t), 0]); et = np.array([math.sin(t), -math.cos(t), 0]); want = -er * C["way"][0] + et * C["way"][1] + np.array([0, 0, C["way"][2]]); want /= np.linalg.norm(want); tip = er * C["r"] + np.array([0, 0, C["z"]])
    names = [("mc1", 0), ("mc1", 1), ("mc1", 2), ("pp1", 0), ("dp1", 0)] + [(f"{b}{i}", 0) for i in F for b in ("pp", "mp")]

    def build(x):
        v = x[3:6] * .2; n = np.linalg.norm(v); R = np.eye(3) if n < 1e-9 else skel.rot(v / n, math.degrees(n)); m = np.eye(4); m[:3, :3] = R @ M0[:3, :3]; m[:3, 3] = M0[:3, 3] + x[:3] * .01; p = {k: list(v) for k, v in P0.items()}
        for (j, ax), q in zip(names, x[6:]):
            p[j][ax] += float(q * 10)
        return m, p, H.fingers(p, m)

    def err(x):
        m, p, w = build(x); e = [(bone(w, "dp1", [1.])[0] - tip) * 600, (w["dp1"][:3, 1] - want) * 5, [min(0, float(-er @ w["dp1"][:3, 2]) - C["roll"]) * 14]]; q = np.concatenate([bone(w, "dp1", np.linspace(0, .9, 7)), bone(w, "pp1", [.4, .7, 1.])]); rr = np.r_[np.full(7, TR["dp"]), np.full(3, TR["pp"])]; d = wood(q) - rr; e.append([(d.min() + .0006) * 2500])   # the pad lies on the crest and gives a little
        for i in F:
            for b in ("pp", "mp", "dp"):
                q = bone(w, f"{b}{i}", [.05, .35, .65, .95]); r, z = np.hypot(q[:, 0], q[:, 1]), q[:, 2]; wall = np.interp(z, [-.058, -.050, -.0415, -.031, -.018, -.006, .003, .0038], [.0335, .0395, .0462, .052, .0562, .0582, .0584, .0573]); e.append(np.minimum(r - wall - RAD[b], 0) * 900); e.append(np.maximum(z + RAD[b] - .0015, 0) * 500)     # outside the wall and below the rim: nothing but thumbs is seen from inside
        e.append(x[:3] * .12); e.append(x[3:6] * .25); e.append(x[6:] * .22); lim = dict(mc1=[(-20, 30), (-18, 32), (-30, 30)], pp1=[(-8, 45)], dp1=[(-18, 55)])
        for j, ax in names:
            lo, hi = lim[j][ax] if j in lim else (-10, 80); v = p[j][ax]; e.append([(max(0, lo - v) + max(0, v - hi)) * .5])
        return np.concatenate([np.ravel(v) for v in e])
    x = least_squares(err, np.zeros(6 + len(names)), max_nfev=200).x; m, p, w = build(x); q = bone(w, "dp1", np.linspace(0, 1, 9)); n = w["dp1"]; d_ = q[-1] * [1, 1, 0] / np.hypot(*q[-1][:2]) * .68 + [0, 0, .73]; print("nail towards us", round(-float(d_ @ n[:3, 2]), 2)); print(f"{side}: cost {0.5 * (err(x) ** 2).sum():.1f} moved {np.round(x[:3] * 10, 1)} mm turned {np.round(np.degrees(x[3:6] * .2), 0)}; wrist {np.round(m[:3, 3], 3)}; thumb {np.round(q[0], 3)} -> {np.round(q[-1], 3)} nail {np.round(n[:3, 2], 2)}, on the rim {1e3 * (wood(q) - TR['dp']).min():.1f} mm; bends {[round(v) for v in p['mc1'] + p['pp1'][:1] + p['dp1'][:1]]}")
    S = []; Q = np.random.default_rng(0)
    for k in np.linspace(0, .86, 14):
        c = bone(w, "dp1", [k])[0]; u = Q.normal(size=(60, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); S += [picture(c + v * TR["dp"]) for v in u]
    seen = np.array([s for s in S if s]); box = np.r_[seen.min(0), seen.max(0)] if len(seen) else np.zeros(4); print(f"   in the picture x {box[0]:.0f} to {box[2]:.0f}, y {box[1]:.0f} to {box[3]:.0f}; other fingers' highest point {max(float((bone(w, f'{b}{i}', [0, 1.])[:, 2]).max()) + RAD[b] for i in F for b in ('pp', 'mp', 'dp')) * 1e3:.1f} mm")
    return dict(hand=m.tolist(), pose={k: [float(a) for a in v] for k, v in p.items()})


if __name__ == "__main__":
    json.dump({k: solve(k) for k in SIDES}, open(os.path.join(HERE, "peer.json"), "w"))
