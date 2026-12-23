"""Hair, brows and beards as strands. All in the rest pose, metres. grow(person, style) -> dict of name -> (points (n, m, 3), radius (n, m), shade (n, m))."""
import math
import numpy as np
from scipy.spatial import cKDTree
import fcore as core, fface as face
from fcore import noise3

LINE = ([0, 22, 42, 56, 68, 82, 96, 112, 140, 180], [.0880, .0905, .0840, .0640, .0350, .0080, .0300, .0060, -.0430, -.0500])      # height of the hair's edge round the head, from the front (0) to the nape (180)


def edge(X, back=0.):
    a = np.degrees(np.abs(np.arctan2(X[:, 0], X[:, 1] + .010))); z = np.interp(a, *LINE); return X[:, 2] - z - back * np.interp(a, [0, 30, 60, 90, 180], [1, 1.35, .8, .1, 0])


def flesh(p):
    P, G = p.parts(head=True, fine=False, hands="simple"); b = P[:, 21].astype(int); k = (P[:, 19] <= 2) & (P[:, 20] % 2 == 0) & (b != 0); return P[k], G


def roots(p, P, G, n, seed, back=0., keep=None):
    """Even random points on the scalp (head space) with their normals."""
    r = np.random.default_rng(seed); d = r.normal(size=(n * 3, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); X = (np.array([0, -.004, .035]) + d * (.10, .125, .115)) * p.hs + p.hc
    for _ in range(9):
        g = core.grad(P, G, X, .001); X = X - g[:, :3] * np.clip(g[:, 3:], -.03, .03)
    H = (X - p.hc) / p.hs; ok = edge(H, back) + r.normal(0, .0022, len(H)) > 0
    if keep is not None:
        ok &= keep(H, r)
    X, g = X[ok][:n], g[ok][:n]; return X, g[:, :3], (X - p.hc) / p.hs


def feel(P, G, x):
    """normal and distance to what the hair lies on: a function (the real head) or a body made of parts"""
    return P(x) if callable(P) else core.grad(P, G, x, .0015)


HEAD = {}                                                     # person -> dict(v, n, f, scalp) of the real head in the rest pose; heads.py makes it


def scalp(p, n, seed, back=0., keep=None):
    """even random roots on the skin that carries hair"""
    D = HEAD[id(p)]; r = np.random.default_rng(seed); f = D["f"]; v = D["v"]; t = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); m = D["scalp"][t].mean(1); t = t[m > .42]; m = m[m > .42]; A = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); k = r.choice(len(t), n * 2, p=A / A.sum()); a, b = r.random((2, n * 2)); s = a + b > 1; a[s], b[s] = 1 - a[s], 1 - b[s]; X = v[t[k, 0]] * (1 - a - b)[:, None] + v[t[k, 1]] * a[:, None] + v[t[k, 2]] * b[:, None]; N = D["n"][t[k, 0]]; H = (X - p.hc) / p.hs; ok = r.random(len(H)) < (m[k] - .38) * 4
    if back:
        ok &= edge(H, back) + r.normal(0, .003, len(H)) > 0
    if keep is not None:
        ok &= keep(H, r)
    return X[ok][:n], N[ok][:n], H[ok][:n]


