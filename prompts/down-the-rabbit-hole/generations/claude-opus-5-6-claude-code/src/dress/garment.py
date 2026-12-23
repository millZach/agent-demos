"""Turns simulated skirt grids into finished sewn garments, and shapes the bodice, bib, sleeves, stockings and boots. numpy only."""
import numpy as np
import common as C
from common import _rho, _q


# ---------------------------------------------------------------- interpolation on the simulated grids
def cubic(n, x, closed):
    """weights and derivative weights [len(x), n] for Catmull-Rom sampling at x in 0..1"""
    m = n if closed else n - 1
    p = np.asarray(x) * m; i = np.floor(p).astype(int)
    if not closed: i = np.clip(i, 0, n - 2)
    t = p - i
    w = np.stack([-.5 * t + t ** 2 - .5 * t ** 3, 1 - 2.5 * t ** 2 + 1.5 * t ** 3, .5 * t + 2 * t ** 2 - 1.5 * t ** 3, -.5 * t ** 2 + .5 * t ** 3], -1)
    d = np.stack([-.5 + 2 * t - 1.5 * t ** 2, -5 * t + 4.5 * t ** 2, .5 + 4 * t - 4.5 * t ** 2, -t + 1.5 * t ** 2], -1) * m
    M = np.zeros((len(p), n), 'f4'); D = np.zeros((len(p), n), 'f4'); r = np.arange(len(p))
    for k in range(4):
        j = i + k - 1
        if closed:
            j = j % n; np.add.at(M, (r, j), w[:, k]); np.add.at(D, (r, j), d[:, k])
        else:   # straight continuation past the ends
            lo = j < 0; hi = j > n - 1; ok = ~(lo | hi)
            np.add.at(M, (r[ok], j[ok]), w[ok, k]); np.add.at(D, (r[ok], j[ok]), d[ok, k])
            for bad, a, b in ((lo, 0, 1), (hi, n - 1, n - 2)):
                for A, q in ((M, w), (D, d)):
                    np.add.at(A, (r[bad], np.full(bad.sum(), a)), 2 * q[bad, k]); np.add.at(A, (r[bad], np.full(bad.sum(), b)), -q[bad, k])
    return M, D


def noise1(x, seed, n=6, f0=1.0, periodic=True):
    r = np.random.RandomState(seed); y = 0 * x
    for k in range(n):
        f = np.round(f0 * 1.7 ** k) if periodic else f0 * 1.7 ** k
        y = y + r.uniform(.6, 1) / 1.35 ** k * np.sin(2 * np.pi * f * x + r.uniform(0, 6.28))
    return y / 2.2


def noise2(x, y, seed, scale, octaves=4, rough=0.55, ridge=False):
    """sum of random plane waves, x and y in metres, scale = size of the biggest lumps"""
    r = np.random.RandomState(seed); z = 0 * x; amp = 1.0; tot = 0
    for o in range(octaves):
        q = 0 * x
        for k in range(7):
            a = r.uniform(0, np.pi * 2); f = 2 * np.pi / scale * 1.9 ** o * r.uniform(.7, 1.35)
            q = q + np.sin((x * np.cos(a) + y * np.sin(a)) * f + r.uniform(0, 6.28) + 0.8 * np.sin((x * np.sin(a) - y * np.cos(a)) * f * .6 + r.uniform(0, 6.28)))
        q = q / 2.6
        if ridge: q = 1 - 2 * np.abs(q)
        z = z + q * amp; tot += amp; amp *= rough
    return z / tot


class Patch:
    """a sheet of cloth that follows a simulated layer: tensor grid of (u, v) with offsets along the normal and down the cloth"""
    def __init__(s, layer, shape, U, V, off=None, ext=None, closed=False, mat=0, scallop=None, uvo=(0, 0), gores=0, soft=0, fine=0.0):
        s.fine = fine
        s.soft = soft
        d = C.LAYERS[layer]; nv, nu = shape
        s.layer = layer; s.closed = closed; s.mat = mat
        s.Mu, s.Du = cubic(nu, U, d['span'] >= 1); s.Mv, s.Dv = cubic(nv, V, False)
        s.nu, s.nv = len(U), len(V); s.U, s.V = U, V
        s.off = np.zeros((s.nv, s.nu), 'f4') if off is None else np.broadcast_to(off, (s.nv, s.nu)).astype('f4')
        s.ext = None if ext is None else np.broadcast_to(ext, (s.nv, s.nu)).astype('f4')
        s.scal = None if scallop is None else scallop.astype('f4')      # metres to pull each vertex up along the cloth
        Cv = d['ctop'] + (d['chem'] - d['ctop']) * V
        e = 0 if s.ext is None else s.ext
        sm = np.broadcast_to((V * d['L'])[:, None], (s.nv, s.nu)) + e - (0 if s.scal is None else s.scal)
        s.st = np.stack([np.broadcast_to(U, (s.nv, s.nu)), sm], -1)            # u 0..1 round the body, metres down the cloth
        s.metre = np.stack([((U - .5) * Cv[:, None]) + uvo[0], sm + uvo[1]], -1)
        s.gores = gores; s.Cv = Cv; s.uvo = uvo

    def pucker(s, X, Du):
        """fine gathers: where the simulated cloth is squeezed sideways it holds less cloth than was cut; the missing width goes into small folds"""
        if not hasattr(s, 'pk'):
            x = s.U[None] * s.Cv[:, None]; y = s.st[..., 1]; r = noise2(np.broadcast_to(x, y.shape), y * .10, 301, .10, 1); lam = .0135
            s.pk = [(l, np.sin(2 * np.pi * (x + sh * y) / l + 1.5 * r + o)) for l, sh, o in ((.0135, .05, 0.), (.0098, -.07, 2.))]
            s.gate = np.clip(.5 + .9 * noise2(np.broadcast_to(x, y.shape), y * .18, 302, .08, 1), .1, 1); s.rest = np.maximum(s.Cv[:, None], 1e-6)
            s.edge = np.ones((1, s.nu)) if s.closed else np.clip(np.minimum(s.U, 1 - s.U) / .03, 0, 1)[None]
        e = s.rest / np.maximum(np.linalg.norm(Du, axis=-1), 1e-6); k = np.hanning(13); k /= k.sum()
        e = np.apply_along_axis(lambda q: np.convolve(np.pad(q, 6, mode='wrap' if s.closed else 'edge'), k, 'valid'), 1, np.clip(e, 1, 1.6))
        for _ in range(8): e[1:-1] = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4
        q = np.interp(e, _rho, _q); g = s.gate
        return (q * (s.pk[0][0] * s.pk[0][1] * g + s.pk[1][0] * s.pk[1][1] * (1 - g) * .8) / (2 * np.pi)).clip(-.0024, .0024) * s.edge * s.fine

    def verts(s, P, t=0.0):
        A = np.einsum('jb,bic->jic', s.Mv, P, optimize=True)
        Du = np.einsum('ia,jac->jic', s.Du, A, optimize=True)
        Dv = np.einsum('ia,jac->jic', s.Mu, np.einsum('jb,bic->jic', s.Dv, P, optimize=True), optimize=True)
        X = np.einsum('ia,jac->jic', s.Mu, A, optimize=True)
        n = np.cross(Dv, Du); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        t = Dv / (np.linalg.norm(Dv, axis=-1, keepdims=True) + 1e-12)
        if s.soft:      # a gathered frill follows the general line of the edge, not every small kink
            k = np.hanning(2 * s.soft + 1); k /= k.sum()
            for A in (n, t):
                for j in range(s.nv):
                    for c in range(3): A[j, :, c] = np.convolve(np.pad(A[j, :, c], s.soft, mode='edge'), k, 'valid')
                A /= np.linalg.norm(A, axis=-1, keepdims=True) + 1e-12
        X = X + n * (s.off + (s.pucker(X, Du) if s.fine else 0))[..., None]
        if s.ext is not None: X = X + t * s.ext[..., None]
        if s.scal is not None: X = X - t * s.scal[..., None]
        return X.reshape(-1, 3)

    def faces(s): return C.grid_faces(s.nu, s.nv, s.closed)

    def loop_uv(s):
        """per face corner: (metre uv, st uv)"""
        F = s.faces(); j = F // s.nu; i = F % s.nu; U = s.U[i].copy()
        if s.closed:
            wrap = (i.max(1) - i.min(1)) > s.nu / 2
            w = np.where(wrap[:, None] & (i == 0)); U[w] = 1.0
        st = np.stack([U, s.st[j, i, 1]], -1)
        if s.gores:
            g = np.floor(U.mean(1) * s.gores - 1e-6); uc = (g + .5) / s.gores
            x = (U - uc[:, None]) * s.Cv[j] + g[:, None] * 0.531
        else:
            x = (U - .5) * s.Cv[j]
        return np.stack([x + s.uvo[0], s.st[j, i, 1] + s.uvo[1]], -1).reshape(-1, 2), st.reshape(-1, 2)


