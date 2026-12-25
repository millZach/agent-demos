"""Electron micrograph of a slice, worked out from the finished meshes. With NEIGHBOURS=1 the empty space round the model is filled with invented parallel fibres and glia (picture only, not part of the model). em.py <out.png> <x of the slice> <thickness> <y0> <y1> <z0> <z1> <nm per pixel> [seed]
The slice is cut into thin planes; each material holds back electrons by its stain; then blur of the microscope and grain."""
import sys; A = sys.argv[1:]; sys.argv = ['x', 'web', 'none']
import os, numpy as np
sys.path.insert(0, '/root/work/insideyou/spine/pylib'); import manifold3d as m3
from PIL import Image, ImageDraw; from scipy.ndimage import gaussian_filter, distance_transform_edt as edt; from multiprocessing.pool import ThreadPool
from cellmesh import rough
S = '/root/work/insideyou/spine/tmp'; px, th, y0, y1, zA, zB, nm = (float(a) for a in A[1:8]); s = nm / 100; seed = int(A[8]) if len(A) > 8 else 2; W, H = int((y1 - y0) / s), int((zB - zA) / s); N = 9; rr = np.random.default_rng(seed)
planes = px + (np.arange(N) + .5) / N * th - th / 2; YY, ZZ = np.meshgrid(y0 + (np.arange(W) + .5) * s, zB - (np.arange(H) + .5) * s)
def solid(l):
    f = f'{S}/fine/{l}.npz'; d = np.load(f if os.path.exists(f) else f'{S}/web/{l}.npz'); v = d['v'].astype(float)[:, [1, 2, 0]]; t = d['t']; _, a, b = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True); to = a[b.reshape(-1)]; w = to[t]; t = t[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]; fr = np.where(to != np.arange(len(v)))[0]
    return m3.Manifold(m3.Mesh(vert_properties=v.astype(np.float32), tri_verts=t.astype(np.uint32), merge_from_vert=fr.astype(np.uint32), merge_to_vert=to[fr].astype(np.uint32)))
def paint(l):
    M = solid(l); out = []
    for x in planes:
        im = Image.new('L', (W * 2, H * 2)); d = ImageDraw.Draw(im); P = [np.array(p) for p in M.slice(float(x)).to_polygons()]; ar = [((p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)).sum() / 2) for p in P]
        for i in np.argsort([-abs(a) for a in ar]): d.polygon([((u - y0) / s * 2, (zB - w) / s * 2) for u, w in P[i]], fill=255 if ar[i] > 0 else 0)
        out.append(np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255)
    return l, [(o * 255).astype(np.uint8) for o in out]
L = ['neuron_membrane', 'neuron_cytosol', 'axon_membrane', 'axon_cytosol', 'glia_membrane', 'glia_cytosol', 'er_membrane', 'er_lumen', 'mito_outer', 'mito_inner', 'mito_matrix', 'microtubules', 'psd', 'release_zone']
R = dict(ThreadPool(3).map(paint, L)); D = np.zeros((H, W), np.float32)
flat = np.c_[np.zeros(W * H), YY.ravel(), ZZ.ravel()]; I = {k: np.load(f'{S}/inst/{k}.npy') for k in ('vesicles', 'ribosomes', 'ampa_receptors', 'bridges', 'actin')}
def leaf(m, a, t):                                                             # wall with two dark lines and a pale middle
    if not (m > .5).any(): return m * 0
    d = edt(m > .3) * s; return a * m * (1 - .55 * np.exp(-((d - t / 2) / (t * .17)) ** 2))
NB = bool(int(os.environ.get('NEIGHBOURS', '0'))); q0 = np.random.default_rng(seed + 40); C0 = []
if NB:                                                                         # seeds of the neighbours: long along the fibres, thin across
    for _ in range(6000):
        c = np.array([q0.uniform(y0 - 3, y1 + 3), q0.uniform(zA - 2, zB + 2)])
        if all(np.hypot((c[0] - o[0]) / 5.2, (c[1] - o[1]) / 1.9) > 1 for o in C0): C0.append(c)
    C0 = np.array(C0); KIND = q0.choice(3, len(C0), p=[.68, .20, .12]); TONE = np.where(KIND == 1, q0.uniform(.03, .08, len(C0)), q0.uniform(.17, .30, len(C0)))      # 0 fibre, 1 glia, 2 bouton with vesicles
    B_ = np.c_[q0.uniform(planes[0] - .2, planes[-1] + .2, 4000), q0.uniform(y0, y1, 4000), q0.uniform(zA, zB, 4000), q0.normal(1, .10, 4000).clip(.8, 1.25)]; BALL = []
    for b in B_:                                                                # no vesicle inside another
        if not BALL or np.linalg.norm(np.array(BALL)[:, :3] - b[:3], axis=1).min() > .47: BALL.append(b)
        if len(BALL) >= 620: break
    BALL = np.array(BALL)