def lay(P, G, X, N, length, steps, comb, gravity, lift, curl=0., wave=0., clump=0, clump_by=.6, seed=0, stiff=.55, hug=.35, neck=None, ring=False):
    """Grows strands: they start along the skin's normal and the comb direction, fall, and lie on whatever is under them."""
    r = np.random.default_rng(seed); n = len(X); L = length * np.ones(n); out = np.empty((n, steps, 3)); out[:, 0] = X - N * .001; d = N * .5 + comb * .9; d /= np.linalg.norm(d, axis=1, keepdims=True); x = out[:, 0].copy(); h = L / (steps - 1)
    for s in range(1, steps):
        t = s / (steps - 1); g = feel(P, G, x); n_, dist = g[:, :3], g[:, 3]; up = lift * (1 - np.exp(-s / 2.0)) * np.ones(n)
        if neck is not None:
            below = np.clip((neck[0] - x[:, 2]) / .05, 0, 1); up = up + neck[2] * below
        c = comb if not callable(comb) else comb(x, t); want = c * max(0, 1 - 2.2 * t) + np.array([0, 0, -1.]) * gravity * (.25 + t) ; want = want - n_ * np.minimum(0, (want * n_).sum(1))[:, None] * (dist < up * 1.6)[:, None]
        if neck is not None:
            conv = neck[4] if len(neck) > 4 else 1.; want[:, 0] -= np.sign(x[:, 0]) * np.clip((np.abs(x[:, 0]) - neck[1]) / .02, -.4 if conv == 1 else 0, 2.2) * below * 1.1 * conv; want[:, 1] += np.where(x[:, 1] > neck[3], .55, -.55) * below * (np.abs(x[:, 0]) > neck[1] * .8)
        want += n_ * np.clip((up - dist) / np.maximum(up, .001), -hug, 1)[:, None] * (dist < .05)[:, None] * .9; want /= np.linalg.norm(want, axis=1, keepdims=True) + 1e-9; d = d * stiff + want * (1 - stiff); d /= np.linalg.norm(d, axis=1, keepdims=True); x = x + d * h[:, None]
        g = feel(P, G, x); low = g[:, 3] < up * .55; x[low] += g[low, :3] * (up[low] * .55 - g[low, 3])[:, None]; out[:, s] = x
    t = np.linspace(0, 1, steps)[None, :, None]
    if clump:
        k = r.choice(n, max(1, n // clump), replace=False); q = cKDTree(X[k]).query(X)[1]; a = k[q]; w = clump_by * t ** .8; w = np.minimum(1, t * 3.2) * np.where(r.random(n) < .16, .35, clump_by)[:, None, None] if ring else w; out = out * (1 - w) + (out[a] + (out[:, :1] - out[a][:, :1]) * (1 - w * (.80 if ring else .55))) * w; ph = r.uniform(0, 6.28, n)[a]; same = .75
    else:
        ph = r.uniform(0, 6.28, n); same = 0
    if curl or wave:
        s = np.linspace(0, 1, steps)[None, :] * L[:, None]; T = np.gradient(out, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9; A = np.cross(T, (0.3, .2, .93)); A /= np.linalg.norm(A, axis=2, keepdims=True) + 1e-9; B = np.cross(T, A); jit = r.uniform(0, 6.28, n) * (1 - same); f = 2 * math.pi / (curl if curl else .06) * (r.uniform(.8, 1.3, n)[a] * r.uniform(.98, 1.02, n) if ring else r.uniform(.85, 1.15, n))[:, None]; w = (ph + jit)[:, None] + s * f; am = (wave * np.minimum(1, (6. if ring else 3.5 if curl > .03 else 14.) * t[..., 0]) * (r.uniform(.75, 1.25, n)[a] * r.uniform(.85, 1.1, n) if ring else r.uniform(.6, 1.2, n))[:, None]); out = out + (A * np.cos(w)[..., None] + B * np.sin(w)[..., None]) * am[..., None]
    out[:, 1:] += np.stack([noise3(out[:, j] / .02, seed + 1) for j in range(1, steps)], 1) * .0011 * np.linspace(.3, 1, steps - 1)[None, :, None]; return out


def falling(N, H, pt=0., side=1.):
    """combed from the parting: over the top to the sides, at the back and the sides straight down"""
    sd = np.sign(H[:, 0] - pt); top = np.clip((H[:, 2] - .050) / .055, 0, 1) * np.clip((H[:, 1] + .075) / .06, 0, 1); f = np.clip((H[:, 1] - .0) / .08, 0, 1); v = np.stack([sd * side * (.12 + .95 * top), -.12 - .95 * f - .5 * (1 - top) * (H[:, 1] < -.03) * np.clip((H[:, 2] - .02) / .06, 0, 1), -1.0 + .62 * top], 1); v = v - N * (v * N).sum(1)[:, None]; return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)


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
            g = core.grad(P, G, X, .001); X = X - np.stack([0 * g[:, 0], g[:, 1] * 0 + 1, 0 * g[:, 2]], 1) * np.clip(g[:, 3:] / np.maximum(.35, g[:, 1:2]), -.02, .02)
        N = g[:, :3]; go = np.stack([x * np.interp(t, [0, .2, 1], [.25, 1, 1]), 0 * t, np.interp(t, [0, .15, .5, 1], [1.0, .50, .15, -.22]) - (z - np.interp(t, [0, .35, .70, 1], [.0325, .0362, .0390, .0362])) / .004 * .35], 1) + r.normal(0, .16, (k, 3)); go -= N * (go * N).sum(1)[:, None]; go /= np.linalg.norm(go, axis=1, keepdims=True); L = length * r.uniform(.6, 1.1, k) * p.hs; s = np.linspace(0, 1, 5)[None, :, None]; Y = X[:, None] - N[:, None] * .0006 + go[:, None] * s * L[:, None, None] + N[:, None] * (np.sin(s * 2.4) * .0012); out.append(Y)
    S = np.concatenate(out); return S, taper(S, .00016, .3), tone(S, p.seed + 71)


def grow(p, style):
    P, G = HEAD[id(p)]["feel"], None; s = p.seed; r = np.random.default_rng(s + 500); hs = p.hs; out = {}; down = np.array([0, 0, -1.]); T = lambda N, v: (lambda q: q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9))(v - N * (v * N).sum(1)[:, None]); hsp = lambda x: (x - p.hc) / hs
    if style == "long":                                        # fringe over the brow, the rest long over the shoulders
        X, N, H = scalp(p, 8200, s); fr = (H[:, 1] > .034) & (np.abs(H[:, 0]) < .052) & (H[:, 2] > .060); part = np.sign(H[:, 0] + .0001); Y = X[~fr]; M = N[~fr]; h = H[~fr]; c = T(M, np.stack([np.sign(h[:, 0]) * .8, -.25 - .5 * (h[:, 1] > .03), -.55 * np.ones(len(h))], 1)); S = lay(P, G, Y, M, r.uniform(.30, .43, len(Y)) * hs, 22, c, 1.0, .0075, neck=(p.hc[2] - .085 * hs, .078 * hs, .020, p.hc[1] - .012), wave=.0035, curl=.11, clump=30, clump_by=.55, seed=s); R = taper(S, .00030)
        out["hair"] = S, R, tone(S, s); Y, M, h = X[fr], N[fr], H[fr]; c = T(M, np.stack([h[:, 0] * 5, np.ones(len(h)), -.15 * np.ones(len(h))], 1)); a = np.clip((h[:, 2] - .060) / .065, 0, 1); S = lay(P, G, Y, M, (.034 + .056 * a + .033 * np.clip((.075 - h[:, 1]) / .04, 0, 1) + r.uniform(-.005, .005, len(h))) * hs, 13, c, .9, .0065, clump=24, clump_by=.45, seed=s + 1, wave=.0010, curl=.08); out["fringe"] = S, taper(S, .00028), tone(S, s + 1)
    elif style == "coil":                                      # short tight curls
        X, N, H = scalp(p, 9000, s); L = np.interp(edge(H), [0, .02, .06], [.008, .018, .027]); S = lay(P, G, X, N, L * hs, 13, N * 1.0, .02, .030, curl=.0085, wave=.0030, clump=9, clump_by=.25, seed=s, stiff=.92, hug=0); out["hair"] = S, taper(S, .00026, .7), tone(S, s, .12)
    elif style == "crop":                                      # a centimetre, very tight
        X, N, H = scalp(p, 9500, s); L = np.interp(edge(H), [0, .012, .04], [.004, .010, .013]); S = lay(P, G, X, N, L * hs, 8, N * 1.0, .02, .010, curl=.0060, wave=.0016, seed=s, stiff=.9, hug=0); out["hair"] = S, taper(S, .00026, .8), tone(S, s, .12)
    elif style == "bob":                                       # straight, parted in the middle, to the collarbone
        X, N, H = scalp(p, 9500, s); pt = .004; sd = np.sign(H[:, 0] - pt); f = np.clip((H[:, 1] - .01) / .08, 0, 1); c = T(N, np.stack([sd * 1.0, -.10 - .75 * f, -.35 * np.ones(len(H))], 1)); S = lay(P, G, X, N, r.uniform(.225, .255, len(X)) * hs, 18, c, 1.05, .0060, neck=(p.hc[2] - .085 * hs, .080 * hs, .016, p.hc[1] - .012), clump=40, clump_by=.35, seed=s, wave=.0008, curl=.13); out["hair"] = S, taper(S, .00027), tone(S, s, .15)
    elif style == "grey bob":
        X, N, H = scalp(p, 8500, s); sd = np.sign(H[:, 0] + .022); f = np.clip((H[:, 1] - .0) / .08, 0, 1); c = T(N, np.stack([sd * 1.0, -.25 - 1.3 * f, -.30 * np.ones(len(H))], 1)); S = lay(P, G, X, N, r.uniform(.15, .20, len(X)) * hs * (1 - .25 * f), 14, c, .9, .0110, clump=26, clump_by=.5, seed=s, wave=.0035, curl=.085); out["hair"] = S, taper(S, .00028), tone(S, s, .3)
    elif style == "bun":                                       # combed back into a knot
        X, N, H = scalp(p, 8000, s); B = np.array([0, -.092, .058]); v = B - H; dist = np.linalg.norm(v, axis=1); c = T(N, v); S = np.empty((len(X), 13, 3)); x = X.copy()
        for j in range(13):
            S[:, j] = x
            if j < 12:
                g = feel(P, G, x); v = B * hs + p.hc - x; d = T(g[:, :3], v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)); lif = np.minimum(1, (j + 1) / 3) * .0045 * (1 + .6 * np.sin(X[:, 0] * 90)); x = x + d * (dist * hs * 1.13 / 12)[:, None]; g = feel(P, G, x); x = x + g[:, :3] * (lif - g[:, 3])[:, None]
        k = r.choice(len(X), 300); q = cKDTree(X[k]).query(X)[1]; t = np.linspace(0, 1, 13)[None, :, None] ** .7 * .45; S = S * (1 - t) + (S[k[q]] + (S[:, :1] - S[k[q]][:, :1]) * .8) * t; out["hair"] = S, taper(S, .00028, .9), tone(S, s, .3)
        n = 1500; a0, tw = r.uniform(0, 6.28, n), r.uniform(0, 6.28, n); rr = .014 * np.sqrt(r.uniform(.25, 1, n)); q = np.linspace(0, 1, 16)[None]; a = a0[:, None] + q * 3.6; b = tw[:, None] + q * 2.4; R0 = .0205; C = np.array([0, -.112, .064]); ax = np.array([0, -.80, .60]); u = np.array([1., 0, 0]); w = np.cross(ax, u); ring = lambda a: np.cos(a)[..., None] * u + np.sin(a)[..., None] * w; S = C + ring(a) * (R0 + rr[:, None] * np.cos(b))[..., None] + ax * (rr[:, None] * np.sin(b) * 1.1)[..., None]; S = S * hs + p.hc; out["bun"] = S, taper(S, .00030, .9), tone(S, s + 3, .3)
        X, N, H = scalp(p, 260, s + 9, keep=lambda h, r: edge(h) < .012); S = lay(P, G, X, N, r.uniform(.03, .10, len(X)) * hs, 10, T(N, np.stack([np.sign(H[:, 0]), -.4 * np.ones(len(H)), -1 * np.ones(len(H))], 1)), .8, .010, wave=.004, curl=.05, seed=s + 9); out["loose"] = S, taper(S, .00022), tone(S, s + 9)
    elif style == "old":                                       # thin and white, gone from the forehead
        X, N, H = scalp(p, 5200, s, back=.030, keep=lambda h, r: r.random(len(h)) < np.interp(h[:, 2], [.08, .125], [1, .30])); c = T(N, np.stack([np.sign(H[:, 0]) * .45, -np.ones(len(H)), -.2 * np.ones(len(H))], 1)); S = lay(P, G, X, N, r.uniform(.045, .075, len(X)) * hs, 10, c, .45, .0085, wave=.0030, curl=.05, clump=18, clump_by=.45, seed=s); out["hair"] = S, taper(S, .00026), tone(S, s, .25)
    elif style == "messy":
        X, N, H = scalp(p, 8200, s); c = T(N, np.stack([.55 * np.ones(len(H)) + 2.5 * H[:, 0], .75 - 9 * np.clip(-H[:, 1], 0, .1), -.10 * np.ones(len(H))], 1) + noise3(H / .035, s) * .75); L = np.interp(H[:, 2], [-.05, .03, .09], [.040, .060, .092]) * (1 - .42 * np.clip((H[:, 1] - .03) / .04, 0, 1)); S = lay(P, G, X, N, L * r.uniform(.8, 1.15, len(X)) * hs, 13, c, .42, .0165, wave=.0065, curl=.058, clump=22, clump_by=.6, seed=s, stiff=.68, hug=.15); out["hair"] = S, taper(S, .00027), tone(S, s, .3)
    elif style == "short":                                     # a small child's fine hair, combed out of the face, to the chin
        X, N, H = scalp(p, 7000, s); f = np.clip((H[:, 1] - .0) / .08, 0, 1); c = T(N, np.stack([np.where(H[:, 0] > -.015, 1., -1.) * 1.0, -.45 - 1.5 * f, -.35 * np.ones(len(H))], 1)); S = lay(P, G, X, N, r.uniform(.12, .17, len(X)) * hs * (1 - .15 * f), 14, c, .85, .0095, wave=.0026, curl=.055, clump=20, clump_by=.55, seed=s); out["hair"] = S, taper(S, .00030), tone(S, s, .3)
    elif style == "flow":                                      # long and loose, parted off the middle, no fringe
        X, N, H = scalp(p, 7600, s); pt = .012; sd = np.sign(H[:, 0] - pt); f = np.clip((H[:, 1] - .0) / .08, 0, 1); c = falling(N, H, pt); S = lay(P, G, X, N, r.uniform(.40, .56, len(X)) * hs, 24, c, 1.0, .0085, neck=(p.hc[2] - .085 * hs, .090 * hs, .018, p.hc[1] + .020, .35), wave=.0026, curl=.15, clump=34, clump_by=.62, seed=s); out["hair"] = S, taper(S, .00034), tone(S, s)
    elif style == "twists":                                    # thumb-long to hand-long twisted locks, loose from the root
        X, N, H = scalp(p, 6500, s); top = np.clip((H[:, 2] - .03) / .09, 0, 1); k = r.choice(len(X), 150, replace=False); own = cKDTree(X[k]).query(X)[1]; Lk = (r.uniform(.10, .19, 150))[own] * (.65 + .45 * top); c = falling(N, H, .006); S = lay(P, G, X[k], N[k], (Lk[np.unique(own, return_index=True)[1]] if len(np.unique(own)) == 150 else .15) * hs, 16, c[k], .8, .016, wave=.002, curl=.07, seed=s, stiff=.7); base = S[own]; t = np.linspace(0, 1, 16)[None, :, None]; D_ = np.gradient(base, axis=1); D_ /= np.linalg.norm(D_, axis=2, keepdims=True) + 1e-9; A = np.cross(D_, (.3, .2, .93)); A /= np.linalg.norm(A, axis=2, keepdims=True) + 1e-9; B_ = np.cross(D_, A); ph = r.uniform(0, 6.28, len(X)); rad = np.sqrt(r.uniform(.15, 1, len(X))) * .0062; sm = np.minimum(1, t * 5); an = ph[:, None] + np.linspace(0, 1, 16)[None] * 14; tail = (1 - .55 * t[..., 0] ** 2)[..., None]; S = base * sm + (base + X[:, None] - base[:, :1]) * (1 - sm) + ((A * np.cos(an)[..., None] + B_ * np.sin(an)[..., None]) * rad[:, None, None]) * sm * tail; out["hair"] = S, taper(S, .00036, .8), tone(S, s, .2)
    elif style.startswith("curls"):                            # our own: long ringlets that stand out and fall to the shoulders, shorter as a child, thinner when old
        old = style.endswith(" 75"); ln = {"curls 6": .56, "curls 14": .80, "curls 30": .86, "curls 75": .66}[style]; X, N, H = scalp(p, 5600 if old else 7000, s); top = np.clip(H[:, 2] / .10, 0, 1); front = np.clip((H[:, 1] - .035) / .045, 0, 1); own = np.random.default_rng(s + 7).uniform(.72, 1.15, len(X)); L = (.150 + .030 * top - .092 * front) * ln * own
        d = N + np.array([0, -.12, .16]) + np.outer(front, (0, -.85, .75)); d /= np.linalg.norm(d, axis=1, keepdims=True); S = lay(P, G, X, N, L * hs * 1.3, 26, d, .95, .050, curl=.034, wave=.0088, clump=20, clump_by=.96, seed=s, stiff=.83, hug=0, ring=True); out["hair"] = S, taper(S, .00044, .6), tone(S, s, .5 if old else .22)
    elif style in ("cloud", "mop"):                            # curls that stand away from the head
        big = style == "cloud"; X, N, H = scalp(p, 6200 if big else 5600, s); top = np.clip((H[:, 2] - .0) / .10, 0, 1); front = np.clip((H[:, 1] - .04) / .04, 0, 1); L = ((.080 + .032 * top - .048 * front) if big else (.045 + .030 * top - .022 * front)) * r.uniform(.75, 1.15, len(X)); out0 = N + np.array([0, -.15, .25 if big else .05]) + np.outer(front, (0, -.1, .6 if big else 0)); out0 /= np.linalg.norm(out0, axis=1, keepdims=True); S = lay(P, G, X, N, L * hs * 1.25, 20 if big else 15, out0, .22 if big else .5, .12 if big else .02, curl=.026 if big else .024, wave=.0062 if big else .0055, clump=16, clump_by=.42, seed=s, stiff=.90 if big else .8, hug=0); out["hair"] = S, taper(S, .00042, .6), tone(S, s, .2)
    return out


