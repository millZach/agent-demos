"""Form design of the swamp gecko as a signed distance field (metres, Z up, facing -Y, +X = character's left)."""
import numpy as np

# ---------- primitives
def V(*a): return np.array(a, float)
def ell(P, c, r):
    r = np.asarray(r, float); q = P - np.asarray(c, float)
    k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / r**2, axis=1)
    return np.where(k1 > 1e-9, k0 * (k0 - 1.0) / np.maximum(k1, 1e-9), -r.min())
def rell(P, c, r, R):
    q = (P - np.asarray(c, float)) @ np.asarray(R)      # R columns = local axes
    return ell(q, (0, 0, 0), r)
def sph(P, c, r): return np.linalg.norm(P - np.asarray(c, float), axis=1) - r
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def cone(P, a, b, ra, rb):
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def catmull(pts, n):
    pts = np.asarray(pts, float); p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []; m = len(pts) - 1
    for s in np.linspace(0, m, n):
        i = min(int(s), m - 1); t = s - i; a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out)
def sweep(P, C, r, sx=1.0):
    """distance to a tube round polyline C (x=0 plane curve ok) with per-point radius r; sx widens in x"""
    Q = P.copy(); Q[:, 0] = Q[:, 0] / sx
    best = np.full(len(P), 1e9)
    for i in range(len(C) - 1):
        a, b = C[i], C[i + 1]; ab = b - a
        t = np.clip(((Q - a) @ ab) / (ab @ ab), 0, 1)
        d = np.linalg.norm(Q - a - t[:, None] * ab, axis=1) - (r[i] + (r[i + 1] - r[i]) * t)
        best = np.minimum(best, d)
    return best
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def frame(fwd, up=(0, 0, 1)):
    """columns: right(+x-ish for fwd=-y -> left side), fwd, up"""
    f = unit(fwd); r = unit(np.cross(up, f)); u = np.cross(f, r)
    return np.stack([r, f, u], 1)

# ---------- design constants
EYE_R = 0.086
EYE_C = V(0.130, -0.340, 0.371)
EYE_AX = unit([0.72, -0.72, 0.22])        # socket axis
GAZE = unit([0.46, -0.88, 0.05])          # where the pupil sits
HEAD_C = V(0, -0.315, 0.285)

TAIL_PTS = catmull([[0, .15, .170], [0, .225, .152], [0, .31, .154], [0, .40, .156], [0, .49, .154], [0, .58, .159], [0, .665, .184], [0, .722, .240]], 50)
_ts = np.linspace(0, 7, 50)
TAIL_R = np.interp(_ts, [0, 1, 2, 3, 4, 5, 6, 7], [.095, .080, .125, .139, .113, .068, .032, .009])
from numpy import convolve
TAIL_R[2:-2] = convolve(TAIL_R, np.ones(5) / 5, 'same')[2:-2]

# legs (left side, +X)
F_SH, F_EL, F_WR = V(.110, -.110, .150), V(.212, -.085, .112), V(.216, -.145, .040)
F_FOOT = V(.228, -.172, .020)
H_HIP, H_KN, H_AN = V(.125, .100, .145), V(.236, .046, .122), V(.238, .118, .050)
H_FOOT = V(.254, .074, .0218)
F_DIR = unit([.22, -1, 0]); H_DIR = unit([.45, -1, 0])
TOE_ANG = np.radians([-46, -15, 16, 48])      # + = outwards
TOE_LEN = np.array([.050, .060, .060, .050])
def toes(foot, dirv, scale):
    base_yaw = np.arctan2(dirv[0], -dirv[1]); out = []
    for a, L in zip(TOE_ANG, TOE_LEN):
        y = base_yaw + a; d = V(np.sin(y), -np.cos(y), 0)
        side = V(np.cos(base_yaw), np.sin(base_yaw), 0)
        s = foot + d * .018 * scale + side * np.sin(a) * .012 * scale; s[2] = .0178
        e = s + d * L * scale; e[2] = .0124
        out.append((s, e, d))
    return out
F_TOES = toes(F_FOOT, F_DIR, 1.0); H_TOES = toes(H_FOOT, H_DIR, 1.12)
PAD_R = .0235

