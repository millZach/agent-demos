"""RBT: the rabbit's surfaces in the rest pose (body, fur, coat, collar, waistcoat, ears) with bone weights. numpy only.
Everything is built on the rest sketch of gait.py and scaled by S at the end."""
import numpy as np
from gait import *

FUR, SKIN, EARM, WOOL, LINEN, VEST, BRASS, EYE, LINING, NAIL = range(10)
MATS = ['RBT_fur', 'RBT_underfur', 'RBT_ear', 'RBT_wool', 'RBT_linen', 'RBT_waistcoat', 'RBT_brass', 'RBT_eye', 'RBT_lining', 'RBT_claw']


# ---------- noise ----------
def _h(i, j, k, s): n = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 69069) & 0x7fffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff; return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
def noise(P, f, s=0):
    Q = np.asarray(P, float) * f + 91.7 + s * 3.13; I = np.floor(Q).astype(np.int64); u = Q - I; u = u * u * (3 - 2 * u); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _h(I[..., 0] + a, I[..., 1] + b, I[..., 2] + c, s) * (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
    return r


# ---------- distance fields and a simple surface-net mesher ----------
def cone(P, a, b, ra, rb, sq=(1, 1, 1)):
    """capsule with two radii; sq scales space (smaller = thicker in that direction)"""
    q = np.array(sq, float); a = np.array(a, float); b = np.array(b, float); X = P * q; a = a * q; b = b * q; ab = b - a; h = np.clip((X - a) @ ab / max(ab @ ab, 1e-12), 0, 1); return np.linalg.norm(X - a - h[..., None] * ab, axis=-1) - (ra + (rb - ra) * h)
def ell(P, c, r, R=None):
    X = P - np.array(c, float); X = X @ R if R is not None else X; r = np.array(r, float); k = np.linalg.norm(X / r, axis=-1); k2 = np.linalg.norm(X / (r * r), axis=-1); return k * (k - 1) / np.maximum(k2, 1e-9)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def blend(ds, k):
    d = ds[0]
    for e in ds[1:]: d = smin(d, e, k)
    return d


def nets(fn, lo, hi, h):
    """surface nets: one vertex per crossed cell, quads across crossed edges"""
    ax = [np.arange(l - 2 * h, u + 2 * h, h) for l, u in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = fn(G.reshape(-1, 3)).reshape(G.shape[:3]); neg = D < 0; nx, ny, nz = D.shape
    c = np.zeros((nx - 1, ny - 1, nz - 1), int); acc = np.zeros((nx - 1, ny - 1, nz - 1, 3)); cnt = np.zeros((nx - 1, ny - 1, nz - 1)); sl = [slice(0, -1), slice(1, None)]
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1): c += neg[sl[a], sl[b], sl[e]]
    act = (c > 0) & (c < 8); idx = -np.ones(act.shape, int); idx[act] = np.arange(act.sum())
    for axis in range(3):
        o = [q for q in range(3) if q != axis]
        for a in (0, 1):
            for b in (0, 1):
                s0 = [None] * 3; s1 = [None] * 3; s0[axis], s1[axis] = sl; s0[o[0]] = s1[o[0]] = sl[a]; s0[o[1]] = s1[o[1]] = sl[b]; d0, d1 = D[tuple(s0)], D[tuple(s1)]; x = (d0 < 0) != (d1 < 0); t = np.where(x, d0 / np.where(x, d0 - d1, 1), 0)
                p = np.zeros(act.shape + (3,)); p[..., axis] = t; p[..., o[0]] = a; p[..., o[1]] = b; acc += p * x[..., None]; cnt += x
    C = np.stack(np.nonzero(act), 1); V = (C + acc[act] / cnt[act][:, None]) * h + [a[0] for a in ax]; F = []
    for axis in range(3):
        o = [q for q in range(3) if q != axis]; s0 = [slice(1, -1)] * 3; s1 = [slice(1, -1)] * 3; s0[axis], s1[axis] = slice(0, -1), slice(1, None); a_, b_ = neg[tuple(s0)], neg[tuple(s1)]; E = np.stack(np.nonzero(a_ != b_), 1); fl = a_[a_ != b_]
        base = E.copy(); base[:, o[0]] += 1; base[:, o[1]] += 1; q = []
        for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): z = base.copy(); z[:, o[0]] -= a; z[:, o[1]] -= b; q.append(idx[z[:, 0], z[:, 1], z[:, 2]])
        q = np.stack(q, 1); flip = fl if axis != 1 else ~fl; q[~flip] = q[~flip][:, ::-1]; F.append(q)
    F = np.concatenate(F); vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]]) + np.cross(V[F[:, 2]], V[F[:, 3]])).sum(); return V, F if vol > 0 else F[:, ::-1]


