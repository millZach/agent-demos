"""Paint base colour, roughness and AO per texel from 3D position, and finish the normal map. args: size"""
import sys, time; sys.path.insert(0, '/path/to/gecko/work')
import numpy as np, gecko_sdf as G, detail as DT, raster as RS
from scipy.spatial import cKDTree; from scipy.ndimage import distance_transform_edt, gaussian_filter
from PIL import Image
S = int(sys.argv[1]); t0 = time.time(); W = '/path/to/gecko/work'; ss = DT.ss
D, uv, ISL, T, L, FI = RS.load(); V, TAG, FP = D['V'], D['TAG'], D['FPART']; tri, bc, hits = RS.raster(S, uv, L); print('raster', round(time.time() - t0, 1), 'overlap', int((hits > 1).sum())); isl_all = np.array(ISL)
yy, xx = np.nonzero(tri >= 0); t = tri[yy, xx]; b = bc[yy, xx].astype(float); P3 = (V[T[t]] * b[:, :, None]).sum(1); part = np.array(FP)[FI[t]]; isl = np.array(ISL)[FI[t]]
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
def par(fn, *a): return [np.concatenate(x) for x in zip(*G.POOL.map(lambda i: fn(*[q[i] for q in a]), np.array_split(np.arange(len(a[0])), 48)))]
def mix(a, c, w): return a * (1 - w[:, None]) + c * w[:, None]
nz = lambda p, c, s=0: G.chunked(lambda q: DT.noise(q, c, s), p)
def fbm(p, c, s=0): return .6 * nz(p, c, s) + .28 * nz(p, c / 2.1, s + 1) + .12 * nz(p, c / 4.3, s + 2)
C = np.zeros((len(t), 3)); RO = np.full(len(t), .6); HN = np.zeros((len(t), 3)); body = part == 'body'
# ------------------------------------------------ skin
import retopo as RT
PAL = dict(back='#5d7f31', flank='#a9b548', belly='#f2e4b6', dark='#2a2c1f', darkin='#54482b', halo='#e2dc84', spot='#2e3220', pad='#f0a45c', blush='#ee8a62', lip='#dfd58c', leaf='#a7e03c', rim='#f1e79b')
PAL = {k: hexc(v) for k, v in PAL.items()}
def skin_fields(p): return (G.project(RT.SKIN, p, 2),)
def spots(cand, n, seed, mind):
    r = np.random.default_rng(seed); o = r.permutation(len(cand)); K = []; R = r.uniform(.45, 1, n * 40) ** 1.3
    for i in o:
        s = R[len(K)]
        if all(np.linalg.norm(cand[i] - cand[j]) > mind * (.6 + .5 * (s + R[k])) for k, j in enumerate(K)): K.append(i)
        if len(K) >= n: break
    return cand[K], R[:len(K)]
def bands(p):
    """signed distance to the nearest dark saddle, negative inside; also how far round the side it reaches"""
    f = -p[:, 1]; z = p[:, 2]; s, _, _ = G.tail_coord(p); wob = (fbm(p, .06, 5) - .5) * .034 + (fbm(p, .02, 8) - .5) * .008; d = np.full(len(p), 1.)
    x = np.abs(p[:, 0]); down = np.clip((.335 - z) / .20, 0, 1)                      # 0 on the spine, 1 low on the flank
    for c, hw, bow in ((.250, .023, .02), (.098, .040, .05), (-.062, .043, .03)):
        e = np.abs(f - c - bow * down ** 1.5 + wob) - hw * (1 - 1.15 * down ** 1.6); d = np.where(f > -.15, np.minimum(d, e), d)
    under = np.clip((np.interp(s, G.TAIL_S, G.TAIL_D[:, 1]) - z) / np.maximum(np.interp(s, G.TAIL_S, G.TAIL_D[:, 2]), .01), -1, 1)
    for k in (0, 2, 4, 6):
        c = .070 + G.RING * (k + .5); e = np.abs(s - c + wob * .25) - G.RING * .5 * (1.02 - .95 * ss(.25, .95, under)); d = np.where(f < -.12, np.minimum(d, e), d)
    return d
