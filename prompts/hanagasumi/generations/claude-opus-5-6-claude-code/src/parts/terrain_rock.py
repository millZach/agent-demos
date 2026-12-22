"""Everything that is living rock: the hanging underside with its spires, the side islands, the crags, the bluff under the paddies, loose boulders, roots and vines."""
import math
from kit import *
from terrain_lib import *
import terrain_map as T, terrain_mat as MT

def lod(W, P, k=.0017, lo=.3, hi=3.0, off=4.5, rad=14.0):
    """Mesh spacing wanted at points: fine when close, off when never in the picture."""
    k = k if W.shot == 'finale' else k * .72      # the last shot holds the whole island at once and has to stay light
    d = near(W, P); return np.where(seen(W, P, rad), np.clip(d * k, lo, hi), np.clip(d * .02, off * .7, off))
def spread(want, length):
    """Positions along a closed curve (0..n) so that steps follow the wanted spacing. want, length per sample."""
    c = np.r_[0, np.cumsum(length / want)]; n = max(int(np.ceil(c[-1])), 24); return np.interp(np.arange(n) / n * c[-1], c, np.arange(len(c)))
def rows(z0, z1, step0, step1):
    z = [z0]
    while z[-1] > z1: f = min((z0 - z[-1]) / max(z0 - z1, 1), 1); z.append(z[-1] - (step0 + (step1 - step0) * f * f))
    return np.array(z)
def rim_curve(edge, cx, cy, ax, ay, n=5000, lo=.6, hi=1.6):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); a, b = np.full(n, lo), np.full(n, hi); c, s = ax * np.cos(th), ay * np.sin(th)
    for _ in range(18): m = (a + b) / 2; k = edge(cx + c * m, cy + s * m) > 0; a, b = np.where(k, m, a), np.where(k, b, m)
    return np.c_[cx + c * a, cy + s * a]
def outward(P, width):
    """Smoothed outward direction of a closed curve that runs anticlockwise."""
    n = len(P); k = max(int(width / (np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).mean())), 1); t = np.roll(P, -k, 0) - np.roll(P, k, 0); o = np.c_[t[:, 1], -t[:, 0]]; return o / np.linalg.norm(o, axis=1)[:, None]

SPOTS = []
def ledges(V, dens=.35):
    """Remember flat spots on a rock face (rows, around, 3) where grass can hold on."""
    a = np.roll(V, -1, 1) - np.roll(V, 1, 1); b = np.gradient(V, axis=0); n = np.cross(a, b); ar = np.linalg.norm(n, axis=2) / 2; up = np.abs(n[..., 2]) / np.maximum(ar * 2, 1e-6); rg = np.random.default_rng(V.shape[0] * 7 + V.shape[1]); top = np.gradient(np.linalg.norm(V[..., :2] - V[..., :2].mean(1, keepdims=True), axis=2), axis=0) > 0      # the face looks up where the rock widens downwards
    k = (up > .55) & top & (rg.random(up.shape) < np.minimum(ar * dens, .9)); p = V[k]
    if len(p): SPOTS.append(p)
def plant(W):
    """Grass and trailing green on the ledges of every rock."""
    P = np.vstack(SPOTS) if SPOTS else np.zeros((0, 3)); SPOTS.clear()
    if not len(P): return
    d = near(W, P); k = seen(W, P, 1) & (d < 450) & (P[:, 2] > -75) & (n3(P[:, 0] / 9, P[:, 1] / 9, P[:, 2] / 9, 151) > -.25); P = P[k]; rg = np.random.default_rng(3); P = P[rg.permutation(len(P))]; far = near(W, P) > 170; P = P[~far | (rg.random(len(P)) < .5)][:3800 if W.shot == 'finale' else 6000]; N = len(P); big = np.where(near(W, P) > 170, 1.55, 1.0) if N else 1
    if N: import terrain_ground as TG; m = MT.blade(W, 'ledge', [(.2, '305030'), (.45, '4d6e3c'), (.65, '738b49'), (.9, 'a4a862')], .38); pr = [put(W, f'ledge{i}', *(lambda q: (q[0], q[1], [m], False, q[2]))(TG.tuft(300 + i, 38, .5, .62, .06, 1, 1.3)), proto=True) for i in range(5)]; W.instances('ledge', pr, P - (0, 0, .05), rg.uniform(.6, 1.7, N) * big, np.c_[rg.normal(0, .15, (N, 2)), rg.uniform(0, 6.28, N)], rg.integers(0, 5, N), rg.random(N))