def vnorm(V, F):
    F4 = np.where(F[:, 3:4] < 0, F[:, 2:3], F[:, 3:4]) if F.shape[1] == 4 else F[:, 2:3]; n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F4[:, 0]] - V[F[:, 1]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    np.add.at(N, F4[:, 0], n); return nrm(N)


# ---------- weights ----------
def W0(n): return np.zeros((n, NB), np.float32)
SPN = np.array([(0, 0, .200), (0, .006, .240), (0, .030, .296), (0, .072, .350), (0, .100, .386)])


def spine_w(P):
    """pelvis, lumbar, chest, neck, head by height along the back"""
    d = nrm(np.array([0, .32, .95])); h = P @ d; lv = [(np.array(J[b]) @ d) for b in ('lumbar', 'chest', 'neck', 'head')]; w = W0(len(P)); a = [ss(l - .020, l + .024, h) for l in lv[:2]] + [ss(lv[2] - .012, lv[2] + .012, h), ss(lv[3] - .012, lv[3] + .012, h)]
    w[:, 0] = 1 - a[0]; w[:, 1] = a[0] * (1 - a[1]); w[:, 2] = a[1] * (1 - a[2]); w[:, 3] = a[2] * (1 - a[3]); w[:, 4] = a[3]; return w


def seg_w(P, segs, tau):
    """segs: (bone, a, b). soft choice of the nearest bone"""
    D = np.stack([np.linalg.norm(P - np.array(a) - np.clip((P - np.array(a)) @ np.subtract(b, a) / (np.subtract(b, a) @ np.subtract(b, a)), 0, 1)[:, None] * np.subtract(b, a), axis=1) for _, a, b in segs], 1); D -= D.min(1, keepdims=True); e = np.exp(-(D / tau)); e /= e.sum(1, keepdims=True); w = W0(len(P))
    for i, (b, _, _) in enumerate(segs): w[:, BI[b]] += e[:, i]
    return w


class MB:
    def __init__(s): s.V, s.F, s.W, s.C, s.M, s.U, s.n = [], [], [], [], [], [], 0
    def add(s, V, F, W, mat, col=(1, 1, 1), uv=None):
        V = np.asarray(V, float); F = np.asarray(F, int); F = np.c_[F, -np.ones(len(F), int)] if F.shape[1] == 3 else F
        s.V.append(V); s.F.append(np.where(F < 0, -1, F + s.n)); s.W.append(np.asarray(W, np.float32)); s.C.append(np.broadcast_to(np.asarray(col, np.float32), (len(V), 3)).copy()); s.M.append(np.full(len(F), mat)); s.U.append(np.zeros((len(V), 2)) if uv is None else uv); s.n += len(V)
    def get(s): return [np.concatenate(q) for q in (s.V, s.F, s.W, s.C, s.M, s.U)]


def gridf(nu, nv, closed=False):
    a = np.arange(nu if closed else nu - 1); b = np.arange(nv - 1); A, B = np.meshgrid(a, b); A, B = A.ravel(), B.ravel(); A1 = (A + 1) % nu; return np.stack([A + B * nu, A1 + B * nu, A1 + (B + 1) * nu, A + (B + 1) * nu], 1)


def tufts(mb, P, N, D, W, L, wd, seed, col, mat=FUR, lift=.30):
    """fur as small bent blades: 5 points, 3 triangles each"""
    r = np.random.default_rng(seed); n = len(P); D = D - N * (D * N).sum(1, keepdims=True); D = nrm(D + r.normal(size=(n, 3)) * .17); D = D - N * (D * N).sum(1, keepdims=True); D = nrm(D); l = (np.broadcast_to(L, n) * np.exp(r.normal(size=n) * .28))[:, None]; lf = (lift * np.exp(r.normal(size=n) * .45))[:, None]
    d = nrm(D + N * lf); B = nrm(np.cross(D, N) + r.normal(size=(n, 3)) * .35); w = (np.broadcast_to(wd, n) * r.uniform(.7, 1.3, n))[:, None]; p0 = P - N * .0012; p1 = p0 + d * l * .55; p2 = p0 + nrm(D * 1.15 + N * lf * .45) * l
    V = np.stack([p0 - B * w, p0 + B * w, p1 + B * w * .72, p1 - B * w * .72, p2], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; F = np.concatenate([i + [0, 1, 2, 3], np.c_[i + [3, 2, 4], np.full((n, 1), -1)]]); c = np.asarray(col, float) * np.ones((n, 3)) * r.uniform(.86, 1.06, (n, 1)); c = np.repeat(c, 5, 0) * np.tile([.80, .80, .95, .95, 1.06], n)[:, None]
    mb.add(V, F, np.repeat(W, 5, 0), mat, np.clip(c, 0, 1))


def scatter(V, F, n, seed, keep=None):
    r = np.random.default_rng(seed); T = np.concatenate([F[:, :3], F[F[:, 3] >= 0][:, [0, 2, 3]]]) if F.shape[1] == 4 else F; a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    if keep is not None: a = a * keep[T].mean(1)
    k = r.choice(len(T), n, p=a / a.sum()); u = r.random((n, 2)); m = u.sum(1) > 1; u[m] = 1 - u[m]; b = np.c_[1 - u.sum(1), u]; f = lambda A: np.einsum('ij,ijk->ik', b, A[T[k]]); return f


WHITE = np.array([.86, .825, .765])


def build():
    mb = MB()
    # ---------- trunk ----------
    def trunk(P): return blend([ell(P, (0, -.004, .198), (.072, .070, .062)), cone(P, (0, .000, .225), (0, .026, .298), .060, .047, (1, 1, 1)), cone(P, (0, .026, .298), (0, .062, .338), .047, .035), cone(P, (0, .062, .338), (0, .092, .376), .035, .033), ell(P, (0, .030, .215), (.052, .048, .060))], .022)
    V, F = nets(trunk, (-.08, -.08, .12), (.08, .10, .42), .0062); N = vnorm(V, F); V = V + N * (noise(V, 60, 2) * .0016)[:, None]; W = spine_w(V); hid = (V[F][:, :, 2].min(1) > .268) & (V[F][:, :, 2].max(1) < .342); mb.add(V, F[~hid], W, SKIN, WHITE * .9)
    low = ss(.272, .244, V[:, 2] - .12 * V[:, 1]); neck = ss(.352, .364, V[:, 2]); f = scatter(V, F, 3300, 1, np.clip(low + neck, 0, 1)); P = f(V); D = np.stack([P[:, 0] * 2, -.35 * np.ones(len(P)), -np.ones(len(P))], 1); tufts(mb, P, nrm(f(N)), D, f(W), .0125, .00115, 11, WHITE)
    # scut: a round tuft, held up
    sc = np.array([0, -.081, .212]); V, F = nets(lambda P: ell(P, sc, (.0165, .017, .021)), sc - .03, sc + .03, .0055); N = vnorm(V, F); w = W0(len(V)); w[:, BI['scut']] = 1; mb.add(V, F, w, SKIN, WHITE); f = scatter(V, F, 1100, 2); P = f(V); n = 1100; tufts(mb, P, nrm(f(N)), nrm(P - sc) * .3 + [0, -.25, .8], f(w), .0170, .00115, 12, WHITE * 1.08, lift=1.3)
    # ---------- legs ----------
    for s in 'LR':
        p = {k: mir(v, s) for k, v in LEG.items()}; g = SG[s]
        def leg(P):
            return blend([ell(P, p['hip'] + [g * .002, -.004, -.004], (.043, .056, .055)), cone(P, p['hip'] + [g * .002, .014, -.012], p['knee'] + [0, -.006, 0], .046, .029, (1.10, 1, 1)), cone(P, p['knee'] + [0, -.004, 0], p['knee'] * .5 + p['hock'] * .5, .0280, .0205), cone(P, p['knee'] * .5 + p['hock'] * .5, p['hock'], .0205, .0120), cone(P, p['hock'], p['ball'], .0130, .0135, (.86, 1, 1)), cone(P, p['ball'] + [0, -.004, 0], p['toe'] + [0, .010, 0], .0140, .0100, (.72, 1, 1)), ell(P, p['hock'] + [0, -.004, .002], (.010, .013, .013))], .012)
        lo = np.min([v for v in p.values()], 0) - .062; hi = np.max([v for v in p.values()], 0) + .062; V, F = nets(leg, lo, hi, .0052); N = vnorm(V, F)
        toe = V[:, 1] > .040; V[:, 0] += 0; W = seg_w(V, [('pelvis', p['hip'] + [0, -.02, .06], p['hip'] + [0, -.01, .030]), ('thigh' + s, p['hip'], p['knee']), ('shin' + s, p['knee'], p['hock']), ('meta' + s, p['hock'], p['ball']), ('toes' + s, p['ball'], p['toe'])], .0062); hold = np.maximum(ss(.165, .212, V[:, 2]), ss(.012, -.030, V[:, 1]) * ss(.105, .145, V[:, 2])); W *= (1 - hold)[:, None]; W[:, 0] += hold          # the haunch itself stays on the hip
        dirt = WHITE * (1 - ss(-.055, -.105, V[:, 2])[:, None] * np.array([.30, .38, .48])); mb.add(V, F, W, SKIN, dirt * .92)
        k = .75 + .7 * ss(.03, -.03, V[:, 2]); k *= 1 - .6 * ss(.205, .225, V[:, 2]); f = scatter(V, F, 4300, 20 + (s == 'R'), k); P = f(V); n = len(P)
        segd = np.stack([p['knee'] - p['hip'], p['hock'] - p['knee'], p['ball'] - p['hock'], p['toe'] - p['ball']]); segd = nrm(segd); wt = f(W); D = wt[:, [BI[b + s] for b in ('thigh', 'shin', 'meta', 'toes')]] @ segd + wt[:, :1] * [0, -.3, -.8] + [0, -.15, -.35]
        L = .0125 - .0055 * ss(.02, -.06, P[:, 2]) + .003 * ss(.0, -.05, P[:, 1]) * ss(.12, .16, P[:, 2]); tufts(mb, P, nrm(f(N)), D, wt, L, .00115, 22 + (s == 'R'), f(dirt))
        for q in (-1.4, -.45, .5, 1.45):              # claws
            a = p['toe'] + [q * .0055, .018 - abs(q) * .003, .001]; c = np.linspace(0, 2 * np.pi, 5)[:-1]; ring = np.stack([np.cos(c) * .0016, 0 * c, np.sin(c) * .0016], 1) + a; vv = np.concatenate([ring, [a + [0, .008, -.004]]]); ww = W0(5); ww[:, BI['toes' + s]] = 1; mb.add(vv, [[i, (i + 1) % 4, 4] for i in range(4)], ww, NAIL, (.30, .24, .20))
    # ---------- head ----------
    hd = np.array([0, .122, .432])
    def head(P):
        d = [ell(P, (0, .118, .436), (.0355, .0415, .0360)), ell(P, (0, .146, .424), (.0255, .0320, .0275)), ell(P, (0, .167, .416), (.0175, .0165, .0185)), cone(P, (0, .092, .392), (0, .110, .425), .023, .025)]
        for g in (-1, 1): d += [ell(P, (g * .0205, .134, .417), (.0205, .0250, .0230)), ell(P, (g * .0085, .172, .411), (.0100, .0110, .0105)), ell(P, (g * .0140, .101, .455), (.0120, .0120, .0110))]
        return blend(d, .010)
    V, F = nets(head, (-.05, .05, .36), (.05, .21, .48), .0046); N = vnorm(V, F); W = W0(len(V)); a = ss(.385, .412, V[:, 2] + .25 * (V[:, 1] - .1)); W[:, BI['head']] = a; W[:, BI['neck']] = 1 - a; HT = lambda q: HP1 + HK * (q - HP0); mb.add(HT(V), F, W, SKIN, WHITE * .95)
    f = scatter(V, F, 3600, 30, 1 - .6 * ss(.165, .19, V[:, 1])); P = f(V); L = .0030 + .0072 * ss(.185, .115, P[:, 1]); D = np.stack([P[:, 0] * 6, -np.ones(len(P)), -.35 * np.ones(len(P))], 1); tufts(mb, HT(P), nrm(f(N)), D, f(W), L, .00095, 31, WHITE)
    for g in (-1, 1):                                  # eyes: dark, wet, pink in the light
        c = np.array([g * .0300, .143, .4385]); a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 13)[:-1], np.linspace(.05, np.pi - .05, 8)); v = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1).reshape(-1, 3) * .0078 + c; v = HT(v); w = W0(len(v)); w[:, BI['head']] = 1; mb.add(v, gridf(12, 8, True)[:, ::-1], w, EYE, (.12, .018, .016))
    # ---------- ears: a cupped leaf, thin, white behind and pink inside ----------
    nu, nv = 13, 30
    for s in 'LR':
        g = SG[s]; d = ear_dir(s); R = aframe(d, np.array([1., 0, 0])) @ ry(g * .55); O = mir(EAR0, s); u = np.linspace(-1, 1, nu); v = np.linspace(0, 1, nv); U, Q = np.meshgrid(u, v)
        w = np.interp(Q, [0, .06, .18, .38, .58, .76, .90, .97, 1], [.0120, .0145, .0210, .0265, .0275, .0235, .0150, .0072, .0008]); cur = np.interp(Q, [0, .15, .5, 1], [2.5, 2.0, 1.15, .5]); th = U * cur; rad = w / np.maximum(np.sin(np.minimum(cur, 1.57)), .3)
        X_ = np.sin(th) * rad * (1 + .05 * noise(np.stack([U * 0, Q * 3, Q * 0 + g], -1), 1.7)); Z_ = -(1 - np.cos(th)) * rad * .85 + .006 * np.sin(Q * 3.0)          # opening towards -z local, the front of the ear
        y_ = -.006 + Q * (EARL + .004); loc = np.stack([X_, y_, Z_], -1); n_ = np.stack([np.sin(th), 0 * th, np.cos(th)], -1); P1 = (loc + n_ * .0011).reshape(-1, 3); P2 = (loc - n_ * .0011).reshape(-1, 3); T = lambda q: q @ R.T + O
        w_ = W0(nu * nv); y = np.clip(y_.ravel() / EARL * NE - .5, 0, NE - 1); i0 = y.astype(int); i1 = np.minimum(i0 + 1, NE - 1); fr = y - i0; ar = np.arange(nu * nv); b0 = BI[f'ear{s}0']; np.add.at(w_, (ar, b0 + i0), 1 - fr); np.add.at(w_, (ar, b0 + i1), fr); hw = np.clip(1 - (y_.ravel() + .006) / .014, 0, 1); w_ *= (1 - hw)[:, None]; w_[:, BI['head']] += hw
        F = gridf(nu, nv); edge = np.abs(U.ravel()) ** 3; mb.add(T(P1), F, w_, EARM, WHITE * (1 - .10 * (1 - edge))[:, None]); mb.add(T(P2), F[:, ::-1], w_, EARM, np.array([.62, .33, .28]) * (1 - edge)[:, None] + WHITE * edge[:, None])
        rim = np.concatenate([np.arange(nv) * nu, (nv - 1) * nu + np.arange(1, nu), (np.arange(nv - 1)[::-1]) * nu + nu - 1]); k = len(rim); mb.add(np.concatenate([T(P1)[rim], T(P2)[rim]]), [[i, i + k, i + 1 + k, i + 1] for i in range(k - 1)], np.concatenate([w_[rim], w_[rim]]), EARM, WHITE)
        r = np.random.default_rng(40 + (s == 'R')); m = 2600; V1 = T(P1); F_ = F; f = scatter(V1, F_, m, 41 + (s == 'R')); tufts(mb, f(V1), nrm(f(n_.reshape(-1, 3) @ R.T)), np.broadcast_to(d, (m, 3)), f(w_), .0058, .0009, 43, WHITE, lift=.28)
        k = r.integers(0, len(rim), 420); q = rim[k]; out = (np.sign(U.ravel()[q])[:, None] * R[:, 0]) + d * .8; tufts(mb, (T(P1)[q] + T(P2)[q]) / 2, nrm(out), np.broadcast_to(d, (420, 3)), w_[q], .0062, .0009, 44, WHITE, lift=.8)
    # ---------- fore paws ----------
    for s in 'LR':
        p = {k: mir(v, s) for k, v in ARM.items()}; V, F = nets(lambda P: blend([cone(P, p['el'] * .3 + p['wr'] * .7, p['wr'], .0095, .0095), ell(P, p['tip'] - [0, .006, 0], (.0115, .0150, .0100))], .006), p['wr'] - .035, p['tip'] + .028, .0042); N = vnorm(V, F); W = seg_w(V, [('fore' + s, p['el'], p['wr']), ('paw' + s, p['wr'], p['tip'])], .004); mb.add(V, F, W, SKIN, WHITE * .92); f = scatter(V, F, 520, 50 + (s == 'R')); tufts(mb, f(V), nrm(f(N)), np.broadcast_to(p['tip'] - p['wr'], (520, 3)), f(W), .0068, .0010, 51, WHITE)
    coat(mb); V, F, W, C, M, U = mb.get(); V = V * S; W = W / W.sum(1, keepdims=True); return V, F, W, C, M, U