def smooth_grid(P, it=2, closed=True):
    """light smoothing that keeps the volume (Taubin): takes out lumps the size of one simulated square"""
    P = P.astype('f8').copy(); it = it + 2; top = P[0].copy()
    for _ in range(it):
        for l in (.5, -.52):
            Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); lap = (np.roll(P, 1, 1) + np.roll(P, -1, 1) + Q[:-2] + Q[2:]) / 4 - P; P = P + l * lap; P[0] = top
    return P


def settle(P, layer, t):
    """the landing: every strip of the skirt runs from the waist down to the leaves and out along them, with soft folds, held up for a moment by the air under it"""
    nv, nu = P.shape[:2]; d = C.LAYERS[layer]; u = np.arange(nu) / nu; v = np.linspace(0, 1, nv)[:, None]; ph = 2 * np.pi * u; s2 = np.sqrt(.5); U = np.array([0, -s2, s2]); E2 = np.array([0, s2, s2])
    W0 = P[0]; gap = .004 if layer == 'petti' else .013; h0 = np.maximum(W0 @ U - C.GROUND - gap, .012)[None]; L = d['L'] * 1.04
    s = np.linspace(0, L, 200)[:, None]; reach = 1.5 * h0 + .07; k = 1 - C.smooth(s, 0, reach); hh = h0 * k; dh = np.gradient(hh, axis=0) / (L / 199); r = np.cumsum(np.sqrt(np.maximum(1 - dh ** 2, .05)), 0) * L / 199
    i = (v[:, 0] * 199); i0 = np.minimum(i.astype(int), 198); f = (i - i0)[:, None]; h = hh[i0] * (1 - f) + hh[i0 + 1] * f; r = r[i0] * (1 - f) + r[i0 + 1] * f
    lo = 1 - .05 * noise1(u, 201, 5, 2)[None] * v - .05 * v; r = r * lo; a = ph + .05 * np.sin(3 * ph + 1)[None] * v
    ff = lambda n, sd: np.exp(1.5 * (np.sin(C.fold_phase(u, n, sd))[None] - 1)); fo = .020 * ff(17, 211) * C.smooth(v, .05, .7) * (1 + .5 * noise1(u, 212, 4, 3)[None]) + .009 * ff(37, 213) * (1 - .5 * v) + .010 * np.maximum(noise1(u, 214, 4, 2)[None], 0) * np.sin(np.pi * v)
    dt = t - C.T_LAND; air = .085 * np.sin(np.pi * np.clip(v, 0, 1) ** .8) * np.exp(-max(dt, 0) / .20) * C.smooth(np.array(dt), -.08, .10)
    dirv = np.sin(a)[..., None] * np.array([1., 0, 0]) - np.cos(a)[..., None] * E2; base = W0 - (W0 @ U)[:, None] * U
    T = base[None] + dirv * r[..., None] + ((C.GROUND + gap + h + fo + air))[..., None] * U
    b = C.smooth((dt + .08 - .16 * v) / (.34 + .22 * v), 0, 1)[..., None]; Q = P * (1 - b) + T * b
    return Q + U * (.05 * np.sin(np.pi * b[..., 0]) * v)[..., None]


BELL = dict(gain=1.0, top=66., mid=45., hem=62., front=54., knee=31., toe=47., back=50., flare=.0085)      # degrees from straight down, along the cloth


def bell(P, layer, t):
    """the billow: a wide even bell by formula that shows its hem to her eyes all the way round, carrying the simulated folds.
    The slow part of the simulation (up to 5 waves round the body), which had grown lopsided, is replaced; the folds are taken over as heights off the surface"""
    nv, nu = P.shape[:2]; d = C.LAYERS[layer]; b = BELL; ph = 2 * np.pi * np.arange(nu) / nu; v = np.linspace(0, 1, nv)[:, None]; q = np.fft.rfft(P, axis=1); q[:, 6:] = 0; S = np.fft.irfft(q, nu, axis=1)
    def nor(A):
        n = np.cross(np.gradient(A, axis=0), np.roll(A, -1, 1) - np.roll(A, 1, 1)); return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)
    h = ((P - S) * nor(S)).sum(-1); h = .022 * np.tanh(h / .022) * b['gain'] * (.6 if layer == 'petti' else 1)
    side = b['mid'] + (b['top'] - b['mid']) * np.exp(-(v / .20) ** 1.3) + (b['hem'] - b['mid']) * C.smooth(v, .50, .95); front = b['front'] + (b['knee'] - b['front']) * C.smooth(v, .42, .64) + (b['toe'] - b['knee']) * C.smooth(v, .70, .97)
    c = np.cos(ph)[None]; kf = C.smooth(c, .25, .95); kb = C.smooth(-c, .2, .95); up = lift(t) * C.smooth(v, .05, .6); side = side + up; front = front + .3 * up; a = np.radians(side * (1 - kf - kb) + front * kf + (b['back'] + 8 * C.smooth(v, .6, 1) + .7 * up) * kb); ds = d['L'] / (nv - 1)
    run = lambda x: np.concatenate([0 * x[:1], np.cumsum((x[1:] + x[:-1]) / 2, 0)]) * ds; rho, z = run(np.sin(a)), -run(np.cos(a))
    B = S[0][None] + np.stack([rho * np.sin(ph), -rho * np.cos(ph), z], -1); u = np.arange(nu) / nu; w = 2 * np.pi / C.LOOP; fl = lambda n, sd, k: np.exp(1.1 * (np.sin(C.fold_phase(u, n, sd) + k * np.sin(w * t + sd + 3 * ph)) - 1))[None] * 1.7 - .75
    h = h * C.smooth(v, 0, .12) + b['flare'] * v ** 1.4 * (fl(15, 221, .5) * (1 + .6 * noise1(u, 222, 4, 3)[None]) + .4 * fl(31, 223, .7)); return B + nor(B) * h[..., None]


def shape(P, layer, t):
    """simulated grid -> finished grid: the bell with the simulated folds, the landing, and clear of her legs"""
    fr = C.smooth(np.cos(2 * np.pi * np.arange(P.shape[1]) / P.shape[1]), .15, .92)[None]; P = bell(P, layer, t)
    if C.BEH == 'fall' and t > C.T_LAND - .10: P = settle(P, layer, t)
    return clear(P, layer, t, fr)


def lift(t):
    """degrees the skirt opens further than in the steady fall: slowly while her weight fades, then all at once in the drop"""
    if C.BEH != 'fall': return 0.0
    dt = max(t - C.T_DROP, 0); return 5. * float(C.smooth(np.array(t), 0, C.T_DROP - .3)) + 7. * (1 - np.exp(-(dt / .13) ** 1.5)) + 4. * np.exp(-dt / .30) * np.sin(2 * np.pi * 1.5 * dt)


def clear(P, layer, t, fr):
    """lie on the legs, never in them: slide forward and up until clear. And never below the leaves"""
    nv, nu = P.shape[:2]; q = np.array([0, -.72, .69]); gap = .007 if layer == 'petti' else .0135; S = np.zeros((nv, nu))
    for sd in 'LR':
        for k, (M, L, r0, r1) in enumerate(zip(C.leg_frames(sd, t), (C.THIGH, C.SHIN), (.062, .045), (.045, .032))):
            ax = -M[:3, 2]; D = P - M[:3, 3]; h = D @ ax; R = r0 + (r1 - r0) * np.clip(h / L, 0, 1) + gap; Dp = D - h[..., None] * ax; qp = q - (q @ ax) * ax; A = qp @ qp; B = Dp @ qp; Cc = (Dp ** 2).sum(-1) - R ** 2
            disc = B * B - A * Cc; e = (-B + np.sqrt(np.maximum(disc, 0))) / A; S = np.maximum(S, np.maximum(e, 0) * C.smooth(disc / (A * R ** 2), 0, .5) * C.smooth(h, -.05, .01) * (1 - C.smooth(h - L, .0, .06)) * C.smooth(fr[0], 0, .15))
    w = np.hanning(2 * max(2, int(nu * .012)) + 3)[1:-1]; w /= w.sum(); m = len(w) // 2; mx = np.max([np.roll(S, i, 1) for i in range(-m, m + 1)], 0)
    mx = sum(c * np.roll(mx, i - m, 1) for i, c in enumerate(w))
    for _ in range(3): mx[1:-1] = (mx[:-2] + 2 * mx[1:-1] + mx[2:]) / 4
    P = P + q * np.maximum(mx, S)[..., None]
    if C.BEH == 'fall' and t > C.T_LAND - 1:      # never below the leaves
        U = np.array([0, -np.sqrt(.5), np.sqrt(.5)]); g = C.GROUND - 1.9 * max(0., C.T_LAND - t) + (.003 if layer == 'petti' else .008); h = P @ U - g; P = P + U * (np.logaddexp(0, -h / .004) * .004)[..., None]
    return P


