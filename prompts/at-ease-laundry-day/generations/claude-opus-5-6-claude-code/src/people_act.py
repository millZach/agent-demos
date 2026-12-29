"""Bodies move from recordings: cut, slowed, joined, feet held on the deck, hands brought to rope, sheet and door.
  people/py/bin/python src/people_act.py <woman|child> <A|B>   ->  people/act_<who>_<scene>.npz   (60 pictures a second, own space = world with z = 0 on the deck)
Nothing here draws a movement: turns of all joints come out of the takes, corrections are places for hands, feet and eyes."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_body as B, people_human as H, people_haul as PH, people_move as PM
from people_rec import Rec
from people_human import unit
from scipy.ndimage import gaussian_filter1d as gf
from scipy.spatial.transform import Rotation as Ro
ROOT = os.environ.get('ATEASE', '/work/atease'); OUT = ROOT + '/people'; FPS = 60; DECK = 7.7
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
W3 = lambda *p: np.array(p, float) - [0, 0, DECK]                        # world -> own space
SPAN = dict(A=(4.4, 17.2), B=(52.3, 56.4))
wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi


def polar(M): U, _, V = np.linalg.svd(M); D = np.linalg.det(U @ V); U[..., :, 2] *= D[..., None]; return U @ V


# ---------------------------------------------------------------- a recording on one body, on the film's clock
class Clip:
    """way(t) = second in the recording for film second t. at: (film second, x, y, facing in degrees) puts it on the deck; facing 0 = -Y, -90 = -X, 90 = +X, 180 = +Y"""
    def __init__(s, h, who, take, tt, way, at, mirror=False, soft=2.):
        r = Rec(take); r = B.flip(r) if mirror else r; s.r = r; I = r.I; fps = r.fps; tr = np.array([way(t) for t in tt]); s.tr = tr; k = np.clip(tr * fps, 1, r.n - 1.001); i = k.astype(int); u = (k - i)
        take_ = lambda A: (lambda S: S[i] * (1 - u).reshape(-1, *[1] * (A.ndim - 1)) + S[i + 1] * u.reshape(-1, *[1] * (A.ndim - 1)))(gf(A.astype(float), soft * fps / 120, axis=0))
        face = lambda q: np.arctan2(*(r.P[q, I['LeftUpLeg']] - r.P[q, I['RightUpLeg']])[[1, 0]]); z0 = B.zrot(-face(0)); s.names = list(B.BONE)
        leg = (np.linalg.norm(h.J[h.I['calf_l']] - h.J[h.I['thigh_l']]) + np.linalg.norm(h.J[h.I['foot_l']] - h.J[h.I['calf_l']])) / (np.linalg.norm(r.rest[I['LeftLeg']] - r.rest[I['LeftUpLeg']]) + np.linalg.norm(r.rest[I['LeftFoot']] - r.rest[I['LeftLeg']])); s.leg = leg
        P = take_(r.P); G = {}
        for n, j in B.BONE.items():
            Q = np.eye(3); b = n.split('_')[0]; e0 = I[j]
            if b in B.NEXT: a = B.NEXT[b] + n[-2:]; side = j[:4] if j.startswith('Left') else 'Right'; e = I[side + B.RNEXT[j[len(side):]]]; Q = H.swing(h.J[h.I[a]] - h.J[h.I[n]], z0 @ (r.P[0, e] - r.P[0, e0]))
            G[n] = polar(take_(r.R[:, e0])) @ (r.R[0, e0].T @ z0.T @ Q)
        # place on the deck
        mid = (P[:, I['LeftUpLeg']] + P[:, I['RightUpLeg']]) / 2; D = P[:, I['LeftUpLeg']] - P[:, I['RightUpLeg']]
        if isinstance(at[0], Clip): p, ta, df = at; ka = int(round((ta - tt[0]) * FPS)); x, y = p.mid[ka, :2]; f = p.face[ka] + df; hw = 0
        else: (ta, x, y, f), hw = at[:4], (at[4] if len(at) > 4 else 0)
        kw = slice(*np.clip([round((ta - hw - tt[0]) * FPS), round((ta + hw - tt[0]) * FPS) + 1], 0, len(tt))); d = D[kw].mean(0); Z = B.zrot(np.radians(f) - np.arctan2(d[1], d[0])); o = mid[kw].mean(0); o[2] = 0; D = D @ Z.T; s.face = np.degrees(np.unwrap(np.arctan2(D[:, 1], D[:, 0])))
        go = lambda p: (p - o) @ Z.T * leg + np.array([x, y, 0]); s.G = np.stack([Z @ G[n] for n in s.names], 1); sole = B.SOLE[who]
        allP = r.P; z_an = np.percentile(np.minimum(allP[:, I['LeftFoot'], 2], allP[:, I['RightFoot'], 2]), 8); z_ba = np.percentile(np.minimum(allP[:, I['LeftToeBase'], 2], allP[:, I['RightToeBase'], 2]), 8); s.mid = go(mid); s.mid[:, 2] = leg * (mid[:, 2] - z_an) + h.J[h.I['foot_l']][2] + sole; s.F = {}
        dt = np.gradient(tr) * FPS
        for q, n in (('l', 'Left'), ('r', 'Right')):
            a, b = P[:, I[n + 'Foot']], P[:, I[n + 'ToeBase']]; ball = go(b); ball[:, 2] = np.maximum(0, leg * (b[:, 2] - z_ba)); v = (b - a) @ Z.T; b0 = h.J[h.I['ball_' + q]] - h.J[h.I['foot_' + q]]; yaw = np.unwrap(np.arctan2(v[:, 1], v[:, 0])) - np.arctan2(b0[1], b0[0])
            rb = r.rest[I[n + 'ToeBase']] - r.rest[I[n + 'Foot']]; flat = np.arctan2(z_an - z_ba, np.linalg.norm(rb[:2])); pitch = np.arctan2(-v[:, 2], np.linalg.norm(v[:, :2], axis=1)) - flat    # > 0: heel up
            sp = np.linalg.norm(np.gradient(gf(ball, 1.5, axis=0), axis=0)[:, :2], axis=1) * FPS; on = (sp < .24) & (ball[:, 2] < .05); s.F[q] = dict(ball=ball, yaw=yaw, pitch=pitch, on=tidy(on))


    def shift(s, f):
        """the same steps on another way over the deck: f(k) = (dx, dy) for picture k"""
        d = np.array([[*f(k), 0.] for k in range(len(s.mid))]); s.mid = s.mid + d
        for q in 'lr': s.F[q]['ball'] = s.F[q]['ball'] + d
        return s


def runs(on):
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); return list(zip(e[::2], e[1::2]))
def tidy(on, gap=5, least=6):
    on = on.copy()
    for a, b in runs(~on):
        if b - a < gap and a > 0 and b < len(on): on[a:b] = 1
    for a, b in runs(on):
        if b - a < least and a > 0 and b < len(on): on[a:b] = 0
    return on


def swing_shape(n=60):
    """one real step: how far the foot has come and how high it is (142_19, one swing)"""
    r = Rec('142_19'); b = gf(r['LeftToeBase'], 2., axis=0); k = np.arange(int(33. * r.fps), int(34.2 * r.fps)); sp = np.linalg.norm(np.gradient(b, axis=0)[:, :2], axis=1)[k] * r.fps; a, e = max(runs(sp > .15), key=lambda q: q[1] - q[0]); p = b[k[a]:k[e - 1] + 1]; d = p[-1] - p[0]; u = np.linspace(0, len(p) - 1, n); g = np.interp(u, np.arange(len(p)), (p - p[0])[:, :2] @ d[:2] / (d[:2] @ d[:2])); z = np.interp(u, np.arange(len(p)), p[:, 2] - np.linspace(p[0, 2], p[-1, 2], len(p))); return np.maximum.accumulate(np.clip(g, 0, 1)), np.clip(z, 0, None) / z.max()


def ease_real(n=100):
    """how a real head turns from one thing to another: share of the way over time (77_01, looking around)"""
    r = Rec('77_01'); f = r.R[:, r.I['Head']] @ np.array([0, -1., 0]); a = gf(np.unwrap(np.arctan2(f[:, 1], f[:, 0])), 3.); v = np.abs(np.gradient(a)); k = int(np.argmax(v[60:-60])) + 60; i = k
    while i > 1 and v[i] > .06 * v[k]: i -= 1
    j = k
    while j < len(v) - 2 and v[j] > .06 * v[k]: j += 1
    q = (a[i:j + 1] - a[i]) / (a[j] - a[i]); return np.maximum.accumulate(np.clip(np.interp(np.linspace(0, len(q) - 1, n), np.arange(len(q)), q), 0, 1)), (j - i) / r.fps


# ---------------------------------------------------------------- several clips make one movement
class Act:
    def __init__(s, who, tt, clips, joins, steer=None, land=None):
        """clips in order; joins = [(film second, half width)] between them; steer(t) = small (dx, dy) added to everything"""
        s.who, s.tt, s.clips = who, tt, clips; h = s.h = B.human(who); s.names = clips[0].names; n = len(tt); Wt = np.zeros((len(clips), n)); Wt[0] = 1
        for i, (tj, w) in enumerate(joins): k = sm((tt - tj + w) / (2 * w)); Wt[:i + 1] *= 1 - k; Wt[i + 1] = k
        s.Wt = Wt; s.G = clips[0].G.copy()
        for i, (tj, w) in enumerate(joins): s.G = s.fade(s.G, clips[i + 1].G, sm((tt - tj + w) / (2 * w)))
        s.mid = sum(w[:, None] * c.mid for w, c in zip(Wt, clips)); st = np.zeros((n, 3)) if steer is None else np.c_[steer(tt), np.zeros(n)]; s.mid = s.mid + st; who_ = Wt.argmax(0); s.F = {}; g_, z_ = swing_shape(); s.steps = {}
        for q in 'lr':
            ball = sum(w[:, None] * c.F[q]['ball'] for w, c in zip(Wt, clips)) + st; ref = np.unwrap(clips[0].F[q]['yaw']); Y = []
            for c in clips: y = c.F[q]['yaw']; Y.append(y + 2 * np.pi * np.round((ref - y) / (2 * np.pi))); Y[-1] = np.unwrap(Y[-1]); ref = Y[-1]
            j_ = [int(np.clip(round((t - tt[0]) * FPS), 0, n - 1)) for t, _ in joins]
            for i, j in enumerate(j_): Y[i + 1] = Y[i + 1] + 2 * np.pi * np.round((Y[i][j] - Y[i + 1][j]) / (2 * np.pi))
            yaw = sum(w * y for w, y in zip(Wt, Y)); pitch = sum(w * c.F[q]['pitch'] for w, c in zip(Wt, clips)); S = []
            for a, b, i in [(a, b, i) for i, c in enumerate(clips) for a, b in runs(c.F[q]['on'] & (who_ == i))]: m = slice(a, b); S.append([a, b, np.median((clips[i].F[q]['ball'] + st)[m, :2], axis=0), float(np.median(Y[i][m])), i])
            S.sort(key=lambda x: x[0]); M = [S[0]]
            for e in S[1:]:
                o = M[-1]; d = np.linalg.norm(e[2] - o[2]); dy = abs(e[3] - o[3])
                if (d < .035 and dy < .20 and e[0] - o[1] < 16) or (d < .015 and dy < .1): o[1] = e[1]; continue
                need = int(FPS * (.24 + .25 * min(d, .5))); gap = e[0] - o[1]
                if gap < need and e[4] != o[4]:
                    c = (e[0] + o[1]) // 2; o[1] = min(o[1], c - need // 2); e[0] = max(e[0], c + need - need // 2); e.append('join')
                    if land and q in land and abs(tt[e[0]] - land[q]) < .5: e[0] = int(round((land[q] - tt[0]) * FPS)); o[1] = e[0] - need
                M.append(e)
            pos = ball.copy(); on = np.zeros(n); yw = yaw.copy()
            for e in M: pos[e[0]:e[1], :2] = e[2]; pos[e[0]:e[1], 2] = 0; on[e[0]:e[1]] = 1; hu = sm((np.degrees(pitch[e[0]:e[1]]) - 8) / 14); dv = yaw[e[0]:e[1]] - e[3]; yw[e[0]:e[1]] = e[3] + np.maximum(dv * hu * .7 * np.sign(dv), np.abs(dv) - .14) * np.sign(dv)      # it may turn on the ball
            for o, e in zip(M, M[1:]):
                a, b = o[1], e[0]; L = b - a
                if L < 1: continue
                u = (np.arange(L) + 1) / (L + 1); w = sm(u)[:, None]
                if e[-1] == 'join':
                    d = np.linalg.norm(e[2] - o[2]); g = np.interp(u, np.linspace(0, 1, 60), g_); pos[a:b, :2] = o[2] + (e[2] - o[2]) * g[:, None]; pos[a:b, 2] = np.interp(u, np.linspace(0, 1, 60), z_) * (.03 + .10 * min(d, .6)); yw[a:b] = yw[a - 1] + (e[3] - yw[a - 1]) * g; pitch[a:b] = pitch[a - 1] * (1 - w[:, 0]) + pitch[min(b, n - 1)] * w[:, 0]
                else: pos[a:b, :2] = ball[a:b, :2] + (o[2] - ball[a, :2]) * (1 - w) + (e[2] - ball[b - 1, :2]) * w; yw[a:b] = yaw[a:b] + (yw[a - 1] - yaw[a]) * (1 - w[:, 0]) + (e[3] - yaw[b - 1]) * w[:, 0]
            if M[0][0] > 0: pos[:M[0][0], :2] = ball[:M[0][0], :2] + (M[0][2] - ball[M[0][0], :2])
            if M[-1][1] < n: b = M[-1][1]; pos[b:, :2] = ball[b:, :2] + (M[-1][2] - ball[b - 1, :2])
            pt = np.where(on > 0, np.maximum(0, pitch - np.radians(6)), pitch); s.F[q] = dict(pos=pos, yaw=gf(yw, 1.5), pitch=gf(pt, 2.), on=on); s.steps[q] = M
        s.goals = {}; s.look = None; s.add = {}; s.plan = None; s.gaze = np.zeros((n, 3))

    def fade(s, A, C, w):
        """from one take to the next, every joint against its parent, always round the same way"""
        h = s.h; I = {b: i for i, b in enumerate(s.names)}; pa = [I.get(h.N[h.par[h.I[b]]], -1) if h.par[h.I[b]] >= 0 else -1 for b in s.names]; m = np.flatnonzero((w > 0) & (w < 1)); O_ = np.where(w[:, None, None, None] >= 1, C, A)
        if not len(m): return O_
        m = np.arange(max(m[0] - 1, 0), min(m[-1] + 2, len(w))); loc = lambda G: np.stack([G[m, i] if p < 0 else np.einsum('tji,tjk->tik', G[m, p], G[m, i]) for i, p in enumerate(pa)], 1); a, c = loc(A), loc(C); out = np.zeros_like(a)
        for i in range(len(pa)):
            rv = Ro.from_matrix(np.einsum('tji,tjk->tik', a[:, i], c[:, i])).as_rotvec()
            for k in range(len(rv)):
                L = np.linalg.norm(rv[k]); ref = rv[k - 1] if k else None
                if ref is not None and L > 1e-6: alt = rv[k] * (1 - 2 * np.pi / L); rv[k] = alt if np.linalg.norm(alt - ref) < np.linalg.norm(rv[k] - ref) else rv[k]
            r_ = a[:, i] @ Ro.from_rotvec(rv * w[m, None]).as_matrix(); out[:, i] = r_ if pa[i] < 0 else np.einsum('tij,tjk->tik', out[:, pa[i]], r_)
        O_ = O_.copy(); O_[m] = out; return O_

    # one picture of the body: trunk out of the take, then legs, arms, head
    def body(s, k, hands=True):
        h = s.h; h.L = [np.eye(3)] * len(h.N); h.root = np.zeros(3); h.fk()
        Gd = {h.I[n]: g for n, g in zip(s.names, s.G[k]) if n[:4] != 'ball'}
        for i, g in Gd.items(): h.L[i] = (Gd[h.par[i]].T if h.par[i] in Gd else np.eye(3)) @ g
        h.fk()
        for n, f in s.add.items(): h.L[h.I[n]] = h.L[h.I[n]] @ H.E(*(f(s.tt[k]) if callable(f) else f))
        h.fk(); m = (h.P[h.I['thigh_l']] + h.P[h.I['thigh_r']]) / 2; h.root = h.root + s.mid[k] + [0, 0, s.dz[k] if hasattr(s, 'dz') else 0] - m; h.fk(); need = 0.
        sole = B.SOLE[s.who]
        for q in 'lr':
            f = s.F[q]; R = B.zrot(f['yaw'][k]); ax = R @ np.array([1., 0, 0]); d = h.J[h.I['foot_' + q]] - h.J[h.I['ball_' + q]]; Gf = H.axang(ax, f['pitch'][k]) @ R; bz = h.J[h.I['ball_' + q]][2] + sole; ball = np.array([*f['pos'][k, :2], bz + f['pos'][k, 2]]); an = ball + Gf @ d
            low = an[2] + (Gf @ np.array([0, .045 * h.k / .1, -h.J[h.I['foot_' + q]][2]]))[2] - sole; an[2] += max(0, -low); T = h.P[h.I['thigh_' + q]]; l = np.linalg.norm(h.J[h.I['calf_' + q]] - h.J[h.I['thigh_' + q]]) + np.linalg.norm(h.J[h.I['foot_' + q]] - h.J[h.I['calf_' + q]]); need = min(need, an[2] + np.sqrt(max((.992 * l) ** 2 - ((T - an)[:2] ** 2).sum(), .01)) - T[2])
            pole = h.P[h.I['calf_' + q]] - (T + h.P[h.I['foot_' + q]]) / 2 + R @ np.array([0, -.05, 0]); h.limb('thigh_' + q, 'calf_' + q, 'foot_' + q, an, pole, .9995); h.glob('foot_' + q, Gf); h.L[h.I['ball_' + q]] = np.eye(3); h.fk(); bend = max(0., f['pitch'][k]) * (1. if f['on'][k] else .25)
            if bend > .01: h.glob('ball_' + q, H.axang(ax, -bend) @ Gf)
        s.need = need
        if s.look is not None and hands is not False: s.look(s, k, h)                    # it turns the upper back, so it comes before the hands
        if hands is True:
            for q, g in s.goals.items(): s.hold(q, g, k)
        return h

    def hold(s, q, g, k):
        """g = dict(w = how much, at = place in the palm, kind, along or palm, curl, lift): arrays over the pictures. The elbow stays where the recording has it."""
        h = s.h; w = g['w'][k]; c = g['curl'][k]; four = (c * .95, c, c * 1.03, c * 1.06); th = .3 + .45 * c
        if w <= 0: h.curl(q, four, th); return
        i = h.I['hand_' + q]; G0 = h.G[i].copy(); t = s._t; t.h = h
        if g['kind'][k] == 'rope':
            j = h.I['lowerarm_' + q]; free = h.G[j].T @ G0; s.tug(q, g['at'][k], unit(g['along'][k]), g['side'], g['lift'][k]); z = g['grab'][k]
            if z < 1:                                                        # on the way forward the hand hangs on the wrist as it was filmed
                G1 = h.G[j] @ free; G2 = h.G[i].copy(); Gz = G1 @ H.expm(H.logm(G1.T @ G2) * z); h.glob('hand_' + q, Gz); o = s.palm_point(h, q)[0] - h.P[i]; sh, el, wr = (h.P[h.I[x + q]] for x in ('upperarm_', 'lowerarm_', 'hand_')); h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, g['at'][k] - o, el - (sh + wr) / 2); h.glob('hand_' + q, Gz)
        else:                                                                # only the place changes, the hand stays as it was filmed
            sh, el, wr = (h.P[h.I[x + q]] for x in ('upperarm_', 'lowerarm_', 'hand_')); pole = el - (sh + wr) / 2; o = s.palm_point(h, q)[0] - wr
            for _ in range(2): h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, g['at'][k] - o, pole)
            h.glob('hand_' + q, G0 @ H.expm(H.logm(G0.T @ h.G[i]) * .6)); w = 1
        h.curl(q, four, th)
        if w < 1: G1 = h.G[i].copy(); h.glob('hand_' + q, G0 @ H.expm(H.logm(G0.T @ G1) * w)); h.curl(q, four, th)

    def tug(s, q, at, d, side, lift):
        """fist round a rope that runs to the wheel along d: thumb towards the wheel, the rope lies slantwise in the palm, the wrist as straight as that allows"""
        h = s.h; k = h.k / .1; sh, el, wr = (h.P[h.I[x + q]] for x in ('upperarm_', 'lowerarm_', 'hand_')); m = 1 if q == 'r' else -1; out = np.array([.375, .927, 0]) * m; pole = unit(el - (sh + wr) / 2); pole[2] = min(pole[2], .05); pole = pole + (.55 if q == 'l' else .20) * out + lift * (.6 * out + [0, 0, 1.]); wr = np.array(at)
        for _ in range(5):
            fore = unit(wr - h.P[h.I['lowerarm_' + q]]) if _ else unit(at - el); p = fore - d * (fore @ d); f0 = p + .5 * side; f0 = unit(f0 - d * (f0 @ d)); n = np.cross(d, f0) * m; a = np.arctan2(fore @ d, max(fore @ f0, .05)); a = np.clip(a, -np.radians(15), np.radians(48)); f = f0 * np.cos(a) + d * np.sin(a); wr = np.asarray(at) - n * .030 * k - f * .072 * k; h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, wr, pole)
        h.hand(q, f, n)

    def palm_point(s, h, q):
        """middle of the closed hand (where a rope would run), as people_body.grip counts it"""
        i = h.I['hand_' + q]; w, m = h.P[i], h.P[h.I['middle_01_' + q]]; n = unit(np.cross(h.P[h.I['index_01_' + q]] - w, h.P[h.I['pinky_01_' + q]] - w)) * (1 if q == 'r' else -1); f = unit(m - w); n = unit(n - f * (n @ f)); return w + n * .030 * h.k / .1 + f * .072 * h.k / .1, n

    def solve(s):
        """hips a little lower where a leg would be too short, softly in time; then everything"""
        n = len(s.tt); s.dz = np.zeros(n); N = np.zeros(n)
        for k in range(n): s.body(k, False); N[k] = s.need
        lo = -np.array([(-N[max(0, k - 6):k + 7]).max() for k in range(n)]); s.dz = gf(lo, 5.); L, R, P = [], [], []; s._t = type('T', (), {})()
        if s.plan:
            s.P0 = {'thigh_' + q: np.zeros((n, 3)) for q in 'lr'}; s.rec = {q: np.zeros((n, 3)) for q in 'lr'}; s.recn = {q: np.zeros((n, 3)) for q in 'lr'}; s.sh = {q: np.zeros((n, 3)) for q in 'lr'}
            for k in range(n):
                h = s.body(k, None)
                for q in 'lr': s.rec[q][k], s.recn[q][k] = s.palm_point(h, q); s.sh[q][k] = h.P[h.I['upperarm_' + q]]; s.P0['thigh_' + q][k] = h.P[h.I['thigh_' + q]]
            s.arm = {q: np.linalg.norm(h.J[h.I['lowerarm_' + q]] - h.J[h.I['upperarm_' + q]]) + np.linalg.norm(h.J[h.I['hand_' + q]] - h.J[h.I['lowerarm_' + q]]) for q in 'lr'}; s.plan(s)
        for _ in range(4 if s.plan and any('lift' in g for g in s.goals.values()) else 0):                                  # raise an elbow that would touch the rail
            bad = 0
            for q, g in s.goals.items():
                if 'lift' not in g: continue
                add = np.zeros(n)
                for k in np.flatnonzero(g['w'] > .2)[::2]:
                    h = s.body(k, None); s.hold(q, g, k); a_, b_, c_ = (h.P[h.I[x + q]] for x in ('upperarm_', 'lowerarm_', 'hand_')); u = np.linspace(0, 1, 12)[:, None]; p = np.concatenate([a_ + (b_ - a_) * u, b_ + (c_ - b_) * u]); m = np.abs(p[:, 0] - 12.627) < .11
                    if m.any(): d = (8.795 - DECK - p[m, 2]).max(); add[k:k + 2] = max(0, d) * 2.2 if d > .004 else 0
                bad += (add > 0).sum(); g['lift'] = g['lift'] + gf(np.array([add[max(0, k - 5):k + 6].max() for k in range(n)]), 3.)
            if not bad: break
        for k in range(n): h = s.body(k); L.append(np.array(h.L)); R.append(np.array(h.root)); P.append(h.P.copy())
        s.L, s.R, s.P = np.array(L), np.array(R), np.array(P); return s

    def save(s, f, **kw): np.savez(f, t=s.tt, L=s.L.astype('f4'), root=s.R, P=s.P.astype('f4'), **{f'on_{q}': s.F[q]['on'] for q in 'lr'}, **{f'ball_{q}': s.F[q]['pos'] for q in 'lr'}, dz=s.dz, gaze=s.gaze, names=np.array(s.h.N), **{f'goal_{q}': g['at'] for q, g in s.goals.items()}, **{f'goalw_{q}': g['w'] for q, g in s.goals.items()}, **kw)


def looker(tt, keys, h, G_head, most=70, share=.45, level=.75):
    """keys = [(film second at which the eyes start for it, seconds the turn takes, place in own space)]: eyes go first, the head follows with the course of a real head turn. Between, the head keeps the small life of the recording."""
    E, _ = ease_real(); d0 = gf(np.einsum('tij,j->ti', G_head, [0, -1., 0]), 30., axis=0)
    def go(s, k, h):
        t = tt[k]; i = h.I['head']; e = h.P[i] + h.G[i] @ np.array([0, -.08, .08]) * h.k / .1; f = unit(d0[k]); d = f.copy(); g = f.copy()
        for t0, dur, at in keys:
            to = unit((at(t) if callable(at) else at) - e) if at is not None else f; ue = np.interp((t - t0) / max(.16, dur * .35), np.linspace(0, 1, len(E)), E); uh = np.interp((t - t0 - .07) / dur, np.linspace(0, 1, len(E)), E); d = H.expm(H.logm(H.swing(d, to)) * uh) @ d if uh > 0 else d; g = H.expm(H.logm(H.swing(g, to)) * ue) @ g if ue > 0 else g
        w = H.logm(H.swing(f, unit(d))); a = np.degrees(np.linalg.norm(w)); w = w * min(1, most / max(a, 1e-6)); tr = [('spine_03', .14), ('neck_01', share)]; done = 0.
        Gh = h.G[i].copy()
        for n, q in tr: j = h.I[n]; h.glob(n, H.expm(w * q) @ h.G[j])
        Gh = H.expm(w) @ Gh; f_, u_ = Gh @ [0, -1., 0], Gh @ [0, 0, 1.]; z_ = np.array([0, 0, 1.]) - f_ * f_[2]; ro = np.arctan2(np.cross(u_, unit(z_)) @ f_, u_ @ unit(z_)) * level * min(1, np.linalg.norm(z_) * 1.6); h.glob('neck_01', H.axang(f_, ro * .4) @ h.G[h.I['neck_01']]); h.glob('head', H.axang(f_, ro) @ Gh); s.gaze[k] = unit(g)
    return go


# ---------------------------------------------------------------- the two scenes
from scipy.interpolate import PchipInterpolator
def way(*p): a, b = np.array(p, float).T; f = PchipInterpolator(a, b); return lambda t: float(f(np.clip(t, a[0], a[-1])))


W2, W2E = W3(11.935, -1.50, 8.985), W3(11.965, -1.565, 8.983)             # the small wheel and where the rope leaves it
ARM, ARM0, TIP = W3(13.20, -1.62, 8.87), -30., .68                         # hinge of the iron arm, its turn while the child holds the basket, its length
def tip(a): a = np.radians(a); return ARM + [-TIP * np.sin(a), -TIP * np.cos(a), 0]
SOCK, HERON, OX = W3(-2.4, -.755, 8.70), W3(-26, -6, 26), W3(19.5, 7, 21.5)


RAIL = 8.733 - DECK                                                       # the rope lies on the west rail when the hand is lower
def rope_way(p):
    """length of rope from the wheel to a place in the hand, over the rail when it must"""
    p = np.atleast_2d(p); k = np.clip((12.627 - W2E[0]) / np.maximum(p[:, 0] - W2E[0], 1e-3), 0, 1); c = W2E + (p - W2E) * k[:, None]; low = (p[:, 0] > 12.64) & (c[:, 2] < RAIL); c[:, 2] = np.where(low, RAIL, c[:, 2]); return np.linalg.norm(c - W2E, axis=1) + np.linalg.norm(p - c, axis=1), c, low


def rope_hands(a):
    """Hand over hand. On the rope: exactly as far from the wheel as the rope has run, the side of the recorded hand kept. On the way forward: the recorded way, bent so that it ends where the next pull begins."""
    c, tt, n = PH.catches(), a.tt, len(a.tt); tr = PM.travel(tt); K = lambda t: int(np.clip(round((t - tt[0]) * FPS), 0, n - 1)); end = {'r': W3(13.08, -1.91, 8.55), 'l': W3(12.95, -2.36, 8.55)}; a.pull = []
    for q in 'lr':
        rec = gf(a.rec[q], 1.5, axis=0); at = rec.copy(); e0 = unit(end[q] - W2E); mine = [i for i in range(10) if PH.HOLD[i][1] == q]; parts = []
        for i in mine:
            ka, kb = K(c[i]), K(c[i + 1] + .10); m = np.arange(ka, kb + 1); d = rec[m] - W2E; rr = np.linalg.norm(d, axis=1); run = tr[m] - tr[ka]; lat = d - (d @ e0)[:, None] * e0; ln = np.linalg.norm(lat, axis=1); lat = lat * (np.minimum(ln, .16) / (ln + 1e-9))[:, None]; best = None
            for r0 in np.arange(.22, .90, .01):
                r = r0 + run; g = np.interp(r, [.5, 1.2], [0, 1]); way_ = W2E + (np.array([[13.0, W2E[1] + (end[q][1] - W2E[1]) * .8, 8.93 - DECK]]) - W2E) * (r / 1.05)[:, None]; far = W2E + e0 * r[:, None]; p = way_ * (1 - g)[:, None] + far * g[:, None] + lat * (np.clip(r / .9, 0, 1) * .6)[:, None]; x = p[:, 0]; p[:, 2] = np.maximum(p[:, 2], (8.80 - DECK) * (np.abs(x - 12.627) < .12))
                for _ in range(4): R_ = rope_way(p)[0]; p = p + unit(p - W2E) * (r - R_)[:, None]
                wr = np.linalg.norm(p - a.sh[q][m], axis=1); ov = np.maximum(0, wr - a.arm[q] * .97 - .045); un = np.maximum(0, .29 - wr); cost = .3 * ((r - rr) ** 2).mean() + 600 * (ov ** 2).mean() + 300 * (un ** 2).mean()
                if best is None or cost < best[0]: best = cost, r0, p, ov.max(), un.max()
            at[m] = best[2]; parts.append((ka, kb)); a.pull.append((i, q, round(float(best[1]), 2), round(float(best[3]), 3), round(float(best[4]), 3)))
        f = parts[0][0]; w = sm((np.arange(f) - (f - .7 * FPS)) / (.7 * FPS))[:, None]; at[:f] = rec[:f] + (at[f] - rec[f]) * w; e = parts[-1][1]; w = 1 - sm((np.arange(n - e - 1) + 1) / (.4 * FPS))[:, None]; at[e + 1:] = rec[e + 1:] + (at[e] - rec[e]) * w
        for (_, e), (f, _) in zip(parts, parts[1:]):
            m = np.arange(e, f + 1); u = rec[f] - rec[e]; g = np.clip((rec[m] - rec[e]) @ u / (u @ u), 0, 1); g = gf(np.maximum.accumulate(g), 4.); g = (g - g[0]) / (g[-1] - g[0]); g = .4 * g + .6 * sm(np.linspace(0, 1, len(m))); L = rec[e] + u * g[:, None]; s_ = np.sin(np.linspace(0, np.pi, len(m)))[:, None] ** .5; at[m] = at[e] + (at[f] - at[e]) * g[:, None] + (rec[m] - L) * .16 * s_
        if q == 'r': e = parts[-1][1]; m = np.arange(e, K(14.12)); u = sm((m - e) / (.45 * FPS))[:, None]; hip = a.mid[m] - a.mid[e]; at[m] = at[e] + hip * u + (W3(12.93, -2.02, 8.66) - at[e]) * u; w = 1 - sm((np.arange(n - m[-1] - 1) + 1) / (.35 * FPS))[:, None]; at[m[-1] + 1:] = rec[m[-1] + 1:] + (at[m[-1]] - rec[m[-1]]) * w      # she keeps the sheet in this hand
        x = at[:, 0]; over = np.exp(-((x - 12.64) / .13) ** 4); at[:, 2] = np.where((tt > 6) & (tt < 14.1), np.maximum(at[:, 2], (8.80 - DECK) * over), at[:, 2]); at = gf(at, 1.6, axis=0)
        hold = np.zeros(n)
        for ka, kb in parts: hold[ka:kb + 1] = 1
        if q == 'r': hold[parts[-1][1]:K(14.12)] = 1
        cu = gf(np.where(hold > 0, .86, .34), 2.4); aw = sm((tt - (c[mine[0]] - .5)) / .4) * (1 - sm((tt - 14.10) / .3)); a.goals[q] = dict(w=aw, at=at, kind=['rope'] * n, along=unit(np.where(rope_way(at)[2][:, None], rope_way(at)[1], W2E) - at), curl=np.where(tt > 14.1, .5, cu), grab=np.clip(gf(hold, 3.) * 1.25 - .125, 0, 1), lift=np.full(n, .03), side=unit(np.array([.375, .927, .55]) * ([1, 1, 1] if q == 'l' else [-1, -1, 1])))
        setattr(a, 'hold_' + q, hold)


def spot(c, tt, t0, t1, to, keep=.2):
    """a turn on the spot: of the way of the recording only a little is kept, by t1 the person stands at `to`"""
    k = lambda t: int(round((t - tt[0]) * FPS)); a = c.mid[k(t0), :2].copy(); m = c.mid[:, :2].copy(); w = sm((tt - t0) / (t1 - t0)); w2 = np.where(tt < t0, 0, 1.); e = a + (m[k(t1)] - a) * keep; return c.shift(lambda j: ((a + (m[j] - a) * keep) - m[j]) * min(1., max(0., (tt[j] - t0) / .1)) + (np.array(to) - e) * w[j])


def carry(a, t0, wide=.13, front=.27, up=.27):
    """arms full of cloth: from t0 on the hands stay before the chest"""
    tt = a.tt; n = len(tt); k = a.h.k / .1; d = a.P0['thigh_l'] - a.P0['thigh_r']; f = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); f = gf(f, 4.); w = sm((tt - t0) / .3)[:, None]
    for q, m in (('l', 1), ('r', -1)):
        p = a.mid + np.stack([np.cos(f) * m * wide * k + np.sin(f) * front * k, np.sin(f) * m * wide * k - np.cos(f) * front * k, 0 * f + up * k], 1); g = a.goals[q]; g['at'] = np.where(tt[:, None] < t0, g['at'], g['at'] * (1 - w) + p * w); g['kind'] = ['move' if t > t0 else x for t, x in zip(tt, g['kind'])]; g['w'] = np.where(tt > t0, np.maximum(g['w'], w[:, 0]), g['w']); g['curl'] = np.where(tt > t0, .6, g['curl'])


def woman_A(tt):
    h = B.human('woman'); c = PH.catches(); d = 1 / 60; r = PH.rec_time
    w1 = lambda t: float(np.interp(t, [4.3, 5.3, 6.5], [.35, .62, 1.42])) if t < 6.5 else float(r(t)[1]) if t < c[6] else 4.90 + (t - c[6]) * .78
    w2 = lambda t: 2.47 + (t - c[6]) * .78 if t < c[6] else float(r(t)[1]) if t < 14.04 else 4.90 + (t - 14.04) * .6
    A1 = Clip(h, 'woman', '79_02', tt, w1, (9., 13.10, -2.09, -112, 1.4)); A2 = Clip(h, 'woman', '79_02', tt, w2, (A1, c[6], 0)); T = Clip(h, 'woman', '62_13', tt, way((13.7, .75), (14.05, .95), (14.95, 2.25), (15.6, 2.6)), (A2, 14.15, 0)); spot(T, tt, 14.1, 15.1, (13.10, -2.12)); W = Clip(h, 'woman', '142_14', tt, way((14.5, 1.5), (15.1, 1.95), (16.8, 3.65), (17.2, 3.9)), (15.1, 13.10, -2.12, 65.5))
    a = Act('woman', tt, [A1, A2, T, W], [(c[6], .18), (14.15, .15), (15.1, .18)]); a.plan = lambda a: (rope_hands(a), carry(a, 14.14)); back = lambda t: 1 - sm((t - 14.05) / .5); a.add = {'spine_01': lambda t: (-10 * back(t), 0, 0), 'spine_02': lambda t: (-7 * back(t), 0, 0)}
    G = a.G[:, a.names.index('head')]; on = lambda x: (lambda t: W3(min(x + float(PM.travel(t)), 11.6), -.85, 8.75)); a.look = looker(tt, [(4.6, .5, on(8.2)), (8.8, .45, on(6.0)), (11.95, .4, on(4.9)), (13.2, .4, lambda t: W3(12.55, -1.9, 8.6)), (14.1, .3, None)], h, G); return a


def child_A(tt):
    h = B.human('child'); A1 = Clip(h, 'child', '14_10', tt, way((4.3, 4.0), (9., 5.9), (12.1, 7.5), (12.8, 8.0)), (8., 13.42, -2.86, -118, 1.)); P = Clip(h, 'child', '80_34', tt, lambda t: np.clip(t - 7.7, 3.2, 8.3), (13.2, 13.32, -2.88, -112, .7)); T = Clip(h, 'child', '142_01', tt, way((13.8, 32.6), (14.1, 32.9), (14.85, 34.2), (15.2, 34.7), (17.2, 35.2)), (P, 14.2, 0)); spot(T, tt, 14.1, 14.85, (13.68, -2.84)); W = Clip(h, 'child', '142_14', tt, way((14.1, 1.3), (14.85, 1.95), (16.5, 3.85), (17.2, 4.5)), (14.85, 13.78, -2.86, 68.))
    a = Act('child', tt, [A1, P, T, W], [(12.28, .22), (14.2, .18), (14.83, .18)], land={'r': 12.18})
    def plan(a):
        n = len(tt); at = np.repeat((tip(ARM0) + W3(-.07, -.14, DECK - .18))[None], n, 0); w = sm((tt - 4.4) / .3) * (1 - sm((tt - 12.40) / .22)); a.goals['r'] = dict(w=w, at=at * w[:, None] + a.rec['r'] * (1 - w[:, None]), kind=['rest'] * n, palm=np.array([.1, .35, -1.]), curl=np.where(tt < 12.4, .5, .5 + .3 * sm((tt - 12.8) / .1) * (1 - sm((tt - 14.) / .1)))); a.goals['l'] = dict(w=0 * tt, at=a.rec['l'], kind=[''] * n, curl=.38 + .42 * sm((tt - 12.8) / .1) * (1 - sm((tt - 14.) / .1)))
    a.plan = lambda a: (plan(a), carry(a, 14.05)); G = a.G[:, a.names.index('head')]; k = lambda t: int(np.clip(round((t - tt[0]) * FPS), 0, len(tt) - 1)); foot = lambda t: a.F['r']['pos'][k(t)] + [0, 0, .04]; on = lambda t: W3(min(4.6 + float(PM.travel(t)), 11.6), -1.1, 8.6)
    a.look = looker(tt, [(4.6, .5, on), (11.75, .35, foot), (12.35, .35, on), (13.0, .3, lambda t: W3(12.62, -2.3, 8.6)), (14.1, .3, None)], h, G); return a


def woman_B(tt):
    h = B.human('woman'); W = Clip(h, 'woman', '111_36', tt, way((52.3, 2.775), (54.34, 5.32), (54.84, 5.7)), (53.75, 16.20, -3.12, 209, .5)); T = Clip(h, 'woman', '142_07', tt, way((53.9, 34.6), (54.45, 35.2), (55.5, 36.75), (56.4, 37.4)), (W, 54.3, 0))
    a = Act('woman', tt, [W, T], [(54.3, .24)]); G = a.G[:, a.names.index('head')]; a.look = looker(tt, [(53.15, .45, SOCK), (53.95, .45, HERON), (54.5, .75, OX)], h, G, most=78); return a


def child_B(tt):
    h = B.human('child'); C = Clip(h, 'child', '142_19', tt, way((52.3, 31.6), (53.45, 32.75), (54.75, 34.85), (55.3, 35.4), (56.4, 36.7)), (54.9, 15.70, -3.07, 215, .1), mirror=True)
    a = Act('child', tt, [C], []); G = a.G[:, a.names.index('head')]; k = lambda t: int(np.clip(round((t - tt[0]) * FPS), 0, len(tt) - 1)); foot = lambda t: a.F['r']['pos'][k(t)] + [0, 0, .04]
    a.look = looker(tt, [(53.75, .35, SOCK), (54.45, .35, foot), (55.0, .5, OX)], h, G, most=78); return a


SCENE = dict(woman_A=woman_A, child_A=child_A, woman_B=woman_B, child_B=child_B)


def bend(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))


def report(name, a):
    h, tt, P = a.h, a.tt, a.P; I = h.I; o = [name + ' %d pictures' % len(tt)]; [o.append('   clip %d %s: ' % (i, q) + ' '.join('%.2f-%.2f' % (tt[x], tt[y - 1]) for x, y in runs(c.F[q]['on']))) for i, c in enumerate(a.clips) for q in 'lr' if '-v' in sys.argv]
    if name[-1] == 'A': see = (tt > 5.5) & (tt < 14.05)
    else: see = (tt > 52.95) & (tt < 55.7)
    for q in 'lr':
        J = lambda n: P[:, I[n + q]]; B0 = J('ball_'); on = a.F[q]['on'] > 0; sl = max([np.linalg.norm(B0[i:j, :2] - np.median(B0[i:j, :2], axis=0), axis=1).max() for i, j in runs(on & see) if j - i > 3] or [0])
        el, wr, kn = bend(J('lowerarm_') - J('upperarm_'), J('hand_') - J('lowerarm_')), bend(J('hand_') - J('lowerarm_'), J('middle_01_') - J('hand_')), bend(J('calf_') - J('thigh_'), J('foot_') - J('calf_')); hv = np.linalg.norm(np.diff(J('hand_'), axis=0), axis=1) * FPS; ha = np.linalg.norm(np.diff(J('hand_'), 2, axis=0), axis=1) * FPS ** 2; m = see[1:]
        o.append(f'{q}: foot slides {sl * 1000:.1f} mm, elbow most {el[see].max():.0f} wrist {wr[see].max():.0f} (at {tt[see][wr[see].argmax()]:.2f}) knee {kn[see].max():.0f} least {kn[see].min():.0f}, hand most {hv[m].max():.1f} m/s, acc {np.percentile(ha[see[2:]], 99):.0f} most {ha[see[2:]].max():.0f} m/s2 at {tt[2:][see[2:]][ha[see[2:]].argmax()]:.2f}')
        ya = np.degrees(a.F[q]['yaw']) - np.degrees(np.unwrap(np.arctan2(*(P[:, I['thigh_l']] - P[:, I['thigh_r']])[:, [1, 0]].T))); ya = (ya + 180) % 360 - 180; o.append(f'   foot against hips {ya[see].min():.0f}..{ya[see].max():.0f} degrees, lands ' + ' '.join('%.2f(%.2f %.2f)%s' % (tt[min(e[0], len(tt) - 1)], *e[2], '*' if e[-1] == 'join' else '') for e in a.steps[q]))
    s = P[:, I['clavicle_l']] - P[:, I['clavicle_r']]; t = P[:, I['thigh_l']] - P[:, I['thigh_r']]; tw = np.degrees(np.arctan2(s[:, 1], s[:, 0]) - np.arctan2(t[:, 1], t[:, 0])); tw = (tw + 180) % 360 - 180; o.append(f'   chest against hips {tw[see].min():.0f}..{tw[see].max():.0f}, hips lowered {-a.dz.min() * 100:.1f} cm')
    if hasattr(a, 'pull'):
        for q in 'lr':
            m = getattr(a, 'hold_' + q) > 0; D = []
            for k in np.flatnonzero(m): h.L, h.root = list(a.L[k]), a.R[k]; h.fk(); D.append(np.linalg.norm(a.palm_point(h, q)[0] - a.goals[q]['at'][k]))
            D = np.array(D); o.append(f'   hand {q} from the rope: mean {D.mean() * 1000:.1f} mm, most {D.max() * 1000:.0f} mm at {tt[m][D.argmax()]:.2f}, {(D > .01).mean() * 100:.0f} % over 1 cm')
        for q in 'lr':
            m = (getattr(a, 'hold_' + q) > 0) & ((q == 'l') | (tt < 13.3)); R_ = rope_way(a.goals[q]['at'])[0]; i = np.flatnonzero(m[1:] & m[:-1]); e = (R_[i + 1] - R_[i]) - (PM.travel(tt[i + 1]) - PM.travel(tt[i])); o.append('   rope through hand %s: slips most %.1f mm a picture, %.0f mm in all' % (q, np.abs(e).max() * 1000, np.abs(e).sum() * 1000))
        for q in 'lr':
            p = np.concatenate([P[:, I['upperarm_' + q]][:, None] + (P[:, I['lowerarm_' + q]] - P[:, I['upperarm_' + q]])[:, None] * np.linspace(0, 1, 12)[None, :, None], P[:, I['lowerarm_' + q]][:, None] + (P[:, I['hand_' + q]] - P[:, I['lowerarm_' + q]])[:, None] * np.linspace(0, 1, 12)[None, :, None]], 1); d = np.where(np.abs(p[..., 0] - 12.627) < .036, 8.721 - DECK + .04 - p[..., 2], -1).max(1); o.append('   arm %s in the rail: deepest %.0f mm at %.2f, lift most %.2f' % (q, max(0, d[see].max()) * 1000, tt[see][d[see].argmax()], a.goals[q]['lift'].max()))
        o.append('   pulls (number, hand, starts from the wheel, out of reach) ' + str(a.pull))
    print('\n'.join(o), flush=True)


if __name__ == '__main__':
    n = sys.argv[1]; tt = np.arange(*SPAN[n[-1]], 1 / FPS); t0 = time.time(); a = SCENE[n](tt).solve(); a.save(f'{OUT}/act_{n}.npz', **({'hold_l': a.hold_l, 'hold_r': a.hold_r} if hasattr(a, 'pull') else {})); report(n, a); print('%.0f s' % (time.time() - t0))
