"""dg30_pose.py: small repairs of the recorded skeleton, a smooth function of the pose itself: joint places stay, the front paw no longer turns sideways against its leg, the hock never bends the wrong way"""
import numpy as np
nrm = lambda v: v / (np.linalg.norm(v) + 1e-12)
def _rot(ax, a): x, y, z = ax; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def repair(Q, R, I, foot_end):
    """Q, R: joints and bone turns; I: name -> number; foot_end: rest vector hock -> foot end by side"""
    Q, R = np.array(Q, float), np.array(R, float)
    for S, home in (("Left", -20.0), ("Right", 21.0)):
        A, E, W = (Q[I[S + n]] for n in ("Arm", "ForeArm", "Hand")); ax = nrm(W - E); pl = nrm(A - E - ax * ((A - E) @ ax)); f = R[I[S + "ForeArm"]] @ np.array([0, 1., 0]); f = nrm(f - ax * (f @ ax)); a = np.degrees(np.arctan2(np.cross(pl, f) @ ax, pl @ f)); d = a - home; want = home + 14 * np.tanh(d / 28.0); M = _rot(ax, np.radians(want - a))
        for n in ("ForeArm", "Hand"): R[I[S + n]] = M @ R[I[S + n]]
        K, H = Q[I[S + "Leg"]], Q[I[S + "Foot"]]; F = R[I[S + "Foot"]]; hx = F @ np.array([1., 0, 0]); u, v = nrm(H - K), nrm(F @ foot_end[S]); u = nrm(u - hx * (u @ hx)); v = nrm(v - hx * (v @ hx)); p = np.degrees(np.arctan2(np.cross(u, v) @ hx, u @ v)); w = 14 + 7 * np.log1p(np.exp((p - 14) / 7)); R[I[S + "Foot"]] = _rot(hx, np.radians(w - p)) @ F
    return Q, R

# ---- hind legs of the leap, laid over the recorded ones (joint angles in the dog's upright plane: 0 = straight down, + = backwards): push-off fully stretched, long trailing over the top, folding under the belly, reaching forward
_U = np.array([.00, .09, .20, .35, .50, .62, .70, .78, .86, .92, 1.0]); _T = dict(UpLeg=[30, 40, 53, 57, 56, 50, 38, 12, -20, -38, -48], Leg=[52, 66, 82, 88, 91, 92, 92, 86, 70, 50, 22], Foot=[36, 48, 64, 71, 75, 76, 74, 60, 32, 8, -20])
_LAG = dict(Left=0.0, Right=.045); _LESS = dict(Left=(-2, -2, -1), Right=(12, 15, 16)); _OUT = dict(UpLeg=9.0, Leg=-3.0, Foot=1.0)
def _pch(x, X, Y):
    """monotone cubic through the keys (no overshoot), smooth in x"""
    X, Y = np.asarray(X, float), np.asarray(Y, float); h = np.diff(X); d = np.diff(Y) / h; m = np.zeros(len(X)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1):
        if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    x = min(max(x, X[0]), X[-1]); i = min(int(np.searchsorted(X, x, side="right")) - 1, len(X) - 2); t = (x - X[i]) / h[i]; return (1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1]
def _soft(x, X, Y, r=.030): g = np.array([-1.5, -1, -.5, 0, .5, 1, 1.5]); w = np.exp(-g ** 2); return float(sum(a * _pch(x + r * b, X, Y) for a, b in zip(w, g)) / w.sum())
def _frame(v, x): v = nrm(v); x = nrm(x - v * (x @ v)); return np.stack([x, v, np.cross(x, v)], 1)
def _mix(A, B, w):
    """turn from A to B by share w along the shortest way"""
    M = B @ A.T; c = np.clip((np.trace(M) - 1) / 2, -1, 1); a = np.arccos(c)
    if a < 1e-6 or w <= 0: return A if w < .5 else B
    ax = nrm(np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])); return _rot(ax, a * w) @ A
def share(u): f = lambda a, b: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(max((u - a) / (b - a), 0.0), 1.0)); return f(.085, .235) * (1 - f(.885, .975))
def hind(Q, R, I, rest, u):
    """rest: name -> joint place in the standing pose; u: share of the flight (ride.C.U_AIR)"""
    Q, R = np.array(Q, float), np.array(R, float); w = share(u)
    if w <= 0: return Q, R
    rx = nrm(np.cross(Q[I["Spine1"]] - Q[I["Hips"]], [0, 0, 1.0])); f = nrm(np.cross([0, 0, 1.0], rx)); up = np.array([0, 0, 1.0])
    for S, sg in (("Left", -1), ("Right", 1)):
        ch = [S + "UpLeg", S + "Leg", S + "Foot", S + "Foot_end"]; p = Q[I[ch[0]]].copy()
        for i, b in enumerate(("UpLeg", "Leg", "Foot")):
            a = np.radians(_soft(u - _LAG[S], _U, _T[b]) - _LESS[S][i]); o = np.radians(_OUT[b]); v = (-f * np.sin(a) - up * np.cos(a)) * np.cos(o) + rx * sg * np.sin(o); r0 = np.array(rest[ch[i + 1]]) - np.array(rest[ch[i]]); N = _frame(v, rx) @ _frame(r0, np.array([1.0, 0, 0])).T; R[I[ch[i]]] = _mix(R[I[ch[i]]], N, w); Q[I[ch[i]]] = p; p = p + R[I[ch[i]]] @ r0
    return Q, R
