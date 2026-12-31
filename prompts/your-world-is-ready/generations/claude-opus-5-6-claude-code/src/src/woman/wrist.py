"""wrist.py: what bones and tendons do to the skin of a bent wrist. Rest space of the right hand (metres): y along the hand (0 = wrist, + fingers), -z the palm, +z the back, -x the thumb.
form(v, n) -> (D0, D1, D2): moves along the normal that are always there (bone at the little finger's side), at full extension (70 degrees), at full flexion.  bend(arm) -> degrees, + = back of the hand towards the forearm.  numpy only"""
import numpy as np


def g(x, m, s): return np.exp(-.5 * ((x - m) / s) ** 2)
def st(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def form(v, n):
    x, y, z = np.asarray(v, float).T; pal, bac = st(.15, .75, -n[:, 2]), st(.15, .75, n[:, 2]); near = g(y, -.01, .075)
    # the knob of the ulna, two fingers' breadth from the hand, on the back at the little finger's side; its small hollow in front of it
    q = ((x - .0215) / .0075) ** 2 + ((y + .021) / .0085) ** 2; D0 = .0030 * np.exp(-.5 * q) * st(-.35, .35, n[:, 2] + .6 * n[:, 0]) - .0009 * g(x, .019, .008) * g(y, -.004, .006) * bac
    # bent backwards: on the palm side the skin is tight over two cords, the heel of the hand stands out as two bumps with a crease below them
    cord = (.0021 * g(x, -.0025, .0019) + .0016 * g(x, -.0105, .0022) + .0009 * g(x, .0150, .0026)) * st(-.115, -.045, y) * (1 - st(-.010, .002, y))
    heel = .0034 * g(x, -.0150, .0065) * g(y, .0085, .0062) + .0032 * g(x, .0165, .0065) * g(y, .0095, .0070) + .0012 * g(y, .010, .0065)
    arc = .0012 * np.sin(x * 160.); crease = -.0017 * g(y + arc, -.0035, .0021) - .0008 * g(y + 1.3 * arc, -.0125, .0016)
    D1 = pal * (cord + heel + crease)
    # and on the back it lies in folds
    w = .0010 * np.sin(x * 210. + .6); fold = sum(-d * g(y + w * k, m, s) for m, d, s, k in ((-.0150, .0013, .0018, 1), (-.0052, .0026, .0020, -.7), (.0050, .0021, .0019, .8), (.0140, .0011, .0017, -1))); pad = .0016 * g(y, -.0005, .013)
    ten = .0011 * sum(g(x - k * np.maximum(y, 0), m, .0019) for m, k in ((-.0085, -.16), (-.001, .0), (.0065, .13))) * st(.012, .028, y) * (1 - st(.060, .082, y))
    D1 = D1 + bac * (fold + pad + ten)
    D2 = pal * (-.0016 * g(y + arc, -.0035, .0016) - .0010 * g(y + arc, -.0120, .0014) + .0010 * g(y, -.008, .010)) + bac * .0012 * g(y, .001, .009)
    return D0, D1 * near / near.max(), D2


def bend(a):
    f, h = a["fore2"][:3, 1], a["hand"][:3, :3]; return float(np.degrees(np.arctan2(f @ h[:, 2] * -1, f @ h[:, 1])))


def add(D, n, a):
    """the moves (n x 3, rest space) for this arm at this moment"""
    b = bend(a); s = lambda x: x * x * (3 - 2 * x); return (n * (D[0] + D[1] * s(np.clip((b - 12) / 55, 0, 1)) + D[2] * s(np.clip((-b - 12) / 50, 0, 1)))[:, None]).astype(np.float32)


# ---- the softer wrist while the hand is bent towards the little finger (lead, 30 December, 16:06): the bend spread over 85 mm instead of 46, the knob low and wide, three soft creases
LONG = -.060, .025                                       # metres along the arm: where the hand begins to take part, where it is alone
# height of the bone (it was 3 mm, narrow), filling of the notch, strength of the creases: 1 = as accepted by the lead (30 December, 16:42), 2 = with the corrective smoothing on top
FORM = {1: (.0013, .0017, 1.), 2: (.0010, 0., .7)}
KNOB, FILL, LINES = FORM[2]
def share(v, W, B):
    """weights for the long bend, from the old ones (list by bone): beyond both ends nothing changes"""
    y = v[:, 1]; arm = [B.index(b) for b in ("upper", "fore", "fore2")]; h = 1 - sum(W[k] for k in arm); new = st(LONG[0], LONG[1], y); q = st(.012, .030, y); new = new * (1 - q) + h * q; out = []
    up = np.where(h > .02, new / np.maximum(h, .02), 0.); dn = np.where(1 - h > .02, (1 - new) / np.maximum(1 - h, .02), 0.)
    for k, w in enumerate(W): out.append(w * (dn if k in arm else up))
    out[B.index("hand")] = out[B.index("hand")] + np.where(h > .02, 0., new); out[B.index("fore2")] = out[B.index("fore2")] + np.where(1 - h > .02, 0., 1 - new); out = [np.where(w < .003, 0., w) for w in out]; s = sum(out); return [w / s for w in out]          # moving.Skin leaves out weights under .001 without making up for them: that would cut a line into the forearm


class Smooth:
    """corrective smoothing of the pushed together skin, worked out beforehand (smoothw.py) for every 30th of a second: a few shapes in rest space and how much of each at what time. i = numbers of the points of the fine net that are in use"""
    def __init__(s, path, i, total):
        d = np.load(path); at = np.full(total, -1); at[d["idx"]] = np.arange(len(d["idx"])); k = at[i]; s.here = np.flatnonzero(k >= 0); s.shape = d["shape"][:, k[s.here]].astype(np.float32); s.amp, s.t, s.n = d["amp"], d["t"], len(i)
    def __call__(s, t): o = np.zeros((s.n, 3), np.float32); o[s.here] = np.tensordot(np.array([np.interp(t, s.t, a) for a in s.amp.T], np.float32), s.shape, 1); return o


def side(v, n, form=None):
    """(E0, E1): always there instead of D0; at 30 degrees towards the little finger"""
    KNOB_, FILL_, LINES_ = form or (KNOB, FILL, LINES)
    x, y, z = np.asarray(v, float).T; bac = st(.15, .75, n[:, 2]); out = st(.05, .85, n[:, 0]); q = ((x - .0190) / .0115) ** 2 + ((y + .0240) / .0150) ** 2
    E0 = KNOB_ * np.exp(-.5 * q) * st(-.35, .35, n[:, 2] + .6 * n[:, 0]); fill = FILL_ * g(y, -.0030, .0100) * out
    arc = .0016 * np.sin(z * 190. + .8) + .10 * (.022 - x); lines = sum(-d * g(y + k * arc, m, s) for m, d, s, k in ((-.0125, .00045, .0012, 1.), (-.0045, .00065, .0012, .8), (.0040, .00050, .0011, 1.2))) * st(.004, .017, x) * st(-.55, .1, n[:, 0])
    return E0, fill + LINES_ * lines


def aside(a):
    """degrees towards the little finger"""
    f, h = a["fore2"][:3, 1], a["hand"][:3, :3]; return float(np.degrees(np.arctan2(-(f @ h[:, 0]), f @ h[:, 1])))


def add2(D, E, n, a):
    b, c = bend(a), aside(a); s = lambda x: x * x * (3 - 2 * x); return (n * (E[0] + E[1] * s(np.clip(c / 30, 0, 1)) + D[1] * s(np.clip((b - 12) / 55, 0, 1)) + D[2] * s(np.clip((-b - 12) / 50, 0, 1)))[:, None]).astype(np.float32)
