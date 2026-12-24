"""Explicit crash solver (like real crash-test software): thin steel shells in real units and real seconds on the graphics card.
Constant-strain triangles with plastic flow, plastic hinges on every edge, contact between all layers, wall, floor, breaking welds.
sim_<name>.npz -> cache/steel/raw_<name>/ (x.npy, dmg.npy, t.npy).    sim.py <name> [t_end film s] [key=value ...]"""
import sys, os, pickle, time, numpy as np, warp as wp
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../src'); import clock as ck
from scipy.spatial import cKDTree
name = sys.argv[1]; args = [a for a in sys.argv[2:] if '=' not in a]; opt = dict(E=30e9, dt=2e-6, M=.25, sy=230e6, hard=900e6, mu=.25, slack=.05, gam=4., Mh=.5, hh=1.25, sh=.10, bh=1.2, air=2500., rc=.0033, out=name); opt.update({k: (v if k == 'out' else float(v)) for k, v in (a.split('=') for a in sys.argv[2:] if '=' in a)})
XC = ck.ZONE['steel'][2]; T0, T1 = 1.5, float(args[0]) if args else 12.5; SL = ck.SLOW; dt = opt['dt']; TW = 10.6     # wheels are pushed until TW
OUT = f"/dev/shm/crash_steel/raw_{opt['out']}"; os.makedirs(OUT, exist_ok=True); LN = f"{H}/../cache/steel_raw/raw_{opt['out']}"; os.makedirs(os.path.dirname(LN), exist_ok=True); os.path.lexists(LN) or os.symlink(OUT, LN)
import shutil; [shutil.copy(f'{H}/sim_{name}.{e}', f'{OUT}/sim.{e}') for e in ('npz', 'pkl')]
d = np.load(f'{H}/sim_{name}.npz'); I = pickle.load(open(f'{H}/sim_{name}.pkl', 'rb')); info = I['info']; V, F, vp, tp = d['V'], d['F'].astype(np.int32), d['vp'], d['tp']; n, m = len(V), len(F); rng = np.random.default_rng(5)
film = np.r_[np.arange(1.4, 11.0001, 1 / 30), np.arange(11 + 1 / 15, 12.5001, 1 / 15)]; film = film[film <= T1 + 1e-6]
# ---- materials
isw = np.array([q['mover'].startswith('wheel_F') for q in info]); mt = [q['mat'] if isinstance(q['mat'], str) else q['main'] for q in info]; ist = np.array([a in ('tire', 'whitewall') for a in mt]); g = np.array([q['g'] for q in info]); rub = ist[tp]
k = rng.normal(size=(60, 3)) * 2 * np.pi / .16; ph = rng.uniform(0, 6.28, 60); nz = np.cos(V @ k.T + ph).mean(1) * np.sqrt(120) / 2; nz = np.clip(nz, -2, 2)       # smooth irregularities: where the first buckles start
g = g * np.where(['hood' in (q['name'] + str(q['group'])).lower() for q in info], opt['hh'], 1); h = g[tp] * (1 + .10 * nz[F].mean(1) * ~rub); E = np.where(rub, 2e7, opt['E']); sy = np.where(rub, 1e12, opt['sy']); rho = np.where(rub, 1100, 7850.)
sy = np.where(~rub & np.array(['bumper' in (q['name'] + str(q['group'])).lower() or 'rail' in q['name'].lower() for q in info])[tp], 300e6, sy)
glass = np.array([bool(q.get('glass')) for q in info]); sy = np.where(glass[tp], 1e12, sy); rho = np.where(glass[tp], 2500, rho)
e1, e2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; l1 = np.linalg.norm(e1, axis=1); a = e1 / l1[:, None]; px = (e2 * a).sum(1); py = np.linalg.norm(e2 - px[:, None] * a, axis=1); A = l1 * py / 2
Dmi = np.zeros((m, 2, 2)); Dmi[:, 0, 0] = 1 / l1; Dmi[:, 0, 1] = -px / (l1 * py); Dmi[:, 1, 1] = 1 / py
mass = np.zeros(n); [np.add.at(mass, F[:, j], rho * h * A / 3) for j in range(3)]
g1, g2 = Dmi[:, 0], Dmi[:, 1]; g0 = -(g1 + g2); K = np.zeros(n); [np.add.at(K, F[:, j], 1.1 * E * h * A * (gg ** 2).sum(1)) for j, gg in enumerate((g0, g1, g2))]
scale = lambda K: 1.5 * dt * dt * K
need = scale(K); print(f'{n} points, {m} triangles, mass {mass.sum():.0f} kg, scaled up by {(np.maximum(mass, need).sum() / mass.sum() - 1) * 100:.0f} %'); mass = np.maximum(mass, need)
mass = np.maximum(mass, np.percentile(mass, 5))
# ---- hinges
ed = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); opp = np.r_[F[:, 2], F[:, 0], F[:, 1]]; tri = np.tile(np.arange(m), 3); key = ed[:, 0].astype(np.int64) * n + ed[:, 1]; o = np.argsort(key, kind='stable'); s = key[o]; i = np.flatnonzero((s[1:] == s[:-1]) & np.r_[True, s[1:-1] != s[:-2]] & np.r_[s[2:] != s[1:-1], True]); p, q = o[i], o[i + 1]
# the first triangle of a pair must contain the edge in the order (a, b)
ta = tri[p]; ea = ed[p]; dirn = np.array([(F[ta, j] == ea[:, 0]) & (F[ta, (j + 1) % 3] == ea[:, 1]) for j in range(3)]).any(0); hi = np.stack([ea[:, 0], ea[:, 1], np.where(dirn, opp[p], opp[q]), np.where(dirn, opp[q], opp[p])], 1).astype(np.int32)
hl = np.linalg.norm(V[hi[:, 0]] - V[hi[:, 1]], axis=1); hh = (h[ta] + h[tri[q]]) / 2; Dv = E[ta] * hh ** 3 / 12 / .91; hk = Dv * 3 * hl ** 2 / (A[ta] + A[tri[q]]) * 2; hm = np.where(rub[ta], 1e9, sy[ta] * hh ** 2 / 4 * hl)
hm = np.where(rub[ta], hk * 1.0, hm)
for a_, w_ in ((hi[:, 2], ta), (hi[:, 3], ta)):      # bending of narrow triangles must stay stable too
    na = np.linalg.norm(np.cross(V[hi[:, 1]] - V[hi[:, 0]], V[a_] - V[hi[:, 0]]), axis=1); gg = hk * (hl / np.maximum(na, 1.7e-5)) ** 2; [np.add.at(K, c_, gg) for c_ in (a_, hi[:, 0], hi[:, 1])]
