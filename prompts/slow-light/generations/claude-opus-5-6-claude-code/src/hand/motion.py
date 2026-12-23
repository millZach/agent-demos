"""Pose values -> joint turns and places of the arms, and the same in the alien's words. Plain numpy. Centimetres and degrees in the creature's own space: x right, y ahead, z up, eyes at (0, 0, 280) when standing.
The movement itself: gesture.py (the raised hand), rim.py (hands on the slabs)."""
import math
import numpy as np
A = lambda *v: np.array(v, float)
# ---------- the same in other people's words ----------
import importlib.util as _u, pathlib as _p, sys as _s
def _solver():
    if "hand_solver" not in _s.modules: q = _u.spec_from_file_location("hand_solver", _p.Path(__file__).resolve().parent / "solver.py"); m = _u.module_from_spec(q); _s.modules["hand_solver"] = m; q.loader.exec_module(m)
    return _s.modules["hand_solver"]
S = _solver(); EYE = S.EYES.copy()
def info(v):
    """Pose values -> the joint turns of both arms, as hand/flesh.py wants them."""
    o = {}; S.pose(o, **v); return o
def joints(I):
    """Where elbow, wrist and every joint and tip of the digits are: {name: (n, 3)} cm in the creature's space."""
    R = S.rot(I["z0"], I["t"]); arm = lambda P: ((I["Rs"] @ (np.asarray(P, float) - I["W0"]).T).T @ R.T + I["W0"] - I["E0"]) @ I["Rf"].T + I["E"] + I.get("slip", 0); F = np.sign(I["W0"][0]) * A(1, 0, 0) + A(0, 1, 1); o = dict(elbow=I["E"][None], wrist=arm(I["W0"][None]))
    for d, J in S.JOINTS.items():
        P = np.array([S.from_hand(j) * F for j in J])
        for k in (2, 1, 0): c, Q = I["digits"][d][k]; P[k + 1:] = (P[k + 1:] - c) @ Q.T + c
        o[d] = arm(P)
    return o
FULL = dict(f=A(26, 52, 40), t=A(18, 34, 34))
def words(v, n="R"):
    """My pose values for one arm -> the values alien/pose.py knows (hand, point, back, elbow, shrug, curl, spread, fingers)."""
    q = {}; S.pose(q, **v); I = q[n]; F = A(1 if n == "R" else -1, 1, 1); Rh = I["Rf"] @ S.rot(I["z0"], I["t"]) @ I["Rs"]; j = v.get(f"joints_{n}") or {}; r = lambda x: tuple(round(float(c), 4) for c in x); sp = np.mean([j[d][3] / (9 if d[0] == "f" else 14.4) for d in j]) if j else 0
    return {f"hand_{n}": r(joints(I)["wrist"][0]), f"point_{n}": r(Rh @ (S.Z_H * F)), f"back_{n}": r(Rh @ (S.Y_H * F)), f"elbow_{n}": r(v[f"elbow_{n}"]), f"shrug_{n}": round(float(v.get(f"shrug_{n}", 0)), 4), f"spread_{n}": round(float(sp), 4), f"fingers_{n}": {d: r(np.array(j[d][:3]) / FULL[d[0]]) for d in j}}
def alien_values(te):
    """Both arms of a body that just stands there, with the gesture, as values for alien/pose.py."""
    n = "hand_gesture"
    if n not in _s.modules: q = _u.spec_from_file_location(n, _p.Path(__file__).resolve().parent / "gesture.py"); m = _u.module_from_spec(q); _s.modules[n] = m; q.loader.exec_module(m)
    return _s.modules[n].raised({f"{k}_{x}": S.STAND[f"{k}_{x}"] for k in ("hand", "point", "back", "elbow", "shrug", "curl", "spread", "fingers") for x in "RL"}, te)
values = alien_values
def picture(P, eye=(0, 0, 280), yaw=0., tilt=10.5, f=960., mid=(960, 540)):
    """Where points stand in the picture (pixels at 1920 x 1080) and how deep (cm)."""
    y, t = math.radians(yaw), math.radians(tilt); fw = A(math.sin(y) * math.cos(t), math.cos(y) * math.cos(t), -math.sin(t)); rt = A(math.cos(y), -math.sin(y), 0); up = np.cross(rt, fw); q = np.atleast_2d(P) - np.asarray(eye, float); z = q @ fw; return np.stack([mid[0] + f * (q @ rt) / z, mid[1] - f * (q @ up) / z, z], 1)
STILL = {'hand_R': (40.6148, 51.8855, 249.4316), 'point_R': (-0.1145, -0.0734, 0.9907), 'back_R': (0.2626, -0.964, -0.041), 'elbow_R': (0.4629, -0.25, -0.8864), 'shrug_R': 0.62, 'spread_R': 0.2674, 'fingers_R': {'f1': (-0.1538, 0.3077, 0.275), 'f2': (-0.4615, 0.1538, 0.15), 't1': (0.5556, 0.7059, 0.4706), 't2': (-0.5556, 0.3529, 0.2647)}}          # the opening still: whole hand between x 1330 and 1800, tips at y 190 to 230, wrist at y 890
