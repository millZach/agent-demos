"""Finger poses. A grip is 8 numbers: curl index, middle, ring, little (0 straight .. 1.2 fist), spread, thumb opposition, thumb flex, spare."""
import numpy as np
from motion_lib import *
GRIPS = dict(relax=np.array([.30, .36, .42, .48, .15, .40, .30, 0]), flat=np.array([.06, .05, .06, .09, .9, .15, .05, 0]), touch=np.array([.22, .55, .72, .80, .1, .55, .45, 0]), rub=np.array([.55, .50, .62, .72, .1, .9, .55, 0]), knee=np.array([.42, .46, .50, .55, .35, .35, .25, 0]), run=np.array([.55, .62, .70, .75, .1, .75, .55, 0]))
def apply(L, s, g):
    fingers(L, s, g[:, :4], g[:, 4], np.stack([g[:, 5], g[:, 6]], -1))
def pad(s, f):                       # where the soft pad touches, and its outward normal, in the last finger part (measured by the lead)
    k = KS[s]
    if f != "thumb": return np.array([-k * .0066, 0, -S.FINGER_LENGTH[f][2] * .74]), np.array([-k, 0, 0.])
    d = nrm(np.array([-k * .002, .010, -.024])); n = np.array([-k * .6, -.8, 0]); n = nrm(n - (n @ d) * d); return d * .015 + n * .0066, n
def chain(L, s, f):
    R, p = np.eye(3), np.zeros(3); q = PV["hand_" + s]
    for i in range(3): n = f"{f}{i+1}_{s}"; p = p + R @ (PV[n] - q); q = PV[n]; R = R @ np.asarray(L[n])
    c, n = pad(s, f); return p + R @ c, R @ n, R
def tips(s, grip):
    """finger pads in hand-local coordinates for a grip"""
    if grip == "rub": q = pinch(s, np.zeros(1)); return dict(index=chain({k: v[0] for k, v in q.items()}, s, "index")[0])
    L = {}; apply(L, s, np.array(GRIPS[grip])[None]); L = {k: v[0] for k, v in L.items()}; return {f: chain(L, s, f)[0] for f in S.FINGERS}
_pin = {}
def pinch(s, phase):
    """local rotations of index and thumb whose pads touch; phase (radians) runs a small circle of 2.5 mm. phase < 0 not allowed"""
    if s not in _pin:
        from scipy.optimize import least_squares
        k = KS[s]; ax = thumb_axis(k)
        def make(x): return {f"index1_{s}": rx(x[1]) @ ry(k * x[0]), f"index2_{s}": ry(k * x[2]), f"index3_{s}": ry(k * x[3]), f"thumb1_{s}": rz(k * x[4]) @ fromvec(ax * x[5]) @ ry(k * x[8]), f"thumb2_{s}": fromvec(ax * x[6]), f"thumb3_{s}": fromvec(ax * x[7])}
        x0 = np.array([.75, .0, .75, .35, .5, .4, .35, .4, 0.]); sol = []; x = x0
        for a in np.linspace(0, 2 * np.pi, 17)[:-1]:
            def f(x):
                L = make(x); pi, ni, Ri = chain(L, s, "index"); pt, nt, Rt = chain(L, s, "thumb"); tgt = pi + .0025 * (np.cos(a) * Ri[:, 2] + np.sin(a) * Ri[:, 1]) - ni * .0006
                return np.concatenate([(pt - tgt) * 900, (nt + ni) * .8, (x - x0) * .22])
            r = least_squares(f, x); x = r.x; sol.append(x)
        sol = np.array(sol + [sol[0]]); _pin[s] = (sol, make); e = make(sol[0]); a, b = chain(e, s, "index"), chain(e, s, "thumb"); print("pinch", s, "pad gap mm", round(1000 * float(np.linalg.norm(a[0] - b[0])), 2), "normals", round(float(a[1] @ b[1]), 2), np.round(sol[0], 2))
    sol, make = _pin[s]; u = np.mod(phase, 2 * np.pi) / (2 * np.pi) * 16; x = np.stack([np.interp(u, np.arange(17), sol[:, c]) for c in range(sol.shape[1])]); return make(x) if False else _vec(make, x)
def _vec(make, x):
    """make() for arrays: rotations built one variable at a time"""
    n = x.shape[1]; L = None; out = {}
    for i in range(n):
        q = make(x[:, i])
        for k, v in q.items(): out.setdefault(k, np.zeros((n, 3, 3)))[i] = v
    return out
