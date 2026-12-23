"""Hand motion in plain numpy. Everything is written for the RIGHT hand; the left hand is the mirror image in X.
World: eye at the origin, looks along -Y, Z up, right hand at -X. Metres and degrees.
"""
import numpy as np
DIG = ['thumb', 'index', 'middle', 'ring', 'little']
FPS = 60
S0 = np.array([-.13, .02, -.17]); LU, LF = .245, .205


def unit(x):
    x = np.asarray(x, float); return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def rot(ax, d):
    a = np.radians(d); c, s = np.cos(a), np.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def frame(y, z):
    y = unit(y); x = unit(np.cross(y, z)); return np.column_stack([x, y, np.cross(x, y)])


class Hand:
    """Bones 0 UpperArm, 1 Forearm_up, 2 Forearm_lo, 3 Hand, 4.. digits.  Rest frame = hand local, metres, arm straight."""

    def __init__(self, a):
        self.names = ['UpperArm', 'Forearm_up', 'Forearm_lo', 'Hand'] + [str(n) for n in a['names'][3:]]
        one = lambda x: np.concatenate([x[:1], x]) * 1.
        self.H = one(a['head'] * .001); self.T = one(a['tail'] * .001); self.A = one(a['axes']); self.par = [-1, 0, 1, 2] + [p + 1 for p in a['parent'][3:]]
        ax = -unit(a['head'][1]); self.ax = ax                    # elbow towards wrist
        self.H[2] = -ax * .095; self.T[2] = 0; self.H[1] = -ax * LF; self.T[1] = self.H[2]; self.H[0] = -ax * (LF + LU); self.T[0] = self.H[1]
        self.A[0] = self.A[1] = self.A[2] = frame(ax, [0, 0, 1]); self.A[3] = np.eye(3); self.H[3] = 0; self.T[3] = [0, .024, 0]
        self.ch = {d: [i for i, n in enumerate(self.names) if n.startswith(d.title())] for d in DIG}
        self.rest = [self.mat(self.A[i], self.H[i]) for i in range(len(self.names))]; self.inv = [np.linalg.inv(m) for m in self.rest]
        self.loc = [self.rest[i] if p < 0 else self.inv[p] @ self.rest[i] for i, p in enumerate(self.par)]
        self.r0 = {}
        for d in DIG[1:]:                                       # angles already in the rest pose
            c = self.ch[d]; y = [self.A[b][:, 1] for b in c]; p = y[1]
            fl = [np.degrees(np.arctan2(-p[2], np.hypot(p[0], p[1])))]
            for q0, q1, b in ((y[1], y[2], c[1]), (y[2], y[3], c[2])):
                l = self.A[b].T @ q1; fl.append(np.degrees(np.arctan2(-l[2], l[1])))
            self.r0[d] = fl + [np.degrees(np.arctan2(p[0], p[1]))]

    @staticmethod
    def mat(R, t):
        m = np.eye(4); m[:3, :3] = R; m[:3, 3] = t; return m

    def fingers(self, p):
        """local rotations for the digit bones from a pose dict: digit -> (mcp, pip, dip, splay); thumb -> (add, palmar, axial, mcp, ip)"""
        B = {}
        for d in DIG[1:]:
            c = self.ch[d]; m, pi, di, sp = p[d]; r = self.r0[d]; cup = {'index': 0, 'middle': 0, 'ring': .06, 'little': .13}[d]
            B[c[0]] = rot('x', -cup * max(m, 0)); m = m - cup * max(m, 0)
            B[c[1]] = rot('z', r[3] - sp) @ rot('x', -(m - r[0])); B[c[2]] = rot('x', -(pi - r[1])); B[c[3]] = rot('x', -(di - r[2]))
        c = self.ch['thumb']; a, pal, axl, m, ip = p['thumb']
        B[c[0]] = rot('z', pal) @ rot('y', axl) @ rot('x', -a); B[c[1]] = rot('x', -m); B[c[2]] = rot('x', -ip)
        return B

    def arm(self, wrist, fdir, palm, pole, sh):
        R = frame(fdir, -unit(palm)); w = np.asarray(wrist, float); s = S0 + sh; q = w - s; L = np.linalg.norm(q)
        if L > (LU + LF) * .995: s = w - q / L * (LU + LF) * .995; q = w - s; L = np.linalg.norm(q)
        a = (LU ** 2 - LF ** 2 + L * L) / (2 * L); hh = np.sqrt(max(LU ** 2 - a * a, 0)); u = q / L; pl = unit(pole - u * (pole @ u)); e = s + u * a + pl * hh
        fd = unit(w - e); zl = R[:, 2] - fd * (R[:, 2] @ fd); lo = frame(fd, zl)
        zn = unit(np.cross(np.cross(u, pl), fd)); zn = zn if zn @ zl > 0 else -zn; ang = np.arctan2(np.cross(zn, unit(zl)) @ fd, zn @ unit(zl))
        up = frame(fd, zn * np.cos(ang * .5) + np.cross(fd, zn) * np.sin(ang * .5))
        return frame(e - s, zn), up, lo, R, s, e, w

    def pose(self, p):
        """pose dict -> (world matrices, local basis matrices)"""
        ua, up, lo, R, s, e, w = self.arm(p['wrist'], p['dir'], p['palm'], p['pole'], p['sh']); n = len(self.names); M = [None] * n; B = [np.eye(4) for _ in range(n)]
        fd = lo[:, 1]; M[0] = self.mat(ua, s); M[1] = self.mat(up, w - fd * LF); M[2] = self.mat(lo, w - fd * .095); M[3] = self.mat(R, w)
        if 'arm' in p: M[0], M[1], M[2] = p['arm'][:3]; M[3] = self.mat(R, p['arm'][3][:3, 3])      # frozen arm: only the hand turns at the wrist
        B[0] = self.inv[0] @ M[0]
        for i in (1, 2, 3): B[i] = np.linalg.inv(M[i - 1] @ self.loc[i]) @ M[i]
        for i, r in self.fingers(p).items(): B[i] = self.mat(r, np.zeros(3))
        for i in range(4, n): M[i] = M[self.par[i]] @ self.loc[i] @ B[i]
        return M, B

    def skin(self, M, v, W):
        """dual quaternion skinning like Blender's preserve volume. v metres, W weights (n, bones in this order)"""
        q = []; dq = []
        for m, i in zip(M, self.inv):
            t = m @ i; r = mat_quat(t[:3, :3]); q.append(r); dq.append(.5 * qmul(np.r_[0, t[:3, 3]], r))
        q = np.array(q); dq = np.array(dq); lead = q[W.argmax(1)]; sg = np.sign(lead @ q.T); sg[sg == 0] = 1; w = W * sg
        a = w @ q; b = w @ dq; l = np.linalg.norm(a, axis=1, keepdims=True); a /= l; b /= l
        t = 2 * (a[:, :1] * b[:, 1:] - b[:, :1] * a[:, 1:] + np.cross(a[:, 1:], b[:, 1:])); u = a[:, 1:]
        return v + 2 * np.cross(u, np.cross(u, v) + a[:, :1] * v) + t


