"""The gecko sculpt as a signed distance field, plus its surface detail. Pure numpy.
World: +X = character's left, -Y = forward, +Z up, metres. Helper P(x,f,z) takes f = forward distance."""
import numpy as np

HF, HZ = .028, .022                       # the whole head sits this much further forward and up
def P(x, f, z): return np.array([x, -f, z], float)
def PH(x, f, z): return P(x, f + HF, z + HZ)

# ---------- primitives (p is (n,3)) ----------
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def ell(p, c, r, R=None):
    q = p - c
    if R is not None: q = q @ R            # R columns = local axes
    r = np.asarray(r, float)
    k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def cone(p, a, b, ra, rb):
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
def rotz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def norm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

# ---------- landmarks ----------
EYE_R = .070
EYE_C = PH(.100, .360, .346)
_yaw, _pit = np.radians(33), np.radians(5)
GAZE = norm(P(np.sin(_yaw) * np.cos(_pit), np.cos(_yaw) * np.cos(_pit), np.sin(_pit)))   # left eye
SHO, ELB, WRI, HAND = P(.130, .125, .142), P(.240, .090, .118), P(.249, .150, .050), P(.257, .174, .020)
HIP, KNE, ANK, FOOT = P(.128, -.140, .138), P(.256, -.086, .128), P(.247, -.164, .050), P(.261, -.146, .020)
EYE_ROLL = np.radians(13)      # outer corners droop, so the open lids look friendly
def eye_frame(side=1):
    """columns: outer-corner hinge axis, up, gaze (mirrored axes, so side=-1 is left-handed)"""
    hx = norm(np.cross([0, 0, 1.], GAZE)); up = np.cross(GAZE, hx)
    M = np.stack([hx * np.cos(EYE_ROLL) - up * np.sin(EYE_ROLL), up * np.cos(EYE_ROLL) + hx * np.sin(EYE_ROLL), GAZE], 1)
    return M * np.array([[side], [1], [1]])
HAND_YAW, FOOT_YAW = np.radians(24), np.radians(36)          # outward turn of each foot
TOE_ANG = np.radians([-81, -27, 27, 81]); TOE_LEN = .069
TAIL = np.array([[-.17, .168, .105], [-.228, .158, .088], [-.285, .154, .104], [-.350, .156, .133], [-.420, .160, .134],
                 [-.492, .172, .110], [-.558, .196, .076], [-.613, .231, .045], [-.652, .272, .025], [-.670, .316, .015]])

def catmull(pts, n=10):
    pts = np.asarray(pts, float); q = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]]); out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [q[-2]])
TAIL_D = catmull(TAIL, 8)
_seg = np.linalg.norm(np.diff(TAIL_D[:, :2], axis=0), axis=1); TAIL_S = np.r_[0, np.cumsum(_seg)]

# ---------- mouth: a curved sheet z = m(x, f), open in front of the corners ----------
MC_X, MC_F, MC_Z = .150, .296, .268      # corner of the smile
def mouth_z(x, f):
    x = np.abs(x); f = f - HF; s = np.clip(x / MC_X, 0, 1.3)
    return HZ + .2245 + .044 * s ** 2.6 - .0045 * np.exp(-(x / .022) ** 2) + .035 * np.clip(.335 - f, 0, .1)
def mouth_front(x):                       # how far back the slit reaches at each x
    return MC_F

def tail_coord(p):
    """smooth arc position 0..L along the tail, distance from its skin, local radius (the tail is wider than tall)"""
    q = np.stack([-p[:, 1], p[:, 2]], 1); D2 = np.empty((len(TAIL_D), len(p)))
    for i, t in enumerate(TAIL_D): D2[i] = (q[:, 0] - t[0]) ** 2 + (q[:, 1] - t[1]) ** 2
    dmin = np.sqrt(D2.min(0)); w = np.exp(-(np.sqrt(D2) - dmin) / .006)
    w /= w.sum(0); s = w.T @ TAIL_S; r = np.interp(s, TAIL_S, TAIL_D[:, 2])
    c0, c1 = np.interp(s, TAIL_S, TAIL_D[:, 0]), np.interp(s, TAIL_S, TAIL_D[:, 1])
    lat = np.sqrt((q[:, 0] - c0) ** 2 + (q[:, 1] - c1) ** 2 + (p[:, 0] / 1.14) ** 2)
    return s, lat - r, r

