"""Grows her hair (processor): wet, pushed back in heavy strands, a few loose ones at temples and neck; brows, lashes, down. All in neutral head coordinates, then placed.
py/bin/python person/hair.py [parts]   -> person/out/hair_<part>.npz: p (all points, view space), n (points per hair), r (radius per point, cm), hd (head weight), extra offsets"""
import sys, time
import numpy as np, ictface, pose, tex
from hair_open import OPEN
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
OUT = f"{ictface.HERE}/out"
rng = np.random.default_rng(5)
V = ictface.mix(pose.ids(), {}).astype(float); T = pose.tri(0, 11144); N = pose.normals(V, T); LM = np.array(tex.LM); L = V[LM]
d = ictface.data(); S = tex.S


def scatter(tris, count, dens=None, seed=1, over=6):
    """random points on triangles, wanted density dens(point) 0..1"""
    g = np.random.default_rng(seed); a, b, c = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = g.choice(len(tris), count * over, p=ar / ar.sum()); u = g.random((len(i), 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]
    w = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); p = (V[tris[i]] * w[..., None]).sum(1); n = (N[tris[i]] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    if dens is not None:
        k = g.random(len(p)) < dens(p, n); p, n, i, w = p[k], n[k], i[k], w[k]
    return p[:count], n[:count], i[:count], w[:count]


def ears(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; w = np.interp(y, [-3, 0, 2, 4, 6, 8], [6.0, 6.9, 7.25, 7.6, 7.7, 7.6]); return ((x > w + .30) & (y > -2.6) & (y < 3.8) & (z > -2.2) & (z < 3.6)) | ((y > -2.6) & (y < 3.7) & (z > -1.7) & (z < 3.25) & (x > 4.5))


LEFT = CubicSpline([0, .8, 1.6, 2.4, 3.2, 4, 5.5, 7], [8.85, 9.0, 9.42, 9.86, 10.2, 10.4, 10.6, 10.7])            # height of the hairline on her left, from the peak in the middle outwards


def line(p):
    """how far inside the hairline (cm, about); below 0 is bare skin"""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; q = p.astype(np.float32); wob = .30 * tex.noise(q, (.55,) * 3, 2, 900) + .30 * tex.noise(q, (1.9,) * 3, 3, 903); front = 9.35 - .050 * x * x + .75 * S(-.5, 2.5, p[:, 0]) + 1.25 * np.exp(-((x - 4.1) / 1.45) ** 2) - .60 * np.exp(-((p[:, 0] - .25) / 1.25) ** 2) + .45 * tex.noise(q, (.9,) * 3, 2, 907) * (z > 5) + .85 * np.exp(-((p[:, 0] - 4.9) / 1.5) ** 2)
    side = np.interp(y, [-6, -4, -1, .2, .9, 3.6, 5, 6.5, 8, 9.5], [-3.2, -2.6, -1.9, -1.6, 4.0, 4.35, 4.8, 5.7, 7.1, 10.0]); side = side - .8 * S(2, 5, p[:, 0]) * S(3.2, 5, y)
    lw = S(.1, 1.6, p[:, 0]); front = front * (1 - lw) + lw * (LEFT(np.clip(p[:, 0], 0, 7)) + .45 * tex.noise(q, (.9,) * 3, 2, 907) * (z > 5)); side = side * (1 - lw) + lw * np.interp(y, [-6, -4, -1, .2, .9, 3.6, 5, 6.5, 7.3, 8, 8.8, 9.5, 10, 10.4, 10.8, 11.2], [-3.2, -2.6, -1.9, -1.6, 4.0, 4.2, 4.0, 4.9, 5.5, 5.95, 6.0, 6.0, 6.2, 6.9, 8.0, 9.5])   # her left: an arch over the temple instead of a flat edge
    return np.maximum(y - front, side - z) + wob


def scalp(p, n=None):
    return (line(p) > 0) & (p[:, 1] > -5.0) & ~ears(p) & ~((p[:, 1] < .9) & (p[:, 2] > -1.5))


def flow(p, n, h, steps, step, g, stiff):
    """hairs combed back over the skull that then hang. p roots, h wanted height over the skin"""
    tree = flow.tree; path = [p - n * .05, p + n * np.minimum(h, .12)[:, None]]; q = path[1].copy(); dn = pose.down(); v = n * .3 + np.array([0, .25, -1.]); v /= np.linalg.norm(v, axis=1, keepdims=True); x0 = p[:, 0].copy()
    for k in range(steps):
        dist, i = tree.query(q); m = flow.nor[i]; sd = ((q - flow.pts[i]) * m).sum(1); near = S(3.0, .4, sd)[:, None]; b = S(4.5, -4.5, q[:, 2])[:, None]; low = S(4., -1., q[:, 1])[:, None]; hang = np.clip(b * .55 + low * .6, 0, 1)
        back = np.stack([-.05 * x0 + .16 * np.sign(x0) * (np.abs(x0) > 3), np.full(len(q), .10), np.full(len(q), -1.)], 1); want = back * (1 - hang) + dn * (hang * 1.15 + .10); want = want - m * (want * m).sum(1, keepdims=True) * near; want = want / (np.linalg.norm(want, axis=1, keepdims=True) + 1e-9) + g; want = want - m * (want * m).sum(1, keepdims=True) * near; want /= np.linalg.norm(want, axis=1, keepdims=True) + 1e-9
        v = v * stiff + want * (1 - stiff); v /= np.linalg.norm(v, axis=1, keepdims=True); q = q + v * step; dist, i = tree.query(q); m = flow.nor[i]; sd = ((q - flow.pts[i]) * m).sum(1); push = np.where(sd < h, h - sd, np.where(sd < 2.2, (h - sd) * .35, 0)); q = q + m * push[:, None]; path.append(q.copy())
    return np.stack(path, 1)


# collision surface: head without ears, plus trunk
_s, _n, _i, _w = scatter(T, 60000, lambda p, n: ~ears(p), 3); flow.pts, flow.nor, flow.tree = _s, _n, cKDTree(_s)
_s, _n, _i, _w = scatter(T, 60000, None, 4); flow.full = _s, _n, cKDTree(_s)               # the same with the ears


def strands(guides, per, r_root, r_tip, thick, seed, wet=1.0, curl=.0):
    """hairs round every guide: spread at the root, drawn together by the water further out"""
    g = np.random.default_rng(seed); G, K, _ = guides.shape; t = np.linspace(0, 1, K); tan = np.gradient(guides, axis=1); tan /= np.linalg.norm(tan, axis=2, keepdims=True) + 1e-9; ref = np.array([.31, .52, .79]); a = np.cross(tan, ref); a /= np.linalg.norm(a, axis=2, keepdims=True) + 1e-9; b = np.cross(tan, a); H = []
    for k in range(per):
        an, ra = g.random((G, 1)) * 6.283, g.random((G, 1)); w = r_root * (1 - t) ** 1.6 + r_tip * (.35 + .65 * np.abs(np.sin(t * 9 + g.random((G, 1)) * 6))); tw = an + t * g.normal(size=(G, 1)) * 2.0; off = (a * np.cos(tw)[..., None] + b * np.sin(tw)[..., None]) * (ra * w)[..., None]
        wild = g.normal(size=(G, 1, 3)) * curl * (t ** 2)[None, :, None]; H.append(guides + off + wild)
    return np.stack(H, 1).reshape(-1, K, 3)


_r, _o = ictface.mix(pose.ids(), pose.REST).astype(float), ictface.mix(pose.ids(), OPEN).astype(float); MO = (_r - V)[:11248]; DO = (pose.place(_o) - pose.place(_r))[:11248]; SK = cKDTree(V[:9409])


def save(name, P, thick, taper=.55, extra=None, morph=True):
    """P (hairs, points, 3) neutral coordinates"""
    H, K, _ = P.shape
    if morph:                                                  # rooted in the skin of the resting face, not of the neutral one
        w, i = SK.query(P[:, 0], k=4); w = 1 / (w + .02); w /= w.sum(1, keepdims=True); P = P + (MO[i] * w[..., None]).sum(1)[:, None]; extra = dict(extra or {}); extra.setdefault("d_open", np.repeat((DO[i] * w[..., None]).sum(1), K, 0).astype(np.float32))
    q = P.reshape(-1, 3); hd = pose.weight(q); t = np.tile(np.linspace(0, 1, K), H); r = np.repeat(np.broadcast_to(np.asarray(thick), H), K) * (1 - taper * t ** 2); out = dict(p=pose.place(q).astype(np.float32), n=np.full(H, K, np.int32), r=r.astype(np.float32), hd=hd.astype(np.float32), rnd=np.repeat(np.random.default_rng(9).random(H), K).astype(np.float32), **(extra or {})); np.savez(f"{OUT}/hair_{name}.npz", **out); print(name, H, "hairs", len(q), "points", flush=True)


def front(p):
    """hair in front of the ear gets thin downwards"""
    return np.where((p[:, 2] > 1.5) & (p[:, 1] < 7), S(.2, 5.6, p[:, 1]), 1)


def head():
    g = np.random.default_rng(17); den = lambda p, n: S(-.2, 2.5 + 1.2 * S(1.5, 4.5, p[:, 0]), line(p)) ** (1.25 + .5 * S(1.5, 4.5, p[:, 0])) * scalp(p) * front(p); p, n, _, _ = scatter(T, 2300, den, 11, 12); m = len(p); big = scatter(T, 190, scalp, 12)[0]; bi = cKDTree(big).query(p)[1]; near = big[bi]; c = p[:, None] - near[:, None]
    hb = np.random.default_rng(18).random(len(big)) ** 1.4; h = (.07 + .55 * hb[bi] + .22 * g.random(m) + .28 * np.exp(-(np.linalg.norm(p - near, axis=1) / .55) ** 2) + .25 * S(5, 10, p[:, 1]) * S(7, 1, p[:, 2])) * (.22 + .78 * S(.2, 3.0, line(p))); h = h + (g.random(m) < .025) * g.uniform(.12, .35, m) * S(2, 5, line(p))
    jit = tex.noise(near.astype(np.float32) * 3.7, (1.,) * 3, 1, 14)[:, None] * np.array([[.24, .10, 0]]) + g.normal(size=(m, 3)) * .06; P = flow(p, n, h, 27, 1.0, jit, .55); ear = (np.abs(p[:, 0]) > 5.8) & (p[:, 1] < 6.8) & (p[:, 2] < 5.2)
    a = flow.pts, flow.nor, flow.tree; flow.pts, flow.nor, flow.tree = flow.full; P[ear] = flow(p[ear], n[ear], h[ear] * .6, 27, 1.0, jit[ear] + np.array([0, -.42, 0]) + np.array([0, -.9, 0]) * (S(6.4, 4.4, p[ear, 1]) * S(2.2, 3.4, p[ear, 2]))[:, None], .5); flow.pts, flow.nor, flow.tree = a                      # over the upper rim of the ear and down behind it
    off = (np.where(P[..., 1] > -2., flow.full[2].query(P.reshape(-1, 3))[0].reshape(m, -1), 0) > 1.7).any(1); good = np.flatnonzero(~off); nb = good[cKDTree(p[good]).query(p[off])[1]]; P[off] = P[nb] + (p[off] - p[nb])[:, None]; print("guides that lost the skull", off.sum())      # they take the way of their neighbour
    tn = np.gradient(P, axis=1); tn /= np.linalg.norm(tn, axis=2, keepdims=True) + 1e-9; t = np.linspace(0, 1, P.shape[1])[None, :, None]; side = c - tn * (c * tn).sum(2, keepdims=True); P = P - side * .74 * S(.03, .42, t)                                             # wet hair gathers in flat clumps, the scalp shows between them
    K = 25; L_ = .70 + .30 * g.random(m); wide = (np.abs(P[..., 0]) > 8.9) | (P[..., 1] < -8.0); wide[:, :9] = False; stop = np.where(wide.any(1), wide.argmax(1), P.shape[1] - 1) / (P.shape[1] - 1); L_ = np.minimum(L_, np.maximum(stop, .3))
    hp, hn, _, _ = scatter(T, 46000, den, 16, 12); M = len(hp); d, i = cKDTree(p).query(hp, k=5); i = i[np.arange(M), np.argmin(d / np.exp(.45 * g.normal(size=m))[i], 1)]                                                                # every hair joins a wet strand; some strands win many hairs
    s = np.linspace(0, 1, K) ** 1.25; ln = L_[i] * g.uniform(.80, 1.0, M) * np.where(g.random(M) < .06, g.uniform(.15, .7, M), 1); own = hp - p[i]; ln = ln * np.clip(.10 + .95 * S(-.1, 1.6, line(hp) + .7 * g.random(M) - .2), 0, 1)
    u = s[None] * ln[:, None] * (P.shape[1] - 1); a = np.minimum(u.astype(int), P.shape[1] - 2); f = (u - a)[..., None]; Q = P[i[:, None], a] * (1 - f) + P[i[:, None], a + 1] * f
    cm = u[..., None]; tan = np.gradient(Q, axis=1); tan /= np.linalg.norm(tan, axis=2, keepdims=True) + 1e-9; e1 = np.cross(tan, np.array([.31, .52, .79])); e1 /= np.linalg.norm(e1, axis=2, keepdims=True) + 1e-9; e2 = np.cross(tan, e1); an = g.random((M, 1)) * 6.283 + cm[..., 0] * g.normal(size=(M, 1)) * .16; ra = np.sqrt(g.random((M, 1))) * (.040 + .05 * g.random(m)[i, None]) * (1 + .5 * np.sin(cm[..., 0] * .6 + g.random((m, 1))[i] * 6))
    keep = 1 - S(.2, 4.5, cm); Q = Q + own[:, None] * (.06 + .94 * keep) + (e1 * np.cos(an)[..., None] + e2 * np.sin(an)[..., None]) * ra[..., None] * (1 - keep); Q[:, 0] = hp - hn * .04; fr = g.random((M, 1, 3)) * 6.28; Q = Q + .020 * np.sin(cm * np.array([[[1.9, 2.3, 1.6]]]) + fr) * S(0, 2., cm); save("head", Q, g.uniform(.0036, .0052, M), .45)
    # the soft edge: short fine hairs, thinner and shorter towards the skin
    edge = lambda p, n: (np.exp(-((line(p) - .15) / .70) ** 2) + .22 * np.exp(-((line(p) + .75) / .55) ** 2)) * (p[:, 1] > .8) * ~ears(p) * (p[:, 2] > -1) * np.maximum(front(p), .25); p, n, _, _ = scatter(T, 6200, edge, 21, 90); inn = S(-.9, .9, line(p)); m = len(p); jig = g.normal(size=(m, 3)) * .26 + np.stack([tex.noise(p.astype(np.float32), (.8,) * 3, 2, q) for q in (22, 23, 24)], 1) * .48; low = (S(7.0, 5.0, p[:, 1]) * S(1.2, 2.4, p[:, 2]))[:, None]; jig = jig * (1 - .6 * low) + np.array([0, -2.6, .35]) * low      # in front of the ear they lie down
    q = flow(p, n, np.full(m, .05), 7, 1., jig, .45); q = q[:, :8]; ln = (g.uniform(.05, .30, m) + 1.0 * inn * g.random(m) + (g.random(m) < .10) * g.uniform(.1, .6, m))[:, None, None]; t = np.linspace(0, 1, 8); qq = np.empty_like(q)
    for k, v in enumerate(t):
        u = v * np.minimum(ln[:, 0, 0], .99) * 6.99; a = np.minimum(u.astype(int), 6); f = (u - a)[:, None]; qq[:, k] = q[np.arange(m), a] * (1 - f) + q[np.arange(m), a + 1] * f
    save("line", qq, .0010 + .0020 * inn * g.uniform(.6, 1.1, m), .8)


def side():
    """fine hairs in front of the ear that thin out downwards to nothing"""
    g = np.random.default_rng(81); den = lambda p, n: (np.abs(p[:, 0]) > 5.6) * S(2.9, 3.5, p[:, 2]) * S(5.3, 4.1, p[:, 2] - .16 * (p[:, 1] - 2)) * S(-.2, 4.6, p[:, 1]) ** 1.4 * (p[:, 1] < 6.4)
    p, n, _, _ = scatter(T, 1500, den, 82, 500); m = len(p); k = S(0, 5, p[:, 1]); v = np.stack([np.zeros(m), -1.0 + .0 * k, -.22 - .12 * k], 1) + g.normal(size=(m, 3)) * .09 + .16 * np.stack([tex.noise(p.astype(np.float32), (1.1,) * 3, 2, q) for q in (83, 84, 85)], 1); v -= n * (v * n).sum(1, keepdims=True); v /= np.linalg.norm(v, axis=1, keepdims=True)
    ln = (.25 + 1.5 * k * g.uniform(.4, 1, m))[:, None, None]; t = np.linspace(0, 1, 8)[None, :, None]; Q = p[:, None] + v[:, None] * ln * t; tree = flow.full[2]; q = Q.reshape(-1, 3); i = tree.query(q)[1]; nr = flow.full[1][i]; sd = ((q - flow.full[0][i]) * nr).sum(1); lift = (.008 + .018 * np.tile(np.linspace(0, 1, 8), m)) * np.repeat(g.uniform(.4, 1.6, m), 8)
    q = q + nr * (lift - sd)[:, None]; Q = q.reshape(m, 8, 3); Q[:, 0] = p - n * .01; save("side", Q, (.0010 + .0016 * k) * g.uniform(.8, 1.2, m), .8)


def tails():
    """short wet ends that hang behind the ears down to the collar"""
    H, R = [], []; g = np.random.default_rng(91); dn = pose.down(); from scipy.ndimage import gaussian_filter1d as gf
    for s, cnt in ((-1, 15), (1, 8)):
        for j in range(cnt):
            q0 = np.array([s * g.uniform(5.0, 6.4), g.uniform(-1.8, 2.2), g.uniform(-4.6, -2.0)]); i = flow.tree.query(q0)[1]; q, n0 = flow.pts[i].copy(), flow.nor[i]; ln = g.uniform(5., 9.5); v = n0 * .7 + dn * .7; ph = g.random(6) * 6.28; pts = [q - n0 * .1, q]; st = ln / 40
            for k in range(40):
                c = k * st; w = dn + n0 * .30 * np.exp(-c / 2.5) + np.array([.16 * np.sin(c * .7 + ph[0]) + .07 * np.sin(c * 2.1 + ph[1]), 0, .14 * np.sin(c * .8 + ph[2]) + .07 * np.sin(c * 1.9 + ph[3])]); v = v * .82 + .18 * w / np.linalg.norm(w); v /= np.linalg.norm(v); q = q + v * st; i = flow.tree.query(q)[1]; m = flow.nor[i]; sd = (q - flow.pts[i]) @ m
                if -3 < sd < .16: q = q + m * (.16 - sd)
                pts.append(q.copy())
            pts = gf(np.array(pts), 1.2, axis=0, mode="nearest"); tn = np.gradient(pts, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); a = np.cross(tn, n0); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(tn, a); t = np.linspace(0, 1, len(pts)); wd = g.uniform(.16, .34)
            for k in range(int(260 * wd)):
                an, ra = g.random() * 6.28, np.sqrt(g.random()); r = ra * wd * ((1 - t) ** .8 * (.75 + .25 * np.sin(t * 7 + ph[4])) + .035); o = a * (np.cos(an + t * .8) * r)[:, None] + b * (np.sin(an + t * .8) * r * .5)[:, None]; e = g.uniform(.72, 1.0); x = pts + o; u = np.linspace(0, 1, 26) * e * (len(pts) - 1); i0 = np.minimum(u.astype(int), len(pts) - 2); f = (u - i0)[:, None]; H.append(x[i0] * (1 - f) + x[i0 + 1] * f); R.append(g.uniform(.0034, .0050))
    for j in range(20):                                        # wet hair over the upper edge of the right ear
        q0 = np.array([-g.uniform(6.9, 7.6), g.uniform(3.4, 5.4), g.uniform(.6, 3.9)]); tr = flow.full[2]; i = tr.query(q0)[1]; q = flow.full[0][i].copy(); n0 = flow.full[1][i]; ln = g.uniform(4.0, 7.0); st = ln / 40; v = np.array([-.15, -.25, -.9]); pts = [q - n0 * .05]; ph = g.random(4) * 6.28
        for k in range(41):
            c = k * st; w = dn * S(.3, 2.4, c) * .9 + np.array([0, -.20, -.85]) * (1 - .65 * S(1.0, 3.5, c)) + .10 * np.array([np.sin(c * 1.3 + ph[0]), 0, np.sin(c * 1.7 + ph[1])]); v = v * .7 + .3 * w / np.linalg.norm(w); v /= np.linalg.norm(v); q = q + v * st; i = tr.query(q, k=4)[1]; m = flow.full[1][i].mean(0); m /= np.linalg.norm(m); sd = ((q - flow.full[0][i]) @ m).mean(); q = q + m * max(.05 - sd, 0) + m * min(.05 - sd, 0) * .25; pts.append(q.copy())
        if np.abs(np.array(pts)[:, 0]).max() > 9.3: continue                                    # lost its hold on the ear
        pts = gf(np.array(pts), 1.5, axis=0, mode="nearest"); tn = np.gradient(pts, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); a = np.cross(tn, n0); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(tn, a); t = np.linspace(0, 1, len(pts)); wd = g.uniform(.10, .22)
        for k in range(int(240 * wd)):
            an, ra = g.random() * 6.28, np.sqrt(g.random()); r = ra * wd * ((1 - t) ** .7 + .06); o = a * (np.cos(an) * r)[:, None] + b * (np.sin(an) * r * .25)[:, None]; e = g.uniform(.6, 1.0); x = pts + o; u = np.linspace(0, 1, 26) * e * (len(pts) - 1); i0 = np.minimum(u.astype(int), len(pts) - 2); f = (u - i0)[:, None]; H.append(x[i0] * (1 - f) + x[i0 + 1] * f); R.append(g.uniform(.0032, .0046))
    save("tails", np.array(H), np.array(R), .55)


def at2900(px):
    """points on her skin (neutral coordinates) under these pixels of film frame 2900 at 2560x1440"""
    sys.path.append(f"{ictface.HERE}/../src"); import zoom
    from scipy.spatial.transform import Rotation as Ro
    v = zoom.view(2900 / 60, .01); k = v["lens"] / 36 * 2560; D = v["distance"]; q = pose.place(_o); c = pose.pivot(); q = (q - c) @ Ro.from_euler("xyz", (-4.5, -7.5, 1.2), degrees=True).as_matrix().T + c; s = k / (D - q[:, 2]); P = np.stack([1280 + q[:, 0] * s, 720 - q[:, 1] * s, q[:, 2]], 1); out = []
    for x in px: i, w = pose.hit(P, T, np.array(x, float)); out.append(w @ V[T[i]])
    return np.array(out)


def strand():
    """a few single hairs that stick together on the wet skin of the temple, bend slowly and part again near the tip. One ends at the cheekbone, one at the jaw"""
    from scipy.ndimage import gaussian_filter1d as gf
    H, R = [], []; dn = pose.down()
    for j, (a0, ln, wd, cnt, wave, amp, lean, fwd) in enumerate((((-6.60, 6.7, 4.9), 10.2, .055, 13, 4.6, 1.05, .16, -.5), ((-6.75, 5.4, 4.7), 6.0, .036, 7, 3.4, .85, .34, -.5), ([(1416, 392), (1430, 415), (1444, 446), (1452, 482), (1455, 520), (1461, 558), (1466, 596), (1464, 634), (1457, 668), (1453, 700)], 0, .080, 20, 0, 0, 0, 0), ([(1378, 398), (1396, 420), (1414, 446), (1425, 474), (1430, 500), (1436, 524)], 0, .045, 11, 0, 0, 0, 0))):
        g = np.random.default_rng(700 + j); drawn = len(a0) > 3; ph = g.random(4) * 6.28
        if drawn:
            from scipy.interpolate import CubicSpline
            w = at2900(a0); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]; pts = CubicSpline(t, w)(np.linspace(0, t[-1], 81)); i = flow.tree.query(pts, k=8)[1]; m = gf(flow.nor[i].mean(1), 3., axis=0, mode="nearest"); m /= np.linalg.norm(m, axis=1, keepdims=True); pts = pts + m * (.014 + (.05 * np.exp(-((np.linspace(0, 1, 81) - .50) / .16) ** 2) if j == 2 else 0) - ((pts[:, None] - flow.pts[i]) * m[:, None]).sum(2).mean(1))[:, None]; pts[0] -= m[0] * .05; print("strand", j, "cm", round(t[-1], 1)); a0 = pts[0]
        q = V[:9409][np.argmin(((V[:9409] - a0) ** 2).sum(1))].copy(); m = flow.nor[flow.tree.query(q)[1]]; pts = list(pts) if drawn else [q - m * .03]; st = ln / 80; v = np.array([0, .1, fwd])
        for k in range(0 if drawn else 80):
            c = k * st; w = dn + np.array([lean + amp * np.sin(c * 6.28 / wave + (.4, 2.6, 2.4, .3)[j]) + .16 * np.sin(c * 6.28 / 1.9 + ph[1]), 0, fwd * np.exp(-c / .8)]); i = flow.tree.query(q, k=8)[1]; m = flow.nor[i].mean(0); m /= np.linalg.norm(m); w = w - m * (w @ m); v = v * .72 + .28 * w / np.linalg.norm(w); v /= np.linalg.norm(v); q = q + v * st; q = q + m * (.012 - ((q - flow.pts[i]) @ m).mean()); pts.append(q.copy())
        pts = gf(np.array(pts), 2., axis=0, mode="nearest"); nr_ = gf(flow.nor[flow.tree.query(pts)[1]], 3., axis=0, mode="nearest"); tn = np.gradient(pts, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); a = np.cross(nr_, tn); t = np.linspace(0, 1, len(pts))
        for k in range(cnt):
            c0 = g.normal() * .6; apart = g.normal() * .10 * S(.62 + .2 * g.random(), 1.05, t) + (g.normal() * .07 * np.sin(np.pi * np.clip((t - .15 - .4 * g.random()) / .35, 0, 1)) if g.random() < .35 else 0); o = a * (c0 * wd * ((1 - t) ** .7 * (1 + .3 * np.sin(t * 8 + ph[2])) + .10) + apart)[:, None] + nr_ * (g.uniform(0, .010) * (1 - .6 * t))[:, None]
            e = 1. if k < 2 else g.uniform(.45, .97); x = pts + o; u = np.linspace(0, 1, 34) * e * (len(pts) - 1); i0 = np.minimum(u.astype(int), len(pts) - 2); f = (u - i0)[:, None]; H.append(x[i0] * (1 - f) + x[i0 + 1] * f); R.append(g.uniform(.0026, .0038))
    save("strand", np.array(H), np.array(R), .62)


def loose():
    """a few single wet strands that got away and stick to the skin"""
    roots = [((-6.7, 5.4, 4.7), (.10, -.8, .20), 11.5, 13), ((-6.0, 6.7, 6.2), (-.10, -.75, .05), 7.5, 7), ((-6.9, 3.6, 3.7), (.0, -.9, .05), 12, 9), ((6.2, 6.3, 5.8), (.1, -.7, .10), 9, 8)]; H = []; R = []; dn = pose.down()
    for k, (a, dr, ln, cnt) in enumerate(roots):
        q = V[:9409][np.argmin(((V[:9409] - a) ** 2).sum(1))].copy(); pts = [q]; v = np.array(dr, float); g = np.random.default_rng(130 + k); ph = g.random(6) * 6
        for s in range(44):
            m = flow.nor[flow.tree.query(q)[1]]; c = s / 44 * ln; w = dn * .95 + np.array(dr) * .45 * np.exp(-c / 2) + np.array([1, 0, .3]) * (.30 * np.sin(c * .8 + ph[0]) + .22 * np.sin(c * 1.9 + ph[1]) + .10 * np.sin(c * 4.3 + ph[2])); w = w - m * (w @ m); v = v * .55 + .45 * w / np.linalg.norm(w); v /= np.linalg.norm(v); q = q + v * ln / 44; i = flow.tree.query(q, k=6)[1]; m = flow.nor[i].mean(0); m /= np.linalg.norm(m); sd = ((q - flow.pts[i]) @ m).mean(); q = q + m * (.010 - sd); pts.append(q.copy())
        pts = np.array(pts)
        from scipy.ndimage import gaussian_filter1d as gf
        pts = gf(pts, 1.2, axis=0, mode="nearest"); nr = flow.nor[flow.tree.query(pts)[1]]; tn = np.gradient(pts, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); sd = np.cross(nr, tn); t = np.linspace(0, 1, 45)
        for j in range(cnt):
            o = g.normal() * (.10 * (1 - t) ** 2 + .006 + .035 * np.sin(np.pi * np.clip((t - .25 - .4 * g.random()) / .35, 0, 1)) * (g.random() < .5)); end = g.uniform(.6, 1.0); x = pts + sd * o[:, None] + nr * (.004 + .006 * g.random()); u = t * end * 44; a = np.minimum(u.astype(int), 43); f = (u - a)[:, None]; H.append(x[a] * (1 - f) + x[a + 1] * f); R.append(g.uniform(.0042, .0056))
    save("loose", np.array(H), np.array(R), .5); g = np.random.default_rng(42)
    p, n, _, _ = scatter(T, 420, lambda a, b: scalp(a) & (a[:, 1] > 1) & (line(a) > 2.0), 41, 20); q = flow(p, n, .20 + .30 * g.random(len(p)) ** 2, 8, .7, g.normal(size=(len(p), 3)) * .16, .5); save("fly", q, g.uniform(.0024, .0036, len(p)), .7)


def brows():
    P = []; g = np.random.default_rng(51); R = []
    for s in (0, 1):
        q = tex.outline(L[17:22] if s == 0 else L[26:21:-1], False, 200)                                                     # from the outer end inward
        for k in range(590):                                                                # 380 read as a drawn line from afar
            u = g.beta(1.35, 1.50); a = q[int(u * 199)]; wide = np.interp(u, [0, .35, .8, 1], [.07, .20, .34, .30]); o = np.clip(g.normal(), -1.6, 1.6) * wide * .72; r = np.array([a[0], a[1] + o - .06, 0]); i, w = pose.hit(V, T, r[:2]); b = w @ V[T[i]]; m = w @ N[T[i]]
            tn = q[max(int(u * 199) - 6, 0)] - q[min(int(u * 199) + 6, 199)]; tn /= np.linalg.norm(tn); up = np.array([0, 1., 0]); lift = np.interp(u, [0, .5, .85, 1], [-.10, .15, .75, 1.5]) - o * .9; dr = tn + up * (lift + g.normal() * .26) ; dr -= m * (dr @ m); dr /= np.linalg.norm(dr); dr = dr + m * g.uniform(.10, .30); ln = np.interp(u, [0, .5, 1], [.45, .80, .62]) * g.uniform(.45, 1.15); c = tn * .10 + m * .02; t = np.linspace(0, 1, 7)[:, None]
            P.append(b - m * .008 + dr * ln * t + c * ln * t * t); R.append(g.uniform(.0022, .0040) * np.interp(u, [.78, 1], [1, .72]))
    save("brows", np.array(P), np.array(R), .8)


def lashes():
    """rooted in the edge of the lids; the same hairs for lowered and for lifted lids"""
    g = np.random.default_rng(61); F = ictface.faces(0, 9230); import collections; e = collections.Counter((min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])); edge = [k for k, c in e.items() if c == 1]; two = {}; adj = collections.defaultdict(set); [(adj[a].add(b), adj[b].add(a)) for f in F for a, b in zip(f, f[1:] + f[:1])]; allb = {i for k in edge for i in k}; vr = ictface.mix(pose.ids(), pose.REST).astype(float)

    def rim(ch, steps):
        """walks from the hidden border of the mesh to the visible edge of the lid; always the same points of the mesh"""
        out = []
        for a in ch:
            seen = set(allb); q = a
            for _ in range(steps):
                n = [x for x in adj[q] if x not in seen]
                if not n: break
                seen |= set(adj[q]); q = min(n, key=lambda x: abs(vr[x, 0] - vr[a, 0]))
            if not out or np.linalg.norm(vr[q] - vr[out[-1]]) > .03: out.append(q)
        return out
    for name, ex in (("rest", pose.REST), ("open", OPEN)):
        v = ictface.mix(pose.ids(), ex).astype(float); P, R = [], []; g = np.random.default_rng(61)
        for s in (-1, 1):
            cen = np.array([2.90 * s, 3.43, 7.97]); ids = np.array(sorted({i for k in edge for i in k if abs(V[i, 0] - 2.9 * s) < 1.4 and abs(V[i, 1] - 3.2) < 1.2 and V[i, 2] > 8})); inn, outr = ids[np.argmin(V[ids, 0] * s)], ids[np.argmax(V[ids, 0] * s)]; nb = {i: [] for i in ids}
            for a, b in edge:
                if a in nb and b in nb:
                    nb[a].append(b); nb[b].append(a)
            for first in (0, 1):
                ch = [inn, nb[inn][first]]
                while ch[-1] != outr and len(ch) < 60:
                    n = [q for q in nb[ch[-1]] if q != ch[-2]]; ch.append(n[0])
                up = V[ch][:, 1].mean() > (V[inn, 1] + V[outr, 1]) / 2; c = rim(ch, 4 if up else 3); q = tex.outline(np.vstack([v[c[:1]], (v[c[:-2]] + 2 * v[c[1:-1]] + v[c[2:]]) / 4, v[c[-1:]]]), False, 200); cnt = 112 if up else 62; clump = np.sort(g.random(24 if up else 17)) * .9 + .07
                for k in range(cnt):
                    u = .08 + .90 * (k + g.random()) / cnt; m = clump[np.argmin(np.abs(clump - u))]; um = u + (m - u) * .82; a, b = q[int(u * 199)], q[int(min(um, .99) * 199)]; rad = b - cen; rad /= np.linalg.norm(rad); fan = np.array([(um - .42) * 1.15 * s, 0, 0]); jt = g.normal(size=3) * .05; ln = (np.interp(u, [0, .14, .3, .75, 1], [.22, .42, .80, .98, .75]) if up else np.interp(u, [0, .5, 1], [.22, .42, .40])) * g.uniform(.78, 1.12) * ((1.18 if name == 'rest' else .84) if up else 1)
                    side = (np.array([0, -.62, .50]) if name == 'rest' else np.array([0, -.16, .60])) if up else np.array([0, -.75, .15]); dr = rad * .85 + side + fan + jt; dr /= np.linalg.norm(dr); cu = np.array([0, (.30 if name == 'rest' else .26) if up else -.05, .04]); t = np.linspace(0, 1, 9)[:, None]; root = a + rad * .004; tip = b + rad * .004; P.append(root + (tip - root) * tex.S(0, .7, t) + dr * ln * t + cu * ln * t * t); R.append(g.uniform(.0042, .0058) if up else g.uniform(.0022, .0032))
        two[name] = np.array(P)
    a, b = pose.place(two["rest"].reshape(-1, 3)), pose.place(two["open"].reshape(-1, 3)); save("lashes", two["rest"], np.array(R), .62, dict(d_open=(b - a).astype(np.float32)), False)