def mat_quat(m):
    K = np.array([[m[0, 0] + m[1, 1] + m[2, 2], m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]],
                  [0, m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0]], [0, 0, m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1]], [0, 0, 0, m[2, 2] - m[0, 0] - m[1, 1]]])
    K = K + np.triu(K, 1).T; w, V = np.linalg.eigh(K); q = V[:, -1]; return q if q[0] >= 0 else -q


def qmul(a, b):
    return np.r_[a[0] * b[0] - a[1:] @ b[1:], a[0] * b[1:] + b[0] * a[1:] + np.cross(a[1:], b[1:])]


# ---------------------------------------------------------------- interpolation, noise
def pchip(tk, yk, t):
    tk = np.asarray(tk, float); yk = np.asarray(yk, float); h = np.diff(tk); d = np.diff(yk) / h; m = np.zeros_like(yk)
    for i in range(1, len(tk) - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * h[i] + h[i - 1]; w2 = h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = np.clip(t, tk[0], tk[-1]); i = np.clip(np.searchsorted(tk, t, 'right') - 1, 0, len(h) - 1); s = (t - tk[i]) / h[i]
    return (1 + 2 * s) * (1 - s) ** 2 * yk[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * yk[i + 1] + s * s * (s - 1) * h[i] * m[i + 1]


def soft(tk, yk, t, r=.09):
    """pchip, then a short smoothing so that speed never jumps"""
    o = np.linspace(-1, 1, 9); k = np.exp(-2.5 * o ** 2); k /= k.sum(); return sum(w * pchip(tk, yk, t + x * r) for x, w in zip(o, k))


def noise(t, seed, T=None, f=(.23, .41, .73, 1.3), amp=(1, .6, .3, .10)):
    """slow wandering, about +-1; with T it repeats exactly after T seconds"""
    r = np.random.default_rng(seed); out = 0
    for fr, a in zip(f, amp):
        if T: fr = max(1, round(fr * T)) / T
        out = out + a * r.uniform(.7, 1.2) * np.sin(2 * np.pi * (fr * t + r.uniform()))
    return out / 1.6


# ---------------------------------------------------------------- finger shapes (absolute angles)
F = {
    'open': dict(index=(2, 9, 4, -7), middle=(4, 11, 6, 0), ring=(4, 13, 6, 6), little=(2, 15, 7, 15), thumb=(4, 2, 0, 0, 0)),
    'relax': dict(index=(16, 24, 11, -5), middle=(23, 31, 15, 0), ring=(29, 35, 17, 5), little=(31, 33, 16, 12), thumb=(16, 12, 0, 6, 14)),
    'float': dict(index=(5, 19, 9, -8), middle=(13, 27, 13, 0), ring=(19, 34, 16, 6), little=(23, 38, 19, 14), thumb=(8, 12, 0, 3, 10)),
    'spread': dict(index=(-10, 9, 4, -15), middle=(-7, 11, 5, -1), ring=(-5, 14, 6, 10), little=(-3, 18, 8, 23), thumb=(-8, 4, 0, -6, -6)),
    'half': dict(index=(20, 38, 18, -9), middle=(27, 44, 21, 0), ring=(30, 47, 22, 7), little=(27, 43, 21, 16), thumb=(16, 24, 8, 12, 20)),
    'close': dict(index=(44, 66, 32, -4), middle=(51, 72, 36, 0), ring=(55, 74, 36, 3), little=(55, 68, 34, 8), thumb=(26, 34, 14, 22, 32)),
    'flat': dict(index=(-4, 10, 5, -9), middle=(-2, 11, 5, 0), ring=(-3, 13, 5, 7), little=(-6, 15, 6, 18), thumb=(2, 2, 0, 0, -4)),
    'seek1': dict(index=(-7, 12, 6, -13), middle=(7, 22, 10, -2), ring=(15, 31, 15, 7), little=(3, 21, 10, 21), thumb=(-3, 8, 0, -3, 3)),
    'seek2': dict(index=(0, 17, 8, -13), middle=(14, 28, 13, -3), ring=(5, 21, 10, 8), little=(16, 33, 16, 19), thumb=(-3, 9, 0, -3, 5)),
    'fan': dict(index=(-8, 11, 5, -14), middle=(8, 24, 11, -3), ring=(22, 37, 18, 8), little=(12, 26, 12, 23), thumb=(-2, 9, 0, -2, 5)),
    'press': dict(index=(2, 9, 1, -15), middle=(1, 9, 1, -3), ring=(-3, 7, 0, 10), little=(-9, 5, 0, 25), thumb=(-6, -2, 0, -3, -4)),
}


def mixf(a, b, k):
    a = F[a] if isinstance(a, str) else a; b = F[b] if isinstance(b, str) else b
    return {d: tuple(np.array(a[d]) * (1 - k) + np.array(b[d]) * k) for d in DIG}


LAG = dict(thumb=.03, index=0., middle=.05, ring=.11, little=.16)


def track(keys, n, seed, loop=False, live=1., delay=0.):
    """keys: list of (seconds, dict(w=wrist, d=finger direction, p=palm normal, f=finger shape, pole=, sh=)). Missing entries hold."""
    t = np.arange(n) / FPS - delay; T = n / FPS if loop else None; out = [dict() for _ in range(n)]
    base = dict(pole=(-.55, .25, -.8), sh=(0, 0, 0))

    def ch(name, r):
        tk = []; yk = []
        for s, k in keys:
            if name in k or (name in base and s == keys[0][0]): tk.append(s); yk.append(k.get(name, base.get(name)))
        yk = np.array(yk, float)
        return np.repeat(yk[:1], n, 0) if len(tk) == 1 else np.column_stack([soft(tk, yk[:, j], t, r) for j in range(yk.shape[1])])
    w = ch('w', .12); d = unit(ch('d', .12)); p = unit(ch('p', .12)); pole = ch('pole', .2); sh = ch('sh', .2)
    tt = np.arange(n) / FPS
    for j in range(3):
        w[:, j] += live * (.0042 * noise(tt, seed + j, T) + .0004 * noise(tt, seed + 40 + j, T, (3.1, 5.3, 7.9), (1, .7, .4)))
        d[:, j] += live * .032 * noise(tt, seed + 10 + j, T); p[:, j] += live * .035 * noise(tt, seed + 20 + j, T)
    fk = [(s, F[k['f']] if isinstance(k['f'], str) else k['f']) for s, k in keys if 'f' in k]; fd = {}
    for q, dg in enumerate(DIG):
        yk = np.array([x[dg] for _, x in fk], float); tk = [s for s, _ in fk]; m = yk.shape[1]; cols = []
        for j in range(m):
            lag = LAG[dg] + (.03 * j if dg != 'thumb' and j < 3 else 0); y = np.full(n, yk[0, j]) if len(tk) == 1 else soft(tk, yk[:, j], t - lag, .10)
            a = (2.4, 3.4, 1.7, 1.1)[j] if dg != 'thumb' else (2.0, 1.8, .8, 1.4, 2.0)[j]
            cols.append(y + live * a * (.55 * noise(tt, seed + 100 + 9 * q + j, T, (.31, .52, .9, 1.7)) + .45 * noise(tt - .05 * q, seed + 90 + j, T)))
        if dg != 'thumb': cols[2] = .5 * cols[2] + .5 * (cols[2].mean() + .55 * (cols[1] - cols[1].mean()))   # the end joint follows the middle one
        fd[dg] = np.column_stack(cols)
    for i in range(n):
        out[i] = dict(wrist=w[i], dir=d[i], palm=p[i], pole=pole[i], sh=sh[i], **{g: fd[g][i] for g in DIG}); ip = out[i]['thumb'][4]; out[i]['thumb'][4] = ip + .85 * max(0, 13 - ip)     # a relaxed thumb is never quite straight
    return out


_ref = None


def arms(clip, side):
    global _ref
    if _ref is None: _ref = np.load('/root/work/alice/cache/hands/arms_ref.npz')
    return _ref[clip + side]


def freeze(clip, r, l):
    """the sleeves are finished: shoulder, elbow and wrist follow the frozen arms, whatever the hand does"""
    for tr, s in ((r, 'R'), (l, 'L')):
        A = arms(clip, s)
        for i, q in enumerate(tr): q['arm'] = A[min(i, len(A) - 1)]
    return r, l


def vary(tr, lag, curl, fan, thumb, twist, bend, loop=False, on=None):
    """make one hand its own: later by lag frames, every finger curled differently, wrist turned (twist about the hand, bend up and down)"""
    n = len(tr); src = [dict(q) for q in tr]; out = []
    for i in range(n):
        q = dict(src[(i - lag) % n] if loop else src[min(max(i - lag, 0), n - 1)]); k = 1. if on is None else float(on[i])
        for d in DIG[1:]: c = curl[d] * k; q[d] = np.array(q[d], float) + [.55 * c, .9 * c, .4 * c, fan[d] * k]
        q['thumb'] = np.array(q['thumb'], float) + np.array(thumb) * k
        R = frame(q['dir'], -unit(q['palm'])) @ rot('y', twist * k) @ rot('x', bend * k); q['dir'] = R[:, 1]; q['palm'] = -R[:, 2]; out.append(q)
    return out


# ---------------------------------------------------------------- the clips. Each returns (right track, left track) both in right-hand terms
LTW = (12, 4)


def reach_up():
    n = 240; A = dict(w=(-.112, -.330, -.060), d=(.06, -.78, .62), p=(.34, -.66, -.66), f='half', pole=(-.8, .1, -.6), sh=(0, -.03, .03))
    k = lambda s, x, z, y, f, **e: (s, dict(w=(x, y, z), f=f, **e))
    R = [(0, A), k(.95, -.104, -.012, -.366, 'spread', d=(.04, -.66, .75)), k(1.9, -.097, .006, -.382, mixf('spread', 'half', .12), d=(.08, -.62, .78), p=(.42, -.70, -.55)),
         k(2.7, -.093, .002, -.378, mixf('spread', 'seek1', .85)), k(3.35, -.095, -.010, -.370, 'seek2', d=(.07, -.72, .69)), k(4., -.101, -.022, -.360, 'seek1', d=(.05, -.78, .62))]
    L = [(0, dict(A, w=(-.124, -.312, -.078), d=(.0, -.80, .60), p=(.44, -.60, -.62), f='relax')), k(1.2, -.120, -.036, -.348, mixf('spread', 'half', .1), d=(.02, -.72, .69)),
         k(2.2, -.112, -.016, -.364, 'spread', d=(.04, -.65, .76)), k(3.05, -.108, -.018, -.362, mixf('spread', 'seek2', .9)), k(3.7, -.112, -.028, -.354, 'seek1'),
         k(4., -.114, -.033, -.350, mixf('seek1', 'seek2', .45), d=(.02, -.74, .66))]
    l = vary(track(L, n, 57, live=.8), 6, dict(index=9, middle=8, ring=-8, little=-9), dict(index=-5, middle=-1, ring=3, little=5), (5, 4, 0, 3, 8), *LTW)
    return freeze('reach_up', track(R, n, 11, live=.8), l)


def rest():
    n = 360                                                       # seen from above: camera at the eye, 68 degrees down
    R = [(0, dict(w=(-.274, -.226, -.415), d=(.07, -.985, .07), p=(-.04, -.12, -.97), f=mixf('float', 'spread', .42), pole=(-.8, .35, -.45)))]
    L = [(0, dict(w=(-.280, -.214, -.424), d=(.02, -.985, .02), p=(.08, -.10, -.98), f=mixf('float', 'spread', .15), pole=(-.8, .35, -.45)))]
    l = vary(track(L, n, 77, True, 1.7), 7, dict(index=12, middle=8, ring=9, little=13), dict(index=5, middle=1, ring=-3, little=-5), (8, 5, 0, 4, 10), 12, 5, True)
    return freeze('rest', track(R, n, 21, True, 1.7), l)


def drift():
    n = 360; f = mixf('fan', 'relax', .45)                       # weightless: slow turning, the wrists lead and the fingers trail
    R = [(0, dict(w=(-.125, -.340, -.120), d=(.38, -.88, .28), p=(.50, .10, -.86), f=f)), (2.0, dict(w=(-.112, -.352, -.088), d=(.30, -.84, .45), p=(.72, .02, -.62), f='fan')),
         (4.1, dict(w=(-.128, -.346, -.070), d=(.44, -.78, .44), p=(.86, .22, -.30), f=mixf('fan', 'seek2', .55))), (6.02, dict(w=(-.125, -.340, -.120), d=(.38, -.88, .28), p=(.50, .10, -.86), f=f))]
    L = [(0, dict(w=(-.142, -.318, -.095), d=(.30, -.88, .36), p=(.74, .05, -.60), f='seek1')), (2.6, dict(w=(-.150, -.330, -.118), d=(.42, -.86, .22), p=(.50, .06, -.86), f=mixf('seek2', 'relax', .4))),
         (4.4, dict(w=(-.138, -.326, -.128), d=(.36, -.90, .20), p=(.40, .02, -.90), f=mixf('fan', 'float', .35))), (6.02, dict(w=(-.142, -.318, -.095), d=(.30, -.88, .36), p=(.74, .05, -.60), f='seek1'))]
    l = vary(track(L, n, 83, True, 1.5), -8, dict(index=9, middle=12, ring=8, little=10), dict(index=-5, middle=-1, ring=3, little=5), (-6, 6, 0, 4, 9), -11, 6, True)
    return freeze('drift', track(R, n, 31, True, 1.5), l)


def brace():
    n = 120; k = lambda s, w, d, p, f: (s, dict(w=w, d=d, p=p, f=f))   # leaves lie about 0.40 m below the eye; contact at 0.80 s
    R = [k(0, (-.150, -.290, -.130), (.10, -.90, .30), (.35, -.15, -.90), 'float'), k(.28, (-.140, -.330, -.140), (.06, -.62, .76), (.14, -.74, -.62), 'spread'), k(.62, (-.135, -.372, -.250), (.08, -.86, .46), (.06, -.44, -.88), mixf('spread', 'flat', .3)),
         k(.80, (-.133, -.380, -.352), (.10, -.97, .16), (.04, -.14, -.98), 'press'), k(.98, (-.132, -.378, -.378), (.12, -.985, .04), (.05, -.05, -1), mixf('press', 'half', .02)), k(1.30, (-.133, -.374, -.364), (.12, -.985, .06), (.06, -.05, -1), mixf('press', 'half', .04)), k(2., (-.134, -.372, -.367), (.13, -.98, .05), (.07, -.05, -1), mixf('press', 'half', .06))]
    L = [k(0, (-.165, -.270, -.150), (.06, -.92, .26), (.45, -.10, -.88), 'relax'), k(.33, (-.158, -.315, -.150), (.04, -.66, .72), (.2, -.70, -.66), 'spread'), k(.68, (-.156, -.350, -.262), (.03, -.88, .42), (.10, -.40, -.90), mixf('spread', 'flat', .3)),
         k(.86, (-.155, -.356, -.356), (.03, -.97, .15), (.06, -.12, -.98), 'press'), k(1.04, (-.154, -.354, -.381), (.02, -.99, .03), (.05, -.04, -1), mixf('press', 'half', .03)), k(1.36, (-.155, -.350, -.368), (.02, -.99, .05), (.06, -.05, -1), mixf('press', 'half', .05)), k(2., (-.156, -.348, -.371), (.01, -.99, .04), (.07, -.05, -1), mixf('press', 'half', .06))]
    fall = 1 - sstep(np.arange(n) / FPS, .45, .80)                 # in the air the left hand is its own; on the leaves only its fan and yaw differ
    l = vary(track(L, n, 93, live=.5), 5, dict(index=-8, middle=8, ring=11, little=9), dict(index=4, middle=0, ring=-3, little=-5), (6, 3, 0, 2, 6), -11, 5, on=fall)
    for i, q in enumerate(l):
        k = 1 - fall[i]; f_ = rot('z', 11 * k); q['dir'] = f_ @ unit(q['dir']); q['palm'] = f_ @ unit(q['palm']); q['index'] = q['index'] + np.array([1, 3, 0, 4]) * k; q['ring'] = q['ring'] + np.array([0, 2, 0, -2]) * k; q['little'] = q['little'] + np.array([1, -2, -1, -5]) * k
    return freeze('brace', track(R, n, 41, live=.5), l)


# ---------------------------------------------------------------- the jar
def sstep(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


LREL = (3.96, 4.06)                                              # when the left fingers let go of the jar
J1 = (-.100, -.455, -.205); J2 = (.075, -.445, -.215)               # where the jar stands: first shelf, second shelf


def jar_path(n):
    """bottom centre, yaw of the label (0 = at her), lean of the top (+ away from her, - towards her)"""
    t = np.arange(n) / FPS; lift = (J1[0] + .004, J1[1] + .004, J1[2] + .016)
    K = [(0, *J1, -40, 0), (.99, *J1, -40, 0), (1.14, *lift, -38, 1), (1.50, -.062, -.405, -.166, -16, 9), (1.90, -.012, -.359, -.162, 0, 17), (2.45, -.014, -.3575, -.1605, 1.5, 16.4), (3.0, -.012, -.358, -.163, -.5, 17), (3.50, -.014, -.384, -.200, 2, -48),
         (3.88, -.012, -.385, -.203, 1, -51), (4.20, .040, -.420, -.182, 6, -10), (4.46, *J2, 10, 0), (n / FPS, *J2, 10, 0)]
    K = np.array(K, float); y = np.column_stack([soft(K[:, 0], K[:, j], t, .05) for j in range(1, 6)]); held = sstep(t, 1.3, 1.8) * (1 - sstep(t, 4.0, 4.4))
    for j, a in enumerate((.0011, .0010, .0013, .7, .8)): y[:, j] += held * a * (noise(t, 500 + j) + .22 * noise(t, 520 + j, None, (4.1, 6.7, 9.3), (1, .6, .4)))
    return [Hand.mat(rot('x', q[4]) @ rot('z', 180 + q[3]), q[:3]) for q in y]


def take_jar():
    import os
    g = np.load(os.environ.get('HND_GRIP', '/root/work/alice/cache/hands/grip.npz')); n = 342; t = np.arange(n) / FPS; J = jar_path(n); MX = np.diag([-1., 1, 1, 1])
    fp = lambda q: dict(thumb=q[:5], index=q[5:9], middle=q[9:13], ring=q[13:17], little=q[17:21]); GR, GL = fp(g['qR']), fp(g['qL'])
    TR = [m @ g['MR'] for m in J]; TL = [MX @ m @ MX @ g['ML'] for m in J]
    P = lambda M, f, dw=(0, 0, 0): dict(w=M[:3, 3] + np.array(dw), d=M[:3, 1], p=-M[:3, 2], f=f)
    def opened(G, m, p, th=(-16, -4, 0, -12, -16)): return {d: tuple(np.array(G[d]) + (np.array(th) if d == 'thumb' else np.array([m, p, p * .5, {'index': -3, 'middle': 0, 'ring': 2, 'little': 5}[d]]))) for d in DIG}
    o1 = opened(GR, -14, -16); out1 = mixf(o1, 'relax', .7); a, b = TR[40], TR[280]; rad = lambda M: M[:3, 2]
    R = [(0, dict(w=(-.235, -.150, -.420), d=(.10, -.80, .55), p=(.80, .1, -.6), f='relax', pole=(-.8, .2, -.6))), (.36, P(a, o1, rad(a) * .050 + np.array([-.004, .060, -.030]))), (.56, P(a, o1, rad(a) * .016 + np.array([0, .016, -.004]))), (.72, P(a, GR)),
         (4.72, P(b, GR)), (4.90, P(b, opened(GR, -16, -16), rad(b) * .010)), (5.02, P(b, opened(GR, -30, -24), rad(b) * .036 - b[:3, 1] * .010)), (5.14, P(b, opened(GR, -36, -26), rad(b) * .074 - b[:3, 1] * .050)), (5.26, P(b, opened(GR, -30, -22), rad(b) * .095 - b[:3, 1] * .110 + np.array([0, 0, -.030]))), (5.5, dict(w=(-.210, -.140, -.420), d=(.12, -.80, .50), p=(.80, .1, -.6), f='relax')), (n / FPS, dict(w=(-.210, -.135, -.430), d=(.12, -.80, .50), p=(.80, .1, -.6), f='relax'))]
    c, e = TL[96], TL[246]; o2 = opened(GL, -16, -3, (4, 4, 0, 2, 6))
    L = [(0, dict(w=(-.230, -.130, -.430), d=(.10, -.85, .45), p=(.7, .1, .3), f='relax', pole=(-.7, .3, -.7))), (.95, dict(w=(-.190, -.180, -.390), d=(.35, -.85, .35), p=(.65, .2, .55), f='relax')), (1.34, P(TL[80], o2, (-.018, .022, -.056))), (1.48, P(TL[89], o2, (-.006, .008, -.022))), (1.62, P(c, GL)),
         (4.02, P(e, GL)), (4.10, P(e, o2, (-.008, .012, -.026))), (4.24, P(TL[254], o2, (-.030, .026, -.060))), (4.75, dict(w=(-.215, -.150, -.410), d=(.25, -.85, .35), p=(.7, .2, .3), f='relax')), (n / FPS, dict(w=(-.225, -.130, -.430), d=(.2, -.85, .35), p=(.7, .2, .3), f='relax'))]
    r = track(R, n, 61, live=.6); l = track(L, n, 67, live=.6)

    def lock(tr, T, G, a0, a1, b0, b1, f0, f1, h0, h1):
        for i, q in enumerate(tr):
            k = sstep(t[i], a0, a1) * (1 - sstep(t[i], b0, b1)); M = T[i]; q['wrist'] = q['wrist'] * (1 - k) + M[:3, 3] * k; q['dir'] = unit(q['dir']) * (1 - k) + M[:3, 1] * k; q['palm'] = unit(q['palm']) * (1 - k) - M[:3, 2] * k
            for j, d in enumerate(DIG):
                lag = {'thumb': .02, 'index': 0, 'middle': .012, 'ring': .025, 'little': .04}[d]; k = sstep(t[i], f0 + lag, f1 + lag) * (1 - sstep(t[i], h0 + lag, h1 + lag)); q[d] = q[d] * (1 - k) + np.array(G[d]) * k
    lock(r, TR, GR, .52, .70, 4.80, 4.94, .60, .76, 4.76, 4.90)
    # the left hand rides with the moving jar while it comes up under it and while it drops away
    k0 = 1 - sstep(t, 1.34, 1.64); k1 = sstep(t, 4.00, 4.26); ride = []
    for i, m in enumerate(TL):
        m = m.copy(); off = np.array([-.016, .022, -.052]) * k0[i] + np.array([-.030, .024, -.060]) * k1[i]; m[:3, 3] += off; ride.append(m)
    lock(l, ride, GL, 1.10, 1.38, 4.24, 4.46, 1.46, 1.66, *LREL)
    for q, x in zip(r, t): q['press'] = float(sstep(x, .68, .80) * (1 - sstep(x, 4.76, 4.86)))
    for q, x in zip(l, t): q['press'] = float(sstep(x, 1.60, 1.70) * (1 - sstep(x, 3.99, 4.06)))
    freeze('take_jar', r, l)
    return r, l, J, dict(closed=.8, lift_off=1.0, label_square=[1.9, 3.0], tipped=[3.4, 3.95], set_down=4.5, released=4.92, jar_still=[[0, .97], [4.5, 5.7]], shelf1_jar=J1, shelf2_jar=J2)


def test():
    out = []                                                      # stills for looking at the anatomy only, never shipped
    for f in ('open', 'relax', 'half', 'close', 'spread', 'float'):
        out.append(track([(0, dict(w=(-.12, -.36, 0), d=(0, -1, 0), p=(0, 0, -1), f=f, pole=(-.6, .3, -.7)))], 1, 5, live=0)[0])
    return out, out


TEST = dict(test=test)
CLIPS = dict(reach_up=reach_up, take_jar=take_jar, drift=drift, brace=brace, rest=rest)