m0 = mass.sum(); mass = np.maximum(mass, scale(K)); print(f'with bending: mass {mass.sum():.0f} kg (was {m0:.0f})')
# ---- when each point is let go
hood = np.array(['hood' in (q['name'] + str(q['group'])).lower() for q in info])[vp]
mg = np.where(hood, np.minimum(opt['Mh'], .96 * np.maximum(XC - V[:, 0], 0)), np.minimum(opt['M'], .9 * np.maximum(XC - V[:, 0], 0))); tt = np.linspace(1.5, ck.ZONE['steel'][4], 4000); rel = np.interp(V[:, 0] - mg, ck.crush(tt), tt); vw = isw[vp]; rel[vw] = 0
# ---- welds between parts
name_ = [(q['name'] + ' ' + str(q['group'])).lower() for q in info]; ti, tj = [], []; tree = cKDTree(V); st = ~vw
cand = rng.permutation(np.flatnonzero(st)); near = tree.query_ball_point(V[cand], .016, workers=8); used = []; pair = {}
for c, nb in zip(cand, near):
    nb = np.array(nb); nb = nb[(vp[nb] != vp[c]) & st[nb]]
    if len(nb) == 0: continue
    j = nb[np.argmin(((V[nb] - V[c]) ** 2).sum(1))]; k = (min(vp[c], vp[j]), max(vp[c], vp[j])); hood = ('hood' in name_[vp[c]]) != ('hood' in name_[vp[j]])
    L = pair.setdefault(k, [])
    if all(((V[c] - V[b]) ** 2).sum() > (.30 if hood else .012 if glass[vp[c]] else .045) ** 2 for b in L): L.append(c); ti.append(c); tj.append(j)
