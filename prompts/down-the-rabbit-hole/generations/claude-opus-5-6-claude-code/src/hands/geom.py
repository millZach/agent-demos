"""Adult hand arrays -> a child's right hand (high resolution), in millimetres, wrist-local frame.
Frame: +Y wrist to fingertips, +Z back of the hand, thumb at -X.   python geom.py
"""
import numpy as np, lzma, io, json
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
C = '/root/work/alice/cache/hand_src/'
W = '/root/work/alice/cache/hands/'
DIG = ['thumb', 'index', 'middle', 'ring', 'little']
a = np.load(io.BytesIO(lzma.decompress(open(C + 'hand_pack.npz.xz', 'rb').read())))
v = a['v'].astype(float) / 100; f = a['f']; n = len(v)
ids = a['ids'].astype(int); w = a['w'].astype(float); w /= w.sum(1, keepdims=True)
WT = np.zeros((n, 22)); np.add.at(WT, (np.repeat(np.arange(n), 4), ids.ravel()), w.ravel())
WT[:, 1] += WT[:, 0]; WT[:, 0] = 0


def sm(x, lo=0., hi=1.):
    x = np.clip((x - lo) / (hi - lo), 0, 1); return x * x * (3 - 2 * x)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); N = np.zeros_like(v)
    for k in range(3):
        for j in range(3): N[:, j] += np.bincount(f[:, k], fn[:, j], len(v))
    return unit(N)


# ---- strip the adult relief (veins, tendons, folds) with a volume keeping low-pass filter
e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A.data[:] = 1
edge_key = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
uq, cnt = np.unique(edge_key, axis=0, return_counts=True); bnd = np.zeros(n, bool); bnd[uq[cnt == 1].ravel()] = True
L = (sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A).tocsr().astype(np.float32)


def taubin(x, it, kpb):
    lam = .5; mu = -1 / (1 / lam - kpb); x = x.astype(np.float32); keep = x[bnd].copy()
    for _ in range(it):
        x = x + lam * (L @ x - x); x[bnd] = keep
        x = x + mu * (L @ x - x); x[bnd] = keep
    return x.astype(float)


def blur(x, it):
    x = x.astype(np.float32)
    for _ in range(it): x = L @ x
    return x


v0 = v.copy()
cf = W + 'smooth.npy'
if os.path.exists(cf): v = np.load(cf).astype(float)
else: v = taubin(v, 420, .010); np.save(cf, v)
print('smoothing moved mean %.2f max %.2f mm' % (np.linalg.norm(v - v0, axis=1).mean(), np.linalg.norm(v - v0, axis=1).max()))
N = normals(v, f)

# ---- skeleton
J = json.load(open(C + 'skeleton.json')); chains = {}; names = ['Elbow', 'Forearm', 'Hand']
head = [np.array([7., -283, 31]), np.array([6., -255, 28]), np.zeros(3)]; tail = [np.array([6., -255, 28]), np.zeros(3), np.array([0, 32., -.5])]
par = [-1, 0, 1]; dorsal = [np.array([0, 0, 1.])] * 3; i = 3
for d in DIG:
    p = np.array(J['digits'][d]['points_local_mm']); chains[d] = []
    nv = a[d + '_v'].astype(float) / 300; ax = unit(p[-1] - p[-2]); nf = a[d + '_f'].astype(int); c3 = np.cross(nv[nf[:, 1]] - nv[nf[:, 0]], nv[nf[:, 2]] - nv[nf[:, 0]]); q = nv.mean(0) - p[-2]; q -= ax * (q @ ax); up = c3 @ unit(q) > 0; q = c3[up].sum(0); q -= ax * (q @ ax)
    dd = np.array(J['digits'][d]['dorsal_direction'])
    q = unit(q); u0 = unit(dd - ax * (dd @ ax)); print(d, 'nail roll against the given back direction %.0f deg' % np.degrees(np.arctan2(np.cross(u0, q) @ ax, u0 @ q)))
    for k in range(len(p) - 1):
        names.append('%s_%d' % (d.title(), k + 1)); head.append(p[k]); tail.append(p[k + 1])
        par.append(2 if k == 0 else i - 1); t = k / (len(p) - 2)
        dorsal.append(unit(dd)); chains[d].append(i); i += 1
