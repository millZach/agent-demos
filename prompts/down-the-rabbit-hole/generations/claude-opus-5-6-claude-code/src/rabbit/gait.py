"""RBT: path, steps, skeleton and secondary motion of the White Rabbit. numpy only. Passage coordinates, metres; local rest frame: +x right, +y forward, +z up."""
import numpy as np
FPS = 60; F0, F1 = 2220, 2380; SUB = 4; WARM = 30          # film frames of the cache, sub-steps per frame, warm-up frames
S = 1.255                                                     # size of the whole animal against the rest sketch below
FL = np.load('/root/work/alice/cache/rabbit/floor.npz')


def floor(x, y):
    xs, ys, H = FL['xs'], FL['ys'], FL['H']; i = np.clip((np.asarray(x) - xs[0]) / .02, 0, len(xs) - 1.001); j = np.clip((np.asarray(y) - ys[0]) / .02, 0, len(ys) - 1.001)
    a, b = i.astype(int), j.astype(int); u, v = i - a, j - b
    return (H[b, a] * (1 - u) + H[b, a + 1] * u) * (1 - v) + (H[b + 1, a] * (1 - u) + H[b + 1, a + 1] * u) * v


def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def nrm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def aframe(d, side):
    y = d / np.linalg.norm(d); x = side - y * (side @ y); x /= np.linalg.norm(x); return np.stack([x, y, np.cross(x, y)], 1)


def mat(R, t): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M


# ---------- rest skeleton (before the scale S) ----------
J = dict(pelvis=(0, 0, .190), lumbar=(0, .006, .236), chest=(0, .028, .296), neck=(0, .074, .354), head=(0, .098, .382))
LEG = dict(hip=(.043, .002, .186), knee=(.049, .046, .100), hock=(.048, -.013, -.013), ball=(.047, .030, -.095), toe=(.047, .072, -.099))
ARM = dict(sh=(.043, .068, .340), el=(.071, .040, .290), wr=(.088, .090, .272), tip=(.092, .112, .270))
HK = 1.16; HP0 = np.array((0, .108, .404)); HP1 = np.array((0, .098, .382))      # the head is sketched at one size, then set on the neck larger
EAR0 = HP1 + HK * (np.array((.0135, .100, .452)) - HP0); EARL = .172; NE = 6; EAR_TILT = np.radians(33); EAR_OUT = np.radians(15)
TAIL0 = np.array((.030, -.064, .246)); TAILL = .090; NT_ = 5
BONES = ['pelvis', 'lumbar', 'chest', 'neck', 'head']
for s_ in 'LR': BONES += [f'thigh{s_}', f'shin{s_}', f'meta{s_}', f'toes{s_}', f'upper{s_}', f'fore{s_}', f'paw{s_}'] + [f'ear{s_}{i}' for i in range(NE)] + [f'ct{s_}{i}' for i in range(NT_)]
BONES += ['scut']; BI = {b: i for i, b in enumerate(BONES)}; NB = len(BONES)
SG = {'L': -1., 'R': 1.}


def mir(p, s): return np.array(p, float) * [SG[s], 1, 1]


def ear_dir(s): return nrm(np.array([SG[s] * np.sin(EAR_OUT), -np.sin(EAR_TILT) * np.cos(EAR_OUT), np.cos(EAR_TILT) * np.cos(EAR_OUT)]))


def rest():
    M = {b: mat(np.eye(3), np.array(J[b])) for b in ('pelvis', 'lumbar', 'chest', 'neck', 'head')}; M['scut'] = mat(np.eye(3), (0, -.066, .206)); X = np.array([1., 0, 0])
    for s in 'LR':
        p = {k: mir(v, s) for k, v in LEG.items()}
        for b, a, c in (('thigh', 'hip', 'knee'), ('shin', 'knee', 'hock'), ('meta', 'hock', 'ball'), ('toes', 'ball', 'toe')): M[b + s] = mat(aframe(p[c] - p[a], X), p[a])
        p = {k: mir(v, s) for k, v in ARM.items()}
        for b, a, c in (('upper', 'sh', 'el'), ('fore', 'el', 'wr'), ('paw', 'wr', 'tip')): M[b + s] = mat(aframe(p[c] - p[a], X), p[a])
        d = ear_dir(s); R = aframe(d, X)
        for i in range(NE): M[f'ear{s}{i}'] = mat(R, mir(EAR0, s) + d * EARL * i / NE)
        for i in range(NT_): M[f'ct{s}{i}'] = mat(np.eye(3), mir(TAIL0, s) + np.array([0, 0, -1.]) * TAILL * i / NT_)
    return M