ti, tj = np.array(ti, np.int32), np.array(tj, np.int32); tl = np.maximum(np.linalg.norm(V[ti] - V[tj], axis=1), .001); print(len(ti), 'welds,', len(hi), 'hinges')
# ---- wheels: pose of the rim over time. The tread meets the pile, the wheel turns outwards until it lies flat against the wreck
ft = np.arange(1.0, T1 + .2, .005); R, W, J, SQ = .362, .105, .045, .035; Xf = .86 + ck.D(ft); end = W + J + .02; Xh = np.maximum(Xf, end); w = .03; Xh = end + w * np.log1p(np.exp((Xf - end) / w))
phg = np.linspace(0, np.radians(84), 400); ext = R * np.cos(phg) + W * np.sin(phg) + J - SQ * np.cos(phg); imax = ext.argmax(); yaw = np.interp(-Xh, -ext[imax:], phg[imax:], left=0); ks = np.exp(-.5 * (np.arange(-120, 121) * .005 / .22) ** 2); ks /= ks.sum(); yaw = np.convolve(np.pad(yaw, 120, mode='edge'), ks, 'valid'); yf = yaw / phg[-1]
def pose(t, s):
    """rotation and place of a front wheel at film time t; s = -1 driver's side"""
    y, f = np.interp(t, ft, yaw), np.interp(t, ft, yf); c, si = np.cos(y), np.sin(y); r = s * .16 * f; Rz = np.array([[c, si * s, 0], [-si * s, c, 0], [0, 0, 1.]]); Rx = np.array([[1, 0, 0], [0, np.cos(r), -np.sin(r)], [0, np.sin(r), np.cos(r)]]); return Rz @ Rx, np.array([np.interp(t, ft, Xh), s * (.775 + .10 * f), .355 + .03 * f])
wkind = np.zeros(n, np.int32); side = np.where(V[:, 1] < 0, 1, 2); wkind[vw] = side[vw]; loc = V - np.stack([np.full(n, .86), np.where(V[:, 1] < 0, -.775, .775), np.full(n, .355)], 1); rad = np.hypot(loc[:, 0], loc[:, 2]); soft = ist[vp] & (rad > .235)
wk = np.where(soft, opt['air'] * (mass / 5e-4), 2e5) * vw      # air spring of the tire; stiff hold of the rim
NS = int(round((T1 - T0) * SL / dt)); st_t = T0 + np.arange(NS + 60) * dt / SL; Dx = np.interp(st_t, ft, ck.D(ft)); Vx = np.gradient(Dx, dt); lim = np.where(st_t < 8, ck.pile(st_t), 0); P8 = float(ck.pile(8.0)); lim = P8 - .02 * np.log1p(np.exp((P8 - ck.pile(st_t)) / .02)); lim = np.where(st_t > 8, np.maximum(lim, P8 - .012), lim) + opt['slack'] * (1 - .6 * ck.smooth((st_t - 5) / 4))
gam = opt['gam'] + 60 * ck.smooth((st_t - 8.2) / 2) + 900 * ck.smooth((st_t - 10.8) / 1.2)
rcv = np.where(ist[vp], .0045, opt['rc'])
wp.init(); dev = wp.get_device('cuda:0')
A_ = lambda x, ty: wp.array(x, dtype=ty, device=dev)
x = A_(V.astype(np.float32), wp.vec3); x0 = A_(V.astype(np.float32), wp.vec3); v = A_(np.tile([Vx[0], 0, 0], (n, 1)).astype(np.float32), wp.vec3); err = wp.zeros(n, dtype=wp.vec3, device=dev); f = wp.zeros(n, dtype=wp.vec3, device=dev)
im = A_((1 / mass).astype(np.float32), float); relS = A_(np.round((rel - T0) * SL / dt).astype(np.int32), int); rc = A_(rcv.astype(np.float32), float); wkd = A_(wkind, int); wks = A_(wk.astype(np.float32), float); lc = A_(loc.astype(np.float32), wp.vec3); slk = A_(np.where(hood, opt['sh'], 0).astype(np.float32), float)
Fi = A_(F, wp.vec3i); Di = A_(Dmi.astype(np.float32), wp.mat22); Ah = A_((A * h).astype(np.float32), float); Ey = A_(E.astype(np.float32), float); Sy = A_(sy.astype(np.float32), float); Fp = A_(np.tile(np.eye(2), (m, 1, 1)).astype(np.float32), wp.mat22); ep = wp.zeros(m, dtype=float, device=dev); Eo = wp.zeros(m, dtype=wp.vec3, device=dev)
Hi = A_(hi, wp.vec4i); Hk = A_(hk.astype(np.float32), float); Hm = A_(hm.astype(np.float32), float); th = wp.zeros(len(hi), dtype=float, device=dev); tp_ = wp.zeros(len(hi), dtype=float, device=dev); tr = wp.zeros(len(hi), dtype=float, device=dev); hac = wp.zeros(len(hi), dtype=float, device=dev)
Ti, Tj, Tl = A_(ti, int), A_(tj, int), A_(tl.astype(np.float32), float); Tb = A_(np.ones(len(ti), np.int32), int); Tm = A_(np.where(glass[vp[ti]] | glass[vp[tj]], .0012, .010).astype(np.float32), float)
KN = 56; nl = wp.zeros((n, KN), dtype=int, device=dev); nc = wp.zeros(n, dtype=int, device=dev)
step = wp.zeros(1, dtype=int, device=dev); aD, aV, aL, aG = [A_(a.astype(np.float32), float) for a in (Dx, Vx, lim, gam)]
PR = np.array([[np.r_[pose(t, s)[0].ravel(), pose(t, s)[1]] for t in st_t[::50]] for s in (-1, 1)]); pr = A_(PR.astype(np.float32), float); DT, MU, HARD, BH = dt, opt['mu'], opt['hard'], opt['bh']