def underside(W):
    P = rim_curve(L.edge, 0, 0, L.AX, L.AY); O = outward(P, 9.0); ln = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); want = np.full(len(P), 1e9)
    lev = np.array([4, -22, -60, -110, -170.]); fine = []
    for z in lev: q = np.c_[P * (1 - (4 - z) * .0016), np.full(len(P), z)]; w = lod(W, q, .0046, .42) * np.where(facing(W, q, np.c_[O, np.zeros(len(P))]), 1, 2.4); w = np.where(buried(W, q), np.maximum(w, 4.5), w); fine.append(w.min()); want = np.minimum(want, w)
    u = spread(want, ln); i = np.floor(u).astype(int); f = (u - i)[:, None]; j = (i + 1) % len(P); p, o = P[i] * (1 - f) + P[j] * f, O[i] * (1 - f) + O[j] * f; m = want.min(); Z = [11.5]
    while Z[-1] > -214: Z.append(Z[-1] - float(np.interp(-Z[-1], -lev, np.array(fine) * (1, 1.1, 1.4, 1.9, 2.4))))
    Z = np.array(Z); nu, nv = len(p), len(Z)
    r = np.hypot(p[:, 0] / L.AX, p[:, 1] / L.AY); q = p * .8; k = np.clip(1 + .42 * L.ridged(q[:, 0] / 60, q[:, 1] / 60, 31, 3), .5, 1.95); z = np.repeat(Z, nu); kk = np.tile(k, nv); e = np.where(z < 6, 235 * (np.clip(6 - z, 0, None) / (235 * kk)) ** 1.6, 0) + np.clip(z - 6, 0, None) * .9; s = 1 - e / (np.tile(r, nv) * 250); s = np.maximum(s, .02); x, y = np.tile(p[:, 0], nv) * s, np.tile(p[:, 1], nv) * s; ox, oy = np.tile(o[:, 0], nv), np.tile(o[:, 1], nv)
    d, bed_, dirt = par(lambda a, b, c: rock(a, b, c, 1.9, 1.0), x, y, z); w = ss(2, -20, z); taper = ss(.03, .3, s); under = 7.5 * np.exp(-((z + 13) / 8.0) ** 2) * ss(-.35, .5, n3(x / 34, y / 34, 0, 71)) - 8.0 * n3(x / 42, y / 42, z / 40, 73) * ss(-6, -30, z) + 5.0 * np.exp(-((z + 47) / 9.0) ** 2) * ss(-.2, .6, n3(x / 40, y / 40, 0, 74)); under = under + 19 * ss(.70, .97, 1 - 2 * np.abs(n3(x / 60, y / 60, z / 190, 75))) * ss(-7, -30, z) - 7 * ss(.3, .9, n3(x / 48, y / 48, z / 80, 76)) * ss(-4, -22, z); d = ((1.5 + np.maximum(.30 * d, -.8)) * (1 - w) + (d - under - 2.0) * w) * taper
    V = np.c_[x + ox * d, y + oy * d, z - .35 * np.clip(d, -3, 9) * w + .5 * w * n3(x / 5, y / 5, z / 5, 72)]; W._rim = dict(V=V.reshape(nv, nu, 3), z=Z, o=o); ledges(V.reshape(nv, nu, 3), .5); put(W, 'underside', V, sheet(nu, nv, True), [MT.rock(W)], True, dict(bed=bed_, dirt=dirt)); return m
def column(W, name, cx, cy, ztop, zbot, rad, mat, big=.5, blk=1.0, step=None, down=False, relief=None):
    """Upright or hanging pillar: rad(theta, f) gives the radius, f from 0 at the root to 1 at the tip."""
    zm = (ztop + zbot) / 2; m = float(lod(W, [[cx, cy, zm]], .0045, .22, rad=abs(ztop - zbot) * .6, off=3.0)[0]) if step is None else step; m = max(m, 3.0) if down and buried(W, [[cx, cy, ztop], [cx, cy, zm], [cx, cy, zbot]]).all() else m; R = float(np.max(rad(np.linspace(0, 6.28, 40), 0.0))); ring = around(W, cx, cy, zm, R, m); nu = len(ring); nv = max(int((ztop - zbot) / m) + 1, 8); th, zz = np.meshgrid(ring, np.linspace(ztop, zbot, nv)); th, zz = th.ravel(), zz.ravel(); f = (ztop - zz) / (ztop - zbot); f = f if down else 1 - f
    r = rad(th, f); c, s = np.cos(th), np.sin(th); x, y = cx + r * c, cy + r * s; d, b, dirt = par((lambda p, q, t: rock(p, q, t, big, blk)) if relief is None else relief, x, y, zz); d = d * np.clip(r / 7, 0, 1); V = np.c_[x + c * d, y + s * d, zz]; put(W, name, V, sheet(nu, nv, True), [mat], True, dict(bed=b, dirt=dirt)); ledges(V.reshape(nv, nu, 3)); return V
def spires(W):
    rg = np.random.default_rng(41); P = rim_curve(L.edge, 0, 0, L.AX, L.AY, 720); M = MT.rock(W)
    for i in range(26):
        a = int((i + rg.uniform(-.3, .3)) / 26 * 720) % 720; inn = rg.uniform(.10, .34); c = P[a] * (1 - inn); zt = float(6 - 235 * ((inn * 250) / 235) ** .62) + 26; h = rg.uniform(55, 105) * (1.15 - inn); R = rg.uniform(9, 17); t0 = rg.uniform(0, 6)
        if zt - h < -205: h = max(zt + 205, 30)
        def rad(th, f, R=R, t0=t0, i=i): return R * (1 + .22 * np.sin(2 * th + t0) + .13 * np.sin(3 * th - t0)) * np.maximum(1 - np.asarray(f) ** 1.25, .0) ** .62 * (1 + .12 * np.sin(np.asarray(f) * 9 + t0)) + .15
        column(W, f'spire{i}', c[0], c[1], zt, zt - h, rad, M, .55, .9, down=True)