RING = .062
def tail_sdf(p):
    d = np.full(len(p), 1.); m = p[:, 1] > .08
    if m.any():
        s, e, r = tail_coord(p[m])
        ring = np.abs(np.sin(np.pi * (s - .070) / RING))                      # plump rolls with tight creases
        amp = .0105 * np.clip(r / .10, 0, 1) * np.clip((s - .045) / .06, 0, 1)
        d[m] = e + amp * (1 - ring) ** 2.2
    return d

def limb(p, pts, rad, k):
    d = cone(p, pts[0], pts[1], rad[0], rad[1])
    return smin(d, cone(p, pts[1], pts[2], rad[1], rad[2]), k)

def foot(p, c, yaw, ankle, s=1.0):
    """palm plus four fat toe discs"""
    R = rotz(yaw)           # local x = left, -y = forward; positive yaw turns -Y toward +X
    d = ell(p, c + np.array([0, 0, .004]), (.040 * s, .042 * s, .024), R)
    d = smin(d, cone(p, ankle, c + np.array([0, 0, .012]), .034, .028), .03)
    for a in TOE_ANG:
        A = rotz(yaw + a); dirn = A @ np.array([0, -1., 0])
        pad = c + dirn * TOE_LEN * s; pad[2] = .0135
        t = cone(p, c + dirn * .018 + np.array([0, 0, .002]), pad, .0175, .0150)
        t = smin(t, ell(p, pad, (.0285 * s, .0285 * s, .0150), A), .010)
        d = smin(d, t, .011)
    return smax(d, .0015 - p[:, 2], .006)

def torso(p):
    q = p.copy(); q[:, 0] = np.abs(q[:, 0])
    d = ell(p, P(0, -.004, .190), (.238, .204, .173))                          # pot belly
    d = smin(d, ell(p, P(0, .122, .186), (.148, .112, .122)), .07)            # chest
    d = smin(d, ell(q, P(.045, -.128, .165), (.122, .108, .124)), .07)        # rump
    return smin(d, tail_sdf(p), .035)

def head(p):
    q = p.copy(); q[:, 0] = np.abs(q[:, 0])
    d = ell(p, PH(0, .325, .270), (.142, .130, .092))
    d = smin(d, ell(p, PH(0, .432, .254), (.094, .084, .062)), .06)            # snout
    d = smin(d, ell(p, PH(0, .378, .207), (.106, .122, .046)), .045)           # chin
    d = smin(d, ell(q, PH(.096, .288, .232), (.078, .082, .060)), .05)         # jowls
    d = smin(d, ell(q, PH(.086, .318, .284), (.076, .084, .040)), .035)       # upper lip and cheek
    d = smin(d, ell(p, PH(0, .275, .178), (.112, .080, .060)), .05)            # throat pouch
    return d

def neck(p): return cone(p, P(0, .130, .200), PH(0, .270, .238), .118, .100)

def eye_mound(q):
    c = EYE_C - GAZE * .030 - np.array([0, 0, .006])
    d = np.linalg.norm(q - c, axis=1) - EYE_R * 1.06
    brow = EYE_C + np.array([0, 0, EYE_R * .74]) - GAZE * .030
    return smin(d, ell(q, brow, (.040, .040, .026)), .02)