@wp.func
def dihedral(a: wp.vec3, b: wp.vec3, c: wp.vec3, d: wp.vec3):
    e = b - a; n1 = wp.cross(e, c - a); n2 = wp.cross(d - a, e); return wp.atan2(wp.dot(wp.cross(n1, n2), wp.normalize(e)), wp.dot(n1, n2))
@wp.kernel
def hinge0(x: wp.array(dtype=wp.vec3), H: wp.array(dtype=wp.vec4i), th: wp.array(dtype=float), tp: wp.array(dtype=float), tr: wp.array(dtype=float)):
    i = wp.tid(); h = H[i]; a = dihedral(x[h[0]], x[h[1]], x[h[2]], x[h[3]]); th[i] = a; tp[i] = a; tr[i] = a
@wp.kernel
def hinges(x: wp.array(dtype=wp.vec3), H: wp.array(dtype=wp.vec4i), k: wp.array(dtype=float), mp: wp.array(dtype=float), th: wp.array(dtype=float), tp: wp.array(dtype=float), acc: wp.array(dtype=float), f: wp.array(dtype=wp.vec3)):
    i = wp.tid(); h = H[i]; a = x[h[0]]; b = x[h[1]]; c = x[h[2]]; d = x[h[3]]; e = b - a; el2 = wp.max(wp.dot(e, e), 1.0e-6); el = wp.sqrt(el2); n1 = wp.cross(e, c - a); n2 = wp.cross(d - a, e)
    t = wp.atan2(wp.dot(wp.cross(n1, n2), e) / el, wp.dot(n1, n2)); dl = t - th[i]; dl = dl - 6.2831853 * wp.round(dl / 6.2831853); t = th[i] + dl; th[i] = t
    M = k[i] * (t - tp[i]); my = mp[i] * (1.0 + BH * wp.min(acc[i], 2.0))
    if wp.abs(M) > my:
        q = t - wp.sign(M) * my / k[i]; acc[i] = acc[i] + wp.abs(q - tp[i]); tp[i] = q; M = wp.sign(M) * my
    M = M + wp.clamp(k[i] * dl * 0.5, -my, my)
    M = wp.clamp(M, -2.0 * my, 2.0 * my)
    nn1 = wp.max(wp.dot(n1, n1), 3.0e-10); nn2 = wp.max(wp.dot(n2, n2), 3.0e-10); g2 = -(el / nn1) * n1; g3 = -(el / nn2) * n2; s2 = wp.clamp(wp.dot(c - a, e) / el2, -1.0, 2.0); s3 = wp.clamp(wp.dot(d - a, e) / el2, -1.0, 2.0)
    wp.atomic_sub(f, h[2], M * g2); wp.atomic_sub(f, h[3], M * g3); wp.atomic_add(f, h[0], M * ((1.0 - s2) * g2 + (1.0 - s3) * g3)); wp.atomic_add(f, h[1], M * (s2 * g2 + s3 * g3))