def beard(p, length=.022, n=3600, white=True):
    """Chin and jaw (moves with the jaw) and moustache (stays)."""
    P, G = flesh(p); m = face.marks(p.face); r = np.random.default_rng(p.seed + 90); q = r.uniform(size=(n * 6, 3)); H = np.stack([(q[:, 0] * 2 - 1) * .072, q[:, 1] * .13 - .015, -.105 + q[:, 2] * .11], 1); X = H * p.hs + p.hc
    for _ in range(9):
        g = core.grad(P, G, X, .001); X = X - g[:, :3] * np.clip(g[:, 3:], -.03, .03)
    H = (X - p.hc) / p.hs; N = g[:, :3]; ax = np.abs(H[:, 0]); mw = m["mw"]; line = m["mz"] + m["mc"] * np.minimum(1, (H[:, 0] / mw) ** 2); lipless = (np.abs(H[:, 2] - line) > np.where(H[:, 2] > line, .0068, .0088)) | (ax > mw + .004); cheek = H[:, 2] < np.interp(H[:, 1], [.0, .02, .045, .07, .09], [.004, -.018, -.036, -.040, -.030]); ok = lipless & cheek & (H[:, 1] > .002) & (H[:, 2] > -.112); mou = (H[:, 2] > line) & (H[:, 1] > .066) & (H[:, 2] < -.030) & (ax < .033) & lipless; ok = ok | mou; X, N, H, mou = X[ok][:n], N[ok][:n], H[ok][:n], mou[ok][:n]; res = {}
    for nm, k, L in (("beard", ~mou, length), ("moustache", mou, length * .62)):
        Y, M, h = X[k], N[k], H[k]; c = np.stack([h[:, 0] * (6 if nm == "beard" else 26), .3 * np.ones(len(h)), -1 * np.ones(len(h))], 1); c -= M * (c * M).sum(1)[:, None]; c /= np.linalg.norm(c, axis=1, keepdims=True); S = lay(P, G, Y, M, L * r.uniform(.6, 1.15, len(Y)) * p.hs, 8, c, .35, .0065 if nm == "beard" else .0035, wave=.0016, curl=.018, clump=12, clump_by=.4, seed=p.seed + 91, stiff=.6); res[nm] = S, taper(S, .00024), tone(S, p.seed + 92, .35)
    return res
