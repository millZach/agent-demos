"""Shared numbers and shapes for Alice's clothes (numpy only)."""
import numpy as np
W = '/root/work/alice'
CACHE = W + '/cache/dress'
ASSET = W + '/assets'

ZW = -0.43          # waist height
YC = 0.085          # torso axis
WA, WB = 0.093, 0.076  # waist ellipse of the body

# ---------------------------------------------------------------- legs
HIP = {'L': np.array([0.052, 0.080, -0.555]), 'R': np.array([-0.052, 0.080, -0.555])}
THIGH, SHIN = 0.262, 0.262
# rest angles from straight down, forward (towards -Y) positive, degrees; and splay outwards
POSE = {'L': dict(th=58., sh=55., splay=8.0, toe=7., foot=-14.), 'R': dict(th=49., sh=45., splay=9.0, toe=11., foot=-20.)}


LOOP = 5.0     # seconds


BEH = 'billow'  # or 'fall': t = 0 is film second 28.5; weightless by 1.7, sudden drop at 4.5, lands sitting at 6.9
T_DROP, T_LAND, GROUND = 4.5, 6.9, -0.455      # GROUND: leaf surface below the eye, measured along world up while she leans back 45 degrees
LANDED = {'L': (49., 47., 8.), 'R': (45., 42., 9.)}


def leg_angles(side, t):
    a = _dangle(side, t)
    if BEH != 'fall': return a
    w = float(smooth(np.array(t), T_LAND - .75, T_LAND + .03)); return tuple(x * (1 - w) + y * w for x, y in zip(a, LANDED[side]))


def wind(t):
    """how much air moves the cloth, 1 = steady fall"""
    if BEH != 'fall': return 1.0
    s = lambda a, b: float(smooth(np.array(t), a, b)); return (1 - .45 * s(0, 1.7) + .75 * s(T_DROP, T_DROP + .2)) * (1 - .97 * s(T_LAND - .1, T_LAND + .5))


def _dangle(side, t):
    """slow dangling of the legs, t in seconds, repeats every LOOP seconds"""
    p = POSE[side]; w = 2 * np.pi / LOOP
    if side == 'L':
        return p['th'] + 1.6 * np.sin(w * t + 0.4), p['sh'] + 3.2 * np.sin(w * t - 0.5) + 0.7 * np.sin(2 * w * t), p['splay'] + 0.7 * np.sin(w * t + 1)
    return p['th'] + 1.6 * np.sin(w * t + 2.9), p['sh'] + 3.4 * np.sin(w * t + 2.1) + 0.7 * np.sin(2 * w * t + 1), p['splay'] + 0.7 * np.sin(w * t + 3)