# ---------- clothes ----------
# rings down the back: centre (y, z), half width, half depth, tilt of the ring (radians, + = front edge lower)
RING = np.array([[.080, .360, .0385, .0385, .55], [.072, .350, .0420, .0405, .50], [.058, .335, .0520, .0450, .42], [.041, .314, .0580, .0510, .32], [.024, .290, .0610, .0570, .22], [.009, .264, .0650, .0630, .12], [.001, .245, .0705, .0690, .06], [-.003, .232, .0750, .0730, .02]])


def ring(v, th, off=0.):
    """th measured from the front (0) over the right side to the back (pi)"""
    k = np.linspace(0, 1, len(RING)); q = [np.interp(v, k, RING[:, i]) for i in range(5)]; x = np.sin(th) * (q[2] + off); y = np.cos(th) * (q[3] + off); sq = 1 + .05 * np.sin(2 * th) ** 2; x = x * sq; y = y * sq; return np.stack([x, q[0] + y * np.cos(q[4]), q[1] - y * np.sin(q[4])], -1)


def shell(mb, P, W, thick, mat, inner, col, ucol=None, uv=None, close=True, flip=False, ref=None):
    """a cloth grid (nv, nu, 3) with thickness and closed edges"""
    nv, nu = P.shape[:2]; F = gridf(nu, nv); V = P.reshape(-1, 3); N = vnorm(V, F); ref = V.mean(0) if ref is None else np.asarray(ref, float); flip = ((V - ref) * N).sum() < 0; F = F[:, ::-1] if flip else F; N = -N if flip else N; V2 = V - N * thick; W = W.reshape(-1, NB); col = np.broadcast_to(np.asarray(col, float), (len(V), 3)); mb.add(V, F, W, mat, col, uv); mb.add(V2, F[:, ::-1], W, inner, col * .8 if ucol is None else ucol, uv)
    G = np.arange(nu * nv).reshape(nv, nu); e = np.concatenate([G[0], G[1:, -1], G[-1, -2::-1], G[-2:0:-1, 0], G[:1, 0]]); k = len(e); bulge = V[e] - N[e] * thick * .5; q = np.concatenate([V[e], V2[e]]); f = np.array([[i, i + k, i + 1 + k, i + 1] for i in range(k - 1)]); f = f if not flip else f[:, ::-1]; mb.add(q, f, np.concatenate([W[e], W[e]]), mat, np.concatenate([col[e], col[e]]) * 1.25, None if uv is None else np.concatenate([uv[e], uv[e]]))
    return N


