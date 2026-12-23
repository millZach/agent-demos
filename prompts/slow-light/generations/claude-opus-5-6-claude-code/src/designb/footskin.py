"""Wider joints for the feet: the skin between shank, foot and toes takes the bend over a long stretch instead of a hand's breadth, so nothing is pulled into a wedge. Only the weights of loXX, footXX and toesXX are dealt out anew,
their sum at every point stays, so do shape, bones, point order and all other weights.
    from designb import footskin;  W, w = footskin.soft_feet(V, W, w, names, R)          V (n,3) standing pose, W (n,k) bone numbers, w (n,k) weights, names: bone names, R: Reacher
Used for the clay films and by stretch.py; meant for the last step of giant/body.py."""
import numpy as np
ZONE = dict(F=dict(above=.40, below=.46, toes=(-.27, .24)), H=dict(above=.40, below=.38, toes=(-.25, .22)))        # metres: how far above and below the ankle the skin bends with it; from where to where along the foot, counted from the ball, it goes over to the toes
def ramp(x): x = np.clip(x, 0, 1); return .55 * x + .45 * x * x * (3 - 2 * x)                       # nearly a straight line, soft at both ends
def soft_feet(V, W, w, names, R):
    V, W, w = np.asarray(V, float), np.array(W).astype(int), np.array(w).astype(float); n, k = W.shape; b = R.rig.b; names = [str(x) for x in names]; row = np.arange(n); D = np.zeros((n, len(names)), np.float32); np.add.at(D, (row[:, None], W), w)
    for q in ("FL", "FR", "HL", "HR"):
        i = [names.index(x + q) for x in ("lo", "foot", "toes")]; z = ZONE[q[0]]; an, ba = np.array(b["lo" + q]["tail"]), np.array(b["foot" + q]["tail"]); own = D[:, i].sum(1); near = (own > 1e-4) & (V[:, 2] < an[2] + 1.1)
        f = ramp((an[2] + z["above"] - V[:, 2]) / (z["above"] + z["below"])); t = ramp((V[:, 1] - ba[1] - z["toes"][0]) / (z["toes"][1] - z["toes"][0])) * ramp((.62 - V[:, 2]) / .34); t = t * f; new = np.stack([1 - f, f - t, t], 1) * own[:, None]; D[near[:, None] & np.isin(np.arange(len(names)), i)] = new[near][:, np.argsort(i)].ravel()
    o = np.argsort(-D, 1, kind="stable")[:, :k]; v = np.take_along_axis(D, o, 1); return o.astype(np.int16), (v / v.sum(1, keepdims=True)).astype(np.float32)
