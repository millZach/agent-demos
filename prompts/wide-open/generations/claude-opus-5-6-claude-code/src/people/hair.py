"""Hair, brows and beards as strands. All in the rest pose, metres. grow(person, style) -> dict of name -> (points (n, m, 3), radius (n, m), shade (n, m))."""
import math
import numpy as np
from scipy.spatial import cKDTree
import core, face
from core import noise3

LINE = ([0, 22, 42, 56, 68, 82, 96, 112, 140, 180], [.0880, .0905, .0840, .0640, .0350, .0080, .0300, .0060, -.0430, -.0500])      # height of the hair's edge round the head, from the front (0) to the nape (180)


def edge(X, back=0.):
    a = np.degrees(np.abs(np.arctan2(X[:, 0], X[:, 1] + .010))); z = np.interp(a, *LINE); return X[:, 2] - z - back * np.interp(a, [0, 30, 60, 90, 180], [1, 1.35, .8, .1, 0])


_f = {}


def flesh(p):
    """The head the hair stands on (the kit's, see kithead.py)."""
    from kithead import Flesh
    if p.seed not in _f:
        _f[p.seed] = Flesh(p.seed)
    return _f[p.seed], None


def grad(P, G, X, e):
    return P.grad(X)


def roots(p, P, G, n, seed, back=0., keep=None):
    """Even random points on the scalp (head space) with their normals."""
    r = np.random.default_rng(seed); d = r.normal(size=(n * 3, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); X = (np.array([0, -.004, .035]) + d * (.10, .125, .115)) * p.hs + p.hc
    for _ in range(9):
        g = grad(P, G, X, .001); X = X - g[:, :3] * np.clip(g[:, 3:], -.03, .03)
    H = (X - p.hc) / p.hs; ok = edge(H, back) + r.normal(0, .0022, len(H)) > 0
    if keep is not None:
        ok &= keep(H, r)
    X, g = X[ok][:n], g[ok][:n]; return X, g[:, :3], (X - p.hc) / p.hs


def lay(P, G, X, N, length, steps, comb, gravity, lift, curl=0., wave=0., clump=0, clump_by=.6, seed=0, stiff=.55, hug=.35, neck=None, rise=.5, tight=None, veil=None, wides=(1.02, 1.34)):
    """Grows strands: they start along the skin's normal and the comb direction, fall, and lie on whatever is under them."""
    r = np.random.default_rng(seed); n = len(X); L = length * np.ones(n); out = np.empty((n, steps, 3)); out[:, 0] = X - N * .001; wide = r.uniform(*wides, n); d = N * rise + comb * .9; d /= np.linalg.norm(d, axis=1, keepdims=True); x = out[:, 0].copy(); h = L / (steps - 1)
    for s in range(1, steps):
        t = s / (steps - 1); g = grad(P, G, x, .0015); n_, dist = g[:, :3], g[:, 3]; up = lift * (1 - np.exp(-s / 2.0)) * np.ones(n)
        if neck is not None:
            below = np.clip((neck[0] - x[:, 2]) / .05, 0, 1); up = up + neck[2] * below
        c = comb if not callable(comb) else comb(x, t); want = c * max(0, 1 - 2.2 * t) + np.array([0, 0, -1.]) * gravity * (.25 + t) ; want = want - n_ * np.minimum(0, (want * n_).sum(1))[:, None] * (dist < up * 1.6)[:, None]
        if neck is not None:
            want[:, 0] -= np.sign(x[:, 0]) * np.clip((np.abs(x[:, 0]) - neck[1]) / .02, -.4, 2.2) * below * 1.7; want[:, 1] += np.where(x[:, 1] > neck[3], .55, -.55) * below * (np.abs(x[:, 0]) > neck[1] * .8)
        hg = hug if tight is None else hug + (tight - hug) * np.clip((x[:, 2] - neck[0] - .075) / .03, 0, 1)
        want += n_ * np.clip((up - dist) / np.maximum(up, .001), -hg, 1)[:, None] * (dist < .05)[:, None] * .9; want /= np.linalg.norm(want, axis=1, keepdims=True) + 1e-9; d = d * stiff + want * (1 - stiff); d /= np.linalg.norm(d, axis=1, keepdims=True); x = x + d * h[:, None]
        if neck is not None:                                            # hair hangs beside the neck and before or behind the shoulders, it does not balloon over them
            lim = neck[1] * wide; b = np.clip((neck[0] + .045 - x[:, 2]) / .07, 0, 1); ax = np.abs(x[:, 0]); x[:, 0] += np.sign(x[:, 0]) * np.minimum(0, lim - ax) * .55 * b; x[:, 1] += np.where(x[:, 1] > neck[3] + .010, .0022, -.0032) * b * (ax > neck[1] * .75)
        if veil is not None:                                            # nothing falls over the face
            q = (x - veil[0]) / veil[1]; over = np.maximum(0, q[:, 1] - np.interp(q[:, 2], [-.14, -.02, .05, .095], [.030, .034, .050, .120])); x[:, 1] -= .5 * over * veil[1]; x[:, 0] += np.sign(x[:, 0]) * .35 * over * veil[1]
        g = grad(P, G, x, .0015); low = g[:, 3] < up * .55; x[low] += g[low, :3] * (up[low] * .55 - g[low, 3])[:, None]; out[:, s] = x
    t = np.linspace(0, 1, steps)[None, :, None]
    if clump:
        k = r.choice(n, max(1, n // clump), replace=False); q = cKDTree(X[k]).query(X)[1]; a = k[q]; w = clump_by * t ** .8; out = out * (1 - w) + (out[a] + (out[:, :1] - out[a][:, :1]) * (1 - w * .55)) * w; ph = r.uniform(0, 6.28, n)[a]; same = .75
    else:
        ph = r.uniform(0, 6.28, n); same = 0
    if curl or wave:
        s = np.linspace(0, 1, steps)[None, :] * L[:, None]; T = np.gradient(out, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9; A = np.cross(T, (0.3, .2, .93)); A /= np.linalg.norm(A, axis=2, keepdims=True) + 1e-9; B = np.cross(T, A); jit = r.uniform(0, 6.28, n) * (1 - same); f = 2 * math.pi / (curl if curl else .06) * r.uniform(.85, 1.15, n)[:, None]; w = (ph + jit)[:, None] + s * f; am = (wave * np.minimum(1, 3.5 * t[..., 0]) * r.uniform(.6, 1.2, n)[:, None]); out = out + (A * np.cos(w)[..., None] + B * np.sin(w)[..., None]) * am[..., None]
    out[:, 1:] += np.stack([noise3(out[:, j] / .02, seed + 1) for j in range(1, steps)], 1) * .0011 * np.linspace(.3, 1, steps - 1)[None, :, None]; return out


def taper(S, r0, tip=.35):
    n, m = S.shape[:2]; return np.repeat((r0 * np.minimum(1, np.linspace(1.0, tip, m) + 0))[None], n, 0)


def tone(S, seed, amount=.25):
    r = np.random.default_rng(seed); return np.clip(r.normal(0, amount, len(S)), -1, 1)[:, None] * np.ones(S.shape[1])[None]


def brows(p, thick=1., length=.0085, n=230, low=0.):
    """Two rows of short hairs over the eyes (head space formula, then moved)."""
    f = p.face; m = face.marks(f); P, G = flesh(p); r = np.random.default_rng(p.seed + 70); out = []
    for x in (1, -1):
        k = int(n * thick); t = r.beta(1.15, 1.25, k); w = np.interp(t, [0, .12, .6, 1], [.0038, .0046, .0034, .0010]) * (.7 + .3 * thick); a = np.interp(t, [0, .35, .68, 1], [.0115, .0245, .0385, .0510]) * (f["wide"] * .5 + .5); z = np.interp(t, [0, .35, .70, 1], [.0325, .0362, .0390, .0362]) - low + r.uniform(-1, 1, k) * w; X = np.stack([x * a, np.interp(t, [0, .5, 1], [.105, .10, .082]), z], 1) * p.hs + p.hc
        for _ in range(8):
            g = grad(P, G, X, .001); X = X - np.stack([0 * g[:, 0], g[:, 1] * 0 + 1, 0 * g[:, 2]], 1) * np.clip(g[:, 3:] / np.maximum(.35, g[:, 1:2]), -.02, .02)
        N = g[:, :3]; go = np.stack([x * np.interp(t, [0, .2, 1], [.25, 1, 1]), 0 * t, np.interp(t, [0, .15, .5, 1], [1.0, .50, .15, -.22]) - (z - np.interp(t, [0, .35, .70, 1], [.0325, .0362, .0390, .0362])) / .004 * .35], 1) + r.normal(0, .16, (k, 3)); go -= N * (go * N).sum(1)[:, None]; go /= np.linalg.norm(go, axis=1, keepdims=True); L = length * r.uniform(.6, 1.1, k) * p.hs; s = np.linspace(0, 1, 5)[None, :, None]; Y = X[:, None] - N[:, None] * .0006 + go[:, None] * s * L[:, None, None] + N[:, None] * (np.sin(s * 2.4) * .0012); out.append(Y)
    S = np.concatenate(out); return S, taper(S, .00016, .3), tone(S, p.seed + 71)


def back(H, sd, c):
    """The parting ends at the crown: behind it the hair falls straight back and down, closed."""
    b = np.clip((-.010 - H[:, 1]) / .030, 0, 1)[:, None]; b = b * b * (3 - 2 * b); return c * (1 - b) + np.stack([H[:, 0] * 5, -.75 * np.ones(len(H)), -.80 * np.ones(len(H))], 1) * b


def parted(A, B, pt):
    """more roots beside the parting, so that it is a line and not a stripe"""
    return tuple(np.concatenate([a, b]) for a, b in zip(A, B))


def grow(p, style):
    P, G = flesh(p); s = p.seed; r = np.random.default_rng(s + 500); hs = p.hs; out = {}; down = np.array([0, 0, -1.]); T = lambda N, v: (lambda q: q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9))(v - N * (v * N).sum(1)[:, None]); hsp = lambda x: (x - p.hc) / hs
    if style == "long":                                        # fringe over the brow, the rest long over the shoulders
        X, N, H = roots(p, P, G, 8200, s); fr = (H[:, 1] > .040) & (np.abs(H[:, 0]) < .046 + r.normal(0, .004, len(H))) & (H[:, 2] > .060); part = np.sign(H[:, 0] + .0001); Y = X[~fr]; M = N[~fr]; h = H[~fr]; c = T(M, np.stack([np.sign(h[:, 0]) * .8 * np.clip((h[:, 1] + .075) / .06, .05, 1), -.25 - .5 * (h[:, 1] > .03), -.55 * np.ones(len(h))], 1)); S = lay(P, G, Y, M, (.20 + .25 * r.beta(2.2, 1.5, len(Y))) * hs, 22, c, 1.0, .0040, rise=.10, tight=1.6, veil=(p.hc, hs), neck=(p.hc[2] - .085 * hs, .078 * hs, .020, p.hc[1] - .012), wave=.0052, curl=.13, clump=16, clump_by=.34, seed=s, wides=(1.0, 1.95)); R = taper(S, .00030)       # layered, spread over the shoulders
        i = r.choice(len(Y), 240, replace=False); S2 = lay(P, G, Y[i], M[i], r.uniform(.16, .38, 240) * hs, 22, c[i], .85, .0120, rise=.16, tight=1.2, veil=(p.hc, hs), neck=(p.hc[2] - .085 * hs, .082 * hs, .026, p.hc[1] - .012), wave=.0085, curl=.10, seed=s + 5, wides=(1.1, 2.3)); S, R = np.concatenate([S, S2]), np.concatenate([R, taper(S2, .00024)])   # and a few that go their own way
        out["hair"] = S, R, tone(S, s); Y, M, h = X[fr], N[fr], H[fr]; c = T(M, np.stack([h[:, 0] * 15, np.ones(len(h)), -.15 * np.ones(len(h))], 1)); a = np.clip((h[:, 2] - .060) / .065, 0, 1); S = lay(P, G, Y, M, (.034 + .056 * a + .033 * np.clip((.075 - h[:, 1]) / .04, 0, 1) + r.uniform(-.011, .006, len(h)) + .006 * np.sin(h[:, 0] * 70) + .012 * (h[:, 0] / .046) ** 2) * .86 * hs, 13, c, .9, .0045, clump=11, clump_by=.55, seed=s + 1, wave=.0018, curl=.07, rise=.25); out["fringe"] = S, taper(S, .00028), tone(S, s + 1)
    elif style == "coil":                                      # short tight curls
        X, N, H = roots(p, P, G, 9000, s); L = np.interp(edge(H), [0, .02, .06], [.008, .018, .027]); S = lay(P, G, X, N, L * hs, 13, N * 1.0, .02, .030, curl=.0085, wave=.0030, clump=9, clump_by=.25, seed=s, stiff=.92, hug=0); out["hair"] = S, taper(S, .00026, .7), tone(S, s, .12)
    elif style == "crop":                                      # a centimetre, very tight
        X, N, H = roots(p, P, G, 9500, s); L = np.interp(edge(H), [0, .012, .04], [.004, .010, .013]); S = lay(P, G, X, N, L * hs, 8, N * 1.0, .02, .010, curl=.0060, wave=.0016, seed=s, stiff=.9, hug=0); out["hair"] = S, taper(S, .00026, .8), tone(S, s, .12)
    elif style == "bob":                                       # straight, parted in the middle, to the collarbone
        pt = .004; X, N, H = parted(roots(p, P, G, 9000, s), roots(p, P, G, 14000, s + 3, keep=lambda h, r: (np.abs(h[:, 0] - pt) < .007) & (h[:, 1] > -.045) & (h[:, 2] > .05)), pt); sd = np.sign(H[:, 0] - pt); f = np.clip((H[:, 1] - .01) / .08, 0, 1); c = T(N, back(H, sd, np.stack([sd * 1.0, -.10 - .75 * f, -.35 * np.ones(len(H))], 1))); S = lay(P, G, X, N, r.uniform(.225, .255, len(X)) * hs, 18, c, 1.05, .0032, rise=.08, tight=1.6, veil=(p.hc, hs), neck=(p.hc[2] - .085 * hs, .080 * hs, .016, p.hc[1] - .012), clump=40, clump_by=.35, seed=s, wave=.0008, curl=.13); out["hair"] = S, taper(S, .00027), tone(S, s, .15)
    elif style == "grey bob":
        pt = -.022; X, N, H = parted(roots(p, P, G, 8000, s), roots(p, P, G, 14000, s + 3, keep=lambda h, r: (np.abs(h[:, 0] - pt) < .007) & (h[:, 1] > -.045) & (h[:, 2] > .05)), pt); sd = np.sign(H[:, 0] - pt); f = np.clip((H[:, 1] - .0) / .08, 0, 1); c = T(N, back(H, sd, np.stack([sd * 1.0, -.35 * f, -.30 * np.ones(len(H))], 1))); S = lay(P, G, X, N, r.uniform(.125, .165, len(X)) * hs, 14, c, .9, .0070, rise=.2, tight=1.2, veil=(p.hc, hs), neck=(p.hc[2] - .085 * hs, .080 * hs, .014, p.hc[1] - .012), clump=26, clump_by=.5, seed=s, wave=.0035, curl=.085); out["hair"] = S, taper(S, .00028), tone(S, s, .3)
    elif style == "bun":                                       # combed back into a knot
        X, N, H = roots(p, P, G, 8000, s); B = np.array([0, -.040, .128]); v = B - H; dist = np.linalg.norm(v, axis=1); c = T(N, v); S = np.empty((len(X), 13, 3)); x = X.copy()
        for j in range(13):
            S[:, j] = x
            if j < 12:
                g = grad(P, G, x, .0015); v = B * hs + p.hc - x; d = T(g[:, :3], v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)); lif = np.minimum(1, (j + 1) / 3) * (.0105 + .004 * np.sin(X[:, 0] * 95) + .003 * np.sin(X[:, 2] * 120 + 1)) * hs; x = x + d * (dist * hs * 1.13 / 12)[:, None]; g = grad(P, G, x, .0015); x = x + g[:, :3] * (lif - g[:, 3])[:, None]
        k = r.choice(len(X), 300); q = cKDTree(X[k]).query(X)[1]; t = np.linspace(0, 1, 13)[None, :, None] ** .7 * .45; S = S * (1 - t) + (S[k[q]] + (S[:, :1] - S[k[q]][:, :1]) * .8) * t; out["hair"] = S, taper(S, .00028, .9), tone(S, s, .3)
        n = 1500; a0, tw = r.uniform(0, 6.28, n), r.uniform(0, 6.28, n); rr = .014 * np.sqrt(r.uniform(.25, 1, n)); q = np.linspace(0, 1, 16)[None]; a = a0[:, None] + q * 3.6; b = tw[:, None] + q * 2.4; R0 = .0225; C = np.array([0, -.044, .147]); ax = np.array([0, -.30, .954]); u = np.array([1., 0, 0]); w = np.cross(ax, u); ring = lambda a: np.cos(a)[..., None] * u + np.sin(a)[..., None] * w; S = C + ring(a) * (R0 + rr[:, None] * np.cos(b))[..., None] + ax * (rr[:, None] * np.sin(b) * 1.1)[..., None]; S = S * hs + p.hc; out["bun"] = S, taper(S, .00030, .9), tone(S, s + 3, .3)
        X, N, H = roots(p, P, G, 420, s + 9, keep=lambda h, r: edge(h) < .012); S = lay(P, G, X, N, r.uniform(.03, .10, len(X)) * hs, 10, T(N, np.stack([np.sign(H[:, 0]), -.4 * np.ones(len(H)), -1 * np.ones(len(H))], 1)), .8, .010, wave=.004, curl=.05, seed=s + 9); out["loose"] = S, taper(S, .00022), tone(S, s + 9)
    elif style == "old":                                       # thin and white, gone from the forehead
        X, N, H = roots(p, P, G, 5200, s, back=.030, keep=lambda h, r: r.random(len(h)) < np.interp(h[:, 2], [.08, .125], [1, .30])); c = T(N, np.stack([np.sign(H[:, 0]) * .45, -np.ones(len(H)), -.2 * np.ones(len(H))], 1)); S = lay(P, G, X, N, r.uniform(.045, .075, len(X)) * hs, 10, c, .45, .0085, wave=.0030, curl=.05, clump=18, clump_by=.45, seed=s); out["hair"] = S, taper(S, .00026), tone(S, s, .25)
    elif style == "messy":
        X, N, H = roots(p, P, G, 8200, s); c = T(N, np.stack([.55 * np.ones(len(H)) + 2.5 * H[:, 0], .75 - 9 * np.clip(-H[:, 1], 0, .1), -.10 * np.ones(len(H))], 1) + noise3(H / .035, s) * .75); L = np.interp(H[:, 2], [-.05, .03, .09], [.030, .046, .070]) * np.interp(H[:, 1], [.03, .08], [1, .72]); S = lay(P, G, X, N, L * r.uniform(.75, 1.15, len(X)) * hs, 13, c, .30, .0125, wave=.0065, curl=.058, clump=22, clump_by=.6, seed=s, stiff=.68, hug=.15); out["hair"] = S, taper(S, .00027), tone(S, s, .3)
    return out


def beard(p, length=.022, n=3600, white=True):
    """Chin and jaw (moves with the jaw) and moustache (stays)."""
    P, G = flesh(p); m = face.marks(p.face); r = np.random.default_rng(p.seed + 90); q = r.uniform(size=(n * 6, 3)); H = np.stack([(q[:, 0] * 2 - 1) * .072, q[:, 1] * .13 - .015, -.105 + q[:, 2] * .11], 1); X = H * p.hs + p.hc
    for _ in range(9):
        g = grad(P, G, X, .001); X = X - g[:, :3] * np.clip(g[:, 3:], -.03, .03)
    H = (X - p.hc) / p.hs; N = g[:, :3]; ax = np.abs(H[:, 0]); mw = m["mw"]; line = m["mz"] + m["mc"] * np.minimum(1, (H[:, 0] / mw) ** 2); lipless = (np.abs(H[:, 2] - line) > np.where(H[:, 2] > line, .0068, .0088)) | (ax > mw + .004); cheek = H[:, 2] < np.interp(H[:, 1], [.0, .02, .045, .07, .09], [.004, -.018, -.036, -.040, -.030]); ok = lipless & cheek & (H[:, 1] > .002) & (H[:, 2] > -.112); mou = (H[:, 2] > line) & (H[:, 1] > .066) & (H[:, 2] < -.030) & (ax < .033) & lipless; ok = ok | mou; X, N, H, mou = X[ok][:n], N[ok][:n], H[ok][:n], mou[ok][:n]; res = {}
    for nm, k, L in (("beard", ~mou, length), ("moustache", mou, length * .62)):
        Y, M, h = X[k], N[k], H[k]; c = np.stack([h[:, 0] * (6 if nm == "beard" else 26), .3 * np.ones(len(h)), -1 * np.ones(len(h))], 1); c -= M * (c * M).sum(1)[:, None]; c /= np.linalg.norm(c, axis=1, keepdims=True); S = lay(P, G, Y, M, L * r.uniform(.6, 1.15, len(Y)) * p.hs, 8, c, .35, .0065 if nm == "beard" else .0035, wave=.0016, curl=.018, clump=12, clump_by=.4, seed=p.seed + 91, stiff=.6); res[nm] = S, taper(S, .00024), tone(S, p.seed + 92, .35)
    return res
