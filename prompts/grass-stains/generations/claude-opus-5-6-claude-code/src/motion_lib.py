"""Grass Stains, the robot's movement: maths, IK, FK over whole time arrays, terrain contact helpers. Numpy only."""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.signal import cont2discrete, lfilter, lfilter_zi
from scipy.spatial.transform import Rotation as Rot
import skeleton as S, terrain as TR
from timeline import T, FPS, FRAMES

SUB = 4; HZ = FPS * SUB; NT = FRAMES * SUB
TT = np.arange(NT) / HZ
G = 9.81
KS = dict(R=1.0, L=-1.0)
PV = S.PIVOT
D2R = np.pi / 180

# ---------- small maths
def rx(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([l, o, o, o, c, -s, o, s, c], -1).reshape(a.shape + (3, 3))
def ry(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([c, o, s, o, l, o, -s, o, c], -1).reshape(a.shape + (3, 3))
def rz(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([c, -s, o, s, c, o, o, o, l], -1).reshape(a.shape + (3, 3))
def nrm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def tr(R): return np.swapaxes(R, -1, -2)
def ap(R, v): return np.einsum("...ij,...j->...i", R, v)
def dot(a, b): return np.sum(a * b, -1)
def mj(u): u = np.clip(u, 0, 1); return u ** 3 * (10 - 15 * u + 6 * u * u)
def ss(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
def ramp(t, a, b): return mj((np.asarray(t) - a) / (b - a))
def bump(t, a, p, b): return np.where(np.asarray(t) < p, mj((t - a) / (p - a)), 1 - mj((t - p) / (b - p)))
def lerp(a, b, w):
    a, b, w = np.asarray(a, float), np.asarray(b, float), np.asarray(w, float)
    while w.ndim < max(a.ndim, b.ndim): w = w[..., None]
    return a + (b - a) * w
def slerp(A, B, w):
    """rotation blend, arrays of matrices (or single ones), w array"""
    w = np.asarray(w, float); A = np.broadcast_to(A, w.shape + (3, 3)); B = np.broadcast_to(B, w.shape + (3, 3))
    d = Rot.from_matrix((tr(A) @ B).reshape(-1, 3, 3)).as_rotvec().reshape(w.shape + (3,))
    return A @ Rot.from_rotvec((d * w[..., None]).reshape(-1, 3)).as_matrix().reshape(w.shape + (3, 3))
def rotvec(R): return Rot.from_matrix(R.reshape(-1, 3, 3)).as_rotvec().reshape(R.shape[:-1])
def fromvec(v): return Rot.from_rotvec(v.reshape(-1, 3)).as_matrix().reshape(v.shape + (3,))
def keys(t, ks, mode="p"):
    """ks: [(time, value), ...]; p = smooth through the keys without overshoot, m = stop at every key"""
    kt = np.array([k[0] for k in ks], float); kv = np.array([np.asarray(k[1], float) for k in ks])
    t = np.clip(t, kt[0], kt[-1])
    if mode == "p": return PchipInterpolator(kt, kv)(t)
    i = np.clip(np.searchsorted(kt, t, "right") - 1, 0, len(kt) - 2)
    u = mj((t - kt[i]) / (kt[i + 1] - kt[i])); u = u.reshape(u.shape + (1,) * (kv.ndim - 1))
    return kv[i] * (1 - u) + kv[i + 1] * u
def noise(t, seed, f, n=5):
    r = np.random.default_rng(seed); fr = f * r.uniform(0.45, 1.6, n); ph = r.uniform(0, 6.28, n); am = r.uniform(0.5, 1, n); am /= np.sqrt((am ** 2).sum() / 2)
    return sum(a * np.sin(6.2832 * q * np.asarray(t) + p) for a, q, p in zip(am, fr, ph))
def noise3(t, seed, f): return np.stack([noise(t, seed + 1000 * i, f) for i in range(3)], -1)
_sp = {}
def spring(x, hz, zeta, axis=0, hzrate=HZ):
    """second order follow of a signal: natural frequency hz, damping zeta. Starts at rest on the first value"""
    k = (round(hz, 4), round(zeta, 4), hzrate)
    if k not in _sp:
        w = 2 * np.pi * hz; d = cont2discrete(([w * w], [1, 2 * zeta * w, w * w]), 1 / hzrate, "bilinear"); _sp[k] = (np.atleast_1d(d[0].squeeze()), d[1])
    b, a = _sp[k]; x = np.moveaxis(np.asarray(x, float), axis, 0); zi = lfilter_zi(b, a); sh = x.shape; xx = x.reshape(sh[0], -1)
    y, _ = lfilter(b, a, xx, axis=0, zi=zi[:, None] * xx[:1]); return np.moveaxis(y.reshape(sh), 0, axis)
def smooth(x, sec, axis=0, hzrate=HZ):
    """zero-phase gaussian, sigma in seconds"""
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(np.asarray(x, float), sec * hzrate, axis=axis, mode="nearest")
def eul(yaw=0., pitch=0., roll=0.):
    """yaw about up (+ = turn left seen from above), pitch + = leaning forwards, roll + = leaning to the robot's right"""
    yaw, pitch, roll = np.broadcast_arrays(np.asarray(yaw, float), np.asarray(pitch, float), np.asarray(roll, float))
    return rz(yaw) @ rx(-pitch) @ ry(roll)
def look(d, roll=0.):
    """rotation whose +Y looks along d, up as near +Z as possible"""
    d = nrm(d); yaw = np.arctan2(-d[..., 0], d[..., 1]); el = np.arcsin(np.clip(d[..., 2], -1, 1)); return rz(yaw) @ rx(el) @ ry(np.broadcast_to(roll, yaw.shape))

# ---------- two-bone chains with a pure hinge (about local X) in the middle
def _chain(a, b, sgn):                       # sgn: +1 elbow (flex moves the end to +Y), -1 knee
    return dict(a=a, b=b, la=np.hypot(a[1], a[2]), lb=np.hypot(b[1], b[2]), x=a[0] + b[0], pa=np.arctan2(a[1], -a[2]), pb=np.arctan2(b[1], -b[2]), sgn=sgn)
LEG = {s: _chain(PV["shin_" + s] - PV["thigh_" + s], PV["foot_" + s] - PV["shin_" + s], -1) for s in "RL"}
ARM = {s: _chain(PV["forearm_" + s] - PV["upperarm_" + s], PV["hand_" + s] - PV["forearm_" + s], 1) for s in "RL"}
LEGMAX = LEG["R"]["la"] + LEG["R"]["lb"]; ARMMAX = ARM["R"]["la"] + ARM["R"]["lb"]
def hinge_ik(ch, start, end, hingex, lo=0.03, hi=2.6):
    """start, end world (n,3); hingex = wished world direction of the hinge axis. -> R of the first bone, flex angle, miss distance"""
    D = end - start; L = np.linalg.norm(D, axis=-1); r2 = np.maximum(L ** 2 - ch["x"] ** 2, 1e-6)
    c = (r2 - ch["la"] ** 2 - ch["lb"] ** 2) / (2 * ch["la"] * ch["lb"]); ang = np.arccos(np.clip(c, -1, 1))
    th = np.clip(ang - ch["sgn"] * (ch["pb"] - ch["pa"]), lo, hi)
    s = ch["sgn"] * th; v = ch["a"] + ap(rx(s), ch["b"])
    vh = nrm(v); X = np.array([1., 0, 0]); lx = nrm(X - dot(vh, X)[..., None] * vh); B0 = np.stack([lx, vh, np.cross(lx, vh)], -1)
    d = nrm(D); wx = nrm(hingex - dot(hingex, d)[..., None] * d); B1 = np.stack([wx, d, np.cross(wx, d)], -1)
    R = B1 @ tr(B0); miss = np.linalg.norm(start + ap(R, v) - end, axis=-1)
    return R, th, miss

# ---------- the foot on the ground
TP = {s: PV["toes_" + s] - PV["foot_" + s] for s in "RL"}
HP = np.array([0, S.SOLE["heel_y"] + 0.010, -0.075])
def plant(s, x, y, yaw, sink=0.004):
    """world matrix of a flat foot whose sole centre stands at x, y. Aligned to the soil under heel and ball."""
    n0 = np.array([0., 0, 1]); pts = np.array([(u, v) for u in (-0.03, 0.03) for v in (-0.05, 0.02, 0.09, 0.15)])
    c, si = np.cos(yaw), np.sin(yaw)
    wx = x + c * pts[:, 0] - si * pts[:, 1]; wy = y + si * pts[:, 0] + c * pts[:, 1]; wz = TR.height(wx, wy)
    A = np.column_stack([wx - x, wy - y, np.ones(8)]); q = np.linalg.lstsq(A, wz, rcond=None)[0]
    n = nrm(np.array([-q[0], -q[1], 1.0])); f = np.array([-si, c, 0]); f = nrm(f - n * (f @ n)); R = np.column_stack([np.cross(f, n), f, n])
    res = wz - A @ q; z = q[2] + max(res.max() - 0.012, 0) - sink
    p = np.array([x, y, z]) + R @ np.array([0, 0.010 - 0.045 + 0.045, 0.075])     # sole centre is under y = 0 of the rest pose, 0.01 in front of the ankle
    return R, p - R @ np.array([0, 0.020, 0])
def foot_pose(s, R0, p0, lift, toeup):
    """flat foot (R0, p0) rolled: lift = heel up, rolling over the toe joint; toeup = toes up, rolling on the heel. -> R, p, toe angle"""
    R = R0 @ rx(np.asarray(toeup) - np.asarray(lift)); tp = TP[s]; hw = p0 + ap(R0, HP); tw = p0 + ap(R0, tp)
    pl = tw - ap(R, np.broadcast_to(tp, R.shape[:-1])); ph = hw - ap(R, np.broadcast_to(HP, R.shape[:-1]))
    return R, np.where((np.asarray(lift) > np.asarray(toeup))[..., None], pl, ph)

# ---------- whole body from controls
class Pose(dict): pass
def fk(root, L):
    """root (n,3), L {part: (n,3,3)} local rotations, missing = identity -> (n, P, 3, 4)"""
    n = len(root); M = np.zeros((n, len(S.PARTS), 3, 4)); I = np.broadcast_to(np.eye(3), (n, 3, 3))
    for i, p in enumerate(S.PARTS):
        R = L.get(p, I); q = S.PARENT[p]
        if q is None: M[:, i, :, :3] = R; M[:, i, :, 3] = root
        else:
            j = S.INDEX[q]; M[:, i, :, :3] = M[:, j, :, :3] @ R; M[:, i, :, 3] = M[:, j, :, 3] + ap(M[:, j, :, :3], np.broadcast_to(PV[p] - PV[q], (n, 3)))
    return M
def fingers(L, s, curl, spread=None, thumb=None, n=None):
    """curl (n,4) index..little 0..1 (or larger), thumb (n,2): opposition, flex 0..1"""
    k = KS[s]; f = (0.95, 1.25, 0.8)
    for j, fn in enumerate(S.FINGERS[1:]):
        for i in range(3):
            R = ry(k * f[i] * curl[:, j])
            if i == 0 and spread is not None: R = rx((1.5 - j) * 0.16 * spread) @ R
            L[f"{fn}{i+1}_{s}"] = R
    ax = thumb_axis(k); fl = lambda a: fromvec(a[:, None] * ax); L["thumb1_" + s] = rz(k * 0.7 * thumb[:, 0]) @ fl(0.35 * thumb[:, 0]); L["thumb2_" + s] = fl(0.6 * thumb[:, 1]); L["thumb3_" + s] = fl(0.8 * thumb[:, 1])
def thumb_axis(k): return nrm(np.array([-0.744, 0.558 * k, 0.21 * k]))
def solve(C):
    """controls -> root, local rotations. C holds arrays over time:
    pel_p, pel_R, chest_R (world), head_R (world), foot_p_s, foot_R_s, knee_s (wished knee direction, world), toe_s (angle, + = toes bent up),
    hand_p_s (wrist, world), elbow_s (where the elbow points, world), hand_R_s (local at the wrist), curl_s (n,4), thumb_s (n,2), spread_s"""
    L = {}; n = len(C["pel_p"]); pp, PR = C["pel_p"], C["pel_R"]; CR = C["chest_R"]; L["pelvis"] = PR; L["chest"] = tr(PR) @ CR
    cp = pp + ap(PR, np.broadcast_to(PV["chest"] - PV["pelvis"], (n, 3))); miss = {}
    rel = tr(CR) @ C["head_R"]; half = slerp(np.eye(3), rel, np.full(n, 0.42)); L["neck"] = half; L["head"] = tr(half) @ rel
    for s in "RL":
        hip = pp + ap(PR, np.broadcast_to(PV["thigh_" + s] - PV["pelvis"], (n, 3)))
        K = C["knee_" + s]; D = C["foot_p_" + s] - hip; hx = np.cross(D, K)
        R, th, m = hinge_ik(LEG[s], hip, C["foot_p_" + s], hx, hi=2.68); miss["leg_" + s] = m
        L["thigh_" + s] = tr(PR) @ R; L["shin_" + s] = rx(-th); L["foot_" + s] = tr(R @ rx(-th)) @ C["foot_R_" + s]; L["toes_" + s] = rx(C["toe_" + s])
        sh = cp + ap(CR, np.broadcast_to(PV["upperarm_" + s] - PV["chest"], (n, 3)))
        E = C["elbow_" + s]; D = C["hand_p_" + s] - sh; ln = np.linalg.norm(D, axis=-1, keepdims=True); D = D * np.minimum(1, (ARMMAX - 0.006) / ln); D = D * np.maximum(1, 0.13 / np.linalg.norm(D, axis=-1, keepdims=True))
        R, th, m = hinge_ik(ARM[s], sh, sh + D, np.cross(D, -E), lo=0.05, hi=2.55); miss["arm_" + s] = np.maximum(ln[:, 0] - ARMMAX, 0)
        L["upperarm_" + s] = tr(CR) @ R; L["forearm_" + s] = rx(th); L["hand_" + s] = C["hand_R_" + s]
        if "hand_ww_" + s in C: L["hand_" + s] = slerp(C["hand_R_" + s], tr(R @ rx(th)) @ C["hand_W_" + s], C["hand_ww_" + s])
        if "grip_" + s in C: g = C["grip_" + s]; fingers(L, s, g[:, :4], g[:, 4], g[:, 5:7])
        else: fingers(L, s, C["curl_" + s], C.get("spread_" + s), C["thumb_" + s])
        if "rub_" + s in C:                                                       # index and thumb pads held together, sliding in a small circle
            import motion_hand as HA; q = HA.pinch(s, C["rub_" + s][:, 1]); w = C["rub_" + s][:, 0]
            for p in q: L[p] = slerp(L[p], q[p], w)
    return pp, L, miss

def clear_knees(C, m, r=0.040, sig=0.05): return clear_elbows(C, m, r, sig, legs=True)
def clear_elbows(C, m, r=0.040, sig=0.05, legs=False):
    """turns the elbows round the shoulder-wrist line where they would be inside the soil (samples m)"""
    i = np.where(m)[0]; pp = C["pel_p"][i]; n = len(i); cp = pp + ap(C["pel_R"][i], np.broadcast_to(PV["chest"] - PV["pelvis"], (n, 3))); dl = np.radians(np.arange(-165, 166, 5.)); cost0 = np.abs(dl) * .05
    for s in "RL":
        if legs: sh = pp + ap(C["pel_R"][i], np.broadcast_to(PV["thigh_" + s] - PV["pelvis"], (n, 3))); W, ch, key, hi = C["foot_p_" + s][i], LEG[s], "knee_", LEGMAX
        else: sh = cp + ap(C["chest_R"][i], np.broadcast_to(PV["upperarm_" + s] - PV["chest"], (n, 3))); W, ch, key, hi = C["hand_p_" + s][i], ARM[s], "elbow_", ARMMAX
        D = W - sh; Ln = np.clip(np.linalg.norm(D, axis=1), .13, hi - .006); d = nrm(D); la, lb = ch["la"], ch["lb"]; a = (la ** 2 - lb ** 2 + Ln ** 2) / (2 * Ln); rho = np.sqrt(np.maximum(la ** 2 - a ** 2, 0)); c = sh + d * a[:, None]
        E = C[key + s][i]; e = nrm(E - dot(E, d)[:, None] * d); g = np.cross(d, e); P = c[:, None] + rho[:, None, None] * (np.cos(dl)[None, :, None] * e[:, None] + np.sin(dl)[None, :, None] * g[:, None]); gap = P[..., 2] - TR.height(P[..., 0], P[..., 1]); cost = cost0 + 60 * np.maximum(r - gap, 0)
        # cheapest smooth path of turning angles through time
        tr_ = 1.2 * np.abs(dl[:, None] - dl[None]); K = np.zeros((n, len(dl)), int); acc = cost[0].copy()
        for k in range(1, n): q = acc[None] + tr_; K[k] = q.argmin(1); acc = q.min(1) + cost[k]
        j = np.zeros(n, int); j[-1] = acc.argmin()
        for k in range(n - 1, 0, -1): j[k - 1] = K[k, j[k]]
        an = smooth(dl[j], sig); w = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 12.); an = an * w; C[key + s][i] = np.cos(an)[:, None] * e + np.sin(an)[:, None] * g
    return C

def extract(M):
    """pose matrices (n,P,3,4) -> the same controls (for joining simulated and acted parts)"""
    I = S.INDEX; C = {}; g = lambda p: M[:, I[p]]; C["pel_p"] = g("pelvis")[:, :, 3].copy(); C["pel_R"] = g("pelvis")[:, :, :3].copy(); C["chest_R"] = g("chest")[:, :, :3].copy(); C["head_R"] = g("head")[:, :, :3].copy()
    for s in "RL":
        C["foot_p_" + s] = g("foot_" + s)[:, :, 3].copy(); C["foot_R_" + s] = g("foot_" + s)[:, :, :3].copy()
        # knee and elbow direction from the hinge axis, so that it is right for tightly folded limbs too
        C["knee_" + s] = nrm(np.cross(g("thigh_" + s)[:, :, 0], g("foot_" + s)[:, :, 3] - g("thigh_" + s)[:, :, 3])); C["elbow_" + s] = nrm(np.cross(g("hand_" + s)[:, :, 3] - g("upperarm_" + s)[:, :, 3], g("upperarm_" + s)[:, :, 0]))
        rel = tr(g("foot_" + s)[:, :, :3]) @ g("toes_" + s)[:, :, :3]; C["toe_" + s] = np.arctan2(rel[:, 2, 1], rel[:, 1, 1])
        C["hand_p_" + s] = g("hand_" + s)[:, :, 3].copy(); C["hand_R_" + s] = tr(g("forearm_" + s)[:, :, :3]) @ g("hand_" + s)[:, :, :3]
    return C

PHONE_FILE = "/work/grass/motion/phone_path.npy"
def phone_path(sec=.12):
    """the phone's position over the whole film at 120 Hz (n, 3), from the camera the lead made; None if there is no copy yet"""
    import os
    if not os.path.exists(PHONE_FILE): return None
    p = np.load(PHONE_FILE).astype(float); return smooth(np.stack([np.interp(TT, np.arange(len(p)) / FPS, p[:, c]) for c in range(3)], -1), sec)

# ---------- body volume: capsules for contact, pictures and stamps. part: (point a, point b, radius) in part-local metres
CAPS = {}
def _cap(p, a, b, r): CAPS.setdefault(p, []).append((np.array(a, float), np.array(b, float), r))
_cap("pelvis", (-0.028, 0, -0.012), (0.028, 0, -0.012), 0.058)                      # sizes measured by the lead on the finished model, coat included
_cap("chest", (-0.050, 0, 0.145), (0.050, 0, 0.145), 0.086); _cap("chest", (-0.045, 0, 0.085), (0.045, 0, 0.085), 0.070); _cap("chest", (0, 0, 0.0), (0, 0, 0.05), 0.045)
_cap("neck", (0, 0, 0), (0, 0.01, 0.075), 0.030)
_cap("head", (0, 0.0, 0.085), (0, 0.020, 0.075), 0.079)
for _s, _k in S.SIDES:
    o = lambda a, b: PV[b + "_" + _s] - PV[a + "_" + _s]
    _cap("thigh_" + _s, (0, 0, -0.03), (0, 0, -0.20), 0.054); _cap("thigh_" + _s, (0, 0, -0.20), o("thigh", "shin") * 0.97, 0.036)
    _cap("shin_" + _s, (0, 0.012, 0.004), (0, 0.004, -0.070), 0.030); _cap("shin_" + _s, (0, 0, -0.07), o("shin", "foot") * 0.95, 0.027)
    _cap("foot_" + _s, (0, -0.022, -0.045), (0, 0.095, -0.050), 0.029); _cap("toes_" + _s, (-0.022, 0.018, -0.006), (-0.018, 0.065, -0.006), 0.013); _cap("toes_" + _s, (0.022, 0.018, -0.006), (0.018, 0.065, -0.006), 0.013)
    _cap("upperarm_" + _s, (0, 0, 0), o("upperarm", "forearm") * 0.96, 0.034); _cap("forearm_" + _s, (0, 0, 0), o("forearm", "hand") * 0.95, 0.028)
    _cap("hand_" + _s, (0, -0.016, -0.035), (0, 0.018, -0.035), 0.022); _cap("hand_" + _s, (0, -0.016, -0.066), (0, 0.018, -0.066), 0.019)
    for fn in S.FINGERS[1:]:
        for i, l in enumerate(S.FINGER_LENGTH[fn]): _cap(f"{fn}{i+1}_{_s}", (0, 0, 0), (0, 0, -l), 0.0085 - 0.0008 * i)
    for i, v in enumerate((PV["thumb2_" + _s] - PV["thumb1_" + _s], PV["thumb3_" + _s] - PV["thumb2_" + _s], np.array([0, 0.008, -0.022]))): _cap(f"thumb{i+1}_{_s}", (0, 0, 0), v, 0.0095 - 0.0008 * i)
BIG = [p for p in CAPS if not any(p.startswith(f) for f in S.FINGERS)]
def cap_points(M, part, k=5):
    """points along the capsule axes -> (n, m, 3), radii (m,)"""
    A = M[:, S.INDEX[part]]; pts, rad = [], []
    for a, b, r in CAPS[part]:
        for u in np.linspace(0, 1, k): pts.append(a + (b - a) * u); rad.append(r)
    pts = np.array(pts); return np.einsum("nij,mj->nmi", A[:, :, :3], pts) + A[:, None, :, 3], np.array(rad), pts
def soil_gap(M, part, k=5):
    """distance of the capsule skin from the soil along the normal, (n, m); negative = inside the soil"""
    P, r, _ = cap_points(M, part, k); h = TR.height(P[..., 0], P[..., 1]); nz = TR.normal(P[..., 0], P[..., 1])[..., 2]
    return (P[..., 2] - h) * nz - r

def com(M):
    c = 0; m = 0
    for p in BIG:
        b = p.split("_")[0]; w = S.MASS[b]; q = np.mean([(a + bb) / 2 for a, bb, r in CAPS[p]], 0); A = M[:, S.INDEX[p]]; c = c + w * (ap(A[:, :, :3], np.broadcast_to(q, (len(M), 3))) + A[:, :, 3]); m += w
    return c / m