def cover(S, P, gap=.007):
    """the skirt S always lies outside the finished petticoat P: wherever the petticoat would come through, the skirt moves out along the petticoat's normal. The petticoat itself never moves, so her knees stay covered"""
    nv, nu = S.shape[:2]; a, b = C.LAYERS['petti'], C.LAYERS['skirt']; m = P.shape[0]; vv = np.linspace(0, 1, nv); x = vv * b['L'] / a['L'] * (m - 1); i = np.minimum(x.astype(int), m - 2); f = (x - i)[:, None, None]
    k = np.hanning(15); k /= k.sum(); n = -np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)); n = sum(q * np.roll(n, j - 7, 1) for j, q in enumerate(k)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    A = P[i] * (1 - f) + P[i + 1] * f; N = n[i] * (1 - f) + n[i + 1] * f; N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; g = gap * C.smooth(vv, 0, .15)[:, None]
    e = ((A - S) * N).sum(-1) + g; e = np.logaddexp(0, e / .003) * .003 * C.smooth(vv, 0, .06)[:, None]; e = np.max([np.roll(e, j, 1) for j in range(-3, 4)], 0); w = np.hanning(9)[1:-1]; w /= w.sum(); e = sum(q * np.roll(e, j - 3, 1) for j, q in enumerate(w))
    return S + N * e[..., None]


def flutter(P, t, late=0.0):
    """small waves that run round the hem with the wind; the same for skirt and petticoat, so they stay apart"""
    nv, nu = P.shape[:2]; u = np.arange(nu)[None] / nu; v = np.linspace(0, 1, nv)[:, None]; w = 2 * np.pi / C.LOOP; du = np.roll(P, -1, 1) - np.roll(P, 1, 1); dv = np.gradient(P, axis=0)
    k = np.hanning(15); k /= k.sum(); n = np.cross(dv, du); n = sum(q * np.roll(n, i - 7, 1) for i, q in enumerate(k)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    p = 2 * np.pi * u; side = .45 + .55 * C.smooth(1 - np.cos(p), .05, .6)       # calmer in front, where it lies over her knees
    z = .0105 * v ** 2.0 * np.sin(7 * p - 3 * w * t + 1.3 * np.sin(2 * p) - late) + .0052 * v ** 3 * np.sin(13 * p - 5 * w * t + 1.7 * np.sin(3 * p + 1) - late) + .0024 * v ** 4 * np.sin(23 * p + 7 * w * t + 2 * np.sin(2 * p) - late)
    if C.BEH == 'fall' and t > C.T_DROP:      # the sudden drop: one whip runs from the waist to the hem, then the rushing air makes the hem rattle
        dt = t - C.T_DROP; on = float(C.smooth(np.array(dt), 0, .16)) * (1 - float(C.smooth(np.array(t), C.T_LAND - .12, C.T_LAND + .10))); bk = 1 - .85 * C.smooth(np.cos(p), .1, .9)
        z = z + on * bk * (.038 * v ** 1.6 * np.sin(2 * np.pi * 1.9 * dt - 2.4 * v + .5 * np.sin(p)) * np.exp(-dt / .45) + .0075 * v ** 2.5 * np.sin(9 * p - 2 * np.pi * 4.6 * dt + 1.5 * np.sin(2 * p) - late) + .0035 * v ** 3.5 * np.sin(17 * p + 2 * np.pi * 6.1 * dt + 2 * np.sin(3 * p) - late))
    z = .55 * z + v ** 1.7 * (.0135 * np.sin(4 * p - 3 * w * t + .7 * np.sin(p + .6) - .5 * late) + .0040 * np.sin(6 * p - 4 * w * t + 1.1 * np.sin(2 * p) - late))      # one slow wave after another travels round, 1.7 s apart
    Q = P + n * (z * side * C.wind(t))[..., None]; wi = C.wind(t); back = 1 - .75 * C.smooth(np.cos(p), .2, .95); s = v ** 1.6 * back * wi      # the whole bell breathes and sways
    Q[..., 0] = Q[..., 0] * (1 + .028 * s * np.sin(w * t - .6 * v)) + s * (.017 * np.sin(w * t + 1.9 - .8 * v) + .008 * np.sin(2 * w * t + .4 - 1.2 * v)); Q[..., 1] = C.YC + (Q[..., 1] - C.YC) * (1 + .028 * s * np.sin(w * t - .6 * v)) + .009 * s * np.sin(2 * w * t - v)
    Q[..., 2] += s * (.012 * np.sin(w * t + .9 - 1.1 * v) + .007 * np.sin(2 * w * t + 2.6 - 1.5 * v)); return Q


def ruffle(E, Out, N, L, width, seed, lam=.0066, amp=.0020, t=0.0, rows=9, lean=(10, 30), seam=.002, thick=.0005):
    """narrow gathered strip. E edge points [n,3], Out pointing away from the garment, N off its face, L metres along the edge.
    Rounded S waves of uneven spacing and height, a shell with real thickness. Returns grid and uv."""
    f = L / L[-1]; ph = 2 * np.pi * L / lam + 2.7 * noise1(f * 1.0, seed, 7, max(2, round(L[-1] / .11)), False)
    h = 1 + .38 * noise1(f, seed + 1, 6, max(3, round(L[-1] / .05)), False); T = np.gradient(E, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    e = np.linspace(0, 1, rows)[:, None]; g = C.smooth(e, -.15, .85); fo = np.radians(lean[0] + (lean[1] - lean[0]) * e) + .10 * np.sin(2 * np.pi * (2.0 * f[None] - 2 * t / C.LOOP)) * e
    co, si = np.cos(fo)[..., None], np.sin(fo)[..., None]; D1 = Out[None] * co + N[None] * si; D2 = N[None] * co - Out[None] * si
    a = amp * h[None] * g; th = ph[None] + .35 * e * np.sin(ph[None] * .37 + seed)
    w = width * (1 + .05 * noise1(f, seed + 2, 5, max(3, round(L[-1] / .06)), False))[None]
    R = E[None] + D1 * (e * w - seam)[..., None] + D2 * (a * np.sin(th) + a.max() * .8 * C.smooth(e, .1, .6))[..., None] + T[None] * (-a * .17 * np.sin(2 * th))[..., None]
    du = np.gradient(R, axis=1); dv = np.gradient(R, axis=0); n = np.cross(dv, du); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    edge = R[-1:] + (R[-1:] - R[-2:-1]) / np.linalg.norm(R[-1:] - R[-2:-1], axis=-1, keepdims=True) * thick * .5
    G = np.concatenate([R + n * thick * .5, edge, (R - n * thick * .5)[::-1]]); vv = np.concatenate([e[:, 0], [1.02], e[::-1, 0]])[:, None] * width
    return G, np.stack(np.broadcast_arrays(L[None] * 1.8, vv), -1)


class Apron:
    """The pinafore skirt. A smooth envelope just outside the simulated blue skirt, with a few long soft folds that open from the gathers, all by formula."""
    HALF = (29., 28.)       # degrees to each side of the front, at the waist and at the hem
    LEN = 0.178             # metres of cloth from waistband to frill seam
    FR = 0.027              # frill

    def __init__(s, shape, seed=5):
        s.nv, s.nu = shape; s.d = C.LAYERS['skirt']; r = np.random.RandomState(seed); s.wid = .39
        n = 9; x = (np.arange(n) + .5) / n + r.uniform(-.022, .022, n); s.fx = x; s.fh = r.uniform(.35, 1.35, n); s.fw = r.uniform(.8, 1.25, n)
        s.fp = r.uniform(0, 6.28, n); s.f0 = r.uniform(-.05, .30, n); s.f0[[1, 4, 6, 8]] = -.05; s.gx = np.sort((np.arange(38) + r.uniform(-.35, 1.35, 38)) / 38); s.gh = r.uniform(.4, 1.3, 38); s.key = None

    def folds(s, U, V, t):
        """height off the envelope (metres) for tensor grid U [0..1 across], V [0..1 down]"""
        u, v = np.meshgrid(U, V); w = 2 * np.pi / C.LOOP; z = 0 * u
        for x, h, wd, p, f0 in zip(s.fx, s.fh, s.fw, s.fp, s.f0):       # long folds: soft crest, calm cloth between
            c = x + (x - .5) * .05 * v + .010 * v * np.sin(3.0 * v - w * t + p); W = wd * (.012 + .025 * C.smooth(v, 0, 1)); d = (u - c) / W
            grow = C.smooth(v, f0, f0 + .75); z += h * (.0024 + .0105 * grow ** 1.2) * C.smooth(v, f0 - .08, f0 + .25) * np.exp(-d * d / (1 + .25 * np.abs(d))) * (1 + .22 * v * np.sin(w * t - 3.2 * v + 2 * p))
        for x, h in zip(s.gx, s.gh):                                      # small gathers at the band, gone a hand's breadth below
            W = .0056 + .015 * v; z += h * .0032 * np.exp(-((u - x - (x - .5) * .04 * v) / W) ** 2) * (1 - C.smooth(v, .04, .18 + .34 * h))
        z += .00075 * noise2(u * s.wid * 5.5, v * s.LEN * .9, 61, .075, 3) * C.smooth(v, .02, .2) + .0005 * np.sin(2 * np.pi * u * 27 + 5 * v + 2.2 * noise2(u * s.wid, v * s.LEN * .4, 62, .10, 2)) * C.smooth(v, .02, .15) * (1 - .8 * C.smooth(v, .3, .9)) * (.5 + .5 * noise2(u * s.wid, v * s.LEN * .3, 63, .09, 1))     # small wrinkles from the gathering
        wi = C.wind(t); z += wi * (.004 * v + .009 * v ** 2.2) * (1 + .45 * np.sin(w * t - 2.4 * v + 1.0) + .35 * np.sin(2 * w * t - 3.1 * v + 2.7)) * (1 - .35 * (2 * u - 1) ** 2)          # the wind under it
        z += wi * .0095 * v ** 2.4 * np.sin(2 * np.pi * 1.6 * u - 4 * w * t) + wi * .0036 * v ** 3.5 * np.sin(2 * np.pi * 4.6 * u - 3 * w * t + 1)   # flutter running along the hem
        return z

    def envelope(s, P):
        k = max(2, int(round(.050 / (s.d['chem'] / s.nu)))); w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum()
        def su(A): return sum(q * np.roll(A, i - k, 1) for i, q in enumerate(w))
        def sv(A, n=3):
            for _ in range(n): A = np.concatenate([A[:1], (A[:-2] + 2 * A[1:-1] + A[2:]) / 4, A[-1:] * .5 + A[-2:-1] * .5])
            return A
        S = sv(su(su(P))); du = np.roll(S, -1, 1) - np.roll(S, 1, 1); dv = np.gradient(S, axis=0); N = np.cross(dv, du); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        r = ((P - S) * N).sum(-1); m = np.max([np.roll(r, i, 1) for i in range(-k, k + 1)], 0); m = np.maximum(m, np.concatenate([m[1:], m[-1:]])); m = np.maximum(m, np.concatenate([m[:1], m[:-1]]))
        m = np.maximum(sv(su(m), 3), 0); f = np.linspace(0, 1, s.nv)[:, None]; return S + N * (m + .0080)[..., None]

    def surf(s, P, t, U, V):
        """points and normals of the apron at U (0..1 across), V (0..1 down)"""
        key = (float(P[-1, 0, 0]), float(P[-1, 7, 2]), t)
        if s.key != key: s.B = s.envelope(np.asarray(P, 'f8')); s.key = key
        vs = np.asarray(V) * s.LEN / s.d['L']; h = np.radians(s.HALF[0] + (s.HALF[1] - s.HALF[0]) * np.asarray(V)) / (2 * np.pi)
        A = np.einsum('jb,bic->jic', cubic(s.nv, vs, False)[0], s.B); X = np.empty((len(V), len(U), 3))
        for j in range(len(V)): X[j] = cubic(s.nu, ((np.asarray(U) - .5) * 2 * h[j]) % 1.0, True)[0] @ A[j]
        du = np.gradient(X, axis=1); dv = np.gradient(X, axis=0) if len(V) > 1 else None; n = np.cross(dv, du); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        X = X + n * s.folds(U, V, t)[..., None]; du = np.gradient(X, axis=1); dv = np.gradient(X, axis=0); n = np.cross(dv, du); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        return X, n, dv / (np.linalg.norm(dv, axis=-1, keepdims=True) + 1e-12)

    def parts(s): return [ApronSheet(s), ApronFrill(s)]


class ApronPart:
    closed = False
    def faces(s): return C.grid_faces(s.nu, s.nv, False)

    def loop_uv(s):
        F = s.faces(); return s.uv.reshape(-1, 2)[F].reshape(-1, 2), s.st.reshape(-1, 2)[F].reshape(-1, 2)


class ApronSheet(ApronPart):
    """the sheet, with an 8 mm hem turned under at both sides"""
    mat = 0
    def __init__(s, a):
        s.a = a; n = 236; s.U = np.linspace(0, 1, n); s.V = np.linspace(0, 1, 108); k = int(np.ceil(.008 / a.wid * n)) + 1; s.k = k
        s.nu, s.nv = n + 2 * (k + 1), 108; x = np.concatenate([s.U[:k + 1][::-1], s.U, s.U[-k - 1:][::-1]]); y = s.V * a.LEN
        s.uv = np.stack(np.broadcast_arrays((x * a.wid)[None], y[:, None]), -1); s.st = np.stack(np.broadcast_arrays((np.minimum(x, 1 - x) * a.wid)[None], y[:, None]), -1)

    def verts(s, P, t=0.0):
        X, n, _ = s.a.surf(P, t, s.U, s.V); k = s.k; off = np.full(k + 1, .0006); off[0] = .0003; b = lambda q, m: q - m * off[None, :, None]
        return np.concatenate([b(X[:, :k + 1], n[:, :k + 1])[:, ::-1], X, b(X[:, ::-1][:, :k + 1], n[:, ::-1][:, :k + 1])], 1).reshape(-1, 3)


class ApronFrill(ApronPart):
    mat = 1
    def __init__(s, a):
        s.a = a; s.n = int(a.wid / .00052); s.U = np.linspace(0, 1, s.n); s.L = s.U * a.wid; Z = np.zeros((s.n, 3)); Z[:, 0] = s.L
        G, s.uv = ruffle(Z, Z * 0 + [0, 0, -1.], Z * 0 + [0, -1., 0], s.L, a.FR, 31); s.st = s.uv; s.nv, s.nu = G.shape[:2]

    def verts(s, P, t=0.0):
        U0 = np.linspace(0, 1, 160); X, n, d = s.a.surf(P, t, U0, np.array([.94, .97, 1.0])); un = lambda A: A / (np.linalg.norm(A, axis=-1, keepdims=True) + 1e-12)
        def sm(A, m):      # smooth along the edge, running straight on at the ends
            w = np.hanning(2 * m + 3)[1:-1]; w /= w.sum(); lo = 2 * A[:1] - A[1:m + 1][::-1]; hi = 2 * A[-1:] - A[-m - 1:-1][::-1]; B = np.concatenate([lo, A, hi]); return np.stack([np.convolve(B[:, c], w, 'valid') for c in range(3)], -1)
        Y = np.stack([sm(r, 9) for r in X]); du = np.gradient(Y[-1], axis=0); dv = Y[-1] - Y[0]; N = un(sm(un(np.cross(dv, du)), 9)); D = un(sm(un(dv), 9)); D = un(D - N * (D * N).sum(-1, keepdims=True))      # its direction comes from the calm line of the edge, so it cannot flip
        q = lambda A: np.stack([np.interp(s.U, U0, A[:, c]) for c in range(3)], -1); N, D = un(q(N)), un(q(D)); return ruffle(q(X[-1]) + N * .0007, D, N, s.L, s.a.FR, 31, t=t, lean=(4, 14), seam=.0055)[0].reshape(-1, 3)


def hem_seq(L, width, step, thick=0.0011):
    """v values and offsets for a sheet 0..1 that turns under at the bottom"""
    n = int(L / step); v = np.linspace(0, 1, n + 1); k = max(3, int(width / step))
    back = np.linspace(1, 1 - width / L, k + 1)
    V = np.concatenate([v, [1.0], back]); o = np.concatenate([np.zeros(n + 1), [-thick * .5], np.full(k + 1, -thick)])
    V[n + 1] = 1 + thick * .6 / L
    return V, o


def skirt_patches(shapes, step=0.0046):
    out = {}
    # --- dress skirt
    d = C.LAYERS['skirt']; V, o = hem_seq(d['L'], 0.030, step)
    U = np.arange(int(d['chem'] / step)) / int(d['chem'] / step)
    uu, vv = np.meshgrid(U * d['chem'], V * d['L'])
    ph = C.fold_phase(U, 58, 9); v1 = np.clip(V, 0, 1)[:, None]; hh = 1 + .5 * noise1(U, 12, 5, 7)[None]      # long gathers that open from the waist
    ga = .0026 * hh * (1 - C.smooth(v1, .05, .5 + .25 * noise1(U, 13, 4, 5)[None])) * (np.exp(1.3 * (np.sin(ph) - 1)) * 1.6 - .5)[None]
    ph2 = C.fold_phase(U, 21, 14); ga = ga + .0032 * C.smooth(v1, .25, .9) * (np.exp(1.1 * (np.sin(ph2)[None] - 1)) * 1.7 - .6) * (1 + .4 * noise1(U, 15, 4, 3)[None])
    off = o[:, None] + ga
    out['skirt'] = [Patch('skirt', shapes['skirt'], U, V, off, closed=True, mat=0, gores=6, fine=.0)]
    # --- petticoat: tucks and a scalloped edge
    d = C.LAYERS['petti']; V = np.concatenate([np.linspace(0, .85, 22), np.linspace(.85, 1, 13)[1:]]); o = 0 * V      # light: it is hardly seen, only the edge needs detail
    n = 96 * 6; U = np.arange(n) / n
    s = V * d['L']; tuck = np.zeros_like(s)
    sc = 0.013 * (1 - np.abs(np.sin(U * np.pi * 96)) ** .75) * C.smooth(V, 0.93, 1.0)[:, None]
    out['petti'] = [Patch('petti', shapes['petti'], U, V, (o + tuck)[:, None], closed=True, mat=0, scallop=sc, gores=4, fine=.4)]
    out['apron'] = Apron(shapes['skirt']).parts()
    return out


# ---------------------------------------------------------------- parts that sit on the body
class M:
    """a small mesh collector: verts, quads, uv in metres, st uv, material index, a paint value"""
    def __init__(s): s.V = []; s.F = []; s.uv = []; s.st = []; s.mi = []; s.n = 0; s.paint = []

    def grid(s, P, uv, mat=0, closed=False, flip=False, st=None, paint=None):
        nv, nu = P.shape[:2]; F = C.grid_faces(nu, nv, closed); j = F // nu; i = F % nu
        U = uv[j, i].copy()
        if closed:
            wrap = (i.max(1) - i.min(1)) > nu / 2
            per = uv[0, 1, 0] - uv[0, 0, 0]; U[..., 0] = np.where(wrap[:, None] & (i == 0), uv[0, -1, 0] + per, U[..., 0])
        S = U if st is None else st[j, i]
        if flip: F = F[:, ::-1]; U = U[:, ::-1]; S = S[:, ::-1]
        s.V.append(P.reshape(-1, 3)); s.F.append(F + s.n); s.uv.append(U.reshape(-1, 2)); s.st.append(S.reshape(-1, 2)); s.mi.append(np.full(len(F), mat))
        s.paint.append(np.zeros(nu * nv) if paint is None else np.broadcast_to(paint, (nv, nu)).ravel()); s.n += nu * nv

    def tube(s, path, r, mat=0, n=8, uvs=1.0, caps=True):
        path = np.asarray(path, float); r = np.broadcast_to(r, len(path)); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
        up = np.array([.31, .87, .39]); a = np.linspace(0, 2 * np.pi, n, endpoint=False); R = []
        x = np.cross(T[0], up); x /= np.linalg.norm(x)
        for p, t, q in zip(path, T, r):
            x = x - t * (x @ t); x /= np.linalg.norm(x); y = np.cross(t, x)
            R.append(p + q * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
        if caps: R = [np.repeat(path[:1], n, 0)] + R + [np.repeat(path[-1:], n, 0)]
        R = np.array(R); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R.mean(1), axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays((a * r.mean())[None], l[:, None]), -1) * uvs
        s.grid(R, uv, mat, closed=True, flip=True)

    def dome(s, c, nrm, r, h, mat=0, n=16, holes=0):
        nrm = np.asarray(nrm, float) / np.linalg.norm(nrm); x = np.cross(nrm, [.3, .5, .81]); x /= np.linalg.norm(x); y = np.cross(nrm, x)
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); R = []
        for q, z in ((.8, -.3), (1.0, 0.0), (1.0, .35), (.93, .62), (.75, .86), (.45, .97), (.02, 1.0)):
            R.append(c + nrm * h * z + r * q * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
        R = np.array(R); uv = np.stack(np.broadcast_arrays((a * r)[None], np.linspace(0, r * 1.5, 7)[:, None]), -1)
        s.grid(R, uv, mat, closed=True, flip=True)

    def done(s):
        return dict(V=np.concatenate(s.V), F=np.concatenate(s.F), uv=np.concatenate(s.uv), st=np.concatenate(s.st), mi=np.concatenate(s.mi), paint=np.concatenate(s.paint))


def fronty(x, z, off, back=False):
    a, b, y = C.torso_at(z); q = np.sqrt(np.maximum(1 - (x / (a + off)) ** 2, 0.0))
    return y + (b + off) * q if back else y - (b + off) * q


def bodice():
    m = M(); n = 260; an = np.linspace(0, 2 * np.pi, n, endpoint=False); zs = np.linspace(-0.150, -0.440, 110)
    a, b, y = C.torso_at(zs); R = np.zeros((110, n, 3))
    per = 0.62
    uu, vv = np.meshgrid(an / (2 * np.pi) * per, zs)
    # soft pull creases that run from the armpit to the waist, more of them low down
    k = 0.0022 * noise2(uu * 1.0 + vv * .55, vv * .35, 41, .05, 3) + 0.0012 * noise2(uu, vv, 42, .035, 3, ridge=True)
    k *= 0.5 + 0.7 * C.smooth(-vv, .25, .42)
    of = 0.0105 + k + 0.004 * C.smooth(-vv, .36, .42) * np.sin(np.pi * C.smooth(-vv, .36, .44))
    nx = np.sin(an)[None] / (a[:, None]); ny = -np.cos(an)[None] / (b[:, None]); l = np.hypot(nx, ny)
    R[..., 0] = a[:, None] * np.sin(an) + nx / l * of; R[..., 1] = y[:, None] - b[:, None] * np.cos(an) + ny / l * of; R[..., 2] = zs[:, None]
    m.grid(R, np.stack([uu, -vv], -1), 0, closed=True)
    # neck band with piping
    for zz, r in ((-0.150, .0022),):
        a0, b0, y0 = C.torso_at(zz); p = np.stack([(a0 + .011) * np.sin(an), y0 - (b0 + .011) * np.cos(an), np.full(n, zz)], -1)
        m.tube(np.vstack([p, p[:2]]), r, 1, 8, caps=False)
    for zz, r, o in ((-0.436, .0024, .0135),):
        a0, b0, y0 = C.torso_at(zz); p = np.stack([(a0 + o) * np.sin(an), y0 - (b0 + o) * np.cos(an), np.full(n, zz)], -1)
        m.tube(np.vstack([p, p[:2]]), r, 0, 8, caps=False)
    # closed neck: a white cotton chemisette fills the opening
    a0, b0, y0 = C.torso_at(-.150); q = np.linspace(1, .01, 12)[:, None]; w = .0010 * np.sin(an * 40)[None] * q
    m.grid(np.stack([(a0 + .011) * q * np.sin(an), y0 - (b0 + .011) * q * np.cos(an), -.1495 + .006 * (1 - q ** 2) + w], -1), np.stack([q * np.sin(an) * .06, q * np.cos(an) * .06], -1), 1, closed=True, flip=True)
    # piped armhole seams
    for sd in 'LR':
        pth = limb_path(sd); T = pth[12] - pth[2]; T /= np.linalg.norm(T); x = np.cross(T, [0, 0, 1.]); x /= np.linalg.norm(x); y = np.cross(x, T); e = np.linspace(0, 2 * np.pi, 90)
        c = pth[4]; m.tube(c + .0515 * (np.cos(e)[:, None] * y + np.sin(e)[:, None] * x), .0021, 0, 8, caps=False)
        # the shoulder cap is closed too, so the bodice is whole when the sleeves are hidden
        r = np.linspace(1, .01, 10)[:, None, None]; e = e[:-1]; m.grid(c + r * .0512 * (np.cos(e)[None, :, None] * y + np.sin(e)[None, :, None] * x) + T * .004 * (1 - r ** 2), np.stack([r[..., 0] * np.sin(e) * .05, r[..., 0] * np.cos(e) * .05], -1), 0, closed=True)
        m.grid(np.stack([c - T * .03 + .044 * (np.cos(e)[:, None] * y + np.sin(e)[:, None] * x), c + .0512 * (np.cos(e)[:, None] * y + np.sin(e)[:, None] * x)]), np.stack(np.broadcast_arrays(e[None] * .05, np.array([[0], [.03]])), -1), 0, closed=True)
    # covered buttons down the back
    for zz in np.linspace(-.18, -.41, 8):
        m.dome(np.array([0.004, fronty(0, zz, .0115, True), zz]), (0, 1, 0), .0055, .004, 2)
    for zz in np.linspace(-.166, -.400, 11):      # and a row of small white ones down the front, the bib covers the lower ones
        m.dome(np.array([0, fronty(0, zz, .0112), zz]), (0, -1, .15), .0033, .0025, 2)
    return m.done()


def bib():
    """pinafore bib, straps, waistband. materials: 0 cloth, 1 frill, 2 double cloth (bands), 3 button"""
    m = M(); zt, zb = -0.232, -0.418
    nx, nz = 90, 100; xs = np.linspace(-1, 1, nx); zs = np.linspace(zt, zb, nz)
    hw = np.interp(zs, [zb, zt], [.066, .078]); X = xs[None] * hw[:, None]; Z = np.repeat(zs[:, None], nx, 1)
    f = C.smooth(-Z, .33, .418)
    gather = f * 0.0032 * np.sin(X / .0095 * 2 * np.pi + 2 * noise1(X * 4, 51, 5, 1, False))
    off = 0.0165 + 0.0022 * noise2(X, Z * .5, 52, .09, 2) + 0.0004 * noise2(X, Z * .7, 53, .04, 2) + gather + .004 * np.sin(np.pi * (Z - zb) / (zt - zb))
    off -= 0.004 * np.maximum(np.abs(xs[None]) - .9, 0) * 10 * .3
    Y = np.array([[fronty(X[j, i], Z[j, i], 0) for i in range(nx)] for j in range(nz)]) - off
    P = np.stack([X, Y, Z], -1); m.grid(P, np.stack([X, -Z], -1), 0)
    # top band and side bindings
    def band(p, w, up, thick, mat=2, wave=0.0, uvo=0.0):
        """ribbon along p, width along 'up' (unit vectors), puffed to a double thickness"""
        T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross(up, T); N /= np.linalg.norm(N, axis=1, keepdims=True)
        if (N * (p - np.array([0, C.YC, p[:, 2].mean()]))).sum() < 0: N = -N
        th = np.linspace(0, 2 * np.pi, 20, endpoint=False); c = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .55; q = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .55
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        w = np.broadcast_to(w, len(p)); nn = 0.0006 * noise1(l / .06, 60 + int(uvo * 10), 5, 1, False)
        R = p[:, None] + up[:, None] * (c[None] * w[:, None] / 2)[..., None] + N[:, None] * (q[None] * thick / 2 + nn[:, None])[..., None]
        uv = np.stack([np.repeat(l[:, None], 20, 1) + uvo, np.broadcast_to(c * .015, (len(p), 20)) + uvo], -1)
        m.grid(R, uv, mat, closed=False, flip=False); m.grid(R[:, [19, 0]], uv[:, [19, 0]], mat)
    top = P[0].copy(); top[:, 1] -= .0012; band(top, .014, np.tile([0, 0, 1.], (nx, 1)), .0018, uvo=.2)
    # frill round the top and the sides of the bib
    edge = np.vstack([P[::-1, 0], P[0, 1:-1], P[:, -1]]); T = np.gradient(edge, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))]); n = int(l[-1] / .00055); t = np.linspace(0, l[-1], n)
    E = np.stack([np.interp(t, l, edge[:, k]) for k in range(3)], -1)
    for _ in range(12): E[1:-1] = (E[:-2] + E[1:-1] * 2 + E[2:]) / 4
    T = np.gradient(E, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); Nn = np.stack([E[:, 0] * 1.4, E[:, 1] - C.YC, 0 * t], -1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    Out = np.cross(T, Nn); s0 = np.sign((Out * (E - E.mean(0))).sum()); Out *= s0
    R, ruv = ruffle(E, Out, Nn, t, .019, 71, lean=(22, 62), amp=.0019); m.grid(R, ruv, 1, flip=s0 > 0)
    # straps over the shoulders
    for sgn in (-1, 1):
        xf = .062; zz = np.linspace(zt - .012, -.153, 30); zz2 = np.linspace(-.153, -.425, 60)
        pf = np.array([[sgn * xf, fronty(xf, z, .017) if C.torso_at(z)[0] > xf else C.torso_at(z)[2], z] for z in zz])
        pb = np.array([[sgn * (xf - .022 * i / 59), fronty(xf - .022 * i / 59, z, .017, True) if C.torso_at(z)[0] > xf - .022 * i / 59 else C.torso_at(z)[2], z] for i, z in enumerate(zz2)])
        p = np.vstack([pf, pb[1:]]); p[:, 2] += .012 * np.exp(-((np.arange(len(p)) - 30) / 7.) ** 2)
        for _ in range(10): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.tile([1., 0, 0], (len(p), 1)); up -= T * (up * T).sum(1)[:, None]; up /= np.linalg.norm(up, axis=1, keepdims=True)
        up = up + np.array([0, .25 * sgn, 0]) * C.smooth(p[:, 2], -.2, -.16)[:, None]; up /= np.linalg.norm(up, axis=1, keepdims=True)
        band(p, .027, up, .0017, uvo=.4 + .2 * sgn)
        q = p[3] + np.array([0, -.0022, 0]); m.dome(q, (0, -1, .12), .0052, .0030, 3, 18)
    # waistband
    an = np.linspace(-np.pi, np.pi, 240); a0, b0, y0 = C.torso_at(-.424); o = .0300 + .0008 * noise1(an / 6.283, 81, 6, 3)
    p = np.stack([(a0 + o) * np.sin(an), y0 - (b0 + o) * np.cos(an), -.4245 + .0014 * noise1(an / 6.283, 82, 4, 2)], -1)
    band(p, .028, np.tile([0, 0, 1.], (240, 1)), .0036, uvo=.7)
    return m.done()


def limb_path(s):
    A = C.ARM[s]; t = np.linspace(0, 1, 120)[:, None]
    p = np.where(t < .52, A['sh'] + (A['el'] - A['sh']) * (t / .52), A['el'] + (A['wr'] - A['el']) * ((t - .52) / .48))
    for _ in range(60): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    return p


def sleeve(s):
    m = M(); p = limb_path(s); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); n = 150; an = np.linspace(0, 2 * np.pi, n, endpoint=False)
    f = np.linspace(0, 1, 120); r = np.interp(f, [0, .06, .25, .5, .75, .9, .955, 1], [.046, .050, .048, .046, .046, .043, .034, .029])
    sg = 1 if s == 'L' else -1; seed = 90 + sg
    uu, vv = np.meshgrid(an * .046, f * .39)
    k = .0042 * noise2(uu * .8, vv, seed, .055, 3) * np.sin(np.pi * np.clip(f, 0, 1))[:, None] ** .4
    inner = np.cos(an)[None]     # inside of the elbow folds
    k += .0036 * np.exp(-((f - .52) / .13) ** 2)[:, None] * np.sin(f * .39 / .013 * 2 * np.pi)[:, None] * np.clip(-inner, 0, 1)
    k += .0028 * C.smooth(f, .78, .955)[:, None] * np.sin(an * 30 + 1.5 * np.sin(an * 3))[None] + .0022 * (1 - C.smooth(f, .02, .12))[:, None] * np.sin(an * 24)[None]
    x = np.cross(T, np.array([0, 0, 1.])); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(x, T)
    R = p[:, None] + ((r[:, None] + k)[..., None]) * (np.cos(an)[None, :, None] * y[:, None] + np.sin(an)[None, :, None] * x[:, None])
    m.grid(R, np.stack([uu, vv], -1), 0, closed=True, flip=False)
    # cuff: a narrow band, turned over a little inside
    c = p[-1]; t = T[-1]; prof = [(.0265, .001), (.0290, 0), (.0305, .002), (.0308, .010), (.0305, .020), (.0290, .0225), (.0272, .021), (.0265, .010)]
    R = np.array([c + t * (z - .003) + q * (np.cos(an)[:, None] * y[-1] + np.sin(an)[:, None] * x[-1]) for q, z in prof])
    m.grid(R, np.stack(np.broadcast_arrays(an[None] * .03, np.arange(8)[:, None] * .006 + .5), -1), 1, closed=True)
    d = np.cos(2.2) * y[-1] + np.sin(2.2) * x[-1]; m.dome(c + t * .008 + d * .0312, d, .0044, .0032, 2)
    return m.done()