@wp.kernel
def tris(x: wp.array(dtype=wp.vec3), F: wp.array(dtype=wp.vec3i), Di: wp.array(dtype=wp.mat22), Ah: wp.array(dtype=float), Ey: wp.array(dtype=float), Sy: wp.array(dtype=float), Fp: wp.array(dtype=wp.mat22), ep: wp.array(dtype=float), Eo: wp.array(dtype=wp.vec3), f: wp.array(dtype=wp.vec3)):
    i = wp.tid(); t = F[i]; a = x[t[0]]; d1 = x[t[1]] - a; d2 = x[t[2]] - a; B = Di[i] * Fp[i]; f1 = d1 * B[0, 0] + d2 * B[1, 0]; f2 = d1 * B[0, 1] + d2 * B[1, 1]
    e = wp.vec3(0.5 * (wp.dot(f1, f1) - 1.0), 0.5 * (wp.dot(f2, f2) - 1.0), 0.5 * wp.dot(f1, f2)); c = Ey[i] / 0.91
    s1 = c * (e[0] + 0.3 * e[1]); s2 = c * (e[1] + 0.3 * e[0]); s3 = c * 0.7 * e[2]; vm = wp.sqrt(wp.max(s1 * s1 + s2 * s2 - s1 * s2 + 3.0 * s3 * s3, 1.0e-6)); y = Sy[i] + HARD * wp.min(ep[i], 0.5)
    ev = e - Eo[i]
    if vm > y:
        r = y / vm; de = (1.0 - r) * e; q = wp.max(1.0, wp.length(de) / 0.05); de = de / q; Fn = Fp[i] * wp.mat22(1.0 - de[0], -de[2], -de[2], 1.0 - de[1]); dd = wp.determinant(Fn)
        if dd > 0.35 and dd < 2.5 and wp.ddot(Fn, Fn) < 9.0: Fp[i] = Fn
        ep[i] = ep[i] + wp.length(de) * 1.2; e = e * r; s1 = s1 * r; s2 = s2 * r; s3 = s3 * r
    Eo[i] = e; vis = 0.25; cap = 0.5 * wp.min(y, 1.0e9); v1 = wp.clamp(vis * c * (ev[0] + 0.3 * ev[1]), -cap, cap); v2 = wp.clamp(vis * c * (ev[1] + 0.3 * ev[0]), -cap, cap); v3 = wp.clamp(vis * c * 0.7 * ev[2], -cap, cap); s1 += v1; s2 += v2; s3 += v3
    p1 = f1 * s1 + f2 * s3; p2 = f1 * s3 + f2 * s2; w = Ah[i]; g1 = -w * (p1 * B[0, 0] + p2 * B[0, 1]); g2 = -w * (p1 * B[1, 0] + p2 * B[1, 1])
    wp.atomic_add(f, t[1], g1); wp.atomic_add(f, t[2], g2); wp.atomic_sub(f, t[0], g1 + g2)
@wp.kernel
def neigh(g: wp.uint64, x: wp.array(dtype=wp.vec3), x0: wp.array(dtype=wp.vec3), rc: wp.array(dtype=float), wk: wp.array(dtype=int), nl: wp.array2d(dtype=int), nc: wp.array(dtype=int), rad: float):
    i = wp.tid(); a = x[i]; c = int(0)
    for j in wp.hash_grid_query(g, a, rad):
        if j != i and c < 56:
            r = rc[i] + rc[j]
            if wp.length(x[j] - a) < r + 0.002 and not (wk[i] > 0 and wk[i] == wk[j]):
                nl[i, c] = j; c += 1
    nc[i] = c