def rotx(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def roty(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rotz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def leg_frames(side, t):
    """4x4 matrices for thigh (origin hip) and shin (origin knee); the bone runs along local -Z, front of leg = local -Y."""
    th, sh, sp = leg_angles(side, t)
    s = 1 if side == 'L' else -1
    r = np.radians
    out = []
    # forward lean: -Z axis turns towards -Y  => rotation about X by -angle
    Rt = roty(-s * r(sp)) @ rotx(-r(th))
    Rs = roty(-s * r(sp * 0.6)) @ rotx(-r(sh)) @ rotz(s * r(POSE[side]['toe']))
    knee = HIP[side] + Rt @ np.array([0, 0, -THIGH])
    for R, o in ((Rt, HIP[side]), (Rs, knee)):
        M = np.eye(4); M[:3, :3] = R; M[:3, 3] = o; out.append(M)
    return out


# ---------------------------------------------------------------- skirts
# phi = 0 front (-Y), pi/2 = her left (+X)
SIM = ('petti', 'skirt')      # the apron is shaped by formula on top of the simulated skirt
FILES = dict(skirt='skirt', apron='apron2', petti='petti')      # cache file endings. apron2: since the pockets went its point count differs, so the old file stays for blends that still load it
LAYERS = {
    'petti': dict(L=0.460, z0=-0.441, off=0.006, ctop=0.92, chem=2.72, span=1.0, nu=330, nv=56, folds=40, dpsi=0.),
    'skirt': dict(L=0.430, z0=-0.435, off=0.014, ctop=1.22, chem=2.70, span=1.0, nu=330, nv=52, folds=40, dpsi=3.),
    'apron': dict(L=0.328, z0=-0.430, off=0.022, ctop=0.37, chem=0.62, span=0.27, nu=84, nv=40, folds=12, dpsi=4.),
}


def smooth(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def waist(phi, off):
    a, b = WA + off, WB + off
    x = a * np.sin(phi); y = YC - b * np.cos(phi)
    nx = np.sin(phi) / a; ny = -np.cos(phi) / b
    l = np.hypot(nx, ny)
    return np.stack([x, y], -1), np.stack([nx / l, ny / l], -1)


_q = np.linspace(0, 14, 400)
_th = np.linspace(0, 2 * np.pi, 400, endpoint=False)
_rho = np.array([np.mean(np.sqrt(1 + (q * np.cos(_th)) ** 2)) for q in _q])


def layer_uv(d):
    nu, nv = d['nu'], d['nv']
    closed = d['span'] >= 1
    u = np.arange(nu) / (nu if closed else nu - 1)
    v = np.linspace(0, 1, nv)
    return u, v, closed


def fold_phase(u, folds, seed):
    r = np.random.RandomState(seed)
    ph = u * folds * 2 * np.pi
    for k in range(1, 9):
        ph = ph + r.uniform(-1, 1) * 1.6 / k ** 0.5 * np.sin(2 * np.pi * k * u + r.uniform(0, 6.28))
    return ph


def start_shape(name):
    """[nv, nu, 3] the swelled bell with folds that hold the full cloth width"""
    d = LAYERS[name]; u, v, closed = layer_uv(d)
    phi = (u - 0.5) * 2 * np.pi * d['span'] if not closed else u * 2 * np.pi
    w2, n2 = waist(phi, d['off'])
    front = smooth(np.cos(phi), 0.25, 0.95)
    s = v * d['L']; ds = s[1] - s[0]
    D = np.zeros_like(phi); Z = np.zeros_like(phi); P = np.zeros((d['nv'], d['nu'], 3))
    ph = fold_phase(u, d['folds'], 3)
    for j in range(d['nv']):
        f = v[j]
        side = np.radians(74 + d['dpsi'] - 66 * f ** 0.8)
        fr = np.radians(60 + d['dpsi'] - 16 * f)
        psi = side * (1 - front) + fr * front
        if j:
            D = D + np.sin(psi) * ds; Z = Z + np.cos(psi) * ds
        base = w2 + n2 * D[:, None]
        nxt = np.roll(base, -1, 0) if closed else np.vstack([base[1:], base[-1:]])
        per = np.linalg.norm(nxt - base, axis=1).sum()
        C = d['ctop'] + (d['chem'] - d['ctop']) * f
        ratio = max(1.0, C / per)
        q = np.interp(ratio, _rho, _q)
        k = d['folds'] * 2 * np.pi / per
        A = q / k * (0.45 + 0.55 * smooth(f, 0.0, 0.09))
        wob = np.sin(ph + 0.5 * f * np.sin(u * 2 * np.pi * 5)) * A
        lift = smooth(f, 0.0, 0.12)
        P[j, :, :2] = base + n2 * wob[:, None]
        P[j, :, 2] = d['z0'] - Z + wob * np.sin(psi) * 0.35 * lift
    return P


def rest_shape(name):
    d = LAYERS[name]; u, v, closed = layer_uv(d)
    phi = (u - 0.5) * 2 * np.pi * d['span'] if not closed else u * 2 * np.pi
    C = (d['ctop'] + (d['chem'] - d['ctop']) * v) / d['span'] / (2 * np.pi)
    ds = d['L'] / (d['nv'] - 1)
    z = -np.concatenate([[0], np.cumsum(np.sqrt(np.maximum(ds ** 2 - np.diff(C) ** 2, 1e-10)))])
    P = np.zeros((d['nv'], d['nu'], 3))
    P[..., 0] = C[:, None] * np.sin(phi); P[..., 1] = YC - C[:, None] * np.cos(phi); P[..., 2] = (d['z0'] + z)[:, None]
    return P


def grid_faces(nu, nv, closed, base=0):
    j, i = np.meshgrid(np.arange(nv - 1), np.arange(nu if closed else nu - 1), indexing='ij')
    i2 = (i + 1) % nu
    # normals outward (phi grows from -Y towards +X, v downwards)
    return (np.stack([j * nu + i, (j + 1) * nu + i, (j + 1) * nu + i2, j * nu + i2], -1).reshape(-1, 4) + base)


# ---------------------------------------------------------------- torso
TORSO = [  # z, a(x), b(y), y centre
    (-0.105, 0.040, 0.042, 0.100), (-0.135, 0.046, 0.047, 0.098), (-0.155, 0.075, 0.055, 0.096), (-0.172, 0.112, 0.062, 0.094),
    (-0.195, 0.124, 0.070, 0.092), (-0.24, 0.112, 0.078, 0.088), (-0.29, 0.105, 0.080, 0.086), (-0.35, 0.098, 0.078, 0.085),
    (-0.43, 0.093, 0.076, 0.085), (-0.49, 0.106, 0.083, 0.087), (-0.545, 0.116, 0.090, 0.088), (-0.59, 0.108, 0.084, 0.085), (-0.62, 0.07, 0.06, 0.08)]


def torso_at(z):
    T = np.array(TORSO)[::-1]
    return [np.interp(z, T[:, 0], T[:, k]) for k in (1, 2, 3)]


ARM = {s: dict(sh=np.array([k * 0.112, 0.092, -0.190]), el=np.array([k * 0.285, 0.085, -0.318]), wr=np.array([k * 0.440, -0.03, -0.350]))
       for s, k in (('L', 1), ('R', -1))}
