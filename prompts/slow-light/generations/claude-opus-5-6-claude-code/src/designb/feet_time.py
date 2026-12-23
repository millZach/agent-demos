"""Each foot seen at ONE moment. Light goes 4 m/s in the film: heel and toes of a foot that swings at 3 m/s are seen up to .3 s apart, that is up to a metre of movement, and the foot is torn into a flat wedge ("anvil") although its pose is right.
A foot is one rigid thing for the eye, so all its points take the moment at which the light left its ankle; up the shank this melts into the true time of every point. Feet that stand look the same as before.

    te = feet_time.as_one(te, V0, W, w, names)
te: own time of every point (n,), as solved from te = t - distance / 4;  V0 (n, 3): the points in the standing pose;  W, w (n, k): bones and weights;  names: the names of the bones;  rig: Reacher() or its .rig, not needed
Works for skin and for the points of a cage. Pure numbers, smooth in time, nothing is remembered but the shares of the points."""
import numpy as np
_known = {}
def joints(rig=None):
    if rig is None: from reacher import Reacher; rig = Reacher()
    return getattr(rig, "rig", rig).b
def shares(V0, W, w, names, rig=None):
    """Per foot: how much each point follows the ankle's moment (n,), and the points that tell this moment (n,), sum 1."""
    b = joints(rig); V0 = np.asarray(V0, float); w = np.asarray(w, float); w = w / w.sum(1, keepdims=True); names = [str(n) for n in names]; o = []
    for q in ("FL", "FR", "HL", "HR"):
        an, kn = np.asarray(b["lo" + q]["tail"], float), np.asarray(b["lo" + q]["head"], float); own = (w * np.isin(np.asarray(W), [names.index(n + q) for n in ("lo", "foot", "toes")])).sum(1)
        x = np.clip((V0[:, 2] - an[2] - .02) / (.62 * (kn[2] - an[2])), 0, 1); low = 1 - x * x * (3 - 2 * x); near = own * np.exp(-((V0 - an) ** 2).sum(1) / (2 * .30 ** 2)); o.append((own * low, near / max(near.sum(), 1e-9)))
    return o
def as_one(te, V0, W, w, names, rig=None):
    k = id(V0)
    if k not in _known or _known[k][0] is not V0: _known[k] = (V0, shares(V0, W, w, names, rig))
    te = np.asarray(te, float); o = te.copy()
    for s, n in _known[k][1]: o = o + s * (float(n @ te) - te)
    return o
