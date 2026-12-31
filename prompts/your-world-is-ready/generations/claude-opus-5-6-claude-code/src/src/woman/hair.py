"""Her hair: dark curls pulled up into a loose knot that is wound round a pencil. Every hair is a line of points. Head space in mm like head.py; saved in world metres.
  ./W -p -m 3 -t 3 src/woman/hair.py up      -> cache/woman/hair_up.npz (groups: scalp, knot, curls, stray, baby, brows, lashes)"""
import math, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from woman import head, pose, nets
KC = np.array([4., -137., 108.]); KB = np.array([2., -119., 90.])                 # middle of the knot, the place on the skull where all hair comes together
AX = np.array([.88, -.12, .46]); AX /= np.linalg.norm(AX)                       # the pencil
TH = [0, 20, 38, 50, 62, 72, 84, 92, 104, 114, 122, 135, 155, 180]; ZH = [69, 67, 58, 47, 31, 7, 1, 13, 13, 6, -18, -46, -61, -66]


def hairline(p):
    """> 0 inside the hair, in mm of height"""
    x, y, z = p.T; th = np.degrees(np.arctan2(np.abs(x), y + 60)); wob = 2.2 * np.sin(th * .21 + np.sign(x) * 1.3) + 1.4 * np.sin(th * .53 + 2); return z - PchipInterpolator(TH, ZH)(th) - wob


