"""How our hands hold the edge of the cup while we look down into it, seen from inside: fingers come from behind the wall, bend over the rim and show their last joint and pad.
Right hand: three fingers over the rim, wrist high enough that the red thread shows. Left hand (solved as a right one, mirrored later): thumb and two fingers, the other two stay behind the wall.
Bones as capsules against a hollow wall. Writes eye/peer.json (cup frame). Runs on the laptop, numpy and scipy:  python eye/peer.py"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(HERE), "hands")]
import numpy as np
from scipy.optimize import least_squares
import skel

H = skel.Hand(); F = (2, 3, 4, 5); RAD = dict(pp=.0098, mp=.0088, dp=.0078); TOP = .0036
J = [(f"{b}{i}", 0) for i in F for b in ("pp", "mp", "dp")] + [(f"pp{i}", 1) for i in F] + [("mc1", 0), ("mc1", 1), ("mc1", 2), ("pp1", 0), ("dp1", 0), ("mc4", 0), ("mc5", 0)]
BASE = dict(pp2=(22, 4, 0), mp2=(24, 0, 0), dp2=(8, 0, 0), pp3=(24, 0, 0), mp3=(26, 0, 0), dp3=(9, 0, 0), pp4=(26, -3, 0), mp4=(28, 0, 0), dp4=(10, 0, 0), pp5=(26, -9, 0), mp5=(28, 0, 0), dp5=(10, 0, 0), mc1=(0, 6, 0), pp1=(12, 0, 0), dp1=(12, 0, 0), mc2=(0, 0, 0), mc3=(0, 0, 0), mc4=(2, 0, 0), mc5=(5, 0, 0)); X0 = np.array([BASE[j][a] for j, a in J], float)
# tip of each finger: azimuth on the rim (degrees), radius it reaches in to, height; dive = how steeply the last bone points down
SIDES = dict(R=dict(phi=13, lean=31, wrist=(.176, .088), tips={2: (-13, .0370, .0122, .28), 3: (7, .0330, .0118, .20), 4: (27, .0375, .0126, .34), 5: (47, .0660, -.004, .8)}, thumb=None),
             L=dict(phi=-22, lean=10, wrist=(.140, .040), hold=330, tips={1: (-14, .0385, .0130, .12), 2: (24, .0420, .0124, .30)}, thumb=1),
             L3=dict(phi=4, lean=26, wrist=(.178, .084), hold=330, tips={2: (-9, .0400, .0124, .22), 3: (13, .0345, .0120, .34), 4: (33, .0490, .0100, .5), 5: (52, .0670, -.004, .8)}, thumb=None),
             La=dict(phi=8, lean=30, wrist=(.160, .080), hold=330, tips={1: (-40, .0470, .0132, .0), 2: (0, .0375, .0124, .26), 3: (21, .0400, .0122, .34)}, thumb=1))


def wood(p):
    r, z = np.hypot(p[..., 0], p[..., 1]), p[..., 2]; return np.hypot(r - .0553, np.maximum(z + .0004, 0)) - .0040


def clear(p, rad):
    """The camera under the brew must see the face: nothing further in than about a seventh of the window's width."""
    return np.hypot(p[..., 0], p[..., 1]) - rad - .0260 - .70 * np.maximum(p[..., 2] - .004, 0)


def bone(w, b, k):
    return w[b][:3, 3] + w[b][:3, 1] * H.length[b] * np.asarray(k, float)[:, None]


