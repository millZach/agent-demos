"""gpu py/bin/python soft/sim.py --stage butter|squash|back [--dx 7] ...
Material point method on one grid for butter and rubber together, in film seconds and world metres.
butter: until 34.45 s everything behind the crush front moves rigidly; saves a restart point. squash: rubber let loose, 34.45 to 40 s. back: rubber alone, 40 to 42.7 s."""
import numpy as np, warp as wp, os, sys, time, argparse
sys.path.insert(0, '/work/crash/src'); import clock as ck; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from soft import Db
a = argparse.ArgumentParser(); A = a.add_argument
A('--stage'); A('--dx', type=float, default=7.); A('--t0', type=float, default=28.0); A('--t1', type=float); A('--margin', type=float, default=.20); A('--tag', default='')
A('--bmu', type=float, default=1.6); A('--bk', type=float, default=5.); A('--by', type=float, default=.044); A('--bh', type=float, default=.25); A('--rmu', type=float, default=.35); A('--rk', type=float, default=1.6); A('--damp', type=float, default=.0); A('--fin', type=float, default=.085); A('--cfl', type=float, default=.33); A('--fmu', type=float, default=.03); A('--fk', type=float, default=.05); A('--half', type=int, default=0); A('--push', type=float, default=.24); A('--mu', type=float, default=.35); A('--smear', type=float, default=.26); A('--wave', type=float, default=.26)
o = a.parse_args(); RAW = os.environ.get('SOFT', '/work/crash/cache/soft_raw'); dx = o.dx / 1e3; XB, XR = ck.ZONE['butter'][1:3]; TL = 34.45
wp.init(); wp.config.quiet = True
G0 = np.array([.50, -1.27, -.03]); dim = tuple(int(np.ceil(k / dx)) for k in ((1.42, 2.54, 1.50))); print('grid', dim, np.prod(dim) / 1e6, 'M nodes')
z = np.load(f'{RAW}/part.npz'); x0, kind, sp = z['x0'], z['kind'], float(z['sp'])
tb, tr = (np.load(f'{RAW}/{k}_mesh.npz')['rest'] for k in ('butter', 'rubber'))
FV = 1.
if o.stage != 'butter' and os.path.exists(f'{RAW}/foam.npz'): zf = np.load(f'{RAW}/foam.npz'); x0 = np.concatenate([x0, zf['x0']]); kind = np.concatenate([kind, zf['kind']]); FV = float(zf['vol'])
if o.half: x0, kind = x0[x0[:, 1] < 0], kind[x0[:, 1] < 0]
if o.stage == 'back': k = kind >= 1; x0, kind = x0[k], kind[k]
n = len(x0); print(n, 'particles', len(tb), len(tr), 'mesh points'); rough = np.sin(x0 @ np.array([9., 7, 4]) + 1) * .5 + np.sin(x0 @ np.array([-5., 13, 8]) + 2) * .3 + np.sin(x0 @ np.array([3., -6, 17])) * .2
rough = rough * .6 + .4 * np.sin(x0 @ np.array([14., 4, 19]) + 3 * np.sin(x0[:, 2] * 5)); yld = o.by * (1 + .30 * rough)
X0 = wp.array(x0, dtype=wp.vec3); Kd = wp.array(kind, dtype=wp.int32); Y0 = wp.array(yld.astype(np.float32), dtype=float)
X = wp.array(x0 + np.array([ck.D(o.t0), 0, 0], np.float32), dtype=wp.vec3); V = wp.zeros(n, dtype=wp.vec3); Cm = wp.zeros(n, dtype=wp.mat33); B = wp.array(np.tile(np.eye(3, dtype=np.float32), (n, 1, 1)), dtype=wp.mat33); J = wp.ones(n, dtype=float); Al = wp.zeros(n, dtype=float)
gv = wp.zeros(dim, dtype=wp.vec4)
t0r = np.concatenate([tb, tr]); nb = len(tb); T0 = wp.array(t0r, dtype=wp.vec3); T = wp.array(t0r + np.array([ck.D(o.t0), 0, 0], np.float32), dtype=wp.vec3); TV = wp.zeros(len(t0r), dtype=wp.vec3); TK = wp.array((np.arange(len(t0r)) >= nb).astype(np.int32), dtype=wp.int32)

@wp.struct
class S:
    org: wp.vec3; dx: float; inv: float; dt: float; D0: float; D1: float; vd: float; free: float; loose: int; hold: float; wall: float; bmu: float; bk: float; bh: float; rmu: float; rk: float; fa: float; damp: float; XR: float; drive: float; front: float; fvel: float; fD: float; vis: float; push: float; wn: float; pf: float; fric: float; smear: float; fmu: float; fk: float; fv: float; fm: float
