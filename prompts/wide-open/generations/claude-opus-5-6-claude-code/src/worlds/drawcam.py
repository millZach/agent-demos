"""Camera of the whole passage for draw.py and smooth_eyes.py, in the flower's axes: up to bloom.JOIN as `time` has it (tm_path.py), then as `worlds` has it (scene.py: the calm way, then the glide to the petal). Plain Python."""
import math, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/time"]
import numpy as np, bloom as B, flower as F, way, tm_path, eyes
from clock import lerp, smooth, smoother
src = open(H + "/worlds/scene.py", encoding="utf8").read(); BEGIN, THERE = eval(re.search(r"^BEGIN, THERE = (.+?)\s+#", src, re.M).group(1)); FLOW = 7.0; CROSS = way.ENTER[1] / 60
PL = F.petal_list(); C = lambda p, t: (lambda q: np.array([q[0], q[1], q[2]]))(np.asarray(F.centre(p, t)) if False else _c(p, t))


def _c(p, t):
    q = F.sheet(np.array([0.]), np.array([.72]), max(F.shape_age(p["ring"], t, p["i"]), 0) * F.LATE[p["var"]], 4 * p["ring"] + p["var"], p["lay"])[0]; M = np.asarray(F.petal_matrix(p, t)); q = M[:3, :3] @ q + M[:3, 3]; return np.array([q[0], -q[2], q[1]])


GATE = min([p for p in PL if p["ring"] == 6], key=lambda p: abs((math.degrees(2 * math.pi * p["i"] / F.N + F.turn(CROSS) + p["jit"][0]) - 84 + 180) % 360 - 180)); C1 = _c(GATE, CROSS); T_ = (math.degrees(math.atan2(.12 * C1[0], 1)), math.degrees(math.atan2(.14 * C1[2], 1)))


def rq(A, B_, k):
    """Between two rotations."""
    D = A.T @ B_; an = math.acos(max(-1, min(1, (np.trace(D) - 1) / 2)))
    if an < 1e-6: return A
    x = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / (2 * math.sin(an)); a = an * k; K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return A @ (np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K)


def cam(t):
    if t * 60 < B.JOIN:
        e = tm_path.path(t); R, o = B.frame(t); m = np.asarray(e["m"]); c = np.stack([m[:3, 0], -m[:3, 2], m[:3, 1]], 1); g = np.eye(4); g[:3, :3] = R.T @ c; g[:3, 3] = R.T @ (m[:3, 3] - o) / B.K; return g, e["hfov"]
    g = np.array(B.here(t)); tau = CROSS - t; D = way.SPEED[1] / FLOW * tau + .83 * tau ** 2; k = smoother(CROSS - BEGIN, CROSS - THERE, t)
    if k > 0:
        G = B.turned(*T_, 0); p = _c(GATE, t) - G[:, 1] * D; g[:3, 3] = g[:3, 3] * (1 - k) + p * k; g[:3, :3] = rq(g[:3, :3], G, k)
    L = eyes.life(t); q = lerp(1.5, 1.0, smooth(43.0, 43.9, t)); R = g[:3, :3]; g[:3, 3] += R @ L["pos"]; g[:3, :3] = R @ B.turned(q * L["yaw"], q * L["pitch"], L["roll"]); return g, 74 + 6 * smooth(43.2, 44.9, t)