def neighbours(x, solid_, g1, f):
    """Cells packed round the model with a gap of about 20 nm; returns their stain."""
    from scipy.spatial import cKDTree
    w = lambda l, a, sd: a * rough(f * (.5, 1, 1), 1, l, sd).reshape(H, W); Y = YY + w(3.0, 1.1, 91); Z = ZZ + w(2.6, .55, 92) + w(1.1, .16, 93); dd, ii = cKDTree(C0 / (5.2, 1.9)).query(np.c_[Y.ravel() / 5.2, Z.ravel() / 1.9], k=2, workers=2); lab = ii[:, 0].reshape(H, W); far = edt(solid_ < .5) * s; out = np.zeros((H, W), np.float32); wall_ = np.zeros((H, W), np.float32)
    for i in np.unique(lab):
        m = (lab == i) & (far > .10); jj, kk = np.where(m)
        if len(jj) < 1500: continue
        a, b, c, e = max(0, jj.min() - 40), jj.max() + 40, max(0, kk.min() - 40), kk.max() + 40; S_ = (slice(a, b), slice(c, e)); pad = np.pad(m[S_], 60, mode='edge'); u = edt(pad) * s; core = u > .27; back = edt(~core) * s; body = np.clip((.19 - back) / s + .5, 0, 1)[60:-60, 60:-60] * (far[S_] > .18)      # opened with a round tool, so the outline is smooth
        t = np.pad(body, 4, mode='edge'); L_ = leaf(t, 1.25, .075)[4:-4, 4:-4]; r_ = np.minimum(edt(t > .3)[4:-4, 4:-4] * s, 9); L_ = L_ * (r_ < .075); inside = body * (r_ >= .075); add = inside * (TONE[i] + (.30 if KIND[i] != 1 else .14) * np.clip(g1[S_] + .15, 0, 1.2))
        if KIND[i] == 0:
            for n_ in range(2):                                                    # microtubules run along the fibre and leave the slice now and then
                off = Z[S_] - C0[i, 1] - (-.28 + .56 * n_) + .12 * np.sin(Y[S_] * .8 + i + n_); deep = np.abs((x - planes.mean()) - .5 * np.sin(Y[S_] * .35 + 2.1 * i + n_)); r2 = np.hypot(off, deep); add += inside * .75 * np.exp(-((r2 - .10) / .028) ** 2) * (r_ > .16)
        if KIND[i] == 2:
            for v in BALL[(np.abs(BALL[:, 0] - x) < .23)]:
                r0 = .2045 * v[3]; cx, cy = int((v[1] - y0) / s) - c, int((zB - v[2]) / s) - a
                if not (22 < cx < body.shape[1] - 22 and 22 < cy < body.shape[0] - 22) or r_[cy, cx] < .34: continue
                z_ = (slice(cy - 24, cy + 25), slice(cx - 24, cx + 25)); G_ = YY[S_][z_]
                if G_.shape != (49, 49): continue
                h_ = np.sqrt((G_ - v[1]) ** 2 + (ZZ[S_][z_] - v[2]) ** 2 + (x - v[0]) ** 2); add[z_] += np.clip((r0 - h_) / .01, 0, 1) * np.where(h_ > r0 - .052, 1.1, -.12)
        out[S_] += add; wall_[S_] = np.maximum(wall_[S_], L_)
    return out + wall_