def down():
    """fine pale hair on cheeks, jaw, lip, forehead edge"""
    dens = lambda p, n: np.clip(.25 + .75 * S(3.0, 6.5, np.abs(p[:, 0])) + .5 * S(-3, -6, p[:, 1]), 0, 1) * (p[:, 2] > 1.5) * (p[:, 1] > -10) * ~scalp(p) * (np.abs(tex.signed(tex.outline(L[48:60], True), p)) > .12) * ~((p[:, 1] > 2.2) & (np.abs(p[:, 0]) < 4.6) & (p[:, 1] < 5) & (np.abs(p[:, 0]) > 1.2))
    p, n, _, _ = scatter(T, 30000, dens, 71); g = np.random.default_rng(72); m = len(p); out = np.stack([np.sign(p[:, 0]) * .8, np.full(m, -.75), np.full(m, -.35)], 1) + g.normal(size=(m, 3)) * .28 + .5 * np.stack([tex.noise(p.astype(np.float32), (.7,) * 3, 2, s) for s in (73, 74, 75)], 1); out -= n * (out * n).sum(1, keepdims=True); out /= np.linalg.norm(out, axis=1, keepdims=True); d_ = out + n * g.uniform(.25, .8, (m, 1)); d_ /= np.linalg.norm(d_, axis=1, keepdims=True); ln = g.uniform(.07, .26, (m, 1, 1)) * (1 + .5 * S(5, 7, np.abs(p[:, 0]))[:, None, None]); t = np.linspace(0, 1, 5)[None, :, None]
    save("down", p[:, None] - n[:, None] * .008 + d_[:, None] * ln * t - n[:, None] * ln * .30 * t * t, g.uniform(.0006, .0010, m), .8)


if __name__ == "__main__":
    for n in sys.argv[1:] or ("head", "side", "tails", "strand", "loose", "brows", "lashes", "down"):
        t = time.time(); globals()[n](); print(n, f"{time.time() - t:.1f} s", flush=True)