def paint_skin(p, lidmode=False):
    n = np.concatenate(list(G.POOL.map(lambda q: G.grad(RT.SKIN, q), np.array_split(p, 48)))); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    f = -p[:, 1]; z = p[:, 2]; x = np.abs(p[:, 0]); s, _, tr = G.tail_coord(p); tl = f < -.17
    zc = np.where(tl, np.interp(s, G.TAIL_S, G.TAIL_D[:, 1]), np.where(f > .27, .262, .195)); hh = np.where(tl, np.maximum(tr, .012), np.where(f > .27, .075, .15))
    up = np.clip((z - zc) / hh, -1.2, 1.2) * .6 + n[:, 2] * .5 + (fbm(p, .05, 1) - .5) * .5                       # +1 spine, -1 belly
    c = mix(np.tile(PAL['belly'], (len(p), 1)), PAL['flank'], ss(-.62, -.12, up)); c = mix(c, PAL['back'], ss(-.05, .62, up))
    c *= (1 + .22 * (fbm(p, .025, 3) - .5))[:, None]; c = mix(c, PAL['flank'], .35 * ss(.55, .75, fbm(p, .045, 11)))
    # legs: green over the top, warm pads
    leg = ss(.17, .20, x) * (z < .22); 
    d = bands(p); headw = ss(.27, .31, f); legm = np.array([q[:3] in ('arm', 'leg') for q in isl_l]) if len(isl_l) == len(p) else np.zeros(len(p), bool)
    d = d + .09 * ss(.002, .030, G.chunked(G.body_nolegs, p)) * (f > -.2) * (z < .26); d = np.where(headw > .5, 1., d)       # saddles taper off onto the limbs
    halo = ss(.017, .006, d) * ss(-.004, .003, d); c = mix(c, PAL['halo'], .85 * halo)
    inside = ss(.0025, -.0025, d); inner = ss(-.008, -.024, d); c = mix(c, mix(np.tile(PAL['dark'], (len(p), 1)), PAL['darkin'], inner * (.55 + .45 * fbm(p, .02, 6))), inside * .96)
    # leopard spots between the saddles, over head and legs
    sc, sr = SPOT; dd, ii = SPT.query(p, k=2, workers=8); dd = dd + (fbm(p, .014, 9)[:, None] - .5) * .009; q = (dd / (.0125 * sr[ii] + .0022)).min(1)
    keep = ss(.012, .022, d) * ss(-.42, -.1, up); sp = ss(1.0, .78, q) * keep; c = mix(c, PAL['halo'], .45 * ss(1.55, 1.15, q) * (1 - sp) * keep); c = mix(c, PAL['spot'], sp * .93)
    # eye stripe: from the eye back to the neck, the fat-tailed gecko's mask
    e = np.stack([x, p[:, 1], z], 1) - G.EYE_C; ax = G.norm([.06, 1, -.25]); al = e @ ax; off = np.linalg.norm(e - al[:, None] * ax, axis=1); st = off - (.019 + .006 * np.sin(al * 60)) - (fbm(p, .02, 4) - .5) * .014
    sm = ss(.003, -.003, st) * ss(.05, .07, al) * ss(.150, .120, al) * (f > .2); c = mix(c, PAL['halo'], .8 * ss(.014, .004, st) * ss(.05, .07, al) * ss(.165, .130, al) * (f > .2) * (1 - sm)); c = mix(c, PAL['dark'], sm * .95)
    # lips, blush, feet
    m = z - G.mouth_z(x, f); fr = ss(G.MC_F + G.HF - .03, G.MC_F + G.HF + .01, f); lipw = fr * ss(.024, .010, np.abs(m)); c = mix(c, PAL['lip'], lipw * .75)
    bl = np.exp(-(np.linalg.norm((p * [1, 1, 1] - 0) * 1. - np.stack([np.sign(p[:, 0]) * .158, np.full(len(p), -(.332)), np.full(len(p), .262)], 1), axis=1) / .034) ** 2); c = mix(c, PAL['blush'], .72 * bl)
    ft = np.stack([np.linalg.norm(np.stack([x, p[:, 1]], 1) - h[:2], axis=1) for h in (G.HAND, G.FOOT)]).min(0)
    toe = ss(.044, .068, ft) * ss(.050, .036, z) * legm; c = mix(c, PAL['pad'], .92 * toe); sole = ss(.008, .004, z) * legm; c = mix(c, PAL['belly'], .6 * sole)
    h, leaf = par(lambda a, b_: DT.height(a, b_), p, n); lum = ss(.0006, .0026, h) * (1 - leaf); c = mix(c, np.clip(c * 1.28 + .07, 0, 1), lum * .8)
    c *= (1 - .20 * ss(.0001, -.00035, h) * (1 - leaf))[:, None]
    dl, il = DT.near(LT['leaf_tree'], LT['leaf'][1], p, 3); r = dl.min(1); lc = mix(np.tile(PAL['leaf'], (len(p), 1)), hexc('#6fae22'), ss(.55, .0, r)); lc = mix(lc, hexc('#d3f57a'), ss(.72, .92, r) * .6); c = mix(c, lc, leaf)
    c = mix(c, hexc('#3b3626'), ss(.0098, .0058, np.linalg.norm((np.stack([x, p[:, 1], z], 1) - G.PH(.031, .505, .268)) / [1.25, 1, .8], axis=1)) * .8)
    ro = .58 - .10 * inside + .06 * lum - .20 * leaf - .16 * lipw - .10 * ss(-.2, -.7, up) - .12 * toe + .10 * (fbm(p, .03, 2) - .5)
    return c, ro