def legs(q, front=True, back=True):
    d = np.full(len(q), 1.)
    if front:
        d = limb(q, (SHO, ELB, WRI), (.070, .053, .037), .03)
        d = smin(d, foot(q, HAND, HAND_YAW, WRI), .018)
    if back:
        e = limb(q, (HIP, KNE, ANK), (.092, .062, .038), .035)
        e = smin(e, foot(q, FOOT, FOOT_YAW, ANK, 1.06), .018)
        d = np.minimum(d, e)
    return d

def groove(d, dist, depth, w):      # carve a soft crease where dist≈0
    return d + depth * np.exp(-(dist / w) ** 2)

def body_nolegs(p):
    q = p.copy(); q[:, 0] = np.abs(q[:, 0]); f = -p[:, 1]; z = p[:, 2]
    d = smin(torso(p), neck(p), .06)
    h = smin(head(p), eye_mound(q), .030)
    d = smin(d, h, .07)
    # neck rolls: two soft creases behind the jaw
    for f0, dep in ((.234, .0065), (.182, .0050)):
        d = groove(d, f - f0 - .35 * (z - .20), dep * np.clip((z - .15) / .09, 0, 1), .0115)
    # crease under the pot belly's front and rear
    return d

def features(p, d, slit=True):
    """mouth slit, nostrils, ears: carved after everything is joined"""
    q = p.copy(); q[:, 0] = np.abs(q[:, 0]); x = q[:, 0]; f = -p[:, 1]; z = p[:, 2]; MCF = MC_F + HF
    m = mouth_z(x, f)
    head_w = np.clip((f - .24) / .05, 0, 1)
    front = np.clip((f - (MCF - .012)) / .02, 0, 1)
    dz = z - m
    # lips: a soft roll above and below the slit
    lip = .0052 * np.exp(-((np.abs(dz) - .0125) / .0085) ** 2) * front
    d = d - lip
    # smile dimple at each corner
    dc = np.linalg.norm(q - PH(MC_X + .006, MC_F - .006, MC_Z + .006), axis=1)
    d = d + .0075 * np.exp(-(dc / .015) ** 2)
    # the slit itself
    if slit: cut = np.maximum(np.abs(dz) * .95 - .0034, (MCF - .004) - f)
    if slit: d = smax(d, -cut, .004)
    if not slit: return d
    # nostrils
    n = np.linalg.norm((q - PH(.031, .505, .268)) / np.array([1.25, 1, .8]), axis=1)
    d = d - .0032 * np.exp(-((n - .0115) / .006) ** 2)
    d = smax(d, .0068 - n, .004)
    # ear hollow
    e = np.linalg.norm((q - PH(.165, .232, .246)) / np.array([1., .75, 1.35]), axis=1)
    d = d + .0085 * np.exp(-(e / .0125) ** 2)
    return d

def sdf(p, feat=True):
    q = p.copy(); q[:, 0] = np.abs(q[:, 0])
    d = smin(body_nolegs(p), legs(q), .030)
    if feat: d = features(p, d)
    return smax(d, .0012 - p[:, 2], .006)

from concurrent.futures import ThreadPoolExecutor
POOL = ThreadPoolExecutor(8)              # numpy releases the GIL, so threads give a real speed-up
def chunked(fn, p, n=20000):
    return np.concatenate(list(POOL.map(fn, [p[i:i + n] for i in range(0, len(p), n)])))

def grad(fn, p, h=1e-3):
    g = np.zeros_like(p)
    for i in range(3):
        e = np.zeros(3); e[i] = h; g[:, i] = (fn(p + e) - fn(p - e)) / (2 * h)
    return g

def project(fn, p, it=5, h=1e-3, damp=1.0):
    p = p.copy()
    for _ in range(it):
        g = grad(fn, p, h); n2 = np.maximum((g * g).sum(1), .05)
        p -= damp * (fn(p) / n2)[:, None] * g
    return p

def project_all(fn, p, it=2, n=20000):
    return np.concatenate(list(POOL.map(lambda q: project(fn, q, it), [p[i:i + n] for i in range(0, len(p), n)])))