def islets(W):
    M, G = MT.rock(W, 'rock_islet', .5), MT.ground(W); out = []
    for i, (cx, cy, cz, a, b, dep, _) in enumerate(L.ISLETS):
        o = i * 13.7; wob = lambda th: 1 + .10 * np.sin(2 * th + o) + .07 * np.sin(3 * th + 2 * o) + .05 * np.sin(5 * th - o) + .11 * n3(np.cos(th) * 2 + o, np.sin(th) * 2, o, 81) + .05 * n3(np.cos(th) * 7 + o, np.sin(th) * 7, o, 82); m = float(lod(W, [[cx, cy, cz - dep * .3]], .0029, .16, 1.6, rad=max(a, dep), off=2.6)[0]); per = 2 * np.pi * (a + b) / 2; th = around(W, cx, cy, cz - dep * .3, per / 2 / np.pi, m, 60); nu = len(th); ct, st = np.cos(th), np.sin(th)
        k = min(a, b) / 40; zr = -.72 * (3.4 * k + .8); Z = rows(zr, -dep * 1.25, m, m * 1.8); inn = np.linspace(.74, .985, max(int(.25 * a / m / 1.5), 5)); nv = len(Z) + len(inn); T_ = np.tile(th, nv); z = np.repeat(np.r_[np.full(len(inn), zr), Z], nu); si = np.repeat(np.r_[inn, np.ones(len(Z))], nu); lob = 1 + .5 * n3(np.cos(T_) * 1.6 + o, np.sin(T_) * 1.6, z / dep * 1.2 + o, 83); f = np.clip(-(z - zr) / (dep * 1.12 * lob), 0, 1) ** 1.45; s = np.maximum(1 - f, .0) * wob(T_) * si; x, y = cx + a * s * np.cos(T_), cy + b * s * np.sin(T_); d, bd, dirt = par(lambda p, q, t: rock(p, q, t, .8 * k + .2, .5 + .5 * k), x, y, z + cz); w = ss(zr, zr - 3 - 5 * k, z)
        d = ((.5 + .25 * np.maximum(d, -1)) * (1 - w) + (d - 1.8 * k - 2.2 * k * np.exp(-((z + 5 + 4 * k) / (3 + 3 * k)) ** 2)) * w) * np.clip(s * a / 6, 0, 1) * ss(.8, .985, si); z2 = z + (1.1 * k * n3(np.cos(T_) * 5 + o, np.sin(T_) * 5, o, 86) + .5 * k * n3(np.cos(T_) * 14 + o, np.sin(T_) * 14, o, 87)) * np.exp(np.minimum(z - zr, 0) / 3) * ss(.8, .985, si); V = np.c_[x + np.cos(T_) * d, y + np.sin(T_) * d, z2 + cz]; Z = np.r_[np.full(len(inn), zr), Z]; put(W, f'islet{i}', V, sheet(nu, nv, True), [M], True, dict(bed=bd, dirt=dirt)); ledges(V.reshape(nv, nu, 3)); rg = np.random.default_rng(50 + i)
        for j in range(4): a0, q0 = rg.uniform(0, 6.28), rg.uniform(.25, .62); R = rg.uniform(.16, .28) * min(a, b); h = dep * rg.uniform(.5, .95); zt = cz - dep * .22 - dep * .2 * (1 - q0); column(W, f'islet{i}_s{j}', cx + a * q0 * math.cos(a0), cy + b * q0 * math.sin(a0), zt, zt - h, lambda th, f, R=R, o=a0 * 9: R * (1 + .2 * np.sin(2 * th + o)) * np.maximum(1 - np.asarray(f) ** 1.2, 0) ** .7 + .1, M, .35, .6, down=True)
        nr = max(int(max(a, b) / m / 1.3), 14); u = np.repeat(1 - (1 - np.linspace(0, 1, nr)) ** 1.25, nu) * 1.035; TT = np.tile(th, nr); q = wob(TT) * u; X, Y = cx + a * q * np.cos(TT), cy + b * q * np.sin(TT); roll = ss(.80, 1.035, u); H = cz - .03 + ss(.45, .8, u) * (1.0 * k * n3(X / 9, Y / 9, o, 84) + .3 * n3(X / 3, Y / 3, o, 85)) - (3.4 * k + .8) * roll ** 1.5; put(W, f'islet{i}_top', np.c_[X, Y, H], sheet(nu, nr, True), [G], True); out.append((V.reshape(nv, nu, 3), Z + cz, np.c_[ct, st], X, Y, H, u, TT))
    W._islets = out