def limb(L, prof, n=64):
    m = M(); an = np.linspace(0, 2 * np.pi, n, endpoint=False); t = np.linspace(0, 1, 60)
    r = np.interp(t, *zip(*[(a, b) for a, b, c in prof])); yo = np.interp(t, [a for a, b, c in prof], [c for a, b, c in prof])
    for _ in range(4): r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
    uu, vv = np.meshgrid(an * r.mean(), t * L); w = .0005 * noise2(uu, vv * .5, 7, .03, 3, ridge=True)
    R = np.stack([(r[:, None] + w) * np.sin(an), -(r[:, None] + w) * np.cos(an) + yo[:, None], np.repeat(-t[:, None] * L, n, 1)], -1)
    m.grid(R, np.stack([uu, vv], -1), 0, closed=True)
    return m


def drawers():
    """one leg of loose white cotton drawers, gathered into a band and a frill just below the knee"""
    m = M(); n = 140; an = np.linspace(0, 2 * np.pi, n, endpoint=False); L = C.THIGH + .030; t = np.linspace(0, 1, 90)
    r = np.interp(t, [0, .15, .5, .8, .93, 1], [.066, .068, .064, .060, .055, .050]); uu, vv = np.meshgrid(an * .06, t * L)
    k = .0030 * noise2(uu, vv * .5, 17, .05, 3) + .0022 * C.smooth(t, .6, .97)[:, None] * np.sin(an * 26 + 1.2 * np.sin(an * 3))[None]
    ring = lambda rr, z: np.stack([rr * np.sin(an), -rr * np.cos(an), z], -1)
    m.grid(ring(r[:, None] + k, np.repeat(-t[:, None] * L, n, 1)), np.stack([uu, vv], -1), 0, closed=True)
    p = np.array([ring(.0515 + d + 0 * an, 0 * an - L - z) for d, z in ((-.002, -.002), (.0016, 0), (.0016, .010), (-.001, .012))]); m.grid(p, np.stack(np.broadcast_arrays(an[None] * .05, np.arange(4)[:, None] * .004), -1), 0, closed=True)
    e = np.linspace(0, 1, 8)[:, None]; m.grid(ring(.0520 + .010 * e + e * .0030 * np.sin(an * 34 + 2 * np.sin(an * 5))[None], np.repeat(-L - .010 - e * .022, n, 1)), np.stack(np.broadcast_arrays(an[None] * .09, e * .022), -1), 1, closed=True)
    return m.done()