def coat(mb):
    r = np.random.default_rng(9); wool = np.array([1., 1., 1.])
    # body of the coat
    nu, nv = 84, 40; v = np.linspace(.10, 1, nv); gap = np.interp(v, [0, .12, .4, .75, 1], [.55, .42, .50, .80, 1.25]); u = np.linspace(0, 1, nu); Q, U = np.meshgrid(v, u, indexing='ij'); th = gap[:, None] + U * (2 * np.pi - 2 * gap[:, None])
    fold = lambda th, Q, a: (np.sin(th * 7 + 5.5 * Q + 1.2) * .5 + np.sin(th * 11 - 8 * Q) * .35 + np.sin(Q * 26 + 2.4 * np.cos(th) * 3) * .42) * a
    P = ring(Q, th, .0065); rad = nrm(P - ring(Q, th, -.03)); amp = .0010 + .0016 * ss(.35, .8, Q); d = fold(th, Q, amp) + noise(P, 45, 5) * .0012; seam = np.exp(-((th - np.pi) / .035) ** 2) + .7 * np.exp(-((np.abs(th - np.pi) - (.55 + .25 * np.cos(Q * 3))) / .03) ** 2); d = d - seam * .0014; P = P + rad * d[..., None]
    dust = 1 + .16 * noise(P, 30, 8) + .25 * ss(.35, .1, Q); W = spine_w(P.reshape(-1, 3)); W[:, 2] += W[:, 3] + W[:, 4]; W[:, 3:5] = 0; uv = np.stack([th * .062, Q * .16], -1).reshape(-1, 2)
    shell(mb, P, W, .0022, WOOL, LINING, wool * dust.reshape(-1, 1) * (1 - .45 * np.clip(seam, 0, 1)).reshape(-1, 1), uv=uv, flip=True)
    # tails: from the waist seam, one each side of the vent
    for s in 'LR':
        g = SG[s]; nu, nv = 24, 30; a = np.linspace(.045, 1.12, nu); w = np.linspace(0, 1, nv); Q, A = np.meshgrid(w, a, indexing='ij'); ua = (A - .045) / 1.075; ln = np.interp(ua, [0, .15, .42, .72, 1], [.980, 1.0, .88, .52, .16]); top = ring(np.full_like(A, .955), np.pi - g * A, .0078); q = Q * ln; e = np.interp(q, [0, .25, .6, 1], [0, .0135, .0205, .0225])
        P = top + np.stack([g * np.sin(A), -np.cos(A), 0 * A], -1) * e[..., None] + np.stack([-g * (.10 * q * (A * .066)) + g * .010 * q * (1 - ua), 0 * q, -q * TAILL], -1); fl = (np.sin(A * 9 + 1.3 * g) * .0042 + np.sin(A * 17 + 2) * .0014) * ss(.05, .9, q); P[..., 0] += g * np.sin(A) * fl; P[..., 1] -= np.cos(A) * fl
        y = np.clip((q * NT_ - .5), 0, NT_ - 1).ravel(); i0 = y.astype(int); i1 = np.minimum(i0 + 1, NT_ - 1); fr = y - i0; W = W0(nu * nv); ar = np.arange(nu * nv); b0 = BI[f'ct{s}0']; np.add.at(W, (ar, b0 + i0), 1 - fr); np.add.at(W, (ar, b0 + i1), fr); body = (np.clip(1 - q / .16, 0, 1)).ravel() ** 1.0; body = np.maximum(body, (ss(.70, 1.0, ua) * .55).ravel()); W *= (1 - body)[:, None]; W[:, 0] += body * .45; W[:, 1] += body * .55
        dst = (1 + .18 * noise(P, 30, 9) + .30 * ss(.75, 1., q)).reshape(-1, 1); shell(mb, P, W, .0022, WOOL, LINING, wool * dst, uv=np.stack([A * .062, .16 + q * .12], -1).reshape(-1, 2), ref=(0, 0, .22))
        c = ring(np.array(.93), np.pi - g * .30, .0100); button(mb, c, nrm(np.array([g * .3, -1, .1])), .0052, 'lumbar')
        # pocket flap on the hip
    # collar: turned down, standing a little at the back of the neck
    nu, nv = 60, 12; t = np.linspace(.42, 2 * np.pi - .42, nu); w = np.linspace(0, 1, nv); Q, T_ = np.meshgrid(w, t, indexing='ij'); hgt = np.interp(Q, [0, .4, 1], [.0, .0125, -.0085]); ofs = np.interp(Q, [0, .35, .5, 1], [.0045, .0050, .0085, .0155]); bk = .5 - .5 * np.cos(T_); P = ring(np.interp(Q, [0, 1], [.10, .10]), T_, 0) ; rad = nrm(P - ring(np.full_like(T_, .10), T_, -.03)); P = P + rad * (ofs + .0008 * noise(P, 60, 3))[..., None] + np.stack([0 * Q, 0 * Q, hgt * (.55 + .6 * bk)], -1)
    W = W0(nu * nv); W[:, 2] = .72; W[:, 3] = .28; shell(mb, P, W, .0026, WOOL, WOOL, wool * .82, uv=np.stack([T_ * .05, Q * .03], -1).reshape(-1, 2), flip=True)
    # Tenniel's stand-up linen collar
    Q, T_ = np.meshgrid(np.linspace(0, 1, 6), np.linspace(.22, 2 * np.pi - .22, 60), indexing='ij'); P = ring(np.full_like(T_, .06), T_, -.0015) + np.stack([0 * Q, -.003 * Q * 0, Q * (.0225 + .006 * np.exp(-((np.minimum(T_, 2 * np.pi - T_) - .22) / .35) ** 2))], -1); W = W0(P.shape[0] * P.shape[1]); W[:, 2] = .45; W[:, 3] = .55; shell(mb, P, W, .0010, LINEN, LINEN, (.80, .77, .70), flip=True)
    # waistcoat and watch chain
    Q, T_ = np.meshgrid(np.linspace(.10, 1.0, 22), np.linspace(-1.75, 1.75, 44), indexing='ij'); P = ring(Q, T_, .0030); W = spine_w(P.reshape(-1, 3)); W[:, 2] += W[:, 3] + W[:, 4]; W[:, 3:5] = 0; shell(mb, P, W, .0012, VEST, VEST, 1 + .2 * noise(P, 50, 4).reshape(-1, 1) * np.ones(3), ref=(0, .02, .29), uv=np.stack([T_ * .06, Q * .16], -1).reshape(-1, 2))
    for q in (.30, .45, .60, .75, .90): button(mb, ring(np.array(q), np.array(0.), .0045), nrm(np.array([0, 1, -.1])), .0030, 'chest' if q < .6 else 'lumbar')
    a = np.linspace(0, 1, 60); cp = ring(.72 + .14 * np.sin(np.pi * a), -.05 - 1.05 * a, .0062); tube(mb, cp, np.full(60, .0011) * (1 + .35 * np.sin(a * 190)), 5, BRASS, (.8, .56, .24), spine_w(cp))
    # sleeves
    for s in 'LR':
        p = {k: mir(v, s) for k, v in ARM.items()}; g = SG[s]; pts = np.array([p['sh'] + [-g * .016, -.004, .006], p['sh'] + [g * .004, 0, .002], p['sh'] * .55 + p['el'] * .45, p['el'], p['el'] * .5 + p['wr'] * .5, p['el'] * .08 + p['wr'] * .92]); k = np.linspace(0, 1, len(pts)); m = 40; q = np.linspace(0, 1, m); C = np.stack([np.interp(q, k, pts[:, i]) for i in range(3)], 1); C = np.stack([np.convolve(np.pad(C[:, i], 3, mode='edge'), np.ones(7) / 7, 'valid') for i in range(3)], 1)
        R_ = np.interp(q, [0, .12, .3, .55, .8, .90, .91, 1], [.0230, .0255, .0225, .0190, .0160, .0152, .0175, .0180]); T_ = nrm(np.gradient(C, axis=0)); X_ = np.array([1., 0, 0]); A = nrm(X_ - T_ * (T_ @ X_)[:, None]); B = np.cross(T_, A); n = 22; c = np.linspace(0, 2 * np.pi, n + 1)
        rr = R_[:, None] + (np.sin(q * 60)[:, None] * np.cos(c - 1.) * .5 + np.sin(q[:, None] * 34 + c * 2)) * .0011 * (ss(.2, .5, q) * (1 - ss(.86, .9, q)))[:, None]; P = C[:, None] + (np.cos(c)[None, :, None] * A[:, None] + np.sin(c)[None, :, None] * B[:, None]) * rr[..., None]
        V = P.reshape(-1, 3); W = seg_w(V, [('chest', p['sh'] - [g * .05, 0, 0], p['sh'] - [g * .012, 0, 0]), ('upper' + s, p['sh'], p['el']), ('fore' + s, p['el'], p['wr'])], .0060); shell(mb, P, W, .0018, WOOL, LINING, wool * (1 + .2 * noise(V, 32, 6))[:, None], uv=np.stack([np.tile(c * .018, m), np.repeat(q * .16, n + 1)], 1), flip=False)
        cu = p['wr'] * .97 + p['el'] * .03; ax = nrm(p['wr'] - p['el']); A2 = nrm(X_ - ax * (ax @ X_)); B2 = np.cross(ax, A2); h = np.linspace(-.004, .0035, 4); P = cu + h[:, None, None] * ax + (np.cos(c)[None, :, None] * A2 + np.sin(c)[None, :, None] * B2) * .0146; W = W0(4 * (n + 1)); W[:, BI['fore' + s]] = 1; shell(mb, P, W, .0008, LINEN, LINEN, (.78, .75, .68))


