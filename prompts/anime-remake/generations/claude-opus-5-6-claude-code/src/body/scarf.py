"""the crimson scarf: two real turns round the neck and two long ends"""
from kit import *
NK = 12          # bones per end
ENDS = [  # way out: from under the wrap, over the collar at the back left; then length, width, drift
    dict(up=[(.030, .030, 1.500), (.052, .066, 1.545), (.074, .108, 1.562), (.092, .142, 1.540), (.104, .162, 1.490)], L=1.50, w=.22, d=(.24, .50)),
    dict(up=[(.050, .012, 1.500), (.080, .040, 1.540), (.112, .070, 1.556), (.138, .096, 1.530), (.152, .112, 1.480)], L=1.20, w=.21, d=(.46, .36))]
LEAD = 10          # rows of points of the fixed way out
def end_line(e, n):
    """rest line of the free part: falls from the collar, then trails away behind him"""
    t = np.linspace(0, 1, n); P = [A(*e['up'][-1])]; dx, dy = e['d']; s = e['L'] / (n - 1)
    for q in t[:-1]: d = unit(A(dx * (.3 + q), dy * (.45 + .9 * q), -1.0 * (1 - .15 * q))); P.append(P[-1] + d * s)
    P = np.array(P); P[:, 2] = np.maximum(P[:, 2], .02); return P
def bones():
    out = []
    for i, e in enumerate(ENDS):
        P = end_line(e, NK + 1)
        for k in range(NK): out.append(('dyn_scarf_%02d_%d' % (i, k), P[k], P[k + 1], 'dyn_scarf_%02d_%d' % (i, k - 1) if k else 'spine_03'))
    return out
def wraps(b):
    """two turns as one long cloth, folded lengthwise, crossing in front"""
    n = 220; q = np.linspace(0, 1, n); th = np.pi * .30 + q * 2 * np.pi * 2.08; lap = q * 2.08
    fr = -np.sin(th); sd = np.cos(th)                   # fr 1 in front (-Y)
    low = 1 - sm(lap, .75, 1.35)                        # first turn lies low and wide, second high and tighter
    rx = .086 + .016 * low; ry = .082 + .018 * low; cy = -.024
    z = 1.488 - .032 * low + .026 * (1 - low) - fr * (.022 + .022 * low) + .010 * np.sin(th * 1 + .8) + .006 * np.sin(3 * th)
    P = np.stack([rx * np.cos(th), cy + ry * np.sin(th) - .016 * np.clip(fr, 0, 1), z], 1)
    # start and end dive under the cloth at the back left
    e = sm(q, .0, .06) * sm(1 - q, 0, .06); P += (A(0, cy, 0) - P) * np.array([1, 1, 0]) * (.22 * (1 - e))[:, None]
    up = np.stack([.35 * np.cos(th), .35 * np.sin(th), np.ones(n)], 1); m_ = 40; a = np.arange(m_) * 2 * np.pi / m_; T, X, Y = frames(P, up); Q = []
    for i in range(n):
        hh = (.043 + .010 * low[i]) * (1 + .10 * math.sin(3.1 * th[i])) * (.55 + .45 * e[i]); tt = .024 + .005 * math.sin(2.3 * th[i] + 1)
        co, si = np.cos(a), np.sin(a); r = 1 / (np.abs(co) ** 2.5 + np.abs(si) ** 2.5) ** (1 / 2.5)
        # long folds: ridges running with the cloth, drifting and splitting
        f = 0
        for (c0, c1, w, h) in ((.75, .9, .26, .0095), (1.55, -.8, .30, .0110), (2.25, .7, .24, .0085), (.15, -.5, .22, .007), (2.9, .5, .2, .006)):
            cc = c0 + .42 * c1 * math.sin(th[i] * .95 + c0 * 4); f = f + h * (np.exp(-((a - cc) / w) ** 2) - .55 * np.exp(-((a - cc - w * 1.35) / (w * .55)) ** 2)) * (.55 + .45 * math.sin(th[i] * 1.7 + c0 * 7))
        rr = 1 + 0 * f; sg = -1 if (Y[i] @ (P[i] - A(0, cy, P[i][2]))) < 0 else 1
        Q.append(P[i] + np.outer(co * r * hh, X[i]) + np.outer(si * r * tt * sg, Y[i]) + (np.outer(co * r, X[i]) + np.outer(si * r * sg, Y[i])) * (f * sm(si, -.3, .3))[:, None])
    m = grid(np.array(Q), False, True); m.F += [tuple(range(m_)), tuple(range((n - 1) * m_, n * m_))[::-1]]; m.C += [0, 0]; m = orient(m); m.set('lw', 1.)
    w = b.sample(m.V); W = np.zeros_like(w); s = sm(m.V[:, 2], 1.40, 1.50); W[:, BI['spine_03']] = 1 - .85 * s; W[:, BI['neck_01']] = .85 * s; W = W * .65 + w * .35 * (wsum_(w, 'spine_03', 'neck_01', 'clavicle_l', 'clavicle_r'))[:, None]; m.W = (W / W.sum(1, keepdims=True)).astype(np.float32); return m