@wp.func
def rigid(p: wp.vec3, kd: int, s: S):
    """0 free, 1 moves with the whole car, 2 frozen butter, 3 rubber's front face led back"""
    if kd == 0:
        if s.loose == 0:
            if p[0] > s.free: return 1
            return 0
        return 2
    if s.loose == 0: return 1
    if p[0] > s.drive and p[2] < 0.80: return 1
    if p[0] < s.front: return 3
    return 0
@wp.func
def wq(f: wp.vec3): return wp.mat33(0.5 * (1.5 - f[0]) ** 2.0, 0.75 - (f[0] - 1.0) ** 2.0, 0.5 * (f[0] - 0.5) ** 2.0, 0.5 * (1.5 - f[1]) ** 2.0, 0.75 - (f[1] - 1.0) ** 2.0, 0.5 * (f[1] - 0.5) ** 2.0, 0.5 * (1.5 - f[2]) ** 2.0, 0.75 - (f[2] - 1.0) ** 2.0, 0.5 * (f[2] - 0.5) ** 2.0)
@wp.kernel
def p2g(s: S, x0: wp.array(dtype=wp.vec3), kd: wp.array(dtype=wp.int32), x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), C: wp.array(dtype=wp.mat33), b: wp.array(dtype=wp.mat33), J: wp.array(dtype=float), g: wp.array3d(dtype=wp.vec4)):
    p = wp.tid(); r = rigid(x0[p], kd[p], s); q = (x[p] - s.org) * s.inv; i = int(q[0] - 0.5); j = int(q[1] - 0.5); k = int(q[2] - 0.5)
    if i < 1 or j < 1 or k < 1 or i > g.shape[0] - 4 or j > g.shape[1] - 4 or k > g.shape[2] - 4: return
    w = wq(q - wp.vec3(float(i), float(j), float(k))); m = 1.0; vel = v[p]; A = C[p]; vol = 1.0
    if kd[p] == 2: m = s.fm; vol = s.fv
    if r == 1: m = 300.0; vel = wp.vec3(s.vd, 0.0, 0.0); A = wp.mat33(0.0)
    elif r == 2: m = 1.0 + 300.0 * s.hold; vel = vel * (1.0 - s.hold); A = A * (1.0 - s.hold)
    elif r == 3: m = 300.0
    if r == 0 and kd[p] == 0 and s.push > 0.0:
        c = x0[p]; near = 1.0 - wp.smoothstep(s.pf - 0.03, s.pf + 0.10, c[0]); near = near * wp.smoothstep(s.wall + 0.015, s.wall + 0.05, x[p][0])
        ph = wp.sin((c[0] - 3.80) * s.wn + 2.1 * wp.sin(c[2] * 5.0 + c[1] * 2.0 + 0.6 + c[0] * 1.5) + 0.8 * wp.sin(c[2] * 12.0 + c[1] * 5.0 + c[0] * 7.0 + 1.0)) * (1.0 + 0.75 * wp.sin(c[0] * 11.0 + c[2] * 7.0 + 2.0 + c[1] * 2.0)) * near * s.push * s.dt
        lip = s.dt * s.smear * (1.0 - wp.smoothstep(s.wall + 0.03, s.wall + 0.07, x[p][0])) * wp.max(0.0, 0.25 + wp.sin(c[2] * 9.0 + c[1] * 4.0 + 0.5)) * (1.0 - wp.smoothstep(s.pf - 0.10, s.pf + 0.02, c[0])); dy = wp.abs(x[p][1]) - wp.abs(c[1])
        if wp.abs(c[1]) <= 0.80: dy = x[p][2] - c[2]
        ph = (ph + lip) * (1.0 - wp.smoothstep(0.05, 0.13, dy))
        if wp.abs(c[1]) > 0.80: vel = vel + wp.vec3(0.0, wp.sign(c[1]) * ph, 0.0)
        elif c[2] > 0.84: vel = vel + wp.vec3(0.0, 0.0, ph)
    if r != 1 and not (r == 2 and s.hold >= 1.0):
        bb = b[p]; tr = (bb[0, 0] + bb[1, 1] + bb[2, 2]) / 3.0; I = wp.identity(n=3, dtype=float); Jp = J[p]
        mu = s.bmu; ka = s.bk
        if kd[p] == 1: mu = s.rmu; ka = s.rk
        if kd[p] == 2: mu = s.fmu; ka = s.fk
        tau = mu * (bb - tr * I) + 0.5 * ka * (Jp * Jp - 1.0) * I + s.vis * mu * 0.5 * (C[p] + wp.transpose(C[p]))
        A = A * m - tau * (vol * 4.0 * s.inv * s.inv * s.dt)
    else: A = A * m
    for a in range(3):
        for bq in range(3):
            for c in range(3):
                dp = (wp.vec3(float(i + a), float(j + bq), float(k + c)) - q) * s.dx; ww = w[0, a] * w[1, bq] * w[2, c]; mv = (vel * m + A @ dp) * ww
                wp.atomic_add(g, i + a, j + bq, k + c, wp.vec4(mv[0], mv[1], mv[2], m * ww))