# ---------- path: heading as a function of the way run, then positions ----------
def path():
    ds = .002; s = np.arange(-2.2, 11.5, ds); y_turn = 6.27          # way run when the turn begins
    psi = np.radians(1.2 + 3.6 * np.sin(np.clip((s + .4) / 7.6, 0, 1) * np.pi * .8) + 1.3 * np.sin(s * 1.1 + .6)); w = ss(y_turn, y_turn + 1.62, s); psi = psi * (1 - w) + np.radians(91) * w
    x = np.cumsum(np.sin(psi)) * ds; y = np.cumsum(np.cos(psi)) * ds; i = np.argmin(abs(s)); x += -.15 - x[i]; y += 7.40 - y[i]
    k = np.gradient(psi, ds); return s, x, y, psi, k


def run():
    dt = 1 / FPS / SUB; n = (F1 - F0 + WARM) * SUB + 1; fr = F0 - WARM + np.arange(n) / SUB; t = (fr - F0) / FPS
    sp, X, Y, PSI, K = path()
    # speed: a hurry that is never quite even; a little slower into the corner
    v = 3.36 + .10 * np.sin(t * 5.1 + 1) + .07 * np.sin(t * 9.7); v = v - .34 * ss(1.95, 2.2, t) + .22 * ss(2.42, 2.6, t); s = np.cumsum(v) * dt; s -= np.interp(0, t, s)
    # steps: middle of each stance
    r = np.random.default_rng(5); tm = [-.62]; amp = []; k = 0
    while tm[-1] < t[-1] + .6:
        P = .202 * (1 + (.035 if k % 2 else -.035) + r.normal() * .022); u = (tm[-1] + .1 - 2.0) / .45
        if 0 < u < 1: P *= .86                                     # short quick steps to get round the corner
        tm.append(tm[-1] + P); amp.append(1 + r.normal() * .10 + (.09 if k % 2 else -.09)); k += 1
    tm = np.array(tm); amp = np.array(amp); Ds = .080                       # time a foot stays on the floor
    ph = np.interp(t, tm, np.arange(len(tm))); ki = np.clip(ph.astype(int), 0, len(amp) - 1); fp = ph - ph.astype(int)
    f_ = lambda q: np.interp(q, sp, X)
    px, py, psi, kap = [np.interp(s, sp, q) for q in (X, Y, PSI, K)]; g = lambda a, sig: np.convolve(np.pad(a, 200, mode='edge'), (lambda w: w / w.sum())(np.exp(-.5 * (np.arange(-200, 201) * dt / sig) ** 2)), 'valid')
    inside = np.abs(px) < 1.42; fz = floor(np.clip(px, -1.4, 1.4), py); gz = g(fz, .05)
    roll = g(np.radians(27) * np.clip(kap * v * v / 11., -1, 1), .045)                  # leans into the corner
    sidev = np.stack([np.cos(psi), -np.sin(psi), 0 * psi], 1); fwd = np.stack([np.sin(psi), np.cos(psi), 0 * psi], 1)      # right, forward
    # vertical: spring on the leg in stance, thrown in between
    bounce = (.5 - .5 * np.cos(2 * np.pi * fp)) ** .85 * .034 * amp[ki]; bounce = g(bounce, .006)
    side = np.where(ki % 2 == 0, -1., 1.); sw = g(side * np.cos(np.pi * np.clip(abs(fp - 0) * 0, 0, 1)), .045)        # which leg carries: -1 left, +1 right (smooth)
    carry = np.cos(np.pi * ph)                                      # +1 at the middle of a left stance (even steps), -1 right
    legx = -carry
    pel = np.stack([px, py, gz], 1) + sidev * (legx * .009 + np.sin(roll) * .20)[:, None]; pel[:, 2] += .190 * S * (np.cos(roll) * .5 + .5) - .030 + bounce
    pel += fwd * (.006 * np.sin(2 * np.pi * fp))[:, None]
    rs = rest(); M = np.zeros((n, NB, 4, 4)); M[:] = np.eye(4); RT = {k: v.copy() for k, v in rs.items()}
    for v_ in RT.values(): v_[:3, 3] *= S
    # glance over the left shoulder at 38.3 s
    ft = fr; gl = ss(2286, 2295, ft) * (1 - ss(2303, 2313, ft)); gl2 = ss(2283, 2294, ft) * (1 - ss(2304, 2316, ft))
    wob = lambda a, b, c: np.sin(t * a + b) * c
    lean = np.radians(-5.0 - 3.2 * np.cos(2 * np.pi * (fp - .10)) + 0) + wob(3.1, .4, .02)
    hipyaw = .15 * np.sin(np.pi * ph + np.pi / 2 * 0); hipyaw = g(np.interp(t, t, .15 * np.sin(np.pi * (ph + .5) + np.pi / 2)), .01)
    hiproll = .085 * carry
    psi_h = np.interp(t + .07, t, psi)                              # the head looks into the corner first
    order = ('pelvis', 'lumbar', 'chest', 'neck', 'head'); par = {'lumbar': 'pelvis', 'chest': 'lumbar', 'neck': 'chest', 'head': 'neck', 'scut': 'pelvis'}
    G = {}
    Rrel = {}
    dy = psi_h - psi
    for i in range(n):
        B = rz(-psi[i]) @ ry(roll[i]); G_ = {}
        c2 = np.cos(2 * np.pi * (fp[i] - .16)); c3 = np.cos(2 * np.pi * (fp[i] - .24))
        R = {'pelvis': B @ rz(hipyaw[i]) @ ry(hiproll[i]) @ rx(lean[i]), 'lumbar': rz(-.8 * hipyaw[i] - .2 * dy[i]) @ ry(-.7 * hiproll[i]) @ rx(-.030 * c2), 'chest': rz(-.9 * hipyaw[i] - .2 * dy[i] + .14 * gl2[i]) @ ry(-.8 * hiproll[i]) @ rx(-.035 * c2),
             'neck': rz(.3 * hipyaw[i] - .3 * dy[i] + .42 * gl2[i]) @ ry(-.4 * roll[i]) @ rx(.055 * c2 + .03), 'head': rz(.3 * hipyaw[i] - .3 * dy[i] + 1.18 * gl[i]) @ ry(-.35 * roll[i] + .10 * gl[i] + .03 * np.sin(t[i] * 4.3)) @ rx(.075 * c3 + .06 + .05 * np.sin(t[i] * 6.1))}
        P_ = {'pelvis': pel[i]}; Q = {'pelvis': R['pelvis']}
        for b in order[1:]: a = par[b]; Q[b] = Q[a] @ R[b]; P_[b] = P_[a] + Q[a] @ (RT[b][:3, 3] - RT[a][:3, 3])
        for b in order: M[i, BI[b]] = mat(Q[b], P_[b])
        M[i, BI['scut']] = mat(Q['pelvis'] @ rx(.16 * np.cos(2 * np.pi * (fp[i] - .3)) - .15), pel[i] + Q['pelvis'] @ (RT['scut'][:3, 3] - RT['pelvis'][:3, 3]))
    pt = lambda i, b, p: M[i, BI[b]][:3, :3] @ (np.array(p) * S - RT[b][:3, 3]) + M[i, BI[b]][:3, 3]

    # ---------- legs ----------
    LT = np.linalg.norm; L1 = LT(np.subtract(LEG['knee'], LEG['hip'])) * S; L2 = LT(np.subtract(LEG['hock'], LEG['knee'])) * S; L3 = LT(np.subtract(LEG['ball'], LEG['hock'])) * S
    over = 0; fold = []; plants = {'L': [], 'R': []}; BALLH = .0150 * S; contact = np.zeros((n, 2), bool); ballw = np.zeros((n, 2, 3))
    hipc = np.stack([px, py, gz], 1) + sidev * (np.sin(roll) * .10)[:, None]
    for si, s1 in enumerate('LR'):
        ks = np.arange(0 if s1 == 'L' else 1, len(tm) - 1, 2)
        pl = []
        for k in ks:
            q = np.interp(tm[k], t, s, left=np.nan, right=np.nan)
            if np.isnan(q): q = np.interp(tm[k], [t[0], t[-1]], [s[0], s[-1]])
            h = np.interp(q, sp, PSI); F = np.array([np.sin(h), np.cos(h), 0]); Sd = np.array([np.cos(h), -np.sin(h), 0]); rl = np.interp(tm[k], t, roll)
            b = np.array([np.interp(q, sp, X), np.interp(q, sp, Y), 0]) + F * (-.018) + Sd * (SG[s1] * .029 - np.sin(rl) * .03); b[2] = floor(np.clip(b[0], -1.4, 1.4), b[1]) + BALLH
            pl.append((tm[k] - Ds / 2, tm[k] + Ds / 2, b, h))
        plants[s1] = pl; T0 = np.array([p[0] for p in pl])
        U_ = np.array([0, .16, .40, .64, .86, 1.]); FW = [None, -.215, -.115, .060, .128, None]; UP = [None, .070, .076, .044, .032, None]; AN = np.radians([98, 118, 100, 44, 28, 27]); TO = np.radians([-30, -96, -82, -26, 2, 6])
        for i in range(n):
            j = int(np.clip(np.searchsorted(T0, t[i], 'right') - 1, 0, len(pl) - 2)); a0, a1, b0, h0 = pl[j]; c0, c1, b1, h1 = pl[j + 1]; hd = fwd[i]; sd = sidev[i]
            if t[i] <= a1 + 1e-9:
                u = np.clip((t[i] - a0) / (a1 - a0), 0, 1); T = b0.copy(); an = np.radians(np.interp(u, [0, .35, .7, 1], [27, 34, 62, 98])); to = np.radians(np.interp(u, [0, .15, .75, 1], [6, 0, 0, -30])); contact[i, si] = True; hd = np.array([np.sin(h0), np.cos(h0), 0]); T[2] += .012 * S * ss(.75, 1, u)
            else:
                u = (t[i] - a1) / (c0 - a1); o = hipc[i]; e0 = b0 + [0, 0, .012 * S] - np.array([np.interp(a1, t, hipc[:, q]) for q in range(3)]); e1 = b1 - np.array([np.interp(c0, t, hipc[:, q]) for q in range(3)])
                hh0, hh1 = np.interp([a1, c0], t, psi); f0 = e0 @ [np.sin(hh0), np.cos(hh0), 0]; f1 = e1 @ [np.sin(hh1), np.cos(hh1), 0]; l0 = e0 @ [np.cos(hh0), -np.sin(hh0), 0]; l1 = e1 @ [np.cos(hh1), -np.sin(hh1), 0]
                f = np.array([f0] + [q * S for q in FW[1:-1]] + [f1]); z = np.array([e0[2]] + [q * S for q in UP[1:-1]] + [e1[2]]); mm = lambda a, m0, m1: herm(U_, a, u, m0, m1)
                T = o + hd * mm(f, -.75, -.55) + sd * ((l0 * (1 - u) + l1 * u) + SG[s1] * .007 * np.sin(np.pi * u)); T[2] = o[2] + mm(z, .5, -.35); an = herm(U_, AN, u, 1.5, 0); to = herm(U_, TO, u, -2.5, 0); T[2] = max(T[2], gz[i] + BALLH * .9)
            ballw[i, si] = T; up = np.array([0, 0, 1.]) + sd * np.sin(roll[i]) * .8; up /= LT(up)
            A = T + L3 * (-np.cos(an) * hd + np.sin(an) * up); H = pt(i, 'pelvis', mir(LEG['hip'], s1)); D = A - H; dl = LT(D); mx = (L1 + L2) * .992
            if not contact[i, si]:              # the shank never folds tighter than a rabbit's can: the foot gives way instead
                q = .092 * S - dl; q = .5 * (q + np.sqrt(q * q + (.014 * S) ** 2)) * ss(0, .22, u) * (1 - ss(.80, 1., u)); sh = nrm(D + np.array([0, 0, -.05 * S])) * q; T = T + sh; T[2] = max(T[2], gz[i] + BALLH * 1.0); A = T + L3 * (-np.cos(an) * hd + np.sin(an) * up); ballw[i, si] = T; D = A - H; dl = LT(D)
            if dl > mx: over = max(over, dl - mx)
            fold.append((dl / S, fr[i]))
            dc = min(dl, mx); ca = (L1 * L1 + dc * dc - L2 * L2) / (2 * L1 * dc); ca = np.clip(ca, -1, 1); d = D / dl; sr = nrm(sd - up * (sd @ up)); pole = nrm(np.cross(sr, d)) + sr * SG[s1] * .10; pole = nrm(pole - d * (pole @ d)); Kn = H + d * L1 * ca + pole * L1 * np.sqrt(1 - ca * ca)
            X_ = sd * 1.0 + 0
            for b, p, q in (('thigh', H, Kn), ('shin', Kn, A), ('meta', A, T)): M[i, BI[b + s1]] = mat(aframe(q - p, X_), p)
            M[i, BI['toes' + s1]] = mat(aframe(np.cos(to) * hd + np.sin(to) * up, sd), T)
    # ---------- arms ----------
    A1 = LT(np.subtract(ARM['el'], ARM['sh'])) * S; A2 = LT(np.subtract(ARM['wr'], ARM['el'])) * S; hand = np.zeros((n, 3))
    for i in range(n):
        for s1 in 'LR':
            C = M[i, BI['chest']]; H = pt(i, 'chest', mir(ARM['sh'], s1)); c = np.cos(np.pi * ph[i] - (.35 if s1 == 'L' else .35)); z2 = np.cos(2 * np.pi * (fp[i] - .22))
            rn = ss(2334, 2345, fr[i])          # round the corner the lantern goes ahead, so that the body does not hide it
            if s1 == 'L': w = np.array([-.122 + .060 * rn, .146 + .036 * rn + .006 * c, .288 + .010 * rn - .005 * z2])                         # lantern paw, held out to the side
            else: w = np.array([.074 + .006 * c, .112 - .032 * c, .300 + .012 * c - .005 * z2])
            W = pt(i, 'chest', w)
            if s1 == 'L': yw = rz(-psi[i]) @ ry(roll[i] * .7); W = .45 * W + .55 * (np.array([*pel[i][:2], 0]) + yw @ (np.array([-.122 + .060 * rn, .142 + .036 * rn, 0]) * S) + [0, 0, gz[i] + .285 * S - .012 + .55 * bounce[i]])
            D = W - H; dl = min(LT(D), (A1 + A2) * .985); d = nrm(D); W = H + d * dl; ca = np.clip((A1 * A1 + dl * dl - A2 * A2) / (2 * A1 * dl), -1, 1); sd = C[:3, 0]; pole = -.7 * C[:3, 1] - .6 * C[:3, 2] + sd * SG[s1] * .55; pole = nrm(pole - d * (pole @ d)); E = H + d * A1 * ca + pole * A1 * np.sqrt(1 - ca * ca)
            for b, p, q in (('upper', H, E), ('fore', E, W)): M[i, BI[b + s1]] = mat(aframe(q - p, sd), p)
            pd = nrm(W - E) + (np.array([0, 0, -.35]) if s1 == 'L' else 0); M[i, BI['paw' + s1]] = mat(aframe(pd, sd), W)
            if s1 == 'L': hand[i] = W + nrm(pd) * .014 * S
    # ---------- ears: a bent spring each, driven by what the head does ----------
    def acc(p): a = np.gradient(np.gradient(p, dt, axis=0), dt, axis=0); return np.stack([g(a[:, q], .008) for q in range(3)], 1) if a.ndim == 2 else g(a, .008)
    hp = np.stack([pt(i, 'head', EAR0 * [0, 1, 1]) for i in range(n)]); ah = acc(hp); HR = M[:, BI['head'], :3, :3]; loc = np.einsum('nji,nj->ni', HR, ah)
    yawh = np.unwrap(np.arctan2(HR[:, 1, 0], HR[:, 0, 0])); ya = acc(yawh); bend = {}
    for s1, w0, z0, p0 in (('L', 2 * np.pi * 3.0, .24, .10), ('R', 2 * np.pi * 3.45, .27, .20)):
        nv = np.array([0, np.cos(EAR_TILT), np.sin(EAR_TILT)]); dr = (loc @ nv) / .105; dl_ = loc[:, 0] / .13 + ya * np.sin(EAR_TILT) * .75; p, q, vp, vq = p0, 0, 0, 0; o = np.zeros((n, 2))
        for i in range(n):
            for _ in range(2):
                h = dt / 2; vp += h * (-w0 * w0 * (p - p0) - 2 * z0 * w0 * vp + dr[i] * 1.45); vq += h * (-(w0 * 1.25) ** 2 * q - 2 * .3 * w0 * vq - dl_[i] * .8 * (1 if 1 else 0)); p += h * vp; q += h * vq
            o[i] = np.clip(p, -.45, .95), np.clip(q, -.8, .8)
        bend[s1] = o; prof = np.array([.10, .16, .20, .22, .18, .14]) * 1.25; d0 = ear_dir(s1); R0 = RT[f'ear{s1}0'][:3, :3]
        for i in range(n):
            Q = HR[i] @ R0; P = pt(i, 'head', mir(EAR0, s1))
            for j in range(NE):
                Q = Q @ rx(o[i, 0] * prof[j]) @ rz(-o[i, 1] * prof[j])          # local: +y along the ear, x to the right; rx+ bends the tip backwards
                M[i, BI[f'ear{s1}{j}']] = mat(Q, P); P = P + Q[:, 1] * EARL * S / NE
    # ---------- coat tails ----------
    ap = acc(np.stack([pt(i, 'pelvis', (0, -.06, .23)) for i in range(n)])); flap = {}
    for s1, w0, si in (('L', 2 * np.pi * 2.7, 0), ('R', 2 * np.pi * 3.05, 1)):
        ext = np.array([(ballw[i, si] - pel[i]) @ -fwd[i] for i in range(n)]); push = .55 * ss(.06, .22, ext / S); p = .4; vp = 0; o = np.zeros(n)
        lat = np.zeros(n); q = vq = 0; al = np.einsum('ij,ij->i', ap, sidev)
        for i in range(n):
            tgt = .30 + push[i]; vp += dt * (-w0 * w0 * (p - tgt) - 2 * .30 * w0 * vp - ap[i, 2] / .10 * .95); p += dt * vp
            if p < .06: p = .06; vp = max(vp, 0) * .3
            vq += dt * (-(w0 * 1.1) ** 2 * q - .6 * w0 * vq - al[i] / .12 * .5); q += dt * vq; o[i] = min(p, 1.5); lat[i] = np.clip(q, -.5, .5)
        flap[s1] = o; prof = np.array([.42, .22, .16, .12, .08])
        od = np.stack([np.interp(t - .016 * j, t, o) for j in range(NT_)], 1)          # the end follows later than the top
        for i in range(n):
            Lm = M[i, BI['pelvis']][:3, :3] @ rx(0); L_ = M[i, BI['lumbar']]; P = pt(i, 'lumbar', mir(TAIL0, s1)); a = 0
            for j in range(NT_):
                a += od[i, j] * prof[j] - (.10 if j == 0 else 0); Q = Lm @ ry(lat[i] * (j + 1) / NT_ + SG[s1] * -.05) @ rx(-a); M[i, BI[f'ct{s1}{j}']] = mat(Q, P); P = P + Q @ np.array([0, 0, -1.]) * TAILL * S / NT_
    # ---------- lantern: a pendulum under the paw ----------
    aw = acc(hand); Lp = .062; th = np.zeros((n, 2)); a = np.zeros(2); va = np.zeros(2)
    for i in range(n):
        for _ in range(2):
            h = dt / 2; ge = max(9.81 + aw[i, 2] * .5, 4.); F = np.array([aw[i] @ fwd[i], aw[i] @ sidev[i]]) * .42; va += h * (-ge / Lp * a - 4.5 * va - F / Lp); a = a + h * va
        a = np.clip(a, -.75, .75); th[i] = a
    lan = np.zeros((n, 4, 4))
    for i in range(n):
        Rl = rz(-psi[i]) @ rx(-0 + th[i, 0]) @ ry(-th[i, 1]); lan[i] = mat(Rl @ rz(.6 + .25 * np.sin(t[i] * 3)), hand[i])
    keep = slice(WARM * SUB, None, SUB); out = dict(frames=fr[keep], M=M[keep], lan=lan[keep], contact=contact[keep], ball=ballw[keep], pel=pel[keep], t=t[keep], over=over, fold=min(fold), bend={k: v[keep] for k, v in bend.items()}, flap={k: v[keep] for k, v in flap.items()}, th=th[keep], gz=gz[keep], s=s[keep], carry=carry[keep], ph=ph[keep], hand=hand[keep], steps=sorted([round(F0 / FPS + p[0], 4), round(float(p[2][0]), 3), round(float(p[2][1]), 3), dict(L='left', R='right')[q]] for q in 'LR' for p in plants[q] if t[0] < p[0] and 0 <= p[0] <= (F1 - F0) / FPS), swings=swing_ends(t, th))
    return RT, out