def one(k):
    x = planes[k]; f = flat + (x * .45, 0, 0); g = lambda l, sd: rough(f, 1, l, sd).reshape(H, W); g1 = 1.35 * g(.15, 81) + 1.05 * g(.08, 82) + .75 * g(.42, 83); r = {l: R[l][k].astype(np.float32) / 255 for l in L}
    er = np.maximum(r['er_membrane'], r['er_lumen']); mi = np.maximum.reduce([r['mito_outer'], r['mito_inner'], r['mito_matrix']]); mt = r['microtubules']; free = (1 - er) * (1 - mi) * (1 - mt)
    d = .13 + .05 * np.clip(g1, -1, 1); near = edt((r['neuron_membrane'] + r['neuron_cytosol']) < .5) * s; na = edt((r['axon_membrane'] + r['axon_cytosol']) < .5) * s; out = (near > 0) & (na > 0); d += ((near < .3) & (na < .3) & out) * (.28 + .3 * np.clip(g1, 0, 1))
    d += r['neuron_cytosol'] * free * (.27 + .30 * np.clip(g1 + .15, 0, 1.2)) + r['axon_cytosol'] * (1 - mi) * (.24 + .28 * np.clip(g1 + .12, 0, 1.2)) + r['glia_cytosol'] * (.05 + .13 * np.clip(g1, 0, 1))
    d += r['er_lumen'] * (.10 + .10 * np.clip(g1, 0, 1)) + r['mito_matrix'] * (.46 + .18 * np.clip(g1, 0, 1)) + leaf(r['mito_outer'], 1.0, .065) + leaf(r['mito_inner'], 1.0, .055) + leaf(r['er_membrane'], 1.05, .065)
    d += leaf(r['neuron_membrane'], 1.35, .075) + leaf(r['axon_membrane'], 1.3, .075) + leaf(r['glia_membrane'], 1.15, .075) + mt * .95 + r['psd'] * np.clip(.50 + .45 * g1, .15, 1.0) + r['release_zone'] * np.clip(.42 + .4 * g1, .1, .9)
    if NB: d += neighbours(x, np.maximum.reduce([r[l] for l in ('neuron_membrane', 'neuron_cytosol', 'axon_membrane', 'axon_cytosol', 'glia_membrane', 'glia_cytosol')]), g1, f)
    q = edt(r['psd'] < .5) * s; d += r['neuron_cytosol'] * .40 * np.exp(-q / .09) * (q < .5)
    for K, Rm, wall, a, lum in (('vesicles', .2045, .052, 1.25, -.16), ('ribosomes', .13, .13, .9, .9), ('ampa_receptors', .05, .05, .5, .5), ('bridges', .05, .05, .5, .5), ('actin', .035, .035, .35, .35)):
        for v in I[K][np.abs(I[K][:, 0] - x) < Rm * 1.05]:
            r0 = Rm * v[7]; c, w = (v[1] - y0) / s, (zB - v[2]) / s; n = int(r0 / s) + 3; i0, i1, j0, j1 = max(0, int(w) - n), min(H, int(w) + n + 1), max(0, int(c) - n), min(W, int(c) + n + 1)
            if i1 <= i0 or j1 <= j0: continue
            u = np.sqrt((YY[i0:i1, j0:j1] - v[1]) ** 2 + (ZZ[i0:i1, j0:j1] - v[2]) ** 2 + (x - v[0]) ** 2); d[i0:i1, j0:j1] += np.clip((r0 - u) / .01, 0, 1) * np.where(u > r0 - wall, a, lum)
    return d
D = np.zeros((H, W))
for o in ThreadPool(2).imap(one, range(N)): D += o / N
D = gaussian_filter(D, 1.1 / nm) + .10 * gaussian_filter(rr.normal(0, 1, D.shape), 2.0 / nm) * (3.5 * 2.0 / nm) * .5; big = gaussian_filter(rr.normal(0, 1, D.shape), 180 / nm); T = np.exp(-1.15 * D) * (1 + .035 * big / big.std())
img = rr.poisson(np.clip(T, 0, 2) * 700) / 700; img = gaussian_filter(img, .6); a, b = np.percentile(img, [.3, 99.7]); img = np.clip((img - a) / (b - a), 0, 1) ** .9 * .93 + .03
bar = int(200 / nm); img[H - 52:H - 42, 44:44 + bar] = .02; img[H - 50:H - 44, 46:42 + bar] = 1; Image.fromarray((img * 255).astype(np.uint8)).save(A[0]); print(A[0], img.shape, 'bar = 200 nm')