LID_ROLL = np.radians(20)
def eye_frame(roll=LID_ROLL):
    """columns: outer canthus, socket axis, up (rolled so the outer lid corner droops)"""
    R = frame(EYE_AX); c, s = np.cos(roll), np.sin(roll)
    return np.stack([R[:, 0] * c - R[:, 2] * s, R[:, 1], R[:, 2] * c + R[:, 0] * s], 1)

def mouth_z(x, y):
    """height of the mouth sheet: low at the snout, lifting to a grin at the corners"""
    t = np.clip((y + .545) / .275, 0, 1.4)
    return .231 + .019 * (np.abs(x) / .15)**2 + .015 * np.maximum(t - .30, 0)**2 * 1.55
MOUTH_CORNER_Y = -.262

def body(A):
    d = ell(A, (0, .045, .188), (.211, .196, .166))              # big round belly
    d = smin(d, ell(A, (0, -.105, .185), (.150, .125, .130)), .07)  # chest
    d = smin(d, cone(A, (0, -.12, .205), (0, -.24, .262), .118, .120), .06)  # neck
    return d
def head(A):
    d = ell(A, (0, -.292, .286), (.204, .172, .131))             # skull
    d = smin(d, ell(A, (0, -.425, .262), (.150, .128, .086)), .06)  # snout, broad
    d = smin(d, ell(A, (.122, -.268, .240), (.090, .092, .074)), .05)  # cheek / jowl
    d = smin(d, ell(A, (0, -.335, .216), (.140, .138, .068)), .05)     # chin pouch
    return d
def turret(A): return sph(A, EYE_C - EYE_AX * .012, EYE_R * 1.145)
def leg_f(A):
    d = cone(A, F_SH, F_EL, .060, .044)
    d = smin(d, cone(A, F_EL, F_WR, .043, .031), .02)
    return smin(d, ell(A, F_FOOT + V(0, .006, .004), (.036, .036, .020)), .025)
def leg_h(A):
    d = cone(A, H_HIP, H_KN, .074, .054)
    d = smin(d, cone(A, H_KN, H_AN, .050, .032), .025)
    d = smin(d, cone(A, H_AN, H_FOOT + V(0, .01, .006), .031, .026), .02)
    return smin(d, ell(A, H_FOOT + V(0, .004, .004), (.040, .042, .020)), .025)
def toe_sdf(A, T, scale):
    d = np.full(len(A), 1e9)
    for s, e, dv in T:
        c = cone(A, s, e, .0142 * scale, .0108 * scale)
        R = frame(dv); p = rell(A, e + V(0, 0, -.001), (PAD_R * scale, PAD_R * 1.08 * scale, .0125), R)
        d = np.minimum(d, smin(c, p, .010))
    return d

def shape(P, legs=True, groove=True):
    A = P.copy(); A[:, 0] = np.abs(A[:, 0])
    m = A[:, 1] > -.02; tl = .055 - A[:, 1]            # cheap lower bound where the tail cannot matter
    if m.any(): tl[m] = sweep(A[m], TAIL_PTS, TAIL_R, 1.08)
    d = smin(body(A), tl, .035)
    h = smin(head(A), turret(A), .036)
    d = smin(d, h, .035)
    d = smax(d, -sph(A, EYE_C + EYE_AX * .066, .0915), .010)      # socket: skin never crowds the eyeball
    if groove:
        y = A[:, 1]; dz = A[:, 2] - mouth_z(A[:, 0], y)
        w = smoothstep(MOUTH_CORNER_Y + .012, MOUTH_CORNER_Y - .03, y)
        d = d + w * (.0105 * np.exp(-(dz / .0062)**2) - .0035 * np.exp(-((np.abs(dz) - .015) / .009)**2))
    if legs:
        d = smin(d, leg_f(A), .030); d = smin(d, leg_h(A), .034)
        m = A[:, 2] < .08; td = A[:, 2] - .034
        if m.any(): td[m] = np.minimum(toe_sdf(A[m], F_TOES, 1.0), toe_sdf(A[m], H_TOES, 1.12))
        d = smin(d, td, .008)
    return d
def grad(f, P, h=4e-4):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
    g = sum(kk * f(P + h * kk)[:, None] for kk in k)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