def swing_ends(t, th):
    """film seconds at which the lantern turns back, in the direction it swings most"""
    k = t >= 0; T, A = t[k], th[k]; ax = np.linalg.svd(A - A.mean(0), full_matrices=False)[2][0]; q = A @ ax; d = np.diff(q); i = np.nonzero(d[1:] * d[:-1] < 0)[0] + 1; out = []
    for j in i:
        if not out or (abs(q[j] - q[out[-1]]) > .06 and T[j] - T[out[-1]] > .05): out.append(j)
    return [round(F0 / FPS + float(T[j]), 4) for j in out]


def herm(U, a, u, m0, m1):
    """cubic through the keys, with the given slopes at both ends"""
    a = np.asarray(a, float); m = np.empty(len(a)); d = np.diff(a) / np.diff(U); m[1:-1] = (d[1:] * np.diff(U)[:-1] + d[:-1] * np.diff(U)[1:]) / (U[2:] - U[:-2]); m[0] = m0; m[-1] = m1
    i = int(np.clip(np.searchsorted(U, u, 'right') - 1, 0, len(U) - 2)); h = U[i + 1] - U[i]; q = (u - U[i]) / h
    return a[i] * (2 * q ** 3 - 3 * q * q + 1) + h * m[i] * (q ** 3 - 2 * q * q + q) + a[i + 1] * (-2 * q ** 3 + 3 * q * q) + h * m[i + 1] * (q ** 3 - q * q)


if __name__ == '__main__':
    RT, o = run(); print('over-reach', o['over'])
    for i in range(0, len(o['frames']), 6): print(int(o['frames'][i]), 'pel', o['pel'][i].round(3), 'z-g', round(o['pel'][i, 2] - o['gz'][i], 3), 'c', o['contact'][i], 'ear', o['bend']['L'][i].round(2), 'flap', o['flap']['L'][i].round(2), o['flap']['R'][i].round(2), 'lan', o['th'][i].round(2), 'hand', (o['hand'][i] - o['pel'][i]).round(3))