head = np.array(head); tail = np.array(tail); AX = []
for h, t, dz in zip(head, tail, dorsal):
    y = unit(t - h); x = unit(np.cross(y, dz)); AX.append(np.column_stack([x, y, np.cross(x, y)]))
AX = np.array(AX)

# ---- broad folds and child dimples on the mesh, in adult millimetres; the narrow lines go to the height map (height.py)
import relief as RL
AXA = AX.copy(); SK = dict(head=head, tail=tail, axes=AX, chains=chains); VA = v.copy(); NA = N.copy()
amp, cre, knuck, PALM, palmside, fing = RL.relief(v, N, WT, SK, False)
pinkt = np.zeros(n)
for d in DIG: pinkt = np.maximum(pinkt, np.exp(-((v - tail[chains[d][-1]]) ** 2).sum(1) / 11 ** 2))
v = v + N * blur(amp, 3)[:, None]

# ---- child proportions, bone by bone (girth across x, length y, depth z), on a straightened rest pose
GP = .712; PX, PZ = .685, .715
gx = np.full(22, PX); gl = np.full(22, .715); gz = np.full(22, PZ); gx[1] = .70; gz[1] = .70; gl[1] = .72; gl[2] = GP
REST = dict(index=(6, 10, 5, -7, 1.5, 1.5), middle=(8, 12, 6, 0, 0, 0), ring=(8, 13, 6, 6.5, -1.5, -1.5), little=(5, 14, 7, 15, -3, -3.5))    # flexion of three joints, splay, sideways set of the outer two
WID = dict(index=(7.9, 7.35, 7.15, 6.35, 6.05, 5.7), middle=(8.0, 7.45, 7.3, 6.5, 6.2, 5.85), ring=(7.5, 7.0, 6.85, 6.1, 5.8, 5.45), little=(6.7, 6.15, 6.0, 5.35, 5.1, 4.8), thumb=(8.6, 8.1, 7.7, 7.6, 7.2))
DEP = dict(index=(7.9, 7.2, 6.55, 5.95, 5.35, 5.35), middle=(8.1, 7.4, 6.75, 6.15, 5.5, 5.5), ring=(7.6, 7.0, 6.35, 5.8, 5.2, 5.2), little=(6.7, 6.1, 5.55, 5.0, 4.6, 4.6), thumb=(8.8, 7.8, 6.9, 6.3, 6.1))
H2 = np.zeros((22, 3)); T2 = np.zeros((22, 3)); AX2 = AX.copy(); T2[2] = tail[2] * GP; H2[1] = unit(head[1]) * 190.; T2[0] = H2[1]; H2[0] = H2[1] * 1.1
RX = lambda d: np.array([[1, 0, 0], [0, np.cos(np.radians(d)), -np.sin(np.radians(d))], [0, np.sin(np.radians(d)), np.cos(np.radians(d))]])
RZ = lambda d: np.array([[np.cos(np.radians(d)), -np.sin(np.radians(d)), 0], [np.sin(np.radians(d)), np.cos(np.radians(d)), 0], [0, 0, 1]])
for d in DIG:
    c = chains[d]; gl[c[0]] = GP
    if d == 'thumb': gl[c[1:]] = [.745, .735]
    else:
        gl[c[1]], gl[c[2]], gl[c[3]] = {'index': (.75, .755, .735), 'middle': (.73, .735, .725), 'ring': (.75, .75, .735), 'little': (.88, .81, .765)}[d]; f1, f2, f3, sp, l2, l3 = REST[d]; roll = np.radians(sp)
        y = np.array([np.sin(roll) * np.cos(np.radians(f1)), np.cos(roll) * np.cos(np.radians(f1)), -np.sin(np.radians(f1))]); z = np.array([{'index': -.16, 'middle': -.03, 'ring': .09, 'little': .19}[d], 0, 1.]); x = unit(np.cross(y, z))
        AX2[c[1]] = np.column_stack([x, y, np.cross(x, y)]); AX2[c[2]] = AX2[c[1]] @ RZ(-l2) @ RX(-f2); AX2[c[3]] = AX2[c[2]] @ RZ(-l3) @ RX(-f3)
    for k, b in enumerate(c):
        H2[b] = head[b] * [PX, GP, PZ] if k == 0 else T2[b - 1]; T2[b] = tail[b] * [PX, GP, PZ] if k == 0 else H2[b] + AX2[b][:, 1] * np.linalg.norm(tail[b] - head[b]) * gl[b]
    if d != 'thumb': AX2[c[0]] = AX[c[0]]