@wp.kernel
def grid(s: S, g: wp.array3d(dtype=wp.vec4)):
    i, j, k = wp.tid(); a = g[i, j, k]
    if a[3] > 1.0e-6:
        v = wp.vec3(a[0], a[1], a[2]) / a[3] * (1.0 - s.damp * s.dt); X = s.org[0] + float(i) * s.dx; Z = s.org[2] + float(k) * s.dx
        if s.fa > 0.0 and X > s.wall: v = v - wp.vec3(s.fa * s.dt * wp.smoothstep(0.84, 1.0, Z), 0.0, 0.0)
        if X <= s.wall + 0.5 * s.dx:
            Y = s.org[1] + float(j) * s.dx; fr = s.fric * (1.0 + 0.85 * wp.sin(Y * 9.0 + 1.0 + 2.0 * wp.sin(Z * 4.0)) * wp.sin(Z * 10.0 + Y * 3.0)); vt = wp.sqrt(v[1] * v[1] + v[2] * v[2]) + 1.0e-9; kp = wp.max(0.0, 1.0 - fr * wp.max(-v[0], 0.0) / vt); v = wp.vec3(0.0, v[1] * kp, v[2] * kp)
        if Z <= 0.4 * s.dx and v[2] < 0.0: v = wp.vec3(v[0] * 0.98, v[1] * 0.98, 0.0)
        g[i, j, k] = wp.vec4(v[0], v[1], v[2], a[3])
@wp.kernel
def g2p(s: S, x0: wp.array(dtype=wp.vec3), kd: wp.array(dtype=wp.int32), yl: wp.array(dtype=float), x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), C: wp.array(dtype=wp.mat33), b: wp.array(dtype=wp.mat33), J: wp.array(dtype=float), al: wp.array(dtype=float), g: wp.array3d(dtype=wp.vec4)):
    p = wp.tid(); r = rigid(x0[p], kd[p], s)
    if r == 1: x[p] = x0[p] + wp.vec3(s.D1, 0.0, 0.0); v[p] = wp.vec3(s.vd, 0.0, 0.0); C[p] = wp.mat33(0.0); return
    if r == 2 and s.hold >= 1.0: v[p] = wp.vec3(0.0, 0.0, 0.0); return
    q = (x[p] - s.org) * s.inv; i = int(q[0] - 0.5); j = int(q[1] - 0.5); k = int(q[2] - 0.5)
    if i < 1 or j < 1 or k < 1 or i > g.shape[0] - 4 or j > g.shape[1] - 4 or k > g.shape[2] - 4: return
    w = wq(q - wp.vec3(float(i), float(j), float(k))); nv = wp.vec3(0.0, 0.0, 0.0); nc = wp.mat33(0.0)
    for a in range(3):
        for bq in range(3):
            for c in range(3):
                h = g[i + a, j + bq, k + c]; u = wp.vec3(h[0], h[1], h[2]) * (w[0, a] * w[1, bq] * w[2, c]); nv = nv + u; nc = nc + wp.outer(u, wp.vec3(float(i + a), float(j + bq), float(k + c)) - q)
    nc = nc * (4.0 * s.inv); f = wp.identity(n=3, dtype=float) + nc * s.dt; de = wp.determinant(f); Jn = J[p] * de; bb = (f @ b[p] @ wp.transpose(f)) * wp.pow(wp.max(de, 0.1), -2.0 / 3.0)
    if kd[p] == 0:
        Jn = wp.clamp(Jn, 0.7, 1.004); tr = (bb[0, 0] + bb[1, 1] + bb[2, 2]) / 3.0; I = wp.identity(n=3, dtype=float); d = bb - tr * I; nm = wp.sqrt(wp.ddot(d, d)) * s.bmu; ylim = 0.8165 * yl[p] * (1.0 + s.bh * wp.min(al[p], 2.0))
        if nm > ylim: al[p] = al[p] + (nm - ylim) / (2.0 * s.bmu) * 0.8165; bb = d * (ylim / nm) + tr * I; bb = bb * wp.pow(wp.max(wp.determinant(bb), 1.0e-3), -1.0 / 3.0)
    x[p] = x[p] + nv * s.dt; v[p] = nv; C[p] = nc; b[p] = bb; J[p] = Jn
