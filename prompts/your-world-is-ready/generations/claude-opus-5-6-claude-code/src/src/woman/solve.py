"""Lays her hands on what they touch: keys, touchpad, lid, mug, and the fingers of both hands between each other. Changes wrist and finger angles as little as possible.
 -> solved.json (read by pose.py).   ./W -p -m 1 -t 4 src/woman/solve.py type click push up"""
import json, os, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from woman import pose
from woman.pose import HR, MIR, frame, mat, S_, N_, HINGE, LIDLEN, LIDTH
G = .875 * pose.SIZE; FN = ["mc1", "pp1", "dp1"] + [f"{a}{i}" for i in "2345" for a in ("pp", "mp", "dp")]
RAD = {"mc1": 11.0, "pp1": 9.6, "dp1": 8.0, "pp2": 8.6, "mp2": 7.6, "dp2": 6.5, "pp3": 8.7, "mp3": 7.7, "dp3": 6.6, "pp4": 8.2, "mp4": 7.3, "dp4": 6.2, "pp5": 7.3, "mp5": 6.4, "dp5": 5.6}
names = [(f, i) for f in ("mc1", "pp1", "dp1", "pp2", "mp2", "dp2", "pp3", "mp3", "dp3", "pp4", "mp4", "dp4", "pp5", "mp5", "dp5") for i in ((0, 1) if f in ("mc1", "pp2", "pp3", "pp4", "pp5") else (0,))]
LO = {"pp": -18, "mp": 2, "dp": 0, "mc1": -30}; HI = {"pp": 85, "mp": 105, "dp": 65, "mc1": 40}


def put(n, s, x):
    """numbers of a key + corrections (3 wrist mm, 3 turn degrees, finger angles) -> right-handed frame and finger pose"""
    h = mat(frame(np.array(n["y" + s], float), np.array(n["z" + s], float)), n["w" + s]); h = MIR @ mat(frame(np.array(n["y" + s], float), np.array(n["z" + s], float)), n["w" + s]) @ MIR if s == "L" else h
    h = h.copy(); h[:3, 3] += x[:3] * 1e-3 * ([-1, 1, 1] if s == "L" else [1, 1, 1]); h[:3, :3] = h[:3, :3] @ Ro.from_rotvec(x[3:6], degrees=True).as_matrix(); f = {k: list(v) for k, v in n["f" + s].items()}
    for (b, i), v in zip(names, x[6:]): f[b][i] += v
    return h, f


def rods(h, f, s):
    """points along every finger bone with their thickness, and the pads"""
    b = HR.fingers({k: tuple(v) for k, v in f.items()}, h); P, R, I, pads = [], [], [], []
    for q in FN:
        L = HR.length[q]; m = b[q]; e = L - (.0066 if q[0] == "d" else 0)
        for t in np.linspace(0, 1, 5): P.append(m[:3, 3] + m[:3, 1] * e * t - m[:3, 2] * .0010); R.append(RAD[q] * pose.SIZE * .93 * 1e-3); I.append(int(q[2]))
        if q[0] == "d": pads.append(m[:3, 3] + m[:3, 1] * (L - .0095) - m[:3, 2] * .0062)
    P, pads = np.array(P), np.array(pads); M = [-1, 1, 1] if s == "L" else [1, 1, 1]; return P * M, np.array(R), np.array(I), pads * M, b


from woman.touch import lid, deck, mug, table