# measured width and depth of every finger along its length, then the scale that brings it to the child's profile
GXV = {}
for d in DIG:
    c = chains[d][1:]; L_ = [np.linalg.norm(tail[b] - head[b]) for b in c]; cum = np.r_[0, np.cumsum(L_)]; W3 = WT[:, c]; sw = W3.sum(1); m = sw > .02
    locs = [(v[m] - head[b]) @ AX[b] for b in c]; st = sum(W3[m][:, k] * (cum[k] + locs[k][:, 1]) for k in range(len(c))) / sw[m]; lx = sum(W3[m][:, k] * locs[k][:, 0] for k in range(len(c))) / sw[m]; lz = sum(W3[m][:, k] * locs[k][:, 2] for k in range(len(c))) / sw[m]
    web = {'thumb': 13, 'little': 23}.get(d, 29); full = sw[m] > .95; end = st[full].max(); q = np.arange(web, end - 3.5, 1.); prof = []
    for t in q:
        g = full & (np.abs(st - t) < 1.1); a0, a1 = np.percentile(lx[g], [1, 99]); b0, b1 = np.percentile(lz[g], [1, 99]); prof.append([(a1 - a0) / 2, (a0 + a1) / 2, (b1 - b0) / 2, (b0 + b1) / 2])
    prof = np.array(prof); kn = np.exp(-.5 * (np.arange(-4, 5) / 1.6) ** 2); kn /= kn.sum(); pad_ = np.pad(prof, ((4, 4), (0, 0)), 'edge'); prof = np.column_stack([np.convolve(pad_[:, i], kn, 'valid') for i in range(4)])
    nodes = [web, (web + L_[0]) / 2 + 2, cum[1], (cum[1] + cum[2]) / 2, cum[2], (cum[2] + end) / 2] if d != 'thumb' else [web, cum[1] * .55, cum[1], (cum[1] + end) / 2, end - 6]
    tw = np.interp(q, nodes, WID[d]); td = np.interp(q, nodes, DEP[d]); kx = np.clip(tw / prof[:, 0], .60, .82); kz = np.clip(td / prof[:, 2], .60, .85); f_ = lambda y: np.interp(st, q, y); tipk = 1 - .11 * sm(st, end - 8, end) ** 1.5
    print(d, 'adult half widths', np.round(np.interp(nodes, q, prof[:, 0]), 1), 'scale', np.round(np.interp(nodes, q, kx), 2)); GXV[d] = (m, f_(kx) * tipk, f_(prof[:, 1]) * sm(st, web - 14, web + 4), f_(kz), f_(prof[:, 3]) * sm(st, web - 14, web + 4), sm(st, web - 20, web))
out = np.zeros_like(v)
for b in range(1, 22):
    m = WT[:, b] > 0
    if not m.any(): continue
    loc = (v[m] - (head[b] if b != 1 else 0)) @ AX[b]; d = next((d for d in DIG if b in chains[d][1:]), None)
    if d is None: loc = loc * [gx[b], gl[b], gz[b]]
    else:
        M, kx, cx_, kz, cz_, on = GXV[d]; full = np.zeros((n, 5)); full[M] = np.column_stack([kx, cx_, kz, cz_, on]); kx, cx_, kz, cz_, on = full[m].T
        kx = PX * (1 - on) + kx * on; kz = PZ * (1 - on) + kz * on; loc = np.column_stack([(loc[:, 0] - cx_) * kx + cx_ * .25, loc[:, 1] * gl[b], (loc[:, 2] - cz_) * kz + cz_ * .55])
    out[m] += WT[m, b][:, None] * (loc @ AX2[b].T + (H2[b] if b != 1 else 0))
