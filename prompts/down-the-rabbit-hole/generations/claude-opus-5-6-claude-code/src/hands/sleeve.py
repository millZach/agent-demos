"""The whole sleeve, wrist to shoulder, in hand-local metres on a straight arm. sleeve_sim.py turns the plain tube into cloth and writes
cache/hands/sleeve_sim_<side>.npz; make() uses that when it exists."""
import numpy as np, os
NT_ = 128; LF, LU = .205, .245; Y0 = .001; CUFF = .021               # Y0: where the cuff edge sits (0 = wrist crease)
SS = [0, .05, .11, .19, .23, .33, .44, .475]
RX = [.0280, .0330, .0365, .0400, .0405, .0420, .0440, .0440]; RZ = [.0235, .0290, .0330, .0370, .0375, .0395, .0420, .0420]


def smst(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def rows():
    """(distance along the arm from the cuff edge, radial inset, is cuff)"""
    inner = [(s, -.0017, 1) for s in (.018, .012, .006, .0022)]; rim = [(.0005, -.0013, 1), (0., -.0006, 1), (.0004, -.0001, 1)]
    outer = [(s, 0., 1) for s in (.0018, .005, .0085, .012, .0155, .0185, CUFF - .0006)] + [(CUFF, -.0010, 1)]
    d = np.linspace(0, 1, 138)[1:]; body = [(CUFF + s, 0., 0) for s in (.470 - CUFF) * (d * .86 + .14 * d ** 2)]
    return np.array(inner + rim + outer + body)


def tube(side, gathered=True):
    R = rows(); th = np.linspace(0, 2 * np.pi, NT_, endpoint=False); S, T = np.meshgrid(R[:, 0], th, indexing='ij'); dr = R[:, 1][:, None]; cf = R[:, 2][:, None] > 0; o = S - CUFF
    r = np.random.default_rng(5 if side == 'R' else 6); rx = np.where(cf, .0232 + .0008 * S / CUFF, np.interp(S, SS, RX)); rz = np.where(cf, .0190 + .0008 * S / CUFF, np.interp(S, SS, RZ))
    k = smst(o / .030); rx = np.where(cf, rx, .0240 * (1 - k) + rx * k); rz = np.where(cf, rz, .0198 * (1 - k) + rz * k); g = 0
    for q in range(5): g = g + r.uniform(.5, 1) * np.cos(r.integers(13, 27) * T + r.uniform(0, 6) + 14 * S * r.uniform(-1, 1))
    f = np.where(cf, 0, .0012 * g * np.exp(-np.maximum(o, 0) / .030) * smst(o / .004))
    for q in range(5): f = f + np.where(cf, 0, .0013 * r.uniform(.6, 1.2) * np.cos(r.integers(2, 6) * T + r.uniform(0, 6) + r.uniform(20, 50) * S) * smst(o / .05))
    x = (rx + f + dr) * np.sin(T); z = (rz + f + dr) * np.cos(T); n = len(R)
    i = np.arange(n * NT_).reshape(n, NT_); j = np.roll(i, -1, 1); F = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    v = np.stack([x, Y0 - S, z], -1).reshape(-1, 3); arc = np.where(R[:, 2] > 0, .138, .262); uv = np.column_stack([(T / (2 * np.pi) * arc[:, None]).ravel(), S.ravel() + (np.broadcast_to(dr, S.shape).ravel() < -.0005) * .05])
    q = F[len(F) - 5]; nn = np.cross(v[q[1]] - v[q[0]], v[q[3]] - v[q[0]])
    if nn[0] * v[q[0], 0] + nn[2] * v[q[0], 2] < 0: F = F[:, ::-1]
    return dict(v=v, f=F, uv=uv, s=S.ravel(), cuff=(np.broadcast_to(cf, S.shape)).ravel(), shape=S.shape)


def button():
    """cloth covered button, 9.5 mm, on the little finger side of the cuff"""
    pr = [(0, .0030), (.0018, .0029), (.0032, .0025), (.0042, .0018), (.0047, .0009), (.0046, .0002), (.0036, -.0004)]; m = 28; V = [(0, 0, pr[0][1])]; F = []
    for r, h in pr[1:]:
        for k in range(m): a = 2 * np.pi * k / m; V.append((r * np.cos(a), r * np.sin(a), h + .00012 * np.sin(5 * a) * (r > .003)))
    for k in range(m): F.append([0, 1 + k, 1 + (k + 1) % m, 1 + (k + 1) % m])
    for q in range(len(pr) - 2):
        for k in range(m): a = 1 + q * m; F.append([a + k, a + m + k, a + m + (k + 1) % m, a + (k + 1) % m])
    return np.array(V), np.array(F)


def make(H, side, W):
    A = H.A[1]; p = W + 'sleeve_sim_%s.npz' % side; t = tube(side); v = t['v']; f = t['f']; uv = t['uv']; s = t['s']; keys = []; amp = []; nv = len(v)
    if os.path.exists(p) and len(np.load(p)['v']) == nv:
        d = np.load(p); v = d['v'].astype(float); keys = [k.astype(float) for k in d['keys']]; amp = d['amp']
    bv, bf = button(); a = np.radians(118); nrm = np.array([np.sin(a), 0, np.cos(a)]); y = np.array([0, 1., 0]); x = np.cross(y, nrm); c = np.array([.0236 * np.sin(a), Y0 - .0105, .0194 * np.cos(a)])
    tilt = nrm + .06 * y; tilt /= np.linalg.norm(tilt); bv = c + bv[:, :1] * x + bv[:, 1:2] * y + bv[:, 2:] * tilt; q = bf[60]
    if np.cross(bv[q[1]] - bv[q[0]], bv[q[3]] - bv[q[0]]) @ nrm < 0: bf = bf[:, ::-1]
    v = np.vstack([v, bv]); bs = np.full(len(bv), .0105); s = np.r_[s, bs]; uv = np.vstack([uv, np.column_stack([bv @ x, bv @ y]) + .4]); keys = [np.vstack([k, np.zeros_like(bv)]) for k in keys]
    f = f.tolist() + [[int(x) for x in dict.fromkeys(q)] for q in (bf + nv).tolist()]
    w = np.zeros((len(v), len(H.names))); hd = .30 * smst(1 - s / .024); k1 = smst((s - .055) / .09); k2 = smst((s - (LF - .045)) / .09)
    w[:, 3] = hd; w[:, 2] = (1 - hd) * (1 - k1); w[:, 1] = (1 - hd) * k1 * (1 - k2); w[:, 0] = (1 - hd) * k1 * k2
    soil = np.where(s < CUFF, .35 * np.exp(-s / .005), 0.) + .25 * np.exp(-((s - LF) / .03) ** 2)
    return dict(v=v @ A.T, f=f, uv=uv, w=w, keys=[k @ A.T for k in keys], amp=amp, soil=soil)
