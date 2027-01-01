"""bk30_dirt.py: real lumps of mud and drops of water, strewn over the finished parts"""
import numpy as np
from bk30_sdf import join
def ico(sub):
    t = (1 + 5 ** .5) / 2; V = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float); V /= np.linalg.norm(V[0]); F = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    for _ in range(sub):
        e = {}; V = list(V); G = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in e: m = V[a] + V[b]; e[k] = len(V); V.append(m / np.linalg.norm(m))
            return e[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G += [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]
        F = np.array(G); V = np.array(V)
    return np.array(V), F
ICO = {1: ico(1), 2: ico(2)}
def basis(N): a = np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); u = np.cross(N, a); u /= np.linalg.norm(u, axis=1)[:, None]; return u, np.cross(N, u)
def blobs(P, N, r, flat, rough, rng, sag=0., sub=1):
    """r: radius of every blob, flat: height / radius"""
    IV, IF = ICO[sub]; n = len(P); u, v = basis(N); an = rng.uniform(0, 6.283, n); u, v = u * np.cos(an)[:, None] + v * np.sin(an)[:, None], v * np.cos(an)[:, None] - u * np.sin(an)[:, None]; el = rng.uniform(.65, 1.45, n); q = np.repeat(IV[None], n, 0)
    if rough: w = rng.normal(0, 1, (n, 5, 3)) * (2.6 if sub == 1 else 3.2); ph = rng.uniform(0, 6.28, (n, 5)); f = 1 + rough * np.sin(np.einsum("nkc,vc->nkv", w, IV) + ph[..., None]).sum(1) / 2.2; q = q * f[..., None]
    V = P[:, None] + (q[..., 0:1] * (r * el)[:, None, None]) * u[:, None] + (q[..., 1:2] * (r / el)[:, None, None]) * v[:, None] + (q[..., 2:3] * (r * flat)[:, None, None]) * N[:, None]; V[..., 2] -= (sag * r)[:, None] * np.clip(-IV[:, 2], 0, 1)[None] if sag else 0
    F = (IF[None] + np.arange(n)[:, None, None] * len(IV)).reshape(-1, 3); a = V.reshape(-1, 3); fn = np.cross(a[F[:, 1]] - a[F[:, 0]], a[F[:, 2]] - a[F[:, 0]]); NN = np.zeros_like(a); [np.add.at(NN, F[:, c], fn) for c in range(3)]; NN /= np.linalg.norm(NN, axis=1)[:, None] + 1e-12; m = (NN * (a - np.repeat(P, len(IV), 0))).sum() < 0
    return dict(V=a, T=F[:, ::-1] if m else F, Q=np.zeros((0, 4), np.int64), N=-NN if m else NN, cav=np.zeros(len(a)))