LT = DT.scatter(); sv = np.load(f'{W}/sculpt.npz')['v'][::37].astype(float); f_ = -sv[:, 1]; ok = (sv[:, 2] > .055) & (np.abs(sv[:, 2] - G.mouth_z(sv[:, 0], f_)) > np.where(f_ > .3, .02, 0)) & (np.linalg.norm(np.abs(sv) * [1, 0, 1] + sv * [0, 1, 0] - G.EYE_C, axis=1) > .082)
ax_ = np.stack([np.abs(sv[:, 0]), sv[:, 1], sv[:, 2]], 1); ok &= np.linalg.norm(ax_ - G.PH(.031, .505, .268), axis=1) > .034                # keep the nostrils and the blush clear
ok &= np.linalg.norm(ax_ - [.158, -.332, .262], axis=1) > .046
hd = f_ > .27; s1, r1 = spots(sv[ok & ~hd], 330, 3, .026); s2, r2 = spots(sv[ok & hd], 80, 4, .019); r2 = r2 * .62; SPOT = (np.vstack([s1, s2]), np.r_[r1, r2]); SPT = cKDTree(SPOT[0])
isl_l = isl[body]; ps, = par(skin_fields, P3[body]); C[body], RO[body] = paint_skin(ps); print('skin', round(time.time() - t0, 1))
# ------------------------------------------------ per-vertex ramps for the shells
def ramp(key): v = np.array([key(q) for q in TAG], float); return (v[T[t]] * b).sum(1)
k = part == 'mouth'; dep = ramp(lambda q: 0 if q[0] != 'in' else q[2][0] + 1)[k]; c = mix(np.tile(PAL['lip'] * .92, (k.sum(), 1)), hexc('#d4697a'), ss(.05, .55, dep)); c = mix(c, hexc('#a23350'), ss(.8, 1.7, dep)); c = mix(c, hexc('#3a0a1c'), ss(1.8, 2.9, dep)); C[k] = c; RO[k] = .38
k = part == 'tongue'; p = P3[k]; g = np.abs(p[:, 0]); fr = -p[:, 1]; c = np.tile(hexc('#ef7f8f'), (k.sum(), 1)); c = mix(c, hexc('#c9506a'), ss(.006, .0, g) * .7); c = mix(c, hexc('#f8a5a8'), ss(.505, .538, fr) * .55); c *= (1 + .16 * (nz(p, .004, 2) - .5))[:, None]; C[k] = c; RO[k] = .28
k = part == 'tuck'; C[k] = hexc('#3b3a24'); RO[k] = .5
row = ramp(lambda q: q[1] if q[0][:3] == 'lid' and q[1] != 'pole' else (2 if q[0][:3] == 'lid' else 0))
for sd, l_ in ((1, 'L'), (-1, 'R')):
    M = G.eye_frame(sd); cen = G.EYE_C * [sd, 1, 1]
    for u in 'UD':
        k = part == f'lid{u}{l_}'; p = P3[k]; r = row[k]; q = (p - cen) @ M; c = np.tile(PAL['back'] * .55 + PAL['flank'] * .45, (k.sum(), 1)) * (1 + .3 * (fbm(p, .02, 3) - .5))[:, None]
        dd, ii = SPT2[l_].query(p, k=1) if 'SPT2' in globals() else (np.full(len(p), 9.), None)
        fre = ss(.60, .72, nz(p, .013, 21)) * ss(3.2, 3.9, r); c = mix(c, PAL['spot'], fre * .75); c = mix(c, PAL['rim'], ss(3.1, 2.4, r) * (1 if u == 'U' else 1 - ss(.55, .80, -q[:, 0] / G.EYE_R))); c = mix(c, PAL['dark'], ss(.75, .35, r) * .9); C[k] = c; RO[k] = .5 - .1 * ss(3, 2, r)
        def hf(a, r_): f1, f2 = DT.worley(a, .0066); return .0008 * ss(0, .34, f2 - f1)
        e = 6e-4; g = np.stack([(hf(p + d_, 0) - hf(p - d_, 0)) / (2 * e) for d_ in np.eye(3) * e], 1); nn = (p - cen) / np.linalg.norm(p - cen, axis=1, keepdims=True); HN[k] = -(g - (g * nn).sum(1, keepdims=True) * nn) * (.35 + .65 * ss(2.4, 3.4, r))[:, None]
    # iris: amber fibres, dark limbus, a slit pupil with the gecko's scalloped edge
    k = part == f'eye{l_}'; q = (P3[k] - cen) @ M; q /= np.linalg.norm(q, axis=1, keepdims=True); x, y = q[:, 0] + .10, q[:, 1]; rr = np.degrees(np.arccos(np.clip(q[:, 2], -1, 1))); th = np.arctan2(y, x); rad = np.hypot(x, y)
    fb = nz(np.stack([np.cos(th) * 9, np.sin(th) * 9, rad * 1.6], 1), 1., 3) * .6 + nz(np.stack([np.cos(th) * 21, np.sin(th) * 21, rad * 3.5], 1), 1., 4) * .4; ve = nz(np.stack([x, y, x * 0], 1), .085, 7)
    c = mix(np.tile(hexc('#ffd04a'), (k.sum(), 1)), hexc('#f28a1c'), ss(.22, .62, rad + .22 * (fb - .5))); c = mix(c, hexc('#b8420f'), ss(.60, .92, rad + .16 * (fb - .5))); c *= (1 + .55 * (fb - .5) + .22 * (ve - .5))[:, None]
    c = mix(c, np.clip(c * 1.35 + .06, 0, 1), ss(-.1, -.6, y) * ss(.95, .5, rad) * .8); c *= (1 - .34 * ss(.15, .75, y))[:, None]                  # lit from below, shaded under the lid
    c = mix(c, hexc('#2a1208'), ss(58, 70, rr))
    yy_ = np.clip(1 - (y / .73) ** 2, 0, 1); wd = .265 * yy_ ** .85 * (1 + .045 * np.cos(y * 21)); pu = ss(.022, -.012, np.abs(x) - wd) * (np.abs(y) < .73); ring = ss(.075, .0, np.abs(x) - wd) * (np.abs(y) < .80) * (1 - pu); c = mix(c, hexc('#7a2c0a'), ring * .55); c = mix(c, hexc('#0b0a10'), pu)
    hx = .17 * sd; hl = ss(.115, .085, np.hypot((x - hx - .02) / 1.0, (y - .36) / 1.12)); h2 = ss(.05, .03, np.hypot(x + hx * 1.1, y + .34)); c = mix(c, np.array([1, 1, .97]), hl * .92); c = mix(c, np.array([1, .95, .85]), h2 * .45); C[k] = np.clip(c, 0, 1); RO[k] = .07
