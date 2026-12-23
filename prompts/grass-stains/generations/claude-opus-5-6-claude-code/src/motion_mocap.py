"""Real running from the 100STYLE motion capture set (Mason, Starke, Komura 2022, CC BY 4.0), turned into body-relative curves for this robot.
load(style) -> dict at 120 Hz: phase (pi per step, 0 = right foot lands), trunk rotations relative to the running direction, arm directions in the chest frame, head, and the ankle path."""
import numpy as np, os, sys
from motion_lib import *
ROOT = "/work/grass/mocap/100STYLE"
Q = np.array([[-1., 0, 0], [0, 0, 1.], [0, 1., 0]])          # capture axes (x left, y up, z forwards) -> ours
def bvh(path):
    names, par, off, ch = [], [], [], []; stack = []; cur = -1
    with open(path) as f:
        for ln in f:
            w = ln.split()
            if not w: continue
            if w[0] in ("ROOT", "JOINT"): names.append(w[1]); par.append(stack[-1] if stack else -1); cur = len(names) - 1; off.append(None); ch.append([])
            elif w[0] == "End": names.append(names[cur] + "_end"); par.append(cur); cur = len(names) - 1; off.append(None); ch.append([])
            elif w[0] == "{": stack.append(cur)
            elif w[0] == "}": stack.pop(); cur = stack[-1] if stack else -1
            elif w[0] == "OFFSET": off[cur] = [float(v) for v in w[1:4]]
            elif w[0] == "CHANNELS": ch[cur] = w[2:]
            elif w[0] == "Frames:": n = int(w[1])
            elif w[0] == "Frame": dt = float(w[2]); break
        X = np.fromstring(f.read(), sep=" ").reshape(n, -1) if hasattr(np, "fromstring") else np.array(f.read().split(), float).reshape(n, -1)
    R = np.zeros((n, len(names), 3, 3)); P = np.zeros((n, len(names), 3)); c = 0
    for i, nm in enumerate(names):
        L = np.broadcast_to(np.eye(3), (n, 3, 3)); o = np.broadcast_to(np.array(off[i]), (n, 3)).copy()
        for k in ch[i]:
            v = X[:, c]; c += 1
            if k.endswith("position"): o[:, "XYZ".index(k[0])] = v
            else: L = L @ dict(X=rx, Y=ry, Z=rz)[k[0]](np.radians(v))
        if par[i] < 0: R[:, i] = L; P[:, i] = o
        else: R[:, i] = R[:, par[i]] @ L; P[:, i] = P[:, par[i]] + ap(R[:, par[i]], o)
    return names, P / 100, R, dt
def load(style, take="FR"):
    from scipy.interpolate import interp1d
    names, P, R, dt = bvh(f"{ROOT}/{style}/{style}_{take}.bvh"); I = {k: i for i, k in enumerate(names)}; P = P @ Q.T; R = Q @ R @ Q.T; t0 = np.arange(len(P)) * dt; t = np.arange(0, t0[-1], 1 / HZ); P = interp1d(t0, P, axis=0)(t)
    n = len(t); j = np.clip(np.searchsorted(t0, t, "right") - 1, 0, len(t0) - 2); w = (t - t0[j]) / dt; g = lambda k: slerp(R[j, I[k]], R[j + 1, I[k]], w); p = lambda k: P[:, I[k]]
    hip = p("Hips"); v = np.gradient(smooth(hip, .12), axis=0) * HZ; sp = np.linalg.norm(v[:, :2], axis=1); hd = np.unwrap(np.arctan2(-v[:, 0], v[:, 1])); turn = np.gradient(smooth(hd, .15)) * HZ; H = rz(-hd)
    out = dict(style=style, t=t, speed=sp, turn=turn, pelvis=H @ g("Hips"), chest=H @ g("Chest4"), head=H @ g("Head"))
    C = g("Chest4"); leg = np.linalg.norm(P[0, I["RightHip"]] - P[0, I["RightKnee"]]) + np.linalg.norm(P[0, I["RightKnee"]] - P[0, I["RightAnkle"]])
    for s, N in (("R", "Right"), ("L", "Left")):
        u = nrm(p(N + "Elbow") - p(N + "Shoulder")); f = nrm(p(N + "Wrist") - p(N + "Elbow")); h = nrm(p(N + "Wrist_end") - p(N + "Wrist")); fl = np.arccos(np.clip(dot(u, f), -1, 1)); b = f - dot(f, u)[:, None] * u
        out["u_" + s] = ap(tr(C), u); out["w_" + s] = ap(tr(C), b); out["fl_" + s] = fl                                             # w keeps its length: near a straight arm its direction means little
        out["ank_" + s] = ap(H, p(N + "Ankle") - p(N + "Hip")) / leg; ft = ap(H, nrm(p(N + "Toe") - p(N + "Ankle"))); out["pit_" + s] = np.arcsin(np.clip(ft[:, 2], -1, 1)); out["knee_" + s] = ap(H, nrm(p(N + "Knee") - p(N + "Hip")))
    # landings: the ankle passes in front and the toe reaches the floor
    land = {}
    for s, N in (("R", "Right"), ("L", "Left")):
        z = np.minimum(p(N + "Toe")[:, 2], p(N + "Ankle")[:, 2] - .05); fl = np.percentile(z, 4); vz = np.linalg.norm(np.gradient(smooth(p(N + "Toe"), .01), axis=0) * HZ, axis=1); con = (z < fl + .045) & (vz < .45 * np.maximum(sp, 1.0)); con = smooth(con.astype(float), .015) > .5; e = np.where(con[1:] & ~con[:-1])[0] + 1; keep = []
        for x in e:
            if not keep or x - keep[-1] > .32 * HZ: keep.append(x)
        land[s] = keep
    ev = sorted([(x, "R") for x in land["R"]] + [(x, "L") for x in land["L"]]); runs, cur = [], []
    for x, s in ev:                                        # strictly alternating stretches with a sensible rhythm
        if cur and (s == cur[-1][1] or not (.15 * HZ < x - cur[-1][0] < .62 * HZ)):
            if len(cur) > 5: runs.append(cur)
            cur = [] if s != cur[-1][1] else cur[:-1]
        cur.append((x, s))
    if len(cur) > 5: runs.append(cur)
    out["runs"] = runs; return out
if __name__ == "__main__":
    for st in sys.argv[1:]:
        d = load(st); print(st, "s", round(d["t"][-1], 1)); 
        for r in d["runs"]:
            a, b = r[0][0], r[-1][0]; k = np.diff([x for x, _ in r]) / HZ; print("   %.1f-%.1f s  steps %d  step %.3f+-%.3f s  speed %.2f  turn max %.2f mean %.2f rad/s" % (a / HZ, b / HZ, len(r), k.mean(), k.std(), d["speed"][a:b].mean(), abs(d["turn"][a:b]).max(), abs(d["turn"][a:b]).mean()))
