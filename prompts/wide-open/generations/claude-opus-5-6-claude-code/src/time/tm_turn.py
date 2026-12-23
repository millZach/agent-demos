"""How the skies stand behind Time. No Blender in here. matrix(which, t): 3x3, world direction of ours -> direction in the sky.
near: the clouds and stars of `space`, exactly as in their last picture (film frame 2102), then drifting slowly. deep: our own folds behind them, drifting slower."""
import math, sys
import numpy as np
import tm_path

JOIN = 2102 / 60
DRIFT = dict(near=2.2, deep=.7)                 # degrees a second
_c = {}


def rot(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def base():
    if "b" not in _c:
        try: import parts; sp = parts.get("space", "sppath")
        except Exception: import importlib; sys.path.insert(0, "space"); sp = importlib.import_module("sppath")
        u = lambda m: (lambda q: q / np.linalg.norm(q, axis=0))(np.asarray(m, float)[:3, :3]); _c["b"] = u(sp.eye(JOIN + getattr(sp, "LATE", 0.))["m"]) @ u(tm_path.path(JOIN)["m"]).T
    return _c["b"]


def matrix(which, t):
    return base() @ rot((.80, -.30, .52), DRIFT[which] * (t - JOIN))
