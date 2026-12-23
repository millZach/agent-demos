"""Motion of one action -> input for the cloth solver.   python prep.py <action> <R|L>"""
import numpy as np, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape as S
from scipy.spatial.transform import Rotation as Ro, Slerp
C = os.environ.get('SLV_C', '/root/work/alice/cache/sleeves/')
# gaze pitch in the film while the clip plays: up in the clip's own space leans by this much. The rest clip is written with a level body.
PITCH = dict(reach_up=80., rest=0., take_jar=-12., drift=2., brace=0.)
LOOP = ('rest', 'drift'); INNER_T = 0.
PAR = dict(SEED=0, EASE=.075, PL=1.0, CR=1.0, SUB=16, MASS=.125, KS=420., KC=120., KSH=26., BU=4e-6, BV=4e-6, FRI=.35, THK=.0018, SELF=.0021, GRAV=2.0, VDAMP=7., EDAMP=.12, WIND=.85, LEE=.12, INNER=-.25, SFRI=.12, IRR=0)
ORDER = 'MASS KS KC KSH BU BV FRI THK SELF GRAV VDAMP EDAMP WIND LEE INNER SFRI'.split()
W1, W2, W3 = 26, 48, 44; KB = 64          # frames: gather into the cuff, move to the first pose, settle; loop blend


def blend(Ra, Rb, k): return Slerp([0, 1], Ro.from_matrix(np.stack([Ra, Rb])))(k).as_matrix()


ACT = dict(drift=dict(GRAV=.25, WIND=.30, INNER=-.15), brace=dict(GRAV=1.2, EASE=.045, IRR=1))      # weightless; the fall ends