def solve(side, C, tries=3):
    f, e_ = math.radians(C["phi"]), math.radians(C["lean"]); o = np.array([math.cos(f), math.sin(f), 0]); up = np.array([0, 0, 1.]); W = o * C["wrist"][0] + up * C["wrist"][1]; H0 = skel.mat(skel.frame(-o * math.cos(e_) - up * math.sin(e_), -o * math.sin(e_) + up * math.cos(e_)), W)

    def build(x):
        v = x[3:6]; a = np.linalg.norm(v); R = np.eye(3) if a < 1e-9 else skel.rot(v / a, math.degrees(a)); hand = skel.mat(R @ H0[:3, :3], H0[:3, 3] + x[:3] * .01); p = {k: list(q) for k, q in BASE.items()}
        for (j, a), q in zip(J, x[6:]):
            p[j][a] = float(q * 10)
        return hand, p, H.fingers(p, hand)

    def err(x, hard=1.):
        hand, p, w = build(x); e = []
        for i in (1,) + F:
            bs = ("pp", "dp") if i == 1 else ("pp", "mp", "dp")
            for b in bs:
                q = bone(w, f"{b}{i}", [.05, .3, .55, .8] if b != "dp" else [.1, .4, .7, .95]); e.append(np.minimum(wood(q) - RAD[b], 0) * 1800 * hard); e.append(np.minimum(clear(q, RAD[b]), 0) * 700 * hard)
            if i in C["tips"]:
                az, r, z, dive = C["tips"][i]; a = math.radians(az); tip = bone(w, f"dp{i}", [.80])[0]; e.append((tip - [math.cos(a) * r, math.sin(a) * r, z]) * np.array([420, 420, 520])); n = w[f"dp{i}"]; e.append([(n[2, 1] + dive) * 6])
                if r < .055:                                               # over the rim: lies on the glaze, pad down
                    q = np.concatenate([bone(w, f"dp{i}", [0., .25, .5]), bone(w, bs[-2] + str(i), [.4, .6, .8])]); e.append([(np.min(wood(q)) - RAD["dp"] + .0005) * 900 * min(1, 4 * hard)]); e.append([min(0, n[2, 2] - .80) * 9])
            if i > 1:
                e.append([(p[f"dp{i}"][0] - .45 * p[f"mp{i}"][0]) * .035]); q = bone(w, f"mc{i}", [.2, .6, 1.]); e.append(np.minimum(wood(q) - .014, 0) * 1500 * hard)
        for b, g in (("dp", (.0170, .0165, .0150)), ("mp", (.0190, .0185, .0170))):
            t = [bone(w, f"{b}{i}", [.4])[0] for i in F]
            for a, c, d in zip(t, t[1:], g):
                e.append([max(0, d - np.linalg.norm(a - c)) * 1500])
        if C["thumb"]:
            e.append([max(0, .0185 - np.linalg.norm(bone(w, "dp1", [.4])[0] - bone(w, b, [.4])[0])) * 1500 for b in ("dp2", "mp2", "pp2")])
        e.append((hand[:3, 3] - W) * C.get("hold", 130)); e.append(x[3:6] * 2.5); e.append((x[6:] - X0 / 10) * .30)
        for (j, a), v in zip(J, x[6:] * 10):
            lo, hi = {"mc4": (0, 5), "mc5": (0, 11), "mc1": ((-14, 18), (-14, 24), (-14, 14))[a], "pp1": (-6, 45), "dp1": (-12, 55)}.get(j, ((-12, 58) if j[:2] == "pp" else (3, 95) if j[:2] == "mp" else (-6, 55)) if a == 0 else (BASE[j][1] - 9, BASE[j][1] + 9)); e.append([(max(0, lo - v) + max(0, v - hi)) * .6])
        return np.concatenate([np.ravel(v) for v in e])
    best = None; Q = np.random.default_rng(3)
    for k in range(tries):
        x = np.concatenate([Q.normal(0, .12, 6) * (k > 0), X0 / 10 + Q.normal(0, .7, len(X0)) * (k > 0)])
        for hard in (0., .05, .4, 1.):
            r = least_squares(err, x, max_nfev=40, kwargs=dict(hard=hard)); x = r.x
        if best is None or r.cost < best.cost:
            best = r
    hand, p, w = build(best.x); deep = min(float((wood(bone(w, f"{b}{i}", [.1, .35, .6, .85])) - RAD[b]).min()) for i in F for b in ("pp", "mp", "dp"))
    print(f"{side}: cost {best.cost:.1f}, deepest {deep * 1e3:.1f} mm; wrist {np.round(hand[:3, 3], 3)} fingers {np.round(hand[:3, 1], 2)} back {np.round(hand[:3, 2], 2)}")
    for i in (1,) + F:
        q = bone(w, f"dp{i}", [0., 1.]); print("  ", i, "last joint", np.round(q[0], 3), "tip", np.round(q[1], 3), "back up", round(float(w[f'dp{i}'][2, 2]), 2), "bends", [round(p[f"{b}{i}"][0]) for b in (("mc", "pp", "dp") if i == 1 else ("pp", "mp", "dp"))])
    return dict(hand=hand.tolist(), pose={k: [float(a) for a in v] for k, v in p.items()})


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    # python eye/peer.py R L ...: solve these; the others stay as they are in peer.json
    path = os.path.join(HERE, "peer.json"); out = json.load(open(path)) if os.path.exists(path) else {}; out = out if "R" in out else {}
    for k in sys.argv[1:] or ("R", "L"):
        r = solve(k, SIDES[k]); json.dump(r, open(os.path.join(HERE, "..", "look", "eye", f"_peer_{k}.json"), "w")); out[k] = r
        if k in "RL":
            json.dump(out, open(path, "w"))