def splats(P, N, r, flat, rng, seg=12):
    """thrown mud: irregular outline that lies flush on the surface, lumpy top"""
    n = len(P); u, v = basis(N); th = np.linspace(0, 2 * np.pi, seg, endpoint=False); a = rng.normal(0, 1, (n, 4)) * [.20, .15, .12, .09]; ph = rng.uniform(0, 6.28, (n, 4)); out = 1 + sum(a[:, k:k + 1] * np.cos((k + 2) * th[None] + ph[:, k:k + 1]) for k in range(4)); out = np.clip(out, .45, 1.7); el = rng.uniform(.75, 1.35, n)[:, None]; an = rng.uniform(0, 6.28, n)[:, None]; H = (r * flat)[:, None]; R = r[:, None]
    X, Y, Z = [np.zeros((n, 1))], [np.zeros((n, 1))], [H * rng.uniform(.7, 1.15, (n, 1))]
    for q, h in ((.42, .95), (.80, .62), (1.03, -.25)): w = q * (1 + rng.normal(0, .06, (n, seg)) * (q < 1)); x = out * w * np.cos(th)[None] * el; y = out * w * np.sin(th)[None] / el; X.append(R * (x * np.cos(an) - y * np.sin(an))); Y.append(R * (x * np.sin(an) + y * np.cos(an))); Z.append(H * h * (1 + rng.normal(0, .22, (n, seg)) * (q < 1)))
    X, Y, Z = (np.concatenate(q, 1) for q in (X, Y, Z)); V = P[:, None] + X[..., None] * u[:, None] + Y[..., None] * v[:, None] + Z[..., None] * N[:, None]; j = np.arange(seg); k = (j + 1) % seg; F = [np.stack([0 * j, 1 + j, 1 + k], 1)]
    for q in (0, 1): a0, b0 = 1 + q * seg, 1 + (q + 1) * seg; F += [np.stack([a0 + j, b0 + j, b0 + k], 1), np.stack([a0 + j, b0 + k, a0 + k], 1)]
    F = np.concatenate(F); m = V.shape[1]; F = (F[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3); a = V.reshape(-1, 3); fn = np.cross(a[F[:, 1]] - a[F[:, 0]], a[F[:, 2]] - a[F[:, 0]])
    if (fn[::60] * N.repeat(60, 0)[::60]).sum() < 0: F = F[:, ::-1]; fn = -fn
    NN = np.zeros_like(a); [np.add.at(NN, F[:, c], fn) for c in range(3)]; NN /= np.linalg.norm(NN, axis=1)[:, None] + 1e-12; return dict(V=a, T=F, Q=np.zeros((0, 4), np.int64), N=NN, cav=np.zeros(len(a)))
def faces(m):
    f = np.concatenate([m["T"], m["Q"][:, [0, 1, 2]], m["Q"][:, [0, 2, 3]]]) if len(m["Q"]) else m["T"]; a, b, c = (m["V"][f[:, i]] for i in range(3)); return f, .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
def pick(m, w, n, rng):
    f, A = faces(m); p = A * w[f].mean(1); s = p.sum()
    if s <= 0 or n < 1: return None
    i = rng.choice(len(f), n, p=p / s); r = rng.uniform(0, 1, (n, 2)); k = r.sum(1) > 1; r[k] = 1 - r[k]; b = np.c_[1 - r.sum(1), r]; P = (m["V"][f[i]] * b[..., None]).sum(1); N = (m["N"][f[i]] * b[..., None]).sum(1); return P, N / (np.linalg.norm(N, axis=1)[:, None] + 1e-9)
def scatter(PARTS, PLACE, field, add, rng, say):
    want = dict(F=(700, 1300), C=(300, 220), S=(420, 260), K=(90, 90), U=(30, 50), V=(25, 0), T=(110, 1050), L=(260, 330), R=(90, 60), PR=(120, 25), PL=(120, 25), G=(45, 10), W1=(140, 130), W2=(170, 110), Q=(20, 0)); skip = {"raw", "disc", "stanchion", "chain", "spoke"}; tot = [0, 0]
    for g, (nl, nd) in want.items():
        ms = [(m, a, b) for m, mt, a, b in PARTS.get(g, []) if mt not in skip]
        if not ms: continue
        w = np.array(PLACE.get(g, (0, 0, 0)), float); mud = np.concatenate([np.clip(field(g, m["V"] + w, m["N"], m["cav"]) * a + b, 0, 1) for m, a, b in ms]); J = join([m for m, *_ in ms])
        q = pick(J, np.clip(mud - .22, 0, 1) ** 1.6 + .002, nl, rng)
        if q: r = np.sort(np.clip(rng.lognormal(math_log(.00155 if g != "L" else .00115), .55 if g != "L" else .85, nl), .0007, .0062) * (.62 if g[0] in "WQG" else .8 if g == "T" else .66 if g == "S" else 1))[::-1]; add(g, splats(q[0], q[1], r * 1.25, rng.uniform(.18, .42, nl), rng), "lump", mud=0., plus=1.); tot[0] += nl
        if nd:
            kv = rng.normal(0, 1, (6, 3)) * 85; ph = rng.uniform(0, 6.28, 6); pat = np.clip(np.sin(J["V"] @ kv.T + ph).sum(1) / 2.4 + .25, 0, 1) ** 1.5 + .04; dry = np.clip(.62 - mud, 0, 1) ** 1.5          # drops come in patches
            q = pick(J, dry * pat * (.25 + .75 * np.clip(J["N"][:, 2] + .55, 0, 1)), nd, rng); u_ = pick(J, dry * np.clip(-J["N"][:, 2] - .72, 0, 1), max(nd // 6, 1), rng) if g != "K" else None          # and hang along lower edges
            if u_: ru = np.clip(rng.lognormal(math_log(.00150), .35, len(u_[0])), .0008, .0028); add(g, blobs(u_[0], u_[1], ru, rng.uniform(.75, 1.05, len(ru)), 0., rng, sag=.45), "water", mud=0., plus=0.); tot[1] += len(ru)
            if q: r = np.clip(rng.lognormal(math_log(.00080), .68, nd), .0004, .0034); add(g, blobs(q[0], q[1], r, rng.uniform(.45, .72, nd), 0., rng), "water", mud=0., plus=0.); tot[1] += nd
    say("lumps of mud %d, drops %d" % tuple(tot))
from math import log as math_log