def shin():
    """stocking from the knee into the boot"""
    return limb(C.SHIN + .01, [(0, .044, 0), (.08, .044, 0), (.3, .043, .006), (.45, .037, .006), (.62, .027, .004), (.72, .0225, .006), (1, .020, .008)]).done()


# ---------------------------------------------------------------- boots
def boot(side):
    """boot frame: sole bottom z=0, toe towards -Y, ankle joint at (0,.015,.062). materials 0 leather, 1 sole, 2 lace, 3 eyelet, 4 lining, 5 toe cap"""
    m = M(); p = -np.radians(C.POSE[side]['foot']); sg = 1 if side == 'L' else -1; rs = np.random.RandomState(7 if side == 'L' else 8)
    # dorsal (top) and plantar (bottom) profiles in the side view (y, z), half width, bottom flatness
    st = np.array([  # Ty, Tz, By, Bz, w
        (-.1335, .0150, -.1335, .0105, .004), (-.1320, .0225, -.1325, .0065, .0150), (-.1270, .0290, -.1280, .0055, .0225), (-.1180, .0335, -.1190, .0052, .0280),
        (-.1040, .0360, -.1050, .0050, .0320), (-.0860, .0385, -.0870, .0050, .0340), (-.0660, .0440, -.0650, .0052, .0335), (-.0460, .0520, -.0420, .0060, .0310),
        (-.0290, .0625, -.0160, .0070, .0285), (-.0170, .0740, .0150, .0072, .0270), (-.0110, .0860, .0420, .0085, .0262), (-.0085, .0965, .0560, .0200, .0258),
        (-.0085, .1050, .0585, .0420, .0258), (-.0095, .1130, .0560, .0660, .0262), (-.0115, .1210, .0545, .0900, .0275), (-.0140, .1300, .0550, .1080, .0295), (-.0160, .1380, .0565, .1260, .0310)])
    q = np.linspace(0, len(st) - 1, 150); w4, _ = cubic(len(st), q / (len(st) - 1), False); S = w4 @ st
    n = 120; an = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(an), np.sin(an); R = np.zeros((150, n, 3)); paint = np.zeros((150, n))
    for j, (Ty, Tz, By, Bz, w) in enumerate(S):
        f = q[j]; flat = C.smooth(np.array(f), 1, 3) * (1 - C.smooth(np.array(f), 10, 12.5))
        lo = ca < 0; c = np.where(lo, -np.abs(ca) ** (1 - .62 * flat), ca); s2 = np.sign(sa) * np.abs(sa) ** np.where(lo, 1 - .5 * flat, 1 - .10 * flat)
        mid = .42 * flat + .5 * (1 - flat)     # widest point sits low on the foot
        h = np.where(c >= 0, mid + (1 - mid) * c, mid + mid * c)
        R[j, :, 0] = w * s2; R[j, :, 1] = By + (Ty - By) * h; R[j, :, 2] = Bz + (Tz - Bz) * h
        paint[j] = np.clip(1 - f / 3.2, 0, 1)
    # outline of a real foot: the inside edge is straighter, toes turn in a little
    cur = -.010 * ((np.clip(-R[..., 1], -.02, .14)) / .13) ** 2 + .003 * np.sin((R[..., 1] + .13) / .19 * np.pi); R[..., 0] += sg * cur * C.smooth(.09 - R[..., 2], 0, .05)
    spring = lambda y0: .010 * C.smooth(-y0, .085, .137)
    R[..., 2] += spring(R[..., 1])
    y, z, x = R[..., 1], R[..., 2], R[..., 0]
    top = np.clip(ca, 0, 1)[None]
    # creases across the vamp where the toes bend, and round the front of the ankle
    cr = 0 * y
    for yc, d, wd in ((-.074, .0019, .0036), (-.082, .0013, .0030), (-.064, .0015, .0034), (-.056, .0007, .0028)):
        yy = y - yc + .010 * (x / .03) ** 2 * (1 if yc > -.07 else -1) + .002 * noise1(x / .06 + yc * 100, int(-yc * 1000), 4, 1, False); cr += -d * np.exp(-(yy / wd) ** 2) + .5 * d * np.exp(-((yy - wd * 1.7) / wd) ** 2)
    R[..., 2] += cr * top ** .8
    ank = 0 * z
    for zc, d in ((.081, .0020), (.093, .0022), (.104, .0014)):
        ank += -d * np.exp(-((z - zc + .25 * np.abs(x)) / .0035) ** 2)
    nr = np.stack([sa * .8, -ca, 0 * sa], -1); sh = C.smooth(z, .06, .08) * (.35 + .65 * np.abs(ca))[None]
    R += (ank * sh)[..., None] * -nr[None] * -1
    R += (.0009 * noise2(an[None] * .03 + 0 * y, q[:, None] * .012 + 0 * y, 13 + sg, .028, 3) * C.smooth(z, .02, .05))[..., None] * np.stack([sa, -ca * .5, ca * .5], -1)[None]

    def bend(V):
        V = np.asarray(V, float); sh = V.shape; V = V.reshape(-1, 3); c = np.array([0, .015, .062]); wgt = C.smooth(V[:, 2] + .35 * (V[:, 1] - .015), .040, .100)
        a = -p * wgt; d = V - c; o = np.stack([d[:, 0], d[:, 1] * np.cos(a) - d[:, 2] * np.sin(a), d[:, 1] * np.sin(a) + d[:, 2] * np.cos(a)], -1) + c
        return o.reshape(sh)
    l = np.concatenate([[0], np.cumsum(np.hypot(np.diff(S[:, 0]), np.diff(S[:, 1])))]); uv = np.stack([np.repeat((an * .03)[None], 150, 0), np.repeat(l[:, None], n, 1)], -1)
    cap = int(np.argmin(np.abs(S[:, 0] + .097)))
    # toe cap: a second skin over the front, 1 mm proud, with its stitched edge
    m.grid(bend(R), uv, 0, closed=True, paint=paint, flip=True)
    N = np.stack([sa, 0 * sa, ca], -1); cp = R[:cap + 1] + N[None] * .0010 + np.array([0, -.0006, 0]); lip = R[cap:cap + 1] + N[None] * .0001 + np.array([0, .0006, 0])
    m.grid(bend(np.vstack([cp, lip])), uv[:cap + 2], 5, closed=True, paint=np.vstack([paint[:cap + 1], paint[cap:cap + 1]]), flip=True)
    # top edge: rolled binding and dark lining going down inside
    tp = R[-1]; m.tube(bend(np.vstack([tp, tp[:2]])), .0014, 0, 8, caps=False)
    cen = tp.mean(0); ins = np.array([cen + (tp - cen) * k + np.array([0, 0, -d]) for k, d in ((.985, 0), (.93, .003), (.86, .014), (.70, .024))]); m.grid(bend(ins), uv[:4], 4, closed=True, flip=False)
    # sole: outline taken from the upper, with a welt, and a low stacked heel
    yy = np.linspace(-.1365, .0600, 90); half = np.interp(yy, S[:100, 0] * .5 + S[:100, 2] * .5, S[:100, 4]) if False else None
    yk = np.array([-.1370, -.1350, -.1290, -.1180, -.1000, -.0820, -.0600, -.0350, -.0100, .0150, .0350, .0480, .0560, .0600]); wk = np.array([.0005, .0125, .0235, .0305, .0350, .0365, .0350, .0300, .0265, .0268, .0275, .0240, .0155, .0005])
    t = np.linspace(0, len(yk) - 1, 90); wy, _ = cubic(len(yk), t / (len(yk) - 1), False); yy = wy @ yk; ww = np.maximum(wy @ wk, .0003)
    cu = lambda y0: sg * (-.010 * (np.clip(-y0, -.02, .14) / .13) ** 2 + .003 * np.sin((y0 + .13) / .19 * np.pi))
    ol = np.vstack([np.stack([ww + cu(yy), yy], -1), np.stack([-ww[::-1] + cu(yy[::-1]), yy[::-1]], -1)])

    def plate(o, z0, z1, mat, wear=0.0, bev=.0008):
        c = o.mean(0); r = []
        for k, zz in ((1 - .9, z1), (1 - .03, z1), (1.0, z1 - bev), (1.0, z0 + bev), (1 - .02, z0)):
            r.append(np.concatenate([c + (o - c) * k, np.full((len(o), 1), zz)], 1))
        r = np.array(r); sprg = spring(r[..., 1]) + (.0045 * np.exp(-((r[..., 1] - .005) / .028) ** 2) if mat == 1 and z0 < .003 and len(o) > 120 else 0)
        r[..., 2] += sprg + wear * rs.normal(0, .0002, r.shape[:2])
        m.grid(bend(r), np.stack([r[..., 0], r[..., 1] + r[..., 2] * 3], -1), mat, closed=True, flip=True)
        w = r[-1, :-12] if z0 < 0 else r[-1]; h = len(w) // 2; a, b = w[:h], w[::-1][:h]; k = np.linspace(0, 1, 16)[None, :, None]; g = a[:, None] * (1 - k) + b[:, None] * k     # the tread, straight across
        g[..., 2] += .0004 * noise2(g[..., 0], g[..., 1], 77, .03, 3); m.grid(bend(g), g[..., :2], mat, flip=True); m.grid(bend(g), g[..., :2], mat)
    R[..., 2] += 0
    plate(ol, .0015, .0066, 1, 1)
    hl = ol[(ol[:, 1] > .012)]; k = np.linspace(0, 1, 14)[1:-1, None]; plate(np.vstack([hl, hl[-1] * (1 - k) + hl[0] * k]), -.0075, .0060, 1, 1)
    # welt stitches
    s0 = np.linspace(0, len(ol) - 1, 200)[:-1]
    # facings and laces. the front opening runs up the dorsal line from the vamp to the top
    def dors(tz, x0):
        """point on the upper at dorsal station tz (0..1 from vamp to top) and sideways distance x0"""
        jf = np.interp(tz, [0, 1], [66, 146]); j0 = int(jf); fr = jf - j0
        ring = R[j0] * (1 - fr) + R[min(j0 + 1, 149)] * fr
        idx = np.argsort(np.abs(an - np.pi) )[::-1]
        half = np.concatenate([np.arange(n // 2, n), np.arange(0, n // 2)]); X = ring[half, 0]; seg = half[(ca[half] > 0)]
        Xs = ring[seg, 0]; o = np.argsort(Xs); pt = np.array([np.interp(x0, Xs[o], ring[seg, k][o]) for k in range(3)])
        cn = ring.mean(0); nn = pt - cn; nn[0] *= 1.0; nn /= np.linalg.norm(nn)
        return pt, nn
    ts = np.linspace(.0, 1, 50)
    for sd in (-1, 1):      # edges of the facings: raised, with a stitched line beside them
        e = []; e2 = []
        for tt in ts:
            g = .0035 + .003 * tt
            a1, n1 = dors(tt, sd * g); a2, n2 = dors(tt, sd * (g + .0125)); a3, n3 = dors(tt, sd * (g + .006))
            e.append([a1 + n1 * .0002, a1 + n1 * .0017, a3 + n3 * .0020, a2 + n2 * .0014, a2 + n2 * .0000])
        e = np.array(e); m.grid(bend(e), np.stack(np.broadcast_arrays(np.linspace(0, .016, 5)[None], ts[:, None] * .09), -1), 0, flip=sd < 0)
    ey = np.linspace(.05, .95, 6); L = {}
    for k, tt in enumerate(ey):
        for sd in (-1, 1):
            g = .0035 + .003 * tt + .0055; a1, n1 = dors(tt, sd * g); L[k, sd] = (a1 + n1 * .0022, n1)
            x = np.cross(n1, [0, .6, .8]); x /= np.linalg.norm(x); yv = np.cross(n1, x); a = np.linspace(0, 2 * np.pi, 13)
            m.tube(bend(a1 + n1 * .0021 + .0021 * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * yv)), .0006, 3, 6, caps=False)

    def bez(a, b, h, k=14, sag=None):
        t = np.linspace(0, 1, k)[:, None]; return a * (1 - t) + b * t + h * (4 * t * (1 - t))
    for k in range(5):
        for sd in (-1, 1):
            a, na = L[k, sd]; b, nb = L[k + 1, -sd]; m.tube(bend(bez(a, b, (na + nb) / 2 * (.0016 + (.0016 if sd > 0 else 0)))), .00105, 2, 7)
    a, na = L[0, -1]; b, nb = L[0, 1]; m.tube(bend(bez(a, b, na * .001 + nb * .001)), .00105, 2, 7)
    # the bow, loose loops lifted by the air
    c = (L[5, -1][0] + L[5, 1][0]) / 2 + (L[5, 1][1] + L[5, -1][1]) / 2 * .003; f = np.array([0, -1., 0])
    m.dome(c - f * .0010, f, .0030, .0032, 2, 10)
    for sd in (-1, 1):
        t = np.linspace(0, 1, 40); lx = .024 * np.sin(np.pi * t) ** .9; lp = c + np.stack([sd * (lx + .002 * np.sin(6 * t)), -.004 - .010 * np.sin(np.pi * t) - .003 * np.sin(2 * np.pi * t), .013 * np.sin(2 * np.pi * t) * (.7 if sd > 0 else 1) + .010 * np.sin(np.pi * t)], -1)
        m.tube(bend(lp), .00105, 2, 7)
        t = np.linspace(0, 1, 36); en = c + np.stack([sd * (.026 * t + .004 * np.sin(5 * t)), -.003 - .020 * t + .006 * np.sin(7 * t + sd), -.022 * t + .012 * t ** 2 * (1 + .6 * sd) + .004 * np.sin(6 * t)], -1)
        m.tube(bend(en), .00100, 2, 7); m.tube(bend(en[-4:] + (en[-1] - en[-4]) * .9), .00115, 3, 7)
    d = m.done()
    # into the shin frame: ankle joint at the end of the shin, foot pointed down by p
    X = d['V'] - np.array([0, .015, .062]); d['V'] = X @ C.rotx(p).T + np.array([0, 0, -C.SHIN])
    return d