def crags(W):
    """Three granite crags. Wherever the map has a tree on one, the rock makes a ledge for it."""
    M = MT.rock(W, 'rock_crag', .6, [(.05, '56544f'), (.25, '77736a'), (.42, '938c7e'), (.6, '716e68'), (.78, 'a39a89'), (.95, '88837a')]); TR = L.trees(); tx, ty, tz = TR['x'], TR['y'], TR['z']
    for i, (cx, cy, h, s) in enumerate(T.CRAGS[:3]):
        m = float(lod(W, [[cx, cy, 90]], .0041 if W.shot == 'canal' else .0033, .3, 2.2, rad=50, off=2.4)[0]); nt, nd = 240, 90; D = np.linspace(0, 1.55 * s, nd); th = np.linspace(0, 2 * np.pi, nt, endpoint=False); X, Y = cx + D[None] * np.cos(th)[:, None], cy + D[None] * np.sin(th)[:, None]; H = L.height(X, Y); H = np.maximum.accumulate(H[:, ::-1], 1)[:, ::-1] + np.linspace(1e-3, 0, nd); top = H[:, 0].max() - 2.5; zb = 28.0
        tt = around(W, cx, cy, 70, s * 1.2, m, 40); nu, nv = len(tt), max(int((top - zb) / m), 30); Z = np.r_[top + .4, np.linspace(top, zb, nv - 1)]; R = np.stack([np.interp(-Z, -H[k], D, left=0, right=1.55 * s) for k in range(nt)], 1); t = tt / 2 / np.pi * nt; a = np.floor(t).astype(int) % nt; f = t - np.floor(t); R = R[:, a] * (1 - f) + R[:, (a + 1) % nt] * f
        T_, ZZ = np.meshgrid(tt, Z); o = i * 7.7; R = np.maximum(R, .5 + np.minimum((top - ZZ) * .34, 4.0)) * (1.02 + .42 * n3(np.cos(T_) * 1.5 + o, np.sin(T_) * 1.5, ZZ / 38, 141) + .22 * n3(np.cos(T_) * 4 + o, np.sin(T_) * 4, ZZ / 16, 142)); c, sn = np.cos(T_), np.sin(T_); d, b, dirt = par(crag, (cx + R * c).ravel(), (cy + R * sn).ravel(), ZZ.ravel()); d, b, dirt = (q.reshape(R.shape) for q in (d, b, dirt)); R = R + (d + 1.2) * np.clip(R / 8, .2, 1)
        dt = np.hypot(tx - cx, ty - cy); cc = h * np.exp(-(dt / s) ** 2.2)
        for k in np.where((dt < 1.4 * s) & (cc > 8))[0]:
            w = np.exp(-(((T_ - math.atan2(ty[k] - cy, tx[k] - cx) + np.pi) % (2 * np.pi) - np.pi) * max(dt[k], 3) / 2.6) ** 4); lo, hi = ss(tz[k] - 16, tz[k] - 1.5, ZZ) * (ZZ < tz[k] + .05), ss(tz[k] + 13, tz[k] + 2, ZZ) * (ZZ >= tz[k] + .05); R = R + (np.maximum(R, dt[k] + 1.9) - R) * w * lo; R = R + (np.minimum(R, max(dt[k] - 1.5, .3)) - R) * w * hi
        R[0] = .05; V = np.stack([cx + R * c, cy + R * sn, ZZ], 2); put(W, f'crag{i}', V.reshape(-1, 3), sheet(nu, nv, True), [M], True, dict(bed=b.ravel(), dirt=dirt.ravel())); ledges(V, .5); rg = np.random.default_rng(80 + i); made = 0
        for _ in range(60):
            a, q, r = rg.uniform(0, 6.28), rg.uniform(.55, 1.15) * s, rg.uniform(4.5, 8.5); px, py = cx + q * math.cos(a), cy + q * math.sin(a); z0 = float(L.height(px, py)); hh = rg.uniform(14, 34) * (1.3 - .5 * q / s)
            if made >= 5 or np.hypot(tx - px, ty - py).min() < r + 1.8 or L.sq(px, py) < 64 + r or float(L.edge(px, py)) < 4: continue
            made += 1; column(W, f'crag{i}_{made}', px, py, z0 + hh, z0 - 14, lambda th, f, r=r, o=a * 5: r * (1 + .25 * np.sin(2 * th + o) + .12 * np.sin(3 * th - o)) * np.maximum(1 - np.asarray(f) ** 2.2, 0) ** .6 * (1.12 - .3 * np.asarray(f)) + .05, M, relief=crag)