def button(mb, c, n, r_, bone):
    x = nrm(np.cross(n, [0, 0, 1.])); y = np.cross(n, x); a = np.linspace(0, 2 * np.pi, 11)[:-1]; R_ = [(1., 0.), (1., .25), (.8, .42), (.35, .5)]; V = np.concatenate([c + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * r_ * q + n * r_ * h for q, h in R_] + [[c + n * r_ * .5]]); F = [list(f) for f in gridf(10, 4, True)] + [[30 + i, 30 + (i + 1) % 10, 40, -1] for i in range(10)]; W = W0(len(V)); W[:, BI[bone]] = 1; mb.add(V, F, W, BRASS, (.72, .50, .22))


def tube(mb, C, rad, n, mat, col, W):
    T_ = nrm(np.gradient(C, axis=0)); X_ = np.array([.13, .2, 1.]); A = nrm(X_ - T_ * (T_ @ X_)[:, None]); B = np.cross(T_, A); c = np.linspace(0, 2 * np.pi, n + 1)[:-1]; V = (C[:, None] + (np.cos(c)[None, :, None] * A[:, None] + np.sin(c)[None, :, None] * B[:, None]) * np.asarray(rad)[:, None, None]).reshape(-1, 3); mb.add(V, gridf(n, len(C), True), np.repeat(W, n, 0), mat, col)