AX = AX2
# the forearm runs on to the elbow under the sleeve
yb = out @ unit(-H2[1]); ext = np.maximum(-46 - yb, 0); xmax = ext.max(); k = ext / xmax
axis = unit(H2[1]); cen = np.outer(-yb, axis); out = cen + (out - cen) * (1 + .38 * sm(k))[:, None]; out += np.outer(k * (185 - 46 - xmax), axis)
v = taubin(out, 24, .06); N = normals(v, f)
# baby fat: the back and the edges of the hand lose every hollow between the bones; palm pads and fingers stay
hand_ = 1 - WT[:, 1] - sum(sm(WT[:, chains[d][1:]].sum(1), .35, .9) for d in DIG); soft = blur(np.clip(hand_ + .8 * WT[:, 1], 0, 1) * sm(N[:, 2], -.55, .05), 60)
vs = v.astype(np.float32)
for _ in range(700): vs = L @ vs
vs = vs.astype(float); d_ = ((v - vs) * normals(vs, f)).sum(1); up = blur(d_, 500); vs += normals(vs, f) * (up + .35)[:, None]     # low-passed shape, put back at its own height
vs[bnd] = v[bnd]; v = v * (1 - soft)[:, None] + vs * soft[:, None]; v = taubin(v, 10, .06)
N = normals(v, f)


def melt(v, k, it):
    """low-pass a region (k 0..1 per vertex): takes out ledges and notches, keeps the broad form"""
    x = v.astype(np.float32); k = k.astype(np.float32)[:, None]
    for _ in range(it): x += .5 * k * (L @ x - x); x -= .5 * .94 * k * (L @ x - x)
    return x.astype(float)


# the root of the thumb and the webs between the fingers flow into the hand; no ledge where the back of the hand meets the fingers
tc = chains['thumb']; a0, a1 = H2[tc[0]], H2[tc[1]]; ax_ = unit(a1 - a0); t_ = np.clip((v - a0) @ ax_, .25 * np.linalg.norm(a1 - a0), np.linalg.norm(a1 - a0) + 5); r_ = np.linalg.norm(v - a0 - t_[:, None] * ax_, axis=1); kt = sm(21 - r_, 0, 8)
kw = np.zeros(n); Dd = DIG[1:]; root = {d: H2[chains[d][1]] for d in DIG}; fdir = {d: AX2[chains[d][1]][:, 1] for d in DIG}
for p_, q_ in zip(Dd[:-1], Dd[1:]):
    c_ = (root[p_] + root[q_]) / 2 + (fdir[p_] + fdir[q_]) / 2 * 15; kw = np.maximum(kw, sm(11 - np.linalg.norm((v - c_) * [1, .8, .8], axis=1), 0, 6))
v = melt(v, kt, 900); v = melt(v, np.maximum(kw, blur(4 * soft * (1 - soft), 20) * .8), 420); N = normals(v, f)
# back of the hand: four low knuckles, soft valleys between them, faint tendons that fade towards the wrist
up_ = sm(N[:, 2], .15, .75); add = np.zeros(n)
for d, am, tn in zip(Dd, (1.35, 1.45, 1.20, 1.05), (.32, .34, .29, .20)):
    c_ = root[d]; y_ = fdir[d]; q = (v - c_)[:, :2]; e1 = unit(y_[:2]); s_ = q @ e1; x_ = q @ np.array([e1[1], -e1[0]]); add += am * np.exp(-((s_ - .5) / 7.2) ** 2 - (x_ / 5.0) ** 2)
    w0 = np.array([c_[0] * .22 + .5, 2.]); T_ = c_[:2] - w0; LT = np.linalg.norm(T_); T_ /= LT; q = v[:, :2] - w0; s_ = q @ T_; x_ = q @ np.array([T_[1], -T_[0]]) + 1.0 * np.sin(s_ * .09 + c_[0]); add += tn * np.exp(-(x_ / 1.9) ** 2) * sm(s_, 6, 34) * (1 - sm(s_, LT - 4, LT + 6))
for p_, q_ in zip(Dd[:-1], Dd[1:]):
    c_ = (root[p_] + root[q_]) / 2; e1 = unit((fdir[p_] + fdir[q_])[:2]); q = (v - c_)[:, :2]; s_ = q @ e1; x_ = q @ np.array([e1[1], -e1[0]]); add -= .85 * np.exp(-((s_ - 3) / 9.) ** 2 - (x_ / 3.4) ** 2)