HANG = []
def hill_rock(W): return MT.rock(W, 'rock_hill', .6, [(.05, '8d8778'), (.25, 'b3aa97'), (.42, 'cfc4ae'), (.6, 'a59d8d'), (.78, 'd9cdb6'), (.95, 'bdb29d')])      # paler than the crags: this side of the hill lies in shadow
def temple(W):
    """The rock of the temple hill: a skin over the steep faces between its grass shelves, with growth hanging over every edge and bushes on the shelves."""
    import terrain_ground as TG
    cx, cy = L.TEMPLE; m = float(np.clip(lod(W, [[cx, cy, 45]], .0028 if W.shot == 'finale' else .0020, .32, 1.3, rad=70, off=2.2)[0], .32, 2.2)); th = around(W, cx, cy, 45, 64, m, 90, 2.2); nu = len(th); ct, st = np.cos(th), np.sin(th); rr = np.arange(37.5, 97, .4); X, Y = cx + rr[:, None] * ct, cy + rr[:, None] * st; G = T.ground(X, Y)
    gr = np.gradient(G, .4, axis=0); G3, t3 = np.concatenate([G[:, -1:], G, G[:, :1]], 1), np.r_[th[-1] - 2 * np.pi, th, th[0] + 2 * np.pi]; gt = np.gradient(G3, t3, axis=1)[:, 1:-1] / rr[:, None]; gx, gy = gr * ct - gt * st, gr * st + gt * ct; g = np.hypot(gx, gy); w = T.shelf_w(X.ravel(), Y.ravel()).reshape(X.shape); k = ss(1.25, 2.0, g) * ss(.05, .35, w)
    arc = np.r_[np.zeros((1, nu)), np.cumsum(np.hypot(.4, np.diff(G, axis=0)), 0)]; nv = int(np.median(arc[-1]) / m); q = np.stack([np.interp(np.linspace(0, arc[-1, j], nv), arc[:, j], np.arange(len(rr))) for j in range(nu)], 1); i = np.minimum(q.astype(int), len(rr) - 2); f = q - i; J = np.arange(nu)[None]; at = lambda A: A[i, J] * (1 - f) + A[i + 1, J] * f; x, y, z, k, gx, gy = (at(A) for A in (X, Y, G, k, gx, gy)); n = np.hypot(gx, gy) + 1e-6; ox, oy = -gx / n, -gy / n
    d, b, dirt = (A.reshape(x.shape) for A in par(lambda a, c, e: rock(a, c, e, .35, .85), x.ravel(), y.ravel(), z.ravel())); K = T._keep()[0]; Q = np.c_[x.ravel(), y.ravel()]; room = np.concatenate([np.sqrt(((Q[i:i + 4000, None] - K[None, :, :2]) ** 2).sum(2).min(1)) for i in range(0, len(Q), 4000)]).reshape(x.shape) - 1.0; d = np.clip(d * .8 + .9 + 3.4 * ss(.05, .55, n3(x / 12, y / 12, z / 26, 172)), .05, np.clip(room, .4, 4.6)) * k; V = np.stack([x + ox * d, y + oy * d, z - .5 * (1 - k) + .22 * k], 2); F = sheet(nu, nv, True); F = F[k.ravel()[F].max(1) > .05]
    if len(F): v, (F,), A = tidy(V.reshape(-1, 3), [F], dict(bed=b.ravel(), dirt=dirt.ravel())); put(W, 'temple_rock', v, F, [hill_rock(W)], True, A)
    rg = np.random.default_rng(91); e = np.zeros(k.shape, bool); e[1:] = (k[1:] > .5) & (k[:-1] <= .5); p, yaw = V[e], np.arctan2(oy, ox)[e]; far = near(W, [[cx, cy, 45]])[0] > 170; j = rg.permutation(len(p)); j = j[seen(W, p[j], 3)]; p, yaw = p[j], yaw[j]; HANG.append((p[:150] + (0, 0, .1), yaw[:150], rg.uniform(.28, .62, min(len(p), 150)))); a = np.arange(min(len(p), 1100 if far else 1900)); N = len(a)
    if N: gm = MT.blade(W, 'meadow', MT.MEADOW, .42); pr = [put(W, f'overhang{s}', *(lambda q: (q[0], q[1], [gm], False, q[2]))(TG.droop(40 + s)), proto=True) for s in range(4)]; W.instances('overhang', pr, p[a] + rg.normal(0, .15, (N, 3)) * (1, 1, .3), rg.uniform(1.3, 2.9, N) * (1.7 if far else 1.0), np.c_[np.zeros((N, 2)), yaw[a] + rg.normal(0, .35, N)], rg.integers(0, 4, N), rg.random(N))
    r, a = rg.uniform(39, 90, 5000) , rg.uniform(0, 6.283, 5000); x, y = cx + r * np.cos(a), cy + r * np.sin(a); K, H, _ = T._keep(); g = np.hypot(T.ground(x + .6, y) - T.ground(x - .6, y), T.ground(x, y + .6) - T.ground(x, y - .6)) / 1.2; ok = (T.shelf_w(x, y) > .3) & (g < .8) & (n3(x / 8, y / 8, 0, 171) > -.15) & (np.sqrt(((x[:, None] - K[:, 0]) ** 2 + (y[:, None] - K[:, 1]) ** 2).min(1)) > 2.3); x, y = x[ok][:420], y[ok][:420]; P = np.c_[x, y, T.ground(x, y) - .12]; P = np.r_[P, p[1100:1100 + 330] - (0, 0, .25)]; big = np.r_[np.ones(len(x)), np.full(len(P) - len(x), 1.55)]; k = seen(W, P, 3); P, big = P[k], big[k]; N = len(P)
    if N: bm = MT.blade(W, 'bush', [(.2, '38633a'), (.45, '548249'), (.7, '7a9e58'), (.92, 'b2bf72')], .35); pr = [put(W, f'bush{s}', *(lambda q: (q[0], q[1], [bm], False, q[2]))(bush(s)), proto=True) for s in range(4)]; s = rg.uniform(.6, 1.6, N) * big; W.instances('bushes', pr, P, np.c_[s, s * rg.uniform(.8, 1.2, N), s * rg.uniform(.7, 1.1, N)], rg.uniform(0, 6.28, N), rg.integers(0, 4, N), rg.random(N))