def noise1(t, n, rng, amp, wave):
    """n soft random lines over t (0..1 long lines, wave in the same unit)"""
    k = max(3, int(math.ceil(t[-1] / wave)) + 3); q = rng.normal(0, amp, (n, k)); return CubicSpline(np.arange(k) * wave, q, axis=1)(t)


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def make(key, dens=1.0, seed=5):
    rng = np.random.default_rng(seed); t0 = time.time(); n = pose.numbers(key); J = pose.joints(n); S = head.setup(J, n); at = lambda P: head.at(np.ascontiguousarray(P.reshape(-1, 3)), *S).reshape(P.shape[:-1])
    def out(P, h):
        """lifts points to at least h above the skin, pushes them along the way out"""
        for _ in range(2):
            d = at(P); m = d < h
            if not m.any(): break
            Q = P[m]; e = .5; g = np.stack([at(Q + np.eye(3)[i] * e) - at(Q - np.eye(3)[i] * e) for i in range(3)], 1); P[m] = Q + unit(g) * (np.broadcast_to(h, d.shape)[m] - d[m])[:, None]
        return P
    G = J["Rh"].T @ np.array([0, 0, -1.0]); H = np.load(f"{env.CACHE}/head_{key}.npz"); V, F = H["rest"].astype(float), H["f"]; N = nets.normals(V, F); ar = np.zeros(len(V)); a_ = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]]), axis=1); np.add.at(ar, F[:, 0], a_); hl = hairline(V); inside = (hl > 0) & (np.abs(V[:, 0]) < 90) & (V[:, 2] > -75); ear = (np.abs(V[:, 0]) > 62) & (V[:, 1] < -52) & (V[:, 1] > -112) & (V[:, 2] < 13) & (V[:, 2] > -50) & (np.abs(V[:, 0]) > 67); inside &= ~ear; G_ = {}
    pick = lambda m, k: rng.choice(np.flatnonzero(m), k, p=ar[m] / ar[m].sum()); C0 = head.C0
    # ---- 1 pulled up from the hairline to the knot. Locks of about 90 hairs share their waves
    ns = int(62000 * dens); nl = 620; lr = V[pick(inside, nl)]; pw = ar * np.clip(hl / 11. + .06, .02, 1) ** 1.3 * inside; i = rng.choice(len(V), ns, p=pw / pw.sum()); R = V[i] + rng.normal(0, .5, (ns, 3)); from scipy.spatial import cKDTree
    lock = cKDTree(lr).query(R + rng.normal(0, 2.5, R.shape))[1]; K = 30; t = np.linspace(0, 1, K); d0, d1 = unit(R - C0), unit(KB + rng.normal(0, 1, (ns, 3)) * [9, 5, 6] - C0); om = np.arccos(np.clip((d0 * d1).sum(1), -1, 1)); so = np.sin(om)[:, None, None] + 1e-6
    nb = 64; sd = V[pick(inside, nb)]; dd, bi = cKDTree(sd).query(R + rng.normal(0, 1.2, R.shape), k=2); gr = np.exp(-((dd[:, 1] - dd[:, 0]) / 5.5) ** 2); gt = np.clip(t / .22, 0, 1); gt = gt * gt * (3 - 2 * gt)
    s = (t ** 1.02)[None, :, None]; D = (np.sin((1 - s) * om[:, None, None]) * d0[:, None] + np.sin(s * om[:, None, None]) * d1[:, None]) / so; L = om * 95 + 8; P = C0 + D * np.linalg.norm(R - C0, axis=1)[:, None, None]
    P = P + (sd[bi[:, 0]] - R)[:, None] * .34 * (gt * (1 - t) ** .6)[None, :, None]
    side = unit(np.cross(d1 - d0, d0 + d1)); depth = rng.beta(1.3, 1.9, ns); lift = (rng.gamma(2.0, 1.9, nl))[lock]; arch = np.sin(np.pi * np.clip(t * 1.03, 0, 1)) ** .7; h = .5 + (depth[:, None] * (2.5 + 5.5 * t) + lift[:, None] * arch + .8 * noise1(t, nl, rng, 1.6, .22)[lock] * arch); h = np.maximum((h + 2.4 * (1 - gr)[:, None] * arch) * (1 - .62 * gr[:, None] * arch), .35)
    w = rng.uniform(26, 44, nl)[lock]; ph = rng.uniform(0, 6.28, nl)[lock]; own = rng.normal(0, .35, ns); am = (rng.uniform(1.2, 3.8, nl)[lock] * rng.uniform(.75, 1.25, ns))[:, None] * np.clip(t * 4, 0, 1) * (1 - .3 * t); dist = L[:, None] * t; wave = am * np.sin(dist / w[:, None] * 6.283 + (ph + own)[:, None]) + noise1(t, nl, rng, 2.6, .3)[lock] * np.clip(t * 3, 0, 1) + noise1(t, ns, rng, .8, .16) * np.clip(t * 3, 0, 1)
    P = P + side[:, None] * wave[..., None]; Q = P.copy(); d = at(Q); e = .6; g = np.stack([at(Q + np.eye(3)[k] * e) - at(Q - np.eye(3)[k] * e) for k in range(3)], -1); g = unit(g); P = P - g * (d - h)[..., None]; h2 = .5 * am * np.cos(dist / w[:, None] * 6.283 + (ph + own)[:, None]); P += g * np.maximum(h2, -h * .5)[..., None]; P[:, 0] = R - g[:, 0] * 1.0
    G_["scalp"] = P; print("scalp", P.shape, f"{time.time() - t0:.0f} s", flush=True)
    # ---- 2 the knot: thick locks wound round the pencil, over each other, ends that got away
    e1 = unit(np.cross(AX, [0, -.55, .83])); e2 = np.cross(AX, e1); nk = 17; per = int(1250 * dens); KP = 64; T = np.linspace(0, 1, KP); parts = []; cores = []
    for j in range(nk):
        big = j < 11; a0 = rng.uniform(0, 6.28); turns = rng.uniform(1.0, 1.7) * (1 if rng.random() < .78 else -1); r0 = rng.uniform(17, 25) if big else rng.uniform(22, 31); a = a0 + turns * 6.283 * T; tl = Rot(rng.normal(0, .38), rng.normal(0, .38)); sh = rng.uniform(-15, 15); rr = r0 * (1 + .13 * np.sin(2 * a + rng.uniform(0, 6)) + .07 * np.sin(3 * a + rng.uniform(0, 6))); c = np.stack([np.cos(a) * rr * 1.08, np.sin(a) * rr * .92, sh + 11 * (T - .5) * rng.choice([-1, 1]) + 3 * np.sin(a * 1.5)], 1) @ tl.T
        if not big: k = np.clip((T - .72) / .28, 0, 1)[:, None]; c = c * (1 + 1.1 * k ** 1.5) + unit(c[-1:] + rng.normal(0, 9, 3)) * 20 * k ** 2                                                                                   # its end sticks out
        C = KC + c[:, :1] * e1 + c[:, 1:2] * e2 + c[:, 2:] * AX; X = strand_tube(C, per if big else per // 2, 8.6 if big else 5.6, rng, twist=rng.uniform(.8, 1.7), curl=(1.6 if big else 2.2, 19.), thin=None if big else (.72, 1.35), flare=1.0 if big else 2.4); parts.append(X); cores.append(C)
    K_ = np.concatenate(parts); K_ = out(K_, 2.0); G_["knot"] = K_; print("knot", K_.shape, f"{time.time() - t0:.0f} s", flush=True)
    # ---- 3 curls that have come loose: nape, behind the ears, temples, crown
    cur = []; J_ = []
    def curl(root, nrm, length, m, rad, pitch, away, start=None, hang=1.0, thick=2.2, off=0.):
        NP = 120; m = int(m * 2.4); dirs = [unit(nrm * away + rng.normal(0, .12, 3) + (start if start is not None else 0))]; p = np.array(root, float); C = [p]; st = length / (NP - 1)
        for k in range(NP - 1):
            d = unit(dirs[-1] + G * .060 * hang + rng.normal(0, .024, 3)); np_ = C[-1] + d * st; sd = float(at(np_[None])[0]); lim = 1.0 + (rad + 1.5 + off) * min(1, k / 20)
            if sd < lim: e = .5; g = unit(np.array([at((np_ + np.eye(3)[i] * e)[None])[0] - at((np_ - np.eye(3)[i] * e)[None])[0] for i in range(3)])); np_ = np_ + g * (lim - sd); d = unit(np_ - C[-1])
            dirs.append(d); C.append(np_)
        X = strand_tube(np.array(C), m, thick, rng, twist=.4, curl=(rad, pitch), grow=True, coherent=.62); cur.append(X)
    spot = lambda q: int(np.argmin(np.linalg.norm(V - np.array(q), axis=1) + (~inside) * 6))
    for k in range(15): x = rng.uniform(-44, 44); i_ = spot((x, -128 + abs(x) * .25, -56 + rng.uniform(-2, 12))); curl(V[i_], N[i_], rng.uniform(48, 125), int(rng.uniform(16, 60)), rng.uniform(3.6, 7.5), rng.uniform(17, 27), .55)
    for sx in (-1, 1):
        for q, ln, m in (((62, -100, -8), 105, 46), ((60, -104, -20), 80, 30)): i_ = spot((q[0] * sx, q[1], q[2])); curl(V[i_], N[i_], ln * rng.uniform(.8, 1.15), m, rng.uniform(4.2, 7.0), rng.uniform(19, 28), .75, start=np.array([.1 * sx, .1, .1]))
        for q, ln, m, ra in (((63, -27, 29), 118, 40, 5.6), ((65, -35, 20), 96, 46, 6.6), ((66, -41, 11), 70, 26, 4.6)): i_ = spot((q[0] * sx, q[1], q[2])); curl(V[i_], N[i_], ln * rng.uniform(.92, 1.08), m, ra, rng.uniform(22, 29), .95, start=np.array([.55 * sx, -.18, .12]), thick=2.9, off=rng.uniform(3., 6.))          # before the ear: soft bundles that stand off the cheek
    for k in range(26): i_ = rng.choice(np.flatnonzero(inside & (V[:, 2] > 45) & (V[:, 1] < -45))); curl(V[i_], N[i_], rng.uniform(30, 75), int(rng.uniform(4, 14)), rng.uniform(3.5, 7.0), rng.uniform(16, 26), .9, start=unit(KB - V[i_]) * .8, hang=.7, thick=1.4)
    for k in range(16): c = cores[rng.integers(nk)]; p = c[rng.integers(10, 60)]; nr = unit(p - KC); curl(p, nr, rng.uniform(28, 70), int(rng.uniform(5, 22)), rng.uniform(3.8, 7), rng.uniform(16, 25), .9, start=rng.normal(0, .5, 3), hang=.8, thick=1.5)
    G_["curls"] = np.concatenate(cur); print("curls", G_["curls"].shape, f"{time.time() - t0:.0f} s", flush=True)
    # ---- 4 single hairs that stand off, 5 short ones at the edge
    m = int(8200 * dens); i = pick(inside, m); q = unit(N[i] * rng.uniform(.2, 1.1, m)[:, None] + unit(KB - V[i]) * rng.uniform(.3, 1.1, m)[:, None] + rng.normal(0, .3, (m, 3))); G_["stray"] = free(V[i], q, rng.gamma(2.4, 9.0, m) + 7, 26, rng, G, 2.9, out)
    m = int(1500 * dens); c = np.array([x[rng.integers(4, 60)] for x in np.array(cores)[rng.integers(0, nk, m)]]); q = unit(unit(c - KC) + rng.normal(0, .6, (m, 3))); G_["stray"] = np.concatenate([G_["stray"], free(c + q * 4, q, rng.gamma(3.0, 8.0, m) + 8, 26, rng, G, 2.6, out)])
    # wisps: a few hairs together that got away, seen against the light
    m = 105; i = pick(inside & (V[:, 2] > -10), m); q = unit(N[i] * rng.uniform(.5, 1.2, m)[:, None] + unit(KB - V[i]) * rng.uniform(.1, .9, m)[:, None] + rng.normal(0, .35, (m, 3))); c = np.array([x[rng.integers(4, 60)] for x in np.array(cores)[rng.integers(0, nk, 34)]]); q2 = unit(unit(c - KC) + rng.normal(0, .5, (34, 3))); p0 = np.concatenate([V[i], c + q2 * 4]); q = np.concatenate([q, q2]); ln = rng.gamma(4., 7., len(q)) + 12; W_ = []
    for j in range(len(q)): st_ = np.random.default_rng(1000 + j); one = free(p0[j:j + 1], q[j:j + 1], ln[j:j + 1], 30, st_, G, 3.4, out)[0]; T_ = np.linspace(0, 1, 30)[:, None]; W_.append(np.stack([one[0] + (one - one[0]) * st_.uniform(.7, 1.05) + st_.normal(0, 1, 3) * (.25 + 1.5 * T_ ** 1.3) + .35 * np.sin(T_ * st_.uniform(6, 16, 3) + st_.uniform(0, 6, 3)) * T_ for _ in range(9)]))
    G_["wisp"] = np.concatenate(W_)
    # single hairs that rise clear above the outline: the lamp shines from low in front, whatever lies flat behind the hairline is in the shadow of her own head
    A = np.concatenate([G_["scalp"][:, 6:27:3].reshape(-1, 3), G_["knot"][:, ::9].reshape(-1, 3)]); A = A[rng.choice(len(A), 60000, False)]; st_ = np.random.default_rng(77); F_ = []
    for C_, m, up in ((C0, 210, .15), (KC, 60, .3)):
        q = unit(st_.normal(0, 1, (m * 5, 3)) + [0, -.45, up * 3]); q = q[(q[:, 2] > -.25) & ~((q[:, 1] > .45) & (q[:, 2] < .75))][:m]; r = A - C_; rl = np.linalg.norm(r, axis=1); r /= rl[:, None]
        for u_ in q:
            c_ = np.flatnonzero(r @ u_ > .985)
            if not len(c_): continue
            b_ = c_[(rl[c_] * (r[c_] @ u_)).argmax()]; g_ = unit(u_ * st_.uniform(.6, 1.2) + unit(KB - A[b_]) * st_.uniform(-.1, .8) + st_.normal(0, .35, 3)); one = free((A[b_] - u_ * 2.5)[None], g_[None], np.array([st_.gamma(4., 6.) + 13]), 30, st_, G, 2.6, out, hang=.6)[0]; T_ = np.linspace(0, 1, 30)[:, None]
            for j in range(int(st_.choice([1, 1, 1, 2, 3, 5]))): F_.append(one if not j else one[0] + (one - one[0]) * st_.uniform(.7, 1.03) + st_.normal(0, 1, 3) * (.12 + 1.1 * T_ ** 1.4))
    G_["fly"] = np.stack(F_); print("fly", G_["fly"].shape, flush=True)
    edge = (hl > -8) & (hl < 11) & (np.abs(V[:, 0]) < 90) & (V[:, 2] > -80) & ~ear; m = int(5600 * dens); i = pick(edge, m); up = unit(KB - V[i]); up -= N[i] * (up * N[i]).sum(1)[:, None]; q = unit(unit(up) + N[i] * rng.uniform(.10, .5, m)[:, None] + rng.normal(0, .35, (m, 3)) - .5 * G * 0); ln = rng.gamma(2.6, 4.6, m) + 3; G_["baby"] = free(V[i], q, ln, 16, rng, G, 1.3, out)
    # ---- 6 brows and lashes
    br = []; m = 420
    for sx in (-1, 1):
        u = rng.beta(1.1, 1.25, m); x = 13 + 37 * u; z = 21.5 + 5.0 * np.sin(np.clip(u, 0, 1) * 2.4) - 5.5 * u ** 3 + rng.normal(0, 1.35, m) * (1 - .6 * u) - 2.0 * n["shut"]; p = np.stack([x * sx, np.full(m, 30.), z], 1)
        for _ in range(30): p[:, 1] -= np.clip(at(p), -3, 3) * .8
        q = np.stack([sx * (.35 + .75 * u), np.full(m, .12), .75 - 1.1 * u], 1) + rng.normal(0, .16, (m, 3)); br.append(free(p, unit(q), rng.uniform(5.5, 9.5, m), 10, rng, G, .15, out, hmin=.18, hang=0))
    G_["brows"] = np.concatenate(br); la = []; m = 110
    for sx in (-1, 1):
        u = np.linspace(-.95, .98, m) + rng.normal(0, .02, m); x = head.EX + 15.5 * u; z = -5.0 + 2.6 * u * u + 1.2 * u; p = np.stack([x * sx, np.full(m, 22.), z], 1)
        for _ in range(30): p[:, 1] -= np.clip(at(p), -2, 2) * .8
        q = np.stack([sx * .55 * u, np.full(m, .80), np.full(m, -.42)], 1) + rng.normal(0, .07, (m, 3)); L_ = free(p, unit(q), rng.uniform(6.5, 9.5, m), 10, rng, G, .05, None, hang=0); L_ += (np.linspace(0, 1, 10) ** 2)[None, :, None] * np.array([0, 0, 2.6]); la.append(L_)
    G_["lashes"] = np.concatenate(la); env.save(f"{env.CACHE}/hair_{key}.npz", **{k: head.world(v.reshape(-1, 3), J).reshape(v.shape).astype("f4") for k, v in G_.items()}, core=head.world(KC, J), pencil=np.stack([head.world(KC + AX * a, J) for a in (-78, 92)]))
    print(key, {k: v.shape[:2] for k, v in G_.items()}, f"{time.time() - t0:.0f} s", flush=True)


def Rot(a, b):
    c, s = math.cos(a), math.sin(a); A = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); c, s = math.cos(b), math.sin(b); return A @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def frames(C):
    T = unit(np.gradient(C, axis=0)); U = np.zeros_like(T); u = np.cross(T[0], [.3, .5, .8]); U[0] = u / np.linalg.norm(u)
    for i in range(1, len(T)): v = U[i - 1] - T[i] * (U[i - 1] @ T[i]); U[i] = v / np.linalg.norm(v)
    return T, U, np.cross(T, U)