def run(key, jobs, solids, prev=None, extra=None, wfree=(6, 6), it=60, n=None, x0=None, wsame=0.):
    """jobs: {"R": {finger: target of the pad}}"""
    n = n or {k: v for k, v in pose.KEYS[key].items()}; ss = list(jobs); N = 6 + len(names)
    def cost(X, full=False):
        o = []; got = {}
        for a, s in enumerate(ss):
            x = X[a * N:(a + 1) * N]; h, f = put(n, s, x); P, R, I, pads, b = rods(h, f, s); got[s] = (P, R, I, b, pads)
            for i, g in jobs[s].items():
                g = np.asarray(g, float); w = np.where(np.isnan(g), 0, 1); o.append((pads[i - 1] - np.nan_to_num(g)) * w * 160); m = I == i; m[:np.flatnonzero(m)[0] + 5 * (1 if i == 1 else 1)] = False; q = solids[0](P[m]) - R[m]; o.append([(np.sort(q)[:1].mean() + .0004) * 1400])
            for d in solids:
                q = d(P) - R; o.append(np.minimum(q + .0006, 0) * 1400)
            o += [x[:3] / wfree[0], x[3:6] / wfree[1], x[6:] / 14.]
            for (q, i), v in zip(names, x[6:]):
                if i == 0: a_ = f[q][0]; k = q if q == "mc1" else q[:2]; o.append([max(0, LO[k] - a_) * .5 + max(0, a_ - HI[k]) * .5])
            for i in "2345": o.append([(f["dp" + i][0] - .58 * f["mp" + i][0]) / 9.])
            for i in range(2, 5):                                                       # neighbours in one hand
                A, B = P[I == i], P[I == i + 1]; d = np.linalg.norm(A[:, None] - B[None], axis=2) - (R[I == i][:, None] + R[I == i + 1][None]) * .93; o.append(np.minimum(d[4:, 4:].min(1), 0) * 500)
        if extra: o += extra(got)
        if wsame and x0 is not None: o.append((X - x0) * wsame)
        return np.concatenate([np.ravel(q) for q in o])
    r = least_squares(cost, np.zeros(N * len(ss)) if x0 is None else x0, max_nfev=it, method="trf", x_scale="jac"); out = {}
    for a, s in enumerate(ss):
        x = r.x[a * N:(a + 1) * N]; h, f = put(n, s, x); P, R, I, pads, b = rods(h, f, s); W = MIR @ h @ MIR if s == "L" else h; out["w" + s], out["y" + s], out["z" + s] = W[:3, 3].tolist(), W[:3, 1].tolist(), W[:3, 2].tolist(); out["f" + s] = {k: [float(q) for q in v] for k, v in f.items()}
        print(key, s, "moved mm", x[:3].round(1), "turned", x[3:6].round(1), "| misses mm", {i: (1e3 * np.linalg.norm(np.nan_to_num(pads[i - 1] - np.asarray(g, float)))).round(2) for i, g in jobs[s].items()}, "| deepest mm", [round(float((d(P) - R).min() * 1e3), 2) for d in solids])
    return out, r


KZ = .7606 - .0008; KEY = {**{c: (-.09975 + .019 * i, -.0915) for i, c in enumerate("QWERTYUIOP")}, **{c: (-.095 + .019 * i, -.1105) for i, c in enumerate("ASDFGHJKL;")}}          # places of the keys as in kitchen/laptop.py
def cap(c): return (*KEY[c], KZ)


def lock(got):
    """fingers of both hands between each other: no finger in another, order from front to back I i M m R r L l"""
    PR, RR, IR, bR, pR = got["R"]; PL, RL, IL, bL, pL = got["L"]; d = np.linalg.norm(PR[:, None] - PL[None], axis=2) - (RR[:, None] + RL[None]); o = [np.minimum(d.min(1), 0) * 900, np.minimum(d.min(0), 0) * 900]
    ML = np.array([-1, 1, 1])
    for i in range(2, 6):
        a, b = bR[f"mp{i}"][:3, 3], bL[f"mp{i}"][:3, 3] * ML; o.append([(a[1] - b[1] - .0085) * 160])                          # each finger of the right hand lies half a finger before the same one of the left
        if i < 5: c = bR[f"mp{i + 1}"][:3, 3]; o.append([(b[1] - c[1] - .0085) * 160])
        o += [[(a[0] - (-.060 - .006)) * 220], [(b[0] - (-.060 + .006)) * 220], [(a[2] - b[2]) * 120]]                                                 # they cross at the middle joints
        kn = bL[f"pp{i}"][:3, 3] * ML; o.append((pR[i - 1] - kn)[[0, 2]] * [40, 90] - [0, -.014 * 90]); kn = bR[f"pp{i}"][:3, 3]; o.append((pL[i - 1] - kn)[[0, 2]] * [40, 90] - [0, -.014 * 90])
    return o