def clear_legs(PO, F, MI, RT, M):
    """cloth stays outside the legs: every point of the coat below the waist is pushed out of the thigh and shin, softly"""
    k = np.zeros(PO.shape[1], bool); q = F[(MI == WOOL) | (MI == LINING)]; k[q[q >= 0]] = True; Ri = lambda b: np.linalg.inv(RT[b]); n = 0
    for f in range(len(M)):
        Mp = M[f, 0] @ Ri('pelvis'); L = (PO[f] - Mp[:3, 3]) @ Mp[:3, :3]; ix = np.nonzero(k & (L[:, 2] < .262 * S) & (L[:, 1] < .045 * S))[0]; P = PO[f, ix].astype(float); bk = -Mp[:3, 1]
        for s in 'LR':
            h, kn, hk = [M[f, BI[b + s]][:3, 3] for b in ('thigh', 'shin', 'meta')]
            for a, b, ra, rb in ((h + bk * .004 * S, h * .1 + kn * .9, .056, .034), (kn, hk, .033, .018)):
                ab = b - a; u = np.clip((P - a) @ ab / (ab @ ab), 0, 1); d = P - a - u[:, None] * ab; r = (ra + (rb - ra) * u) * S; l = np.linalg.norm(d, axis=1); d = d / np.maximum(l, 1e-6)[:, None] + bk * .6; d = nrm(d); w = ss(1.12, .92, l / r); P += d * (np.maximum(r * 1.05 - l, 0) * w)[:, None]; n += (w > 0).sum()
        PO[f, ix] = P
    return n


def pose(V, W, RT, M):
    """linear blend skinning with the four strongest bones"""
    ix = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, ix, 1); w = w / w.sum(1, keepdims=True); Ri = np.stack([np.linalg.inv(RT[b]) for b in BONES]); out = np.zeros((len(M), len(V), 3), np.float32); Vh = np.c_[V, np.ones(len(V))]
    for f in range(len(M)):
        A = (M[f] @ Ri)[:, :3, :]; out[f] = sum(w[:, k, None] * np.einsum('nij,nj->ni', A[ix[:, k]], Vh) for k in range(4))
    return out