def wsum_(w, *n): return sum(w[:, BI[x]] for x in n)
NW = 25
def ends(nw=NW, per=5):
    ms = []
    for i, e in enumerate(ENDS):
        n = NK * per + 1; P = end_line(e, n); up = resamp(catmull(np.array(e['up']), 8), LEAD + 1)[:-1]; P = np.concatenate([up, P]); t = np.concatenate([np.zeros(LEAD), np.linspace(0, 1, n)]); T, X, Y = frames(P, A(1, -.75, 0)); s = np.linspace(-1, 1, nw); G = []; n += LEAD
        for _ in range(24): X[1:-1] = unit(X[1:-1] * .5 + (X[:-2] + X[2:]) * .25)
        Y = unit(np.cross(T, X))
        for k in range(n):
            g = sm(t[k], 0, .30); w = e['w'] / 2 * (.36 + .64 * g); x = s * w; ph = i * 1.7
            q = t[k]; x = x + .010 * g * np.sin(q * 9 + ph) * (1 - s ** 2)
            # three soft pleats, gathered at the neck; one dies half way, a new one opens towards the hem: no fine ribs, no cup
            y = 0; f_ = 1 if i == 0 else -1
            for (c0, c1, wd, h, a0, a1) in ((-.60, .34, .30, 1.0, -.3, 1.30), (.05, .30, .28, 1.0, -.3, .60), (.66, -.12, .27, .9, -.3, 1.30), (-.62, .10, .26, .8, .42, 1.40)):
                cc = f_ * (c0 + c1 * q + .10 * math.sin(5.2 * q + c0 * 5 + ph)); r = (s - cc) / (wd * (1 + .25 * g)); r = np.where(r * f_ > 0, r * 1.45, r * .85); y = y + h * np.exp(-r ** 2) * sm(q, a0, a0 + .30) * sm(-q, -a1, -a1 + .34)
            y = (.0095 + .0115 * g) * (y - .45) + .012 * g * np.sin(s * 1.7 + 6.0 * q + ph)
            G.append(P[k] + np.outer(x, X[k]) + np.outer(y, Y[k]))
        m = grid(np.array(G)); lead = np.arange(len(m.V)) < LEAD * nw; fr_ = np.maximum(np.arange(len(m.V)) // nw - LEAD, 0) / (n - 1 - LEAD); tt = fr_ * NK; k = np.clip(np.floor(tt - .5).astype(int), 0, NK - 1); f = np.clip(tt - .5 - k, 0, 1); m.W = np.zeros((len(m.V), len(BONES)), np.float32)
        for r in range(len(m.V)):
            m.W[r, BI['dyn_scarf_%02d_%d' % (i, k[r])]] += 1 - f[r]; m.W[r, BI['dyn_scarf_%02d_%d' % (i, min(k[r] + 1, NK - 1))]] += f[r]
        fx = 1 - sm(fr_, .0, .05); m.W *= (1 - fx)[:, None]; m.W[:, BI['spine_03']] += fx * .75; m.W[:, BI['neck_01']] += fx * .25
        m.set('pin', fx); ms.append(m)
    return ms
def fringe(m, nw=NW, seed=1):
    """frayed hem: tapered threads at the last row of an end"""
    g = np.random.default_rng(seed); n = len(m.V) // nw; R1, R0 = m.V[-nw:], m.V[-2 * nw:-nw]; out = []; W1 = m.W[-nw:]
    for x in np.linspace(.005, .995, 64):
        p = interp(np.array([x * (nw - 1)]), np.arange(nw), R1)[0]; d = unit(interp(np.array([x * (nw - 1)]), np.arange(nw), R1 - R0)[0]); sd = unit(R1[-1] - R1[0]); nn = np.cross(d, sd); l = g.uniform(.018, .045); k = np.linspace(0, 1, 6)[:, None]
        Q = p - d * .004 + d * l * k + sd * g.uniform(-.010, .010) * k ** 2 + nn * g.uniform(-.008, .008) * k ** 2; t = tube(Q, circ(.0017, 5), up=nn, scale=np.stack([(1 - k[:, 0] ** 1.5) * .9 + .12] * 2, 1)); t.W = np.repeat(W1[[int(round(x * (nw - 1)))]], len(t.V), 0); t.set('lw', .6); out.append(t)
    return join(out)
def resamp(P, n):
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return interp(np.linspace(0, d[-1], n), d, P)