@wp.kernel
def trace(s: S, near: wp.array(dtype=wp.int32), px0: wp.array(dtype=wp.vec3), px: wp.array(dtype=wp.vec3), pv: wp.array(dtype=wp.vec3), x0: wp.array(dtype=wp.vec3), kd: wp.array(dtype=wp.int32), x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), g: wp.array3d(dtype=wp.vec4)):
    p = wp.tid(); r = rigid(x0[p], kd[p], s)
    if r == 1: x[p] = x0[p] + wp.vec3(s.D1, 0.0, 0.0); v[p] = wp.vec3(s.vd, 0.0, 0.0); return
    if r == 2 and s.hold >= 1.0: return
    q = (x[p] - s.org) * s.inv; i = int(q[0] - 0.5); j = int(q[1] - 0.5); k = int(q[2] - 0.5)
    if i < 1 or j < 1 or k < 1 or i > g.shape[0] - 4 or j > g.shape[1] - 4 or k > g.shape[2] - 4: return
    w = wq(q - wp.vec3(float(i), float(j), float(k))); nv = wp.vec3(0.0, 0.0, 0.0); ws = 0.0
    for a in range(3):
        for bq in range(3):
            for c in range(3):
                h = g[i + a, j + bq, k + c]
                if h[3] > 2.0e-2: ww = w[0, a] * w[1, bq] * w[2, c]; nv = nv + wp.vec3(h[0], h[1], h[2]) * ww; ws = ws + ww
    c = near[p]; e = px[c] + (x0[p] - px0[c]) - x[p]; far = wp.length(e)
    if ws > 0.05: nv = nv / ws
    else: nv = pv[c] + e * 8.0
    if far > 0.03: nv = nv + e * ((far - 0.03) / far * 20.0)
    v[p] = nv; x[p] = x[p] + nv * s.dt
@wp.kernel
def lead(s: S, x0: wp.array(dtype=wp.vec3), x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3)):
    p = wp.tid()
    if x0[p][0] < s.front: k = 1.0 - wp.exp(-s.dt / s.fD); w = (x0[p] + wp.vec3(s.fvel, 0.0, 0.0) - x[p]) * (k / s.dt); v[p] = w

s = S(); s.org = wp.vec3(*G0); s.dx = dx; s.inv = 1 / dx; s.bmu, s.bk, s.bh, s.rmu, s.rk, s.damp = o.bmu, o.bk, o.bh, o.rmu, o.rk, o.damp; s.XR = XR; s.drive = 5.64; s.front = 0; s.fD = 1.; s.vis = 0.; s.push = o.push; s.fric = o.mu; s.smear = o.smear; s.fmu = o.fmu; s.fk = o.fk; s.fv = FV; s.fm = FV * .4; s.wn = 2 * np.pi / o.wave
cp = max((o.bk + 4 / 3 * o.bmu) ** .5, (o.rk + 4 / 3 * o.rmu * 1.6) ** .5)
if o.stage != 'butter': cp = max((o.rk + 4 / 3 * o.rmu * 2) ** .5, (o.bk + 4 / 3 * o.bmu) ** .5 if o.stage == 'squash' else 0)
t0, t1 = dict(butter=(o.t0, TL), squash=(TL, 40.), back=(40., 42.7))[o.stage]; t1 = o.t1 or t1
if o.stage != 'butter':
    c = np.load(f'{RAW}/{"A" if o.stage == "squash" else "B"}{o.tag}.npz'); k = c['kind'] >= 1 if o.stage == 'back' else slice(None); ex = 0 if o.stage == 'back' else n - len(c['kind'])
    for arr, nm in ((X, 'x'), (V, 'v'), (Cm, 'C'), (B, 'b'), (J, 'J'), (Al, 'al')): arr.assign(c[nm][k] if not ex else np.concatenate([c[nm], {'x': x0[-ex:] + np.array([float(ck.D(TL)), 0, 0], np.float32), 'v': np.zeros((ex, 3), np.float32), 'C': np.zeros((ex, 3, 3), np.float32), 'b': np.tile(np.eye(3, dtype=np.float32), (ex, 1, 1)), 'J': np.ones(ex, np.float32), 'al': np.zeros(ex, np.float32)}[nm].astype(np.float32)]))
    T.assign(c['tx']); TV.assign(c['tv'])
    if o.stage == 'back': m = len(tr); T, TV, T0, TK = T[nb:], TV[nb:], T0[nb:], TK[nb:]