def main(act, side, **over):
    par = dict(PAR, **{**ACT.get(act, {}), **over}); d = np.load(C + 'm_%s.npz' % act); M = d['M' + side].copy(); loop = act in LOOP; N = len(M) - (1 if loop else 0); r = np.random.default_rng((3 if side == 'R' else 8) + 10 * len(act) + 1000 * int(par['SEED']))
    pre = [(N - KB - W3 + i) % N for i in range(W3 + KB)] if loop else [0] * W3
    Rt = M[:, :, :3, :3].copy(); n = len(Rt)
    # The rig's upper arm (and in drift its forearm_up) turns half round between two frames, so only its directions are used here.
    # The roll of the upper arm is made afresh: free of jumps, and turning a little against the forearm so that the cloth twists as the hand turns.
    LO = Rt[:, 2].copy()
    G = lambda x, s: np.apply_along_axis(lambda c: np.convolve(np.pad(c, 12, 'wrap' if loop else 'edge'), (lambda k: k / k.sum())(np.exp(-.5 * (np.arange(-12, 13) / s) ** 2)), 'valid'), 0, x)
    E0 = M[:, 0, :3, 3] + Rt[:, 0, :, 1] * S.LU; W0 = M[:, 3, :3, 3]; pop = np.zeros(n); pop[1:-1] = np.linalg.norm(E0[:-2] - 2 * E0[1:-1] + E0[2:], axis=1); k = np.convolve(np.pad((pop > .008) * 1., 14, 'edge'), np.ones(5), 'same')[14:-14].clip(0, 1); k = G(k[:, None], 2.); E1 = E0 + (G(E0, 2.5) - E0) * k
    if pop.max() > .008:                                              # the elbow of the rig pops: soften it for a few frames
        print('elbow jumps by %.0f mm at frames' % (pop.max() * 1000), (np.where(pop > .008)[0] + 1).tolist()); s1 = E1 + S.unit(M[:, 0, :3, 3] - E1) * S.LU; M[:, 0, :3, 3] = s1; u1 = S.unit(E1 - s1); f1 = S.unit(W0 - E1)
        for f in range(n):
            c = np.cross(Rt[f, 2, :, 1], f1[f]); q = Ro.from_rotvec(S.unit(c) * np.arcsin(min(np.linalg.norm(c), 1))).as_matrix() if np.linalg.norm(c) > 1e-9 else np.eye(3); Rt[f, 2] = q @ Rt[f, 2]; Rt[f, 0, :, 1] = u1[f]
    def swing(a, b): c = np.cross(a, b); s = np.linalg.norm(c); return Ro.from_rotvec(c / max(s, 1e-9) * np.arctan2(s, a @ b)).as_matrix()
    ua = Rt[:, 0, :, 1]; fd = Rt[:, 2, :, 1]; T0 = np.array([swing(fd[f], ua[f]) @ Rt[f, 2] for f in range(n)]); body = np.array([0, -.55, -.83]); body /= np.linalg.norm(body); B0 = S.frame(body, [0, 0, 1])
    th = np.array([np.arctan2((B @ B0)[:, 0] @ T0[f][:, 2], (B @ B0)[:, 0] @ T0[f][:, 0]) for f in range(n) for B in [swing(body, ua[f])]]); th = np.unwrap(th); th = th - th.mean() + np.radians(25); lim = np.radians(65); th = lim * np.tanh(th / lim)
    for f in range(n): Rt[f, 0] = T0[f] @ Ro.from_rotvec([0, th[f], 0]).as_matrix(); Rt[f, 1] = Rt[f, 2] @ Ro.from_rotvec([0, .4 * th[f], 0]).as_matrix()
    print('roll of the upper arm against the forearm %.0f..%.0f' % tuple(np.degrees([th.min(), th.max()])))
    first = pre[0]; rel = [Rt[first, i].T @ Rt[first, i + 1] for i in range(3)]; sh = M[first, 0, :3, 3]
    def chain(R0, r1, r2, r3, s):
        a = R0 @ r1; b = a @ r2; return R0, a, b, b @ r3, s, None, None
    seq = []
    for i in range(W1): seq.append((chain(Rt[first, 0], np.eye(3), np.eye(3), np.eye(3), sh), 0.))
    for i in range(W2): k = float(S.sm((i + 1) / W2)); seq.append((chain(Rt[first, 0], *[blend(np.eye(3), q, k) for q in rel], sh), k))
    for i in pre + list(range(N)): seq.append(((Rt[i, 0], Rt[i, 1], Rt[i, 2], Rt[i, 3], M[i, 0, :3, 3], W0[i], LO[i]), 1.))
    F = len(seq); dl = np.linalg.norm(S.SHOUL['d'] - sh); total = S.LF + S.LU + dl; rs, hv = S.rowpos(total, par['EASE']); NV = len(rs); cu = S.circ(rs); hu = cu / S.NU
    pb, ph1 = S.pleat(20, r, 1.); pt, ph2 = S.pleat(22, r, .0022); arm = S.ARM.copy(); arm[-1, 0] = S.LF + S.LU + dl; K = len(arm); T = S.TH
    rad = d['rad' + side]; ST = d['ST']; na = rad.shape[1]; th = (np.arange(na) + .5) / na * 2 * np.pi            # the arm shape must hold all of the real hand's skin
    for i, (a, rx, rz, cx, cz) in enumerate(arm):
        if not .028 < a < .19: continue
        sk = rad[np.abs(ST - a) < .0075].max(0); px, pz = sk * np.sin(th), sk * np.cos(th)
        if a > .09: sk = rad[np.abs(ST - a) < (.021 if a > .12 else .0075)].max(0); q = sk.max(); px = q * np.sin(th) * (.975 if a > .12 else .97); pz = q * np.cos(th) * (.975 if a > .12 else .97); cx = cz = 0.; arm[i, 3:] = 0
        k = np.sqrt(((px - cx) / rx) ** 2 + ((pz - cz) / rz) ** 2).max(); arm[i, 1:3] *= max(1., k * 1.035)
    ok = (ST > .0055) & (ST < .0275); sk = rad[ok]; gap = [(1 / np.sqrt(((r_ * np.sin(th) - S.CX) / S.RXC) ** 2 + (r_ * np.cos(th) / S.RZC) ** 2).max() - 1) * 21 for r_ in sk]
    print('cuff to skin, mm, from its edge up:', np.round(gap, 1), 'arm half widths', (arm[3:9, 1:3] * 1000).round(1).tolist())
    pins = np.zeros((F, S.PB + S.PT, S.NU, 3)); st = np.zeros((F, K, 4, 3)); cf = np.zeros((F, 4, 4)); sh_ = np.zeros((F, 4, 4)); af = np.zeros((F, K, 3, 3)); ac = np.zeros((F, K, 3)); wq = np.ones(F)
    e1 = np.stack([np.sin(T), np.zeros(S.NU), np.cos(T)], -1)
    for f, ((R0, R1, R2, R3, s, Wx, Rl), k) in enumerate(seq):
        E = s + R0[:, 1] * S.LU; W = E + R1[:, 1] * S.LF
        if Wx is not None: W = Wx; E = W - R2[:, 1] * S.LF; R0 = swing(R0[:, 1], S.unit(E - s)) @ R0           # the wrist is always exactly where the real hand is
        # armhole ring
        ty = R0[:, 1]; b1 = s - ty * dl; tgt = s + (S.SHOUL['d'] - s) * dl / max(np.linalg.norm((S.SHOUL['d'] - s)), 1e-9); cen = b1 + (tgt - b1) * k
        want = S.unit(ty * .25 + .45 * S.unit(s - cen) + .3 * np.array([-.93, -.04, -.36])) if k else ty; RT = swing(ty, want) @ R0
        Rl = R2 if Rl is None else Rl; RC = blend(Rl, R3, .16); WC = W + (RC[:, 1] - Rl[:, 1]) * .020; cf[f, :3, :3] = RC; cf[f, :3, 3] = WC; cf[f, 3, 3] = 1; sh_[f, :3, :3] = RT; sh_[f, :3, 3] = cen
        g = S.sm(f / (W1 - 4)); wide = cu[0] / (2 * np.pi)
        for q in range(S.PB):                                         # gathers: hidden in the band, then standing out of it
            o = (.0021, .0026, .0036)[q] + pb * (.0006, .0012, .0019)[q]; rx = (1 - g) * wide + g * (S.RXC + o); rz = (1 - g) * wide + g * (S.RZC + o)
            p = np.stack([S.CX + rx * np.sin(T), np.full(S.NU, -(.0262, .0292, .0322)[q]), rz * np.cos(T)], -1); pins[f, q] = WC + p @ RC.T
        for q in range(S.PT):
            rad = (1 - g) * cu[-1] / (2 * np.pi) + g * (.0435 + pt); y = (1 - q) * hv[-1]; pins[f, S.PB + q] = cen + (e1 * np.reshape(rad, (-1, 1)) + np.array([0, y, 0])) @ RT.T
        for i, (a, rx, rz, x, z) in enumerate(arm):
            if a <= .032: Rr = RC; c = WC - RC[:, 1] * a
            elif a <= S.LF + 1e-6: u = S.sm(a, .055, .145); Rr = blend(R2, R1, u); zz = S.sm(a, .16, .205); Rr = blend(blend(Rl, R2, zz), Rr, u); c = W - (Rl[:, 1] * (1 - zz) + R2[:, 1] * zz) * a
            elif a <= S.LF + S.LU: Rr = R0; c = E - R0[:, 1] * (a - S.LF)
            else: Rr = RT; c = s + (cen - s) * (a - S.LF - S.LU) / dl
            c = c + Rr[:, 0] * x + Rr[:, 2] * z; st[f, i] = [c, Rr[:, 0], Rr[:, 1], Rr[:, 2]]
        if i and not loop: pass
    # at the elbow the station frame sits half way
    ie = int(np.argmin(np.abs(arm[:, 0] - S.LF)))
    for f in range(F): Rr = blend(st[f, ie - 1, 1:].T, st[f, ie + 1, 1:].T, .5); st[f, ie, 1:] = Rr.T
    p = np.radians(PITCH.get(act, 0)); up = np.array([0, -np.sin(p), np.cos(p)]); fu = np.repeat(up[None], F, 0); wq = .35 + .65 * S.sm(np.arange(F), W1, W1 + W2)
    puff = 3.0 * S.sm(np.arange(F), 0, 12) * (1 - S.sm(np.arange(F), W1 + W2 - 4, W1 + W2 + 16))      # blown up while the arm bends into its first pose, so that nothing catches in the elbow
    if loop: ts = 2 * np.pi / (N / 60)
    md = []
    for q in range(12):                                            # eddies carried up along the arm
        lam = r.uniform(.08, .26); kv = S.unit(up * 1.0 + r.normal(size=3) * .75) * 2 * np.pi / lam; om = r.uniform(.12, .24) * 2 * np.pi / lam * .8
        if loop: om = max(1, round(om / ts)) * ts
        md.append([*kv, om, r.uniform(0, 6.28), par['WIND'] * r.uniform(.07, .17) * (lam / .12) ** .5, *S.unit(up * .8 + r.normal(size=3) * .6)])
    # start: a straight wide tube
    R0, *_ , s, _, _ = seq[0][0]; ang = T[None]; wob = sum(.0010 * r.uniform(.4, 1) * np.cos(k * ang + r.uniform(0, 6) + r.uniform(-60, 60) * rs[:, None]) for k in (2, 3, 5, 8, 11, 15, 19)); rad = cu[:, None] / (2 * np.pi) * .985 + wob
    X = np.stack([rad * np.sin(ang), np.repeat((S.LU + S.LF - rs)[:, None], S.NU, 1), rad * np.cos(ang)], -1) @ R0.T + s; X[:S.PB] = pins[0, :S.PB]; X[-S.PT:] = pins[0, S.PB:]
    bs = np.ones((NV, S.NU)); bs[:, 0] = 6.; bs[:, [1, -1]] = 3.; hvv = np.r_[hv, 0]
    # curl set into the cloth: gathers running out of the cuff and the armhole, creases across the inside of the elbow, a few soft lengthwise folds
    w1 = np.exp(-np.maximum(rs - .031, 0) / .030); w2 = np.exp(-np.maximum(rs[-1] - rs, 0) / .035); k1 = 20 / (cu / (2 * np.pi)); k2 = 22 / (cu / (2 * np.pi)); at = ang + 0
    c0u = .5 * hu[:, None] ** 2 * par['PL'] * (np.cos(ph1)[None] * (.0021 * k1 ** 2 * w1)[:, None] + np.cos(ph2)[None] * (.0019 * k2 ** 2 * w2)[:, None])
    for q in range(5): k = r.integers(3, 8); c0u = c0u + .5 * hu[:, None] ** 2 * par['CR'] * r.uniform(14, 34) * np.cos(k * ang + r.uniform(0, 6) + r.uniform(-14, 14) * rs[:, None])
    hm = np.r_[hv[:1], .5 * (hv[1:] + hv[:-1]), hv[-1:]]; bend = np.exp(-((rs - S.LF) / .055) ** 2)[:, None]; ins = .5 + .5 * np.cos(ang - INNER_T); c0v = .5 * hm[:, None] ** 2 * par['CR'] * bend * (.25 + ins) * 75 * np.cos(2 * np.pi * rs[:, None] / .021 + 1.2 * np.sin(2 * ang + r.uniform(0, 6)) + r.uniform(0, 6))
    if par['IRR']:                                                 # flat, broken, slanting creases in place of rings
        c0v = 0.
        for q in range(5): lam = r.uniform(.026, .052); sl = r.choice([-1, 1]) * r.uniform(.8, 2.2); pa = np.clip(np.cos(ang - r.uniform(0, 6.28)), 0, 1) * np.exp(-((rs - S.LF - r.uniform(-.06, .06)) / .035) ** 2)[:, None]; c0v = c0v + .5 * hm[:, None] ** 2 * par['CR'] * pa * r.uniform(25, 50) * np.cos(2 * np.pi * rs[:, None] / lam + sl * ang + .8 * np.sin(2 * ang + r.uniform(0, 6)) + r.uniform(0, 6))
    pre_ = C + '%s_%s' % (act, side)
    with open(pre_ + '.bin', 'wb') as fh:
        np.array([S.NU, NV, F, int(par['SUB']), S.PB, S.PT, K, len(md)], 'i4').tofile(fh); np.array([par[k] for k in ORDER], 'f4').tofile(fh)
        for a in (hu, hvv, rs, arm[:, 0], bs, c0u, c0v, X, pins, st, arm[:, 1:3], fu, wq, puff, np.array(md)): np.asarray(a, 'f4').tofile(fh)
    np.savez(pre_ + ('_meta.tmp.npz' if 'SLV_C' not in os.environ else '_meta.npz'), rs=rs, hv=hv, cu=cu, cuff=cf, top=sh_, pt=pt, st=st, arm=arm, pb=pb, skip=F - N, N=N, loop=loop, F=F, NV=NV); print('PREP', act, side, 'rows', NV, 'quads', NV * S.NU, 'frames', F, 'record', N)


if __name__ == '__main__': main(sys.argv[1], sys.argv[2], **{k: float(v) if k != 'SUB' else int(v) for k, v in (a.split('=') for a in sys.argv[3:])})
