"""Skin that moves. Takes the sculpt and the solver's joint turns and gives back every point: folds slacken or bunch, tendons stand up, bone heads show,
then each joint bends its skin along an arc round its own centre (no pinching), the wrist swings, the forearm twists. Plain numpy, centimetres."""
import math
import numpy as np
import importlib.util as _u, pathlib as _p, sys as _s
def _solver():
    if "hand_solver" not in _s.modules: q = _u.spec_from_file_location("hand_solver", _p.Path(__file__).resolve().parent / "solver.py"); m = _u.module_from_spec(q); _s.modules["hand_solver"] = m; q.loader.exec_module(m)
    return _s.modules["hand_solver"]
S = _solver()
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def axis_angle(R):
    c = min(max((np.trace(R) - 1) / 2, -1), 1); a = math.acos(c); v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); n = np.linalg.norm(v)
    if n < 1e-9:
        if a < 1: return np.array([0, 0, 1.0]), 0.0
        w, U = np.linalg.eigh((R + R.T) / 2); return U[:, 2], a
    return v / n, a
def turn(P, c, ax, ang):
    """Each point turned about the axis through c by its own angle."""
    ax = ax.astype(P.dtype); r = P - c.astype(P.dtype); s, k = np.sin(ang)[:, None], (1 - np.cos(ang))[:, None]; x = np.empty_like(r); x[:, 0] = ax[1] * r[:, 2] - ax[2] * r[:, 1]; x[:, 1] = ax[2] * r[:, 0] - ax[0] * r[:, 2]; x[:, 2] = ax[0] * r[:, 1] - ax[1] * r[:, 0]; d = (r @ ax)[:, None]
    return P + x * s + (ax * d - r) * k
class Flesh:
    """arrays: v, n (hand frame, cm), twist, wrist, who, joint_w, moves {name: (index, value)}"""
    def __init__(s, side, v, n, twist, wrist, who, joint_w, moves, digits=("f1", "f2", "t1", "t2")):
        F = np.array([1 if side == "R" else -1, 1, 1], "f4"); s.side = side; s.V = (S.from_hand(v) * F).astype("f4"); s.N = ((n @ S.R_H) * F).astype("f4"); s.tw, s.wr, s.moves, s.digits = twist.astype("f4"), wrist.astype("f4"), moves, digits; s.dig = []
        for i, d in enumerate(digits): k = np.where((who == i) & (joint_w[:, 0] > 1e-4))[0]; s.dig.append((d, k, joint_w[k].astype("f4")))
        s.iw = np.where((wrist > 1e-4) & (wrist < .9999))[0]; s.ih = np.where(wrist >= .9999)[0]; s.wrw = wrist[s.iw].astype("f4")
    def amounts(s, I):
        """How strongly each moving field shows for these joint angles."""
        a = {}; g = I["angles"]
        for d in s.digits:
            q = g.get(d) or (0, 0, 0, 0)
            for j in range(3): t = q[j]; a[f"slack_{d}_{j}"] = float(.30 * smooth(0, -22, t) - .88 * smooth(4, 52, t)); a[f"knob_{d}_{j}"] = float(smooth(4, 55, t)); a[f"fold_{d}_{j}"] = float(1.1 * smooth(0, 62, t) - .35 * smooth(0, -20, t))
            a[f"ten_{d}"] = float(-.55 + 1.55 * smooth(16, -16, q[0] + .25 * q[1]))
        for d in ("t1", "t2"): q = g.get(d) or (0, 0, 0, 0); a[f"gather_{d}"] = float(np.clip(-(q[3] + 2) / 13, -.25, 1.25) + .3 * smooth(5, 30, q[0]))
        ax, an = axis_angle(I["Rs"]); w = math.degrees(an) * float(np.dot(np.cross(I["z0"], S.Y_H * (np.array([1 if s.side == "R" else -1, 1, 1]))), ax)); bend = w; s.bend = bend                          # + bent back, - bent to the palm
        for j in range(3): a[f"wrist_back_{j}"] = float(1.6 * smooth(5, 45, bend) - .8 * smooth(0, -30, bend))
        for d in ("f1", "f2"): a[f"ten_{d}"] += .5 * float(smooth(5, 40, bend))
        return a
    def points(s, I):
        """All points for one pose, in the creature's space."""
        P = s.V.copy(); am = s.amounts(I)
        for k, (i, val) in s.moves.items():
            q = am.get(k, 0.0)
            if abs(q) > 1e-3: P[i] += s.N[i] * (val * np.float32(q))[:, None]
        for d, k, w in s.dig:
            q = P[k]
            for j in (2, 1, 0):
                c, R = I["digits"][d][j]; ax, an = axis_angle(R)
                if abs(an) > 1e-5: m = w[:, j] > 1e-4; q[m] = turn(q[m], c, ax, w[m, j] * np.float32(an))
            P[k] = q
        return s.arm(P, I, s.wr, s.tw)
    def arm(s, P, I, wr, tw):
        ax, an = axis_angle(I["Rs"]); m = wr > 1e-4
        if abs(an) > 1e-5: P[m] = turn(P[m], I["W0"], ax, wr[m] * np.float32(an))
        P = turn(P, I["W0"], I["z0"], tw * np.float32(math.radians(I["t"]))); q = ((P - I["E0"].astype("f4")) @ I["Rf"].T.astype("f4") + I["E"].astype("f4")).astype("f4"); slip = I.get("slip")
        if slip is not None and np.abs(slip).max() > 1e-4: q += np.clip(tw, 0, 1)[:, None] * slip.astype("f4")          # when wrist and elbow are shown at different moments
        return q
    def stiff(s, V, I, digit=None, z=None):
        """Something hard that rides along: a nail on the last bone of a digit, or beads and cord at height z on the forearm."""
        P = V.copy(); n = len(P); one = np.ones(n, "f4")
        if digit:
            for j in (2, 1, 0): c, R = I["digits"][digit][j]; ax, an = axis_angle(R); P = turn(P, c, ax, one * np.float32(an)) if abs(an) > 1e-5 else P
            return s.arm(P, I, one, one)
        return s.arm(P, I, one * 0, one * np.float32(np.interp(z, [-59, -50, -28, -7, 0], [.02, .08, .48, .90, 1.0])))
class Coat:
    """Hairs rooted in triangles of the skin."""
    def __init__(s, tri, u, v, h): s.tri, s.u, s.v, s.h = tri, u.astype("f4"), v.astype("f4"), h.astype("f4")
    def points(s, P, mirror=False):
        a, b, c = P[s.tri[:, 0]], P[s.tri[:, 1]], P[s.tri[:, 2]]; e1, e2 = b - a, c - a; n = np.empty_like(a); n[:, 0] = e1[:, 1] * e2[:, 2] - e1[:, 2] * e2[:, 1]; n[:, 1] = e1[:, 2] * e2[:, 0] - e1[:, 0] * e2[:, 2]; n[:, 2] = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; n /= np.maximum(np.sqrt((n * n).sum(1, keepdims=True)), 1e-12)
        if mirror: n = -n
        o = np.empty((*s.u.shape, 3), "f4")
        for j in range(3): o[..., j] = a[:, j:j + 1] + s.u * e1[:, j:j + 1] + s.v * e2[:, j:j + 1] + s.h * n[:, j:j + 1]
        return o