def bush(seed):
    """A low rounded shrub: leaves over a dark lumpy core."""
    rg = np.random.default_rng(seed + 60); g = Pile(); lump = lambda d: 1 + .22 * np.sin(3 * d[:, 0] + seed) + .18 * np.sin(4 * d[:, 1] - seed) + .12 * np.sin(5 * d[:, 2] + 2 * seed); u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 9, endpoint=False), np.linspace(.05, 1.75, 5)); d = np.c_[(np.sin(v) * np.cos(u)).ravel(), (np.sin(v) * np.sin(u)).ravel(), np.cos(v).ravel()]; g.add(d * (.80 * lump(d))[:, None] * (1, 1, .85), sheet(9, 5, True), np.zeros((0, 3)), dict(h=np.full(45, .05), v=np.full(45, .1)))
    n = 380; d = rg.normal(size=(n, 3)); d[:, 2] = np.abs(d[:, 2]) - .15; d /= np.linalg.norm(d, axis=1)[:, None]; c = d * (lump(d) * rg.uniform(.82, 1.05, n))[:, None] * (1, 1, .85); t = np.cross(d, rg.normal(size=(n, 3))); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(d, t) + d * rg.uniform(-.2, .8, n)[:, None]; s = rg.uniform(.07, .13, n)[:, None]; V = np.stack([c - t * s, c - b * s * .6, c + t * s * 1.2, c + b * s * .6], 1).reshape(-1, 3); g.add(V, np.arange(4 * n).reshape(-1, 4), np.zeros((0, 3)), dict(h=np.repeat(np.clip(.35 + .65 * d[:, 2], .2, 1), 4), v=np.repeat(rg.random(n), 4))); return g.get()
def spur(W):
    """The rocky rib that carries the gate path up to the temple: living rock on both sides of the stair, green hanging over its edge."""
    P = L.TORII_PATH; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = float(np.clip(lod(W, [[*P[2], 35]], .0020, .3, 1.2, rad=60, off=2.0)[0], .3, 2.0)); n = int(ln[-1] / m); s = np.linspace(.13, .985, n) * ln[-1]; x, y = np.interp(s, ln, P[:, 0]), np.interp(s, ln, P[:, 1]); kk = np.hanning(int(9 / m) * 2 + 3); kk /= kk.sum(); q = len(kk) // 2; sm = lambda v: np.convolve(np.r_[2 * v[0] - v[q:0:-1], v, 2 * v[-1] - v[-2:-q - 2:-1]], kk, 'valid'); dx, dy = sm(np.gradient(x)), sm(np.gradient(y)); h = np.hypot(dx, dy); dx, dy = dx / h, dy / h; top = 11.5 + (L.TEMPLE_Z - 11.5) * L.ss(.12, .98, s / ln[-1]); M = hill_rock(W)
    for sd in (-1, 1):
        ox, oy = sd * dy, -sd * dx; foot = np.minimum(sm(T.ground(x + ox * 6.3, y + oy * 6.3)), top) - .9; H = top - foot; nv = max(int(24 / m), 8); v = np.linspace(-.06, 1, nv)[:, None]; vv = np.clip(v, 0, 1); w = 2.45 + np.minimum(v, 0) * 9 + np.minimum(3.0, .55 + .5 * H) * vv ** .75; z = top - .03 - H * vv; X, Y = x + ox * w, y + oy * w; d, b, dirt = (A.reshape(X.shape) for A in par(crag, X.ravel(), Y.ravel(), z.ravel())); d = np.clip(d * .7 + .5 + 1.0 * n3(X / 7, Y / 7, z / 14, 181), -.05, 1.9) * ss(-.03, .07, v) * np.clip(H / 6, .08, 1); V = np.stack([X + ox * d, Y + oy * d, z], 2)
        F = sheet(n, nv); F = F if sd > 0 else F[:, ::-1]; put(W, f'spur{sd + 1}', V.reshape(-1, 3), F, [M], True, dict(bed=b.ravel(), dirt=dirt.ravel())); rg = np.random.default_rng(95 + sd); j = rg.integers(0, n, 70); j = j[H[j] > 4]; HANG.append((V[int(nv * .09)][j], np.arctan2(oy, ox)[j], rg.uniform(.35, .8, len(j)) * np.clip(H[j] / 12, .4, 1))); ledges(np.concatenate([V, V[:, :1]], 1)[:, :-1], .5)
def outcrops(W):
    """Buttresses of crag standing out of the temple hill."""
    M = hill_rock(W); rg = np.random.default_rng(67); K, H, _ = T._keep(); made = []
    for _ in range(2600):
        if len(made) >= 17: break
        a = rg.uniform(0, 6.283); q = rg.uniform(47, 80); r = rg.uniform(3.6, 7.2) if len(made) < 10 else rg.uniform(2.4, 4.2); px, py = L.TEMPLE[0] + q * math.cos(a), L.TEMPLE[1] + q * math.sin(a)
        if np.hypot(K[:, 0] - px, K[:, 1] - py).min() < r * 1.2 + 1.0 or np.hypot(H[:, 0] - px, H[:, 1] - py).min() < r + 7 or L.seg_dist(px, py, L.TORII_PATH)[0] < r + 8 or T.shelf_w(np.array([px]), np.array([py]))[0] < .6 or any(math.hypot(px - m[0], py - m[1]) < (r + m[2]) * 1.5 for m in made): continue
        made.append((px, py, r)); z = float(T.ground(px, py)[0]); h = r * rg.uniform(1.1, 2.0); yaw = a; column(W, f'outcrop{len(made)}', px + math.cos(a) * r * .15, py + math.sin(a) * r * .15, z + h, z - r * 2.2, lambda th, f, r=r, o=a * 7, yaw=yaw: r * (1 + .22 * np.cos(2 * (th - yaw) + math.pi) + .14 * np.sin(3 * th + o)) * np.maximum(1 - np.asarray(f) ** 2.4, 0) ** .6 * (1.1 - .25 * np.asarray(f)) + .05, M, step=float(np.clip(lod(W, [[px, py, z]], .0028 if W.shot == 'finale' else .0021, .22, rad=14, off=2.2)[0], .22, 2.2)), relief=crag)