from scipy.spatial import cKDTree
TN = T0.numpy(); kt = TK.numpy(); nn = np.zeros(len(TN), np.int32)
for q in (0, 1):
    ip = np.nonzero(kind == q)[0]; it = np.nonzero(kt == q)[0]
    if len(it): nn[it] = ip[cKDTree(x0[ip]).query(TN[it], workers=8)[1]]
TN = wp.array(nn, dtype=wp.int32)
FR = np.arange(int(round(28.0 * 30)), int(round(42.7 * 30)) + 1) / 30.; FR = FR[(FR > t0 - 1e-6) & (FR <= t1 + 1e-6)]; NT = len(T)
out = np.lib.format.open_memmap(f'{RAW}/{o.stage}{o.tag}.npy', 'w+', np.float32, (len(FR), NT, 3)); np.save(f'{RAW}/{o.stage}{o.tag}_t.npy', FR)
order0 = x0[:, 0]; order0 = np.maximum.accumulate(order0); tim = time.time(); t = t0; step = 0; fi = 0
if abs(FR[0] - t) < 1e-6: out[0] = T.numpy(); fi = 1
stops = list(FR[fi:]) + ([t1] if t1 - FR[-1] > 1e-6 else [])
for tf in stops:
    ns = int(np.ceil((tf - t) * cp / (o.cfl * dx))); dt = (tf - t) / ns
    for _ in range(ns):
        d0, d1 = float(ck.D(t)), float(ck.D(t + dt)); trem = 0.
        if 38.8 < t < 40.6: g = lambda u: .0035 * np.sin(2 * np.pi * 6.5 * (u - 38.8)) * ck.smooth((u - 38.8) / .8) * (1 - ck.smooth((u - 40.) / .5)); d0 += float(g(t)); d1 += float(g(t + dt))
        s.dt, s.D0, s.D1, s.vd = dt, d0, d1, (d1 - d0) / dt; s.wall = float(ck.pile(t)) if t < 28.5 else float(ck.pile(28.5)); s.free = float(ck.crush(t)) + o.margin * float(ck.smooth((t - 27.6) / .9)); s.pf = float(ck.crush(t)); s.loose = int(o.stage != 'butter'); s.hold = float(np.clip(1 - np.exp(-dt / .12) if t < 35.1 else 1, 0, 1)) if o.stage == 'squash' else 0.
        s.fa = o.fin * float(ck.smooth((t - 35.2) / 1.6) * (1 - ck.smooth((t - 39.9) / .4))) if o.stage != 'butter' else 0.
        m = n
        if o.stage == 'butter': m = int(np.searchsorted(order0, s.free + 4 * dx + .01))
        if o.stage == 'back' and t > 40.25: s.front = XR + .02; s.fvel = float(Db(t)); s.fD = max(.25 * (1 - (t - 40.25) / .7), .012)
        gv.zero_(); wp.launch(p2g, m, [s, X0, Kd, X, V, Cm, B, J, gv]) if s.front == 0 else (wp.launch(lead, m, [s, X0, X, V]), wp.launch(p2g, m, [s, X0, Kd, X, V, Cm, B, J, gv]))
        wp.launch(grid, dim, [s, gv]); wp.launch(g2p, m, [s, X0, Kd, Y0, X, V, Cm, B, J, Al, gv]); wp.launch(trace, NT, [s, TN, X0, X, V, T0, TK, T, TV, gv]); t += dt; step += 1
    t = tf
    if fi < len(FR): out[fi] = T.numpy(); fi += 1
    if fi % 15 == 0: v = V.numpy()[:m:97]; xx = X.numpy()[:m:97]; print(f't {t:.2f} step {step} {time.time() - tim:.0f} s active {m} vmax {np.abs(v).max():.2f} x {xx.min(0).round(3)} {xx.max(0).round(3)} J {J.numpy()[:m:97].min():.2f} finite {np.isfinite(xx).all()}', flush=True)
out.flush()
if o.stage == 'butter':   # whatever still stood behind the front starts from its rigid place
    x = X.numpy(); r = x0[:, 0] > s.free; x[r] = x0[r] + np.array([float(ck.D(t)), 0, 0]); X.assign(x)
if o.stage != 'back' and not o.half: np.savez(f'{RAW}/{"A" if o.stage == "butter" else "B"}{o.tag}.npz', kind=kind, x=X.numpy(), v=V.numpy(), C=Cm.numpy(), b=B.numpy(), J=J.numpy(), al=Al.numpy(), tx=T.numpy(), tv=TV.numpy())
print(o.stage, 'done', step, 'steps', round(time.time() - tim), 's')