def main(todo):
    p = os.path.dirname(os.path.abspath(__file__)) + "/solved.json"; old = json.load(open(p)) if os.path.exists(p) else {}; nan = np.nan
    if "type" in todo: old["type"] = run("type", {"R": {2: cap("K"), 3: cap("O"), 4: cap(";")}, "L": {2: cap("F"), 3: cap("E"), 4: cap("S"), 5: cap("A")}}, [deck])[0]
    if "click" in todo: old["click"] = run("click", {"R": {2: (.018, -.212, .7594), 3: (.040, -.204, .7594)}, "L": {2: cap("F"), 3: cap("E"), 4: cap("S"), 5: cap("A")}}, [deck])[0]
    if "push" in todo:
        B = lambda x, down: pose.lid(x, down, LIDTH - .0005); old["push"] = run("push", {"R": {2: B(.050, .013), 3: B(.072, .015)}, "L": {}}, [lid, mug, table], wfree=(12, 9))[0]
    if "up" in todo: old["up"] = run("up", {"R": {}, "L": {}}, [], extra=lock, wfree=(14, 12), it=120)[0]
    import fcntl                                                  # several of these may run side by side: each one writes only its own key
    with open(p + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); now = json.load(open(p)) if os.path.exists(p) else {}; now.update({k: old[k] for k in todo}); json.dump(now, open(p + ".new", "w"), indent=0); os.replace(p + ".new", p)



def follow(K=13):
    """her right hand shuts the lid: palm on the upper edge, fingers first hooked behind it, then flat on its back. One hand for every part k that the lid is shut -> track.json"""
    from woman import touch
    x0 = None; out = []; nan = np.nan; L = lambda a, b, k: a + (b - a) * k; base = pose.solved("push")
    for k in np.linspace(0, 1, K):
        S, N_k = touch.lidframe(k); e = touch.lidpoint(0, 0, LIDTH / 2, k); y = np.array([L(-.30, -.16, k), 1., L(.04, -.02, k) - .24 * np.sin(np.pi * k)]); y /= np.linalg.norm(y); z = np.array([.04, 0, 1.]); z -= y * (z @ y); z /= np.linalg.norm(z)
        kn = np.array([.074, e[1] + L(.004, .022, k), e[2] + L(.017, .0165, k)]); w = kn - y * .083 + np.array([-.002, 0, 0]); q = np.sin(np.pi * k); m, p, d = L(50, 9, k) + 4 * q, L(38, 13, k), L(21, 7, k)
        n = dict(base); n["wR"], n["yR"], n["zR"] = w, y, z; n["fR"] = pose.fingers(i=(m - 3, 4, p, d), m=(m, 0, p + 3, d + 1), r=(m + 1, -4, p + 4, d + 1), p=(m - 1, -9, p + 3, d), t=(L(2, -6, k), L(4, 10, k), 0, L(6, 4, k), L(10, 6, k)))
        dn = L(.034, .062, k); P_ = lambda x, a: touch.lidpoint(x, a, LIDTH - .0005, k); jobs = {"R": {1: touch.lidpoint(L(.030, .026, k), L(-.0002, .014, k), LIDTH - .0005 if k > .15 else .003, k), 2: P_(.048, dn), 3: P_(.069, dn + .006), 4: P_(.089, dn + .002), 5: P_(.106, dn - .010)}}
        def palm(got):
            P, R, I, b, pads = got["R"]; A = np.array([b[f"pp{i}"][:3, 3] - b[f"pp{i}"][:3, 2] * .0035 for i in "2345"]); q_ = touch.lid(A, k) - .0100; mc = np.array([b[f"mc{i}"][:3, 3] + b[f"mc{i}"][:3, 1] * HR.length[f"mc{i}"] * t - b["hand"][:3, 2] * .004 for i in "2345" for t in (.25, .5, .75)]); return [[np.sort(q_)[:2].mean() * 700], np.minimum(q_, 0) * 900, np.minimum(touch.lid(mc, k) - .0105, 0) * 900]
        lid_k = lambda P: touch.lid(P, k)
        o, r = run(f"lid {k:.2f}", jobs, [lid_k, table], extra=palm, wfree=(9, 10), it=70, n=n, x0=x0, wsame=0. if x0 is None else .06); x0 = r.x; o["k"] = float(k); out.append(o)
    json.dump(out, open(os.path.dirname(os.path.abspath(__file__)) + "/track.json", "w"), indent=0)


if __name__ == "__main__": follow() if sys.argv[1:] == ["follow"] else main(sys.argv[1:] or ["type", "click", "push", "up"])