def bluff(W):
    """The rock face where the rice terraces end above the ground beside them."""
    M = MT.rock(W, 'rock_crag', .6); cx, cy = L.RICE; ell = lambda x, y: 1.0 - (np.hypot((x - cx) / 58, (y - cy) / 78) + .08 * L.fbm(x / 30, y / 30, 12, 3)); P = rim_curve(ell, cx, cy, 58, 78, 1600, .7, 1.4); O = outward(P, 4); g = P - O * 1.6; top = T.ground(g[:, 0], g[:, 1]); g = P + O * 2.5; bot = np.minimum(T.ground(g[:, 0], g[:, 1]), top) - 1.5; ln = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); want = lod(W, np.c_[P, bot], .0028, .25, 2.0, rad=8, off=2.0) * np.where(facing(W, np.c_[P, bot], np.c_[O, np.zeros(len(P))]), 1, 2); u = spread(want, ln); i = np.floor(u).astype(int); m = want.min(); nv = max(int(24 / m / 1.2), 10); v = np.linspace(-.12, 1, nv)[:, None]; k = i % len(P); tp, bt = top[k], bot[k]
    k9 = np.hanning(31); k9 /= k9.sum(); tp = np.convolve(np.r_[tp[-15:], tp, tp[:15]], k9, 'valid'); hh = tp - bt; vv = np.clip(v, 0, 1); z = tp + .12 - vv * hh + np.minimum(v, 0) * 2; ins = np.minimum(v, 0) * 14 + .18 * hh * vv ** 1.4 - .2; x, y = P[k, 0] + O[k, 0] * ins, P[k, 1] + O[k, 1] * ins; d, b, dirt = par(lambda p, q, t: rock(p, q, t, .3, .75), x.ravel(), y.ravel(), z.ravel()); d = np.maximum(d * .6 + .5, -.1).reshape(x.shape) * ss(-.02, .10, v) * np.clip(hh / 5, .15, 1); put(W, 'bluff', np.stack([x + O[k, 0] * d, y + O[k, 1] * d, z], 2).reshape(-1, 3), sheet(len(k), nv, True), [M], True, dict(bed=b, dirt=dirt))
def floaters(W):
    """Loose lumps of the island drifting beside it, slowly bobbing."""
    rg = np.random.default_rng(23); P = rim_curve(L.edge, 0, 0, L.AX, L.AY, 720); O = outward(P, 20); M = MT.rock(W, 'rock_islet', .5); obs = []; paths = np.array([L.camera(f)['pos'] for f in np.r_[np.arange(0, 75, 5), np.arange(450, 600, 5)]])
    for i in range(34):
        a = int(rg.integers(720)) if i % 3 else int(720 * rg.uniform(.78, 1.0)); s = 1.2 + 6.5 * rg.random() ** 2.2; out = rg.uniform(7, 40) + s; c = np.r_[P[a] + O[a] * out, rg.uniform(-62, 4)]
        if np.linalg.norm(paths - c, axis=1).min() < 45 or min(math.hypot(c[0] - q[0], c[1] - q[1]) - q[3] for q in L.ISLETS) < 12 or min(L.seg_dist(c[0], c[1], q)[0] for q in L.OUTFALLS) < 14: continue
        m = float(lod(W, [c], .0028, .07, 1.2, rad=s, off=.8)[0]); nu, nv = max(int(6.3 * s / m), 16), max(int(4 * s / m), 12); nu, nv = min(nu, 260), min(nv, 160); u, v = np.meshgrid(np.linspace(0, 2 * np.pi, nu, endpoint=False), np.linspace(0, 1, nv)); u, v = u.ravel(), v.ravel(); o = i * 5.3; h = s * rg.uniform(1.2, 2.2); r = s * np.where(v < .16, np.sqrt(np.clip(v / .16, 0, 1)) , (1 - np.clip((v - .16) / .84, 0, 1) ** 1.7) ** .8) * (1 + .2 * np.sin(2 * u + o) + .12 * np.sin(3 * u - o)); z = np.where(v < .16, .25 * s * (1 - v / .16) * .5, -(v - .16) / .84 * h)
        x, y = r * np.cos(u), r * np.sin(u); k = np.clip(s / 7, .12, 1); q = .3 + .7 * k; d, b, dirt = par(lambda p, t, w: rock(p, t, w, .35, 1.0), x / q + c[0], y / q + c[1], z / q + c[2]); d = d * q * .62 * ss(.10, .3, v) * np.clip(r / (s * .5), 0, 1); ob = put(W, f'float{i}', np.c_[x + np.cos(u) * d, y + np.sin(u) * d, z], sheet(nu, nv, True), [M], True, dict(bed=b, dirt=dirt)); ob.location = c; obs.append((ob, c, rg.uniform(0, 6.3), rg.uniform(.12, .35)))
    def tick(fr):
        for ob, c, p, a in obs: ob.location = (c[0], c[1], c[2] + a * math.sin(fr['t'] * .55 + p)); ob.rotation_euler = (.012 * math.sin(fr['t'] * .4 + 2 * p), .012 * math.sin(fr['t'] * .33 + p), 0)
    tick(dict(t=0)); W.tick.append(tick)