@wp.kernel
def contact(x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), x0: wp.array(dtype=wp.vec3), rc: wp.array(dtype=float), im: wp.array(dtype=float), nl: wp.array2d(dtype=int), nc: wp.array(dtype=int), f: wp.array(dtype=wp.vec3)):
    i = wp.tid(); a = x[i]; F = wp.vec3(0.0)
    for q in range(nc[i]):
        j = nl[i, q]; d = a - x[j]; r = rc[i] + rc[j]; l2 = wp.dot(d, d)
        if l2 < r * r:
            r = wp.min(r, 0.93 * wp.length(x0[i] - x0[j])); l = wp.sqrt(l2) + 1.0e-7
            if l < r:
                n = d / l; mr = 1.0 / (im[i] + im[j]); k = 0.10 * mr / (DT * DT); dv = v[i] - v[j]; vn = wp.dot(dv, n); fn = wp.max(k * wp.min(r - l, 0.003) - 0.12 * mr / DT * vn, 0.0); vt = dv - vn * n; F += fn * n - vt * wp.min(0.1 * mr / DT, MU * fn / (wp.length(vt) + 1.0e-4))
    wp.atomic_add(f, i, F)
@wp.kernel
def welds(x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), im: wp.array(dtype=float), I: wp.array(dtype=int), J: wp.array(dtype=int), L: wp.array(dtype=float), mx: wp.array(dtype=float), on: wp.array(dtype=int), f: wp.array(dtype=wp.vec3)):
    i = wp.tid()
    if on[i] == 0: return
    a = I[i]; b = J[i]; d = x[a] - x[b]; l = wp.length(d) + 1.0e-7; n = d / l; mr = 1.0 / (im[a] + im[b]); p = 0.08 * mr / (DT * DT) * wp.min(l - L[i], 0.004) + 0.1 * mr / DT * wp.dot(v[a] - v[b], n)
    if l - L[i] > mx[i]: on[i] = 0; return
    wp.atomic_sub(f, a, p * n); wp.atomic_add(f, b, p * n)
@wp.kernel
def move(x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), err: wp.array(dtype=wp.vec3), x0: wp.array(dtype=wp.vec3), f: wp.array(dtype=wp.vec3), im: wp.array(dtype=float), rel: wp.array(dtype=int), rc: wp.array(dtype=float), wk: wp.array(dtype=int), ks: wp.array(dtype=float), slk: wp.array(dtype=float), lc: wp.array(dtype=wp.vec3), pr: wp.array3d(dtype=float), aD: wp.array(dtype=float), aV: wp.array(dtype=float), aL: wp.array(dtype=float), aG: wp.array(dtype=float), step: wp.array(dtype=int)):
    i = wp.tid(); s = step[0]; F = f[i]; f[i] = wp.vec3(0.0); m = 1.0 / im[i]
    if wk[i] == 0 and s < rel[i]:
        x[i] = x0[i] + wp.vec3(aD[s], 0.0, 0.0); v[i] = wp.vec3(aV[s], 0.0, 0.0); return
    p = x[i]; u = v[i]
    if wk[i] > 0:
        w = wk[i] - 1; b = s // 50; q = float(s % 50) / 50.0; l = lc[i]; t = wp.vec3(0.0); t2 = wp.vec3(0.0)
        for r in range(3):
            t[r] = pr[w, b, 3 * r] * l[0] + pr[w, b, 3 * r + 1] * l[1] + pr[w, b, 3 * r + 2] * l[2] + pr[w, b, 9 + r]; t2[r] = pr[w, b + 1, 3 * r] * l[0] + pr[w, b + 1, 3 * r + 1] * l[1] + pr[w, b + 1, 3 * r + 2] * l[2] + pr[w, b + 1, 9 + r]
        tv = (t2 - t) / (50.0 * DT); t = t + (t2 - t) * q; F += ks[i] * (t - p) + (3.0 if ks[i] < 1.0e5 else 0.7) * wp.sqrt(ks[i] * m) * (tv - u)
    k = 0.12 * m / (DT * DT); g = rc[i] - p[0]
    if g > 0.0:
        fn = wp.max(k * wp.min(g, 0.004) - 0.2 * m / DT * u[0], 0.0); vt = wp.vec3(0.0, u[1], u[2]); F += wp.vec3(fn, 0.0, 0.0) - vt * wp.min(0.15 * m / DT, 0.35 * fn / (wp.length(vt) + 1.0e-4))
    g = rc[i] - p[2]
    if g > 0.0: F += wp.vec3(-0.02 * m / DT * u[0], -0.02 * m / DT * u[1], wp.max(k * wp.min(g, 0.004) - 0.2 * m / DT * u[2], 0.0))
    if wk[i] == 0:
        g = p[0] - aL[s] - slk[i]
        if g > 0.0: F += wp.vec3(-m * wp.min(4.0e6 * g, 6.0e4) - 3000.0 * m * wp.max(u[0], 0.0), 0.0, 0.0)
    u = (u + F * im[i] * DT) * (1.0 - aG[s] * DT) - wp.vec3(0.0, 0.0, 9.81 * DT); sp = wp.length(u)
    if sp > 45.0: u = u * (45.0 / sp)
    v[i] = u; y = u * DT - err[i]; z = p + y; err[i] = (z - p) - y; x[i] = z