v += N * (add * up_)[:, None]; v = taubin(v, 6, .06); N = normals(v, f)
VEIN = {'vein': ([(19, 54), (16, 43), (11, 30), (7, 17), (4, 3), (6, -16)], [(-5, 53), (-3, 42), (-6, 31), (0, 23), (7, 17)], [(-23, 33), (-17, 22), (-13, 8), (-12, -14)]), 'veinL': ([(17, 55), (18, 42), (12, 32), (3, 22), (1, 6), (3, -16)], [(6, 52), (5, 41), (12, 32)], [(-16, 40), (-15, 27), (-11, 15), (-13, -12)])}
veins = {}
for k_, ls in VEIN.items():
    x_ = np.zeros(n)
    for j_, p_ in enumerate(ls):
        d_, t_ = RL.poly(p_, v[:, :2], 8.); d_ = np.abs(d_ + .5 * np.sin(v[:, 1] * .35 + j_)); x_ = np.maximum(x_, (1., .75, .6)[j_] * np.exp(-(d_ / 1.35) ** 2) * sm(t_, 0, .2) * sm(1 - t_, 0, .2) * (.7 + .3 * np.sin(t_ * 9 + j_)))
    veins[k_] = x_ * up_

# fuller pads
for d in DIG:
    b = chains[d][-1]; loc = (v - H2[b]) @ AX[b]; Lb = np.linalg.norm(T2[b] - H2[b]); cc = loc[:, 2] / np.maximum(np.hypot(loc[:, 0], loc[:, 2]), 1e-6); k = {'thumb': .90, 'little': .55}.get(d, .75)
    v += N * (k * np.exp(-((loc[:, 1] - .52 * Lb) / (.38 * Lb)) ** 2) * sm(-cc, -.1, .9) * sm(WT[:, b], .4, .95))[:, None]
v = taubin(v, 8, .06); N = normals(v, f)
for d in DIG:                                                  # the very end is a round cap, not a point
    b = chains[d][-1]; m = WT[:, b] > .9; y = (v[m] - H2[b]) @ AX[b][:, 1]; t = np.maximum(y - (y.max() - 6), 0); v[m] -= np.outer(.50 * (t / 6) ** 2, AX[b][:, 1])
    loc = (v[m] - H2[b]) @ AX[b]; c = np.array([np.median(loc[t > 1.5][:, 0]), 0, np.median(loc[t > 1.5][:, 2])]); v[m] += ((loc - c) * [.015, 0, .01] * (sm(t, .3, 3.5) * (1 - .5 * sm(t, 4.5, 6)))[:, None]) @ AX[b].T
v = taubin(v, 14, .06); N = normals(v, f)