def tube(P, r, k=5):
    """Tapering tube along points P (n,3) with radii r."""
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; a = np.cross(t, [1.0, .2, .1]); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(t, a); u = np.linspace(0, 2 * np.pi, k, endpoint=False); return (P[:, None] + r[:, None, None] * (np.cos(u)[None, :, None] * a[:, None] + np.sin(u)[None, :, None] * b[:, None])).reshape(-1, 3), sheet(k, len(P), True)
def hanging(seed, leafy):
    """A curtain of roots or vines hanging down from the origin, outwards along +X."""
    rg = np.random.default_rng(seed); g = Pile(); n = rg.integers(7, 12)
    for i in range(n):
        ln = rg.uniform(2.5, 13) if not leafy else rg.uniform(3, 10); k = int(ln * 2) + 4; s = np.linspace(0, 1, k); y0 = rg.normal(0, 1.5); wob = np.cumsum(rg.normal(0, .10, (k, 2)), 0) * (.5 + s[:, None]); P = np.c_[1.3 * np.sin(np.minimum(s * ln / 2.2, 1.57)) + wob[:, 0] * .6 - .5, y0 + wob[:, 1], .5 - s * ln + .6 * np.exp(-s * ln)]; r = rg.uniform(.045, .13) * (1.05 - s) ** .7 + .012; V, F = tube(P, r * (.55 if leafy else 1), 4); g.add(V, F, np.zeros((0, 3)), dict(h=np.zeros(len(V)), v=np.full(len(V), rg.random())))
        if leafy:
            m = int(ln * 26); j = rg.uniform(.05, k - 1.01, m); a = j.astype(int); c = P[a] + (P[a + 1] - P[a]) * (j - a)[:, None] + rg.normal(0, .13, (m, 3)) * (1, 1.5, 1); L_ = rg.uniform(.10, .24, m)[:, None]; d = rg.normal(size=(m, 3)) + (0, 0, -1.2); d /= np.linalg.norm(d, axis=1)[:, None]; w = np.cross(d, rg.normal(size=(m, 3))); w /= np.linalg.norm(w, axis=1)[:, None]; V = np.stack([c, c + d * L_ * .5 + w * L_ * .42, c + d * L_, c + d * L_ * .5 - w * L_ * .42], 1).reshape(-1, 3); F = np.arange(4 * m).reshape(-1, 4); g.add(V, F, np.zeros((0, 3)), dict(h=np.tile([.4, .8, 1, .8], m), v=np.repeat(rg.random(m), 4)))
    return g.get()
def curtains(W):
    rg = np.random.default_rng(9); R = W._rim; V, Z = R['V'], R['z']; bark = W.mat('root', lambda n: MT.pbr(n, n.ramp(MT.noise(n, MT.pos(n), 3, 4), [(.35, '3a2d21'), (.6, '6d5842')]), .9)); ivy = MT.blade(W, 'ivy', [(.2, '243f25'), (.45, '415f33'), (.7, '667f42'), (.9, '8f8347')], .35); PR = [put(W, f'roots{i}', *hanging(i, False)[:2], [bark], True, hanging(i, False)[2], proto=True) for i in range(4)]
    for i in range(4): v, f, a = hanging(20 + i, True); PR.append(put(W, f'vines{i}', v, f, [ivy], False, a, proto=True))
    n = 2600; j = np.argmin(np.abs(Z[:, None] - rg.uniform(-9, 5.5, n)[None] ** 1), 0); u = rg.integers(0, V.shape[1], n); p = V[j, u]; o = R['o'][u]; dens = n3(p[:, 0] / 17, p[:, 1] / 17, 0, 91); k = (dens > -.12) & seen(W, p, 8) & (near(W, p) < 420); p, o, dens = p[k], o[k], dens[k]; m = len(p)
    if m: W.instances('curtains', PR, p + np.c_[o * .1, np.zeros(m)], rg.uniform(.5, 1.25, m) * np.where(p[:, 2] < 0, .7, 1), np.arctan2(o[:, 1], o[:, 0]) + rg.normal(0, .25, m), np.where(rg.random(m) < .42, rg.integers(0, 4, m), rg.integers(4, 8, m)), rg.random(m))
    if HANG: q = [np.concatenate(a) for a in zip(*HANG)]; m = len(q[0]); HANG.clear(); m and W.instances('curtains_hill', PR, q[0], q[2], q[1], np.where(rg.random(m) < .2, rg.integers(0, 4, m), rg.integers(4, 8, m)), rg.random(m))
    for q, (v, z, o, *_) in enumerate(W._islets):
        w = np.linalg.norm(v[0].max(0) - v[0].min(0)); n = int(w * 1.6); j = np.argmin(np.abs((z - z[0])[:, None] - rg.uniform(-5, -.1, n)[None]) + (np.arange(len(z)) < np.argmax(z < z[0]))[:, None] * 99, 0); u = rg.integers(0, v.shape[1], n); p = v[j, u]; k = seen(W, p, 8); p, o = p[k], o[u][k]; m = len(p)
        if m: W.instances(f'curtains{q}', PR, p, rg.uniform(.3, .8, m) * min(1, w / 70), np.arctan2(o[:, 1], o[:, 0]) + rg.normal(0, .25, m), np.where(rg.random(m) < .35, rg.integers(0, 4, m), rg.integers(4, 8, m)), rg.random(m))
def build(W): underside(W); spires(W); islets(W); crags(W); bluff(W); temple(W); spur(W); outcrops(W); floaters(W); curtains(W); plant(W)