@wp.kernel
def tick(step: wp.array(dtype=int)): step[0] = step[0] + 1
wp.launch(hinge0, len(hi), [x0, Hi, th, tp_, tr], device=dev); grid = wp.HashGrid(192, 128, 128, device=dev); Rq = float(2 * rcv.max() + .002); B = 20
def block():
    for _ in range(B):
        wp.launch(tris, m, [x, Fi, Di, Ah, Ey, Sy, Fp, ep, Eo, f], device=dev); wp.launch(hinges, len(hi), [x, Hi, Hk, Hm, th, tp_, hac, f], device=dev); wp.launch(contact, n, [x, v, x0, rc, im, nl, nc, f], device=dev)
        if len(ti): wp.launch(welds, len(ti), [x, v, im, Ti, Tj, Tl, Tm, Tb, f], device=dev)
        wp.launch(move, n, [x, v, err, x0, f, im, relS, rc, wkd, wks, slk, lc, pr, aD, aV, aL, aG, step], device=dev); wp.launch(tick, 1, [step], device=dev)
grid.build(x, Rq); wp.launch(neigh, n, [grid.id, x, x0, rc, wkd, nl, nc, Rq], device=dev)
with wp.ScopedCapture(device=dev) as cap: block()
wp.launch(hinge0, len(hi), [x0, Hi, th, tp_, tr], device=dev)
X = np.lib.format.open_memmap(OUT + '/x.npy', 'w+', np.float32, (len(film), n, 3)); DM = np.lib.format.open_memmap(OUT + '/dmg.npy', 'w+', np.uint8, (len(film), n)); tcount = np.maximum(np.bincount(F.ravel(), minlength=n), 1); w0 = time.time(); done = 0
def damage():
    a = ep.numpy(); b = hac.numpy(); dA = np.zeros(n); [np.add.at(dA, F[:, j], a) for j in range(3)]; dB = np.zeros(n); np.maximum.at(dB, hi[:, 0], b); np.maximum.at(dB, hi[:, 1], b); return np.clip((dA / tcount * 1.2 + dB * .45) * 255, 0, 255).astype(np.uint8)
for k, t in enumerate(film):
    if t <= T0: X[k] = V + [float(ck.D(t)), 0, 0]; DM[k] = 0; continue
    tgt = int((t - T0) * SL / dt)
    while done < tgt:
        if done % B == 0: grid.build(x, Rq); wp.launch(neigh, n, [grid.id, x, x0, rc, wkd, nl, nc, Rq], device=dev)
        wp.capture_launch(cap.graph); done += B
    y = x.numpy(); X[k] = y; DM[k] = damage()
    if k % 10 == 0 or not np.isfinite(y).all(): u = v.numpy(); sp = np.linalg.norm(u, axis=1); fr = rel < t; print(f't {t:.2f} step {done} {time.time() - w0:.0f} s  minX {y[:, 0].min() * 1000:.1f} mm  fast {np.percentile(sp, 99):.0f} m/s  maxX of let go {np.percentile(y[fr & ~vw, 0], 99) if fr.any() else 0:.3f} pile {float(ck.pile(t)):.3f}  welds {Tb.numpy().sum()}  ep99 {np.percentile(ep.numpy(), 99):.2f} neigh {nc.numpy().max()}', flush=True)
    if not np.isfinite(y).all(): print('BLEW UP'); break
np.save(OUT + '/t.npy', film); print('done', time.time() - w0)