# ---- nails: short, rounded plates seated on the distal segment
NS = dict(thumb=(13.0, 11.2), index=(10.5, 9.3), middle=(10.7, 9.7), ring=(10.0, 9.1), little=(8.7, 7.5))   # width, length mm
nails = {}; bed = np.zeros(n); fold = np.zeros(n)
for di, d in enumerate(DIG):
    b = chains[d][-1]; X, Y, Z = AX[b].T; h = H2[b]; wd, ln = NS[d]
    m = np.where(WT[:, chains[d][1:]].sum(1) > .9)[0]; q = v[m] - h; ly = q @ Y; m = m[ly > -4]; q = v[m] - h
    tipy = (q @ Y).max(); cz = np.median((q @ Z)[np.abs(q @ Y - (tipy - ln)) < 2]); cx = np.median((q @ X)[np.abs(q @ Y - (tipy - ln)) < 2])
    lx = q @ X - cx; lz = q @ Z - cz; ly = q @ Y; th = np.arctan2(lx, lz); R = np.hypot(lx, lz)
    y1 = tipy - (1.7 if d != 'thumb' else 2.0); y0 = y1 - ln; R0 = np.median(R[(np.abs(th) < .3) & (np.abs(ly - (y0 + .4 * ln)) < 1.5)])
    F = LinearNDInterpolator(np.column_stack([th * R0, ly])[R > .35 * R0], R[R > .35 * R0])
    nu, nt = 25, 27; uu = np.linspace(-1, 1, nu); tt = np.linspace(0, 1, nt); half = wd / 2
    thm = half / R0 * 1.10                                         # the plate wraps round the finger
    prof = F(np.zeros(60), np.linspace(y0 - 1, y0 + .62 * ln, 60)); yy = np.linspace(y0 - 1, y0 + .62 * ln, 60); lin = np.polyfit(yy, prof, 1)
    slope = np.clip(lin[0], -.22, .02)

    def plate_r(theta, y):
        side = np.nanmean([F(np.abs(theta) * R0, np.full_like(theta, y0 + .35 * ln)), F(-np.abs(theta) * R0, np.full_like(theta, y0 + .35 * ln))], axis=0); side = .35 * side + .65 * np.nanmean([F(theta * R0, np.full_like(theta, y0 + q_ * ln)) for q_ in (.2, .35, .5)], axis=0)
        yc = y - (y0 + .35 * ln); return side + slope * yc - .0085 * yc ** 2 + .10 * np.cos(np.clip(theta / thm, -1, 1) * np.pi / 2)
    U, T = np.meshgrid(uu, tt); sh = (1 - .16 * (1 - T) ** 3) * (1 - .10 * T ** 5)
    wt = np.sqrt(np.clip(1 - np.abs(U) ** 3.2, 0, 1))
    ylo = y0 + (1 - np.sqrt(np.clip(1 - .97 * U ** 2, 0, 1))) * ln * .36; yhi = y1 - (1 - np.sqrt(np.clip(1 - .95 * U ** 2, 0, 1))) * ln * .46 + .12 * np.sin(U * 3.1 + 2.1 * di) + .04 * np.sin(U * 8.7 + di)
    yy2 = ylo + (yhi - ylo) * T; TH = U * thm * sh
    rr = plate_r(TH.ravel(), yy2.ravel()).reshape(TH.shape) + .13 - .66 * np.abs(U) ** 4 * (1 - .60 * sm(T, .80, 1)) - .85 * (1 - sm(T, 0, .20)) ** 1.5 - .30 * np.abs(U) ** 6 * (1 - sm(T, 0, .45))
    P = h + X * (cx + rr * np.sin(TH))[..., None] + Z * (cz + rr * np.cos(TH))[..., None] + Y * yy2[..., None]
    top = P.reshape(-1, 3); nrm = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); nrm *= np.sign((nrm * Z).sum(-1).mean()); bot = (P - nrm * .32).reshape(-1, 3)
    idx = np.arange(nu * nt).reshape(nt, nu); q4 = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    o = nu * nt; fr = np.array([[idx[-1, k], idx[-1, k + 1], idx[-1, k + 1] + o, idx[-1, k] + o] for k in range(nu - 1)])
    F4 = np.vstack([q4, q4[:, ::-1] + o, fr[:, ::-1]])
    if (np.cross(top[q4[0, 1]] - top[q4[0, 0]], top[q4[0, 3]] - top[q4[0, 0]]) @ Z) < 0: F4 = F4[:, ::-1]
    nails[d + '_v'] = np.vstack([top, bot]); nails[d + '_f'] = F4; nails[d + '_t'] = np.r_[T.ravel(), T.ravel()]; nails[d + '_u'] = np.r_[U.ravel(), U.ravel()]
    # seat the plate: press the bed down, raise a soft fold round the sides and root
    u = th / thm; ylo_ = y0 + (1 - np.sqrt(np.clip(1 - .97 * np.clip(u, -1, 1) ** 2, 0, 1))) * ln * .36
    yhi_ = y1 - (1 - np.sqrt(np.clip(1 - .95 * np.clip(u, -1, 1) ** 2, 0, 1))) * ln * .46
    dx = (1 - np.abs(u)) * half; din = np.minimum(np.minimum(dx, ly - ylo_), 99); dfree = yhi_ - ly            # >0 inside
    inside = sm(din, .50, 1.55) * sm(dfree, -.25, .5); ok = np.abs(th) < 1.9
    tr = plate_r(np.clip(th, -thm, thm), np.minimum(ly, y1)); tr = np.where(np.isnan(tr), R, tr)
    newR = R + inside * ok * (np.minimum(tr - .17, R + .3) - R)
    lip = np.exp(-((din + .25) / 1.05) ** 2) * sm(dfree, 0, 2.2) * ok * (np.abs(th) < 1.9); newR += .30 * lip
    dR = np.zeros(n); dR[m] = newR - R; dR = blur(dR, 5)[m]; dR = np.where(din > .9, np.minimum(dR, newR - R), dR)
    v[m] += dR[:, None] * unit(np.outer(lx, X) + np.outer(lz, Z))
    bed[m] = np.maximum(bed[m], inside * ok); fold[m] = np.maximum(fold[m], np.exp(-((din + .4) / 1.0) ** 2) * sm(dfree, -.5, .5) * ok)
    print(d, 'tip y %.1f  nail r0 %.1f slope %.3f nan %d' % (tipy, R0, slope, np.isnan(rr).sum()))