print('shells', round(time.time() - t0, 1))
# ------------------------------------------------ assemble
def down(a): n = a.shape[0] // S; return a if n == 1 else a.reshape(S, n, S, n, -1).mean((1, 3))
N = down(np.load(f'{W}/bake_NORMAL.npy').astype(np.float32)); A = down(np.load(f'{W}/bake_AO.npy').astype(np.float32))[:, :, 0]
nt = N[yy, xx] * 2 - 1; ao = A[yy, xx].copy(); bad = (np.linalg.norm(nt, axis=1) < .5) & body; print('normal misses', int(bad.sum()), 'of', int(body.sum())); nt[~body | bad] = [0, 0, 1]
q = V[T]; e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; w = uv[L]; d1, d2 = w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)
Tn = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; Bn = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]; Tn /= np.linalg.norm(Tn, axis=1, keepdims=True) + 1e-9; Bn /= np.linalg.norm(Bn, axis=1, keepdims=True) + 1e-9
kk = np.array([q_[:3] == 'lid' for q_ in part]); nt[kk, 0] = (HN[kk] * Tn[t[kk]]).sum(1); nt[kk, 1] = (HN[kk] * Bn[t[kk]]).sum(1); nt /= np.linalg.norm(nt, axis=1, keepdims=True)
wb = np.char.endswith(isl, '_web'); ftc = np.stack([np.linalg.norm(np.abs(P3[wb][:, :2]) - np.abs(h[:2]), axis=1) + 9 * (np.sign(P3[wb][:, 1]) != np.sign(h[1])) for h in (G.HAND, G.FOOT)]).min(0)
nt[wb] = [0, 0, 1]; ao[wb] = .38 + .62 * ss(.040, .085, ftc)                               # rays between toes hit the neighbour, so these are set by rule
lm = np.abs(P3[:, 2] - G.mouth_z(P3[:, 0], -P3[:, 1])); lw = body & (lm < .0075) & (-P3[:, 1] > G.MC_F + G.HF - .012); k_ = ss(.0075, .0045, lm[lw]); nt[lw] = nt[lw] * (1 - k_)[:, None] + np.array([0, 0, 1]) * k_[:, None]; ao[lw] = ao[lw] * (1 - k_) + .72 * k_; nt /= np.linalg.norm(nt, axis=1, keepdims=True)
ao[bad] = .7
# deep folds: where the cage started inside a neighbour the bake is black or back-facing; rebuild those texels from good ones around them
wrong = body & ((A[yy, xx] < .10) | (N[yy, xx, 2] < .60)) & ~wb; lab = np.zeros((S, S)); val = np.zeros((S, S)); good = body & ~wrong & ~wb; lab[yy[good], xx[good]] = 1; val[yy[good], xx[good]] = ao[good]
sg = S / 110; den = gaussian_filter(lab, sg); fill = gaussian_filter(val, sg) / np.maximum(den, 1e-4); soft = np.zeros((S, S)); soft[yy[wrong], xx[wrong]] = 1; soft = np.clip(gaussian_filter(soft, S / 700) * 1.6, 0, 1)[yy, xx] * body; soft[wrong] = 1
fv = np.where(den > .02, fill, .5)[yy, xx]; ao = ao * (1 - soft) + np.clip(fv, .3, 1) * soft; nt = nt * (1 - soft)[:, None] + np.array([0, 0, 1]) * soft[:, None]; nt /= np.linalg.norm(nt, axis=1, keepdims=True); print('rebuilt fold texels', int(wrong.sum()))
ao[~body] = 1; k = part == 'mouth'; ao[k] = 1 - .6 * ss(.8, 2.8, dep); ao[part == 'tuck'] = .35; k = np.char.startswith(part, 'eye'); q = np.where(P3[k][:, :1] > 0, 1, -1)
ey = ((P3[k] - G.EYE_C * np.hstack([q, q * 0 + 1, q * 0 + 1])) @ G.eye_frame(1)[:, 1]) / G.EYE_R; ao[k] = 1 - .35 * ss(.45, .72, ey)
ao = np.clip(ao, 0, 1); C = C * (1 - .42 * (1 - ao))[:, None] * np.where(body, 1, 1)[:, None]
miss = tri < 0; ind = distance_transform_edt(miss, return_distances=False, return_indices=True)
def out(name, vals, sz=None, ext='png'):
    im = np.zeros((S, S, 3)); im[yy, xx] = vals; im = im[ind[0], ind[1]]; a = Image.fromarray((np.clip(im[::-1], 0, 1) * 255 + .5).astype(np.uint8)); a = a.resize((sz, sz), Image.LANCZOS) if sz and sz != S else a; a.save(f'{W}/{name}.{ext}', **({'quality': 94, 'subsampling': 0} if ext == 'jpg' else {}))
out('gecko_basecolor', C, ext='jpg'); out('gecko_normal', nt * .5 + .5, min(S, 1024)); out('gecko_normal_full', nt * .5 + .5); out('gecko_orm', np.stack([ao, np.clip(RO, .05, 1), ao * 0], 1), min(S, 1024), 'jpg'); print('done', round(time.time() - t0, 1))