def strand_tube(C, m, rad, rng, twist=1., curl=(1.5, 20.), thin=None, grow=False, coherent=.7, flare=1.0):
    """m hairs along the line C inside a lock of this half thickness: they turn round each other and carry the same curl"""
    T, U, W = frames(C); n = len(C); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; r = np.sqrt(rng.random(m)) * rad; f = rng.uniform(0, 6.283, m); a = f[:, None] + twist * 6.283 * l / 90.; R = r[:, None] * np.ones(n); R = R * (1 + .16 * noise1(np.linspace(0, 1, n), m, rng, 1, .2))
    R *= np.interp(np.linspace(0, 1, n), [0, .5, 1], [1, 1, .75])
    if thin: R *= np.interp(np.linspace(0, 1, n), [0, thin[0], 1], [1, 1, thin[1]])
    t = np.linspace(0, 1, n); ns_ = max(2, m // (26 if grow else 45)); sub = rng.integers(0, ns_, m); ps = rng.normal(0, 3.2, ns_) * (1 - coherent); g = np.interp(t, [0, .25, 1], [.10, .75, 1.2]) if grow else np.ones(n)
    wild = .24 if grow else .10; pit = curl[1] * np.clip(1 + wild * noise1(t, 1, rng, 1, .17)[0], .55, 1.6); th = np.r_[0, np.cumsum(np.diff(l) / pit[1:])] * 6.283; drift = noise1(t, ns_, rng, .55 if grow else .2, .25) * np.clip(t * 3, 0, 1)
    c = th[None] + (ps[:, None] + drift)[sub] + rng.normal(0, .26, m)[:, None] + rng.uniform(0, 6.283); q = curl[0] * g * (1 + .16 * rng.normal(0, 1, m))[:, None] * np.clip(1 + (wild * 1.1 * noise1(t, ns_, rng, 1, .2))[sub], .35, 1.8) * np.interp(t, [0, .70, 1], [1, 1, flare])
    x, y = R * np.cos(a) + q * np.cos(c), R * np.sin(a) + q * np.sin(c); fz = (.55 if grow else .35) * np.clip(t * 3, 0, 1) * rng.gamma(2, .5, m)[:, None]; w3 = min(.12, 9. / l[-1]); x, y = x + fz * noise1(t, m, rng, 1, w3), y + fz * noise1(t, m, rng, 1, w3); P = C[None] + x[..., None] * U[None] + y[..., None] * W[None]
    if grow or flare > 1: P += (C[0] - P[:, :1]) * np.exp(-t * 14)[None, :, None] * .8 if grow else 0; k = rng.uniform(.55, 1.0, m) if grow else rng.uniform(.80, 1.0, m); u = t[None] * k[:, None] * (n - 1); i = np.minimum(u.astype(int), n - 2); f_ = (u - i)[..., None]; P = np.take_along_axis(P, i[..., None].repeat(3, 2), 1) * (1 - f_) + np.take_along_axis(P, (i + 1)[..., None].repeat(3, 2), 1) * f_
    return P


def free(p, d, ln, k, rng, G, curly, out, hmin=.4, hang=1.0):
    m = len(p); t = np.linspace(0, 1, k); u = unit(np.cross(d, rng.normal(0, 1, (m, 3)))); w = np.cross(d, u); s = ln[:, None] * t; a = rng.uniform(.4, 1.0, m)[:, None] * curly * np.clip(t * 2, 0, 1); f = s / rng.uniform(13, 24, m)[:, None] * 6.283 + rng.uniform(0, 6.283, m)[:, None]; P = p[:, None] + d[:, None] * s[..., None] + u[:, None] * (a * np.cos(f))[..., None] + w[:, None] * (a * np.sin(f))[..., None] + G * (hang * .0065 * s ** 2)[..., None]; P += (p - P[:, 0])[:, None] * np.exp(-t * 8)[None, :, None]
    return out(P, hmin) if out is not None else P


if __name__ == "__main__":
    for k in sys.argv[1:] or ("up",): make(k)