N = normals(v, f)
# colour fields
zone = np.zeros(n)                                             # blood under the skin: tips and joints pink, the shafts between them pale
for d in DIG:
    c = chains[d][1:]; mem = sm(WT[:, c].sum(1), .5, .95); sr = np.random.default_rng(len(d) + 3)
    for k, b in enumerate(c):
        s_ = (v - H2[b]) @ AX[b][:, 1]; dor = sm(((v - H2[b]) @ AX[b][:, 2]) / 6, -.6, .5); own = sm(WT[:, b] + WT[:, b - 1], .15, .85)
        if k == len(c) - 1: zone = np.maximum(zone, mem * own * sm(s_, -6, 13) * .92)
        elif k: zone = np.maximum(zone, mem * own * np.exp(-np.abs(s_ / 5.2) ** 2.4) * (.30 + .45 * dor))
        else: zone = np.maximum(zone, own * np.exp(-((s_ + 1) / 8) ** 2) * dor * .52)
for d in DIG:                                                  # blood shows at the sides of the fingers
    c = chains[d][1:]; mem = sm(WT[:, c].sum(1), .5, .95); lt = sum(WT[:, b] * np.abs(N @ AX[b][:, 0]) for b in c); zone = np.maximum(zone, zone * .85 + .24 * mem * sm(lt, .55, .95))
pink = np.clip(blur(zone, 90) + .22 * blur(PALM * (a['palm_pads'] / 255.), 60), 0, 1)
palmc = blur(np.maximum(PALM, palmside * sm(fing, .4, .9)), 25)
print('length wrist to middle tip %.1f  breadth at knuckles %.1f  wrist %.1f x %.1f' % (v[:, 1].max(), np.ptp(v[(np.abs(v[:, 1] - 60) < 1) & (WT[:, 3:6].sum(1) < .3)][:, 0]), np.ptp(v[np.abs(v[:, 1] + 6) < 1][:, 0]), np.ptp(v[np.abs(v[:, 1] + 6) < 1][:, 2])))
for d in DIG[1:]:
    print(d, 'widths PIP, DIP, mid tip', [round(float(np.ptp(((v - H2[b_]) @ AX[b_][:, 0])[(np.abs((v - H2[b_]) @ AX[b_][:, 1] - o_) < .8) & (WT[:, chains[d]].sum(1) > .9)])), 1) for b_, o_ in ((chains[d][2], 0), (chains[d][3], 0), (chains[d][3], 8.))])
    b = chains[d][2]; s = np.abs((v - H2[b]) @ AX[b][:, 1]) < .8; s &= WT[:, chains[d]].sum(1) > .9; print(d, 'PIP width %.1f' % np.ptp((v[s] - H2[b]) @ AX[b][:, 0]))
np.savez(W + 'hi.npz', v=v, f=f, WT=WT.astype(np.float32), crease=cre, knuckle=knuck, pink=pink, palm=palmc, VA=VA, NA=NA, adult_head=head, adult_tail=tail, bed=bed, fold=fold, tip=pinkt, **veins, fing=fing,
         names=np.array(names), head=H2, tail=T2, axes=AX2, adult_axes=AXA, parent=np.array(par), **{'nail_' + k: x for k, x in nails.items()})
