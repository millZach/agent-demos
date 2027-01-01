"""hd30_parts.py who : retention cradle with dial, straps, buckle, glasses -> lib/hd30_{who}_parts.npz. venv python, metres, head frame"""
import numpy as np, sys; sys.path.insert(0, "/root/collie/work")
from scipy.spatial import cKDTree
WHO = sys.argv[1]; L = "/root/collie/lib/"; import hd30_anybase as AB; B = AB.load(WHO); V = B["skin_v"].astype(float); h = np.load(L + "hd30_%s_helm.npz" % WHO); rng = np.random.default_rng(5 if WHO == "man" else 9); OUT = {}
lt, lv = B["skin_lt"], B["skin_lv"]; st = np.concatenate([[0], np.cumsum(lt)[:-1]]); Nn = np.zeros_like(V); q4 = lv[st[:, None] + np.arange(4)]; fn = np.cross(V[q4[:, 2]] - V[q4[:, 0]], V[q4[:, 3]] - V[q4[:, 1]])
for i in range(4): np.add.at(Nn, q4[:, i], fn)
Nn /= np.linalg.norm(Nn, axis=1)[:, None] + 1e-12; ears = B["skin_ears"] > .3; ok = np.ones(len(V), bool); ok &= B["skin_lips"] < .5; T = cKDTree(V[ok]); Vo, No = V[ok], Nn[ok]
def push(p, off):
    d, i = T.query(p, 6); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1)[:, None]; n = (No[i] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1)[:, None]; s = ((p[:, None] - Vo[i]) * No[i]).sum(2); s = (s * w).sum(1); return p + n * np.maximum(off - s, 0)[:, None], n
def taut(pts, off, n=70, it=260, hold=()):
    pts = np.array(pts, float); seg = np.linspace(0, len(pts) - 1, n); p = np.stack([np.interp(seg, np.arange(len(pts)), pts[:, i]) for i in range(3)], 1); fix = np.zeros(n, bool); fix[[0, -1]] = 1
    for i in range(it): q = p.copy(); q[1:-1] = .5 * p[1:-1] + .25 * (p[:-2] + p[2:]); q[fix] = p[fix]; p, nn = push(q, off)
    return p, nn
def ribbon(p, nn, w, t, twist=0.):
    n = len(p); tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nn = nn - (nn * tg).sum(1)[:, None] * tg; nn /= np.linalg.norm(nn, axis=1)[:, None]
    for _ in range(8): nn[1:-1] = (nn[:-2] + 2 * nn[1:-1] + nn[2:]); nn /= np.linalg.norm(nn, axis=1)[:, None]
    b = np.cross(tg, nn); prof = [(-1, 0), (-.96, 1), (-.5, 1.06), (0, 1.0), (.5, 1.06), (.96, 1), (1, 0), (.96, -.2), (-.96, -.2)]; w = np.broadcast_to(w, n); v = np.concatenate([p + b * (x * w / 2)[:, None] + nn * (z * t) for x, z in prof]); m = len(prof); f = [[a * n + i, a * n + i + 1, ((a + 1) % m) * n + i + 1, ((a + 1) % m) * n + i] for a in range(m) for i in range(n - 1)]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); uv = np.stack([np.tile(s, m), np.repeat([x for x, z in prof], n)], 1); return v, np.array(f), uv
def join(L_):
    v, f, u, o = [], [], [], 0
    for a in L_: v.append(a[0]); f.append(a[1] + o); u.append(a[2] if len(a) > 2 else np.zeros((len(a[0]), 2))); o += len(a[0])
    return np.concatenate(v), np.concatenate(f), np.concatenate(u)
def box(c, ax, hs, r=.25, n=6):
    """rounded box: superellipsoid"""
    a = np.linspace(-np.pi / 2, np.pi / 2, n * 2 + 1); b = np.linspace(-np.pi, np.pi, n * 4 + 1); g = lambda x: np.sign(x) * np.abs(x) ** r; A, Bb = np.meshgrid(a, b, indexing="ij"); p = np.stack([g(np.cos(A)) * g(np.cos(Bb)), g(np.cos(A)) * g(np.sin(Bb)), g(np.sin(A))], -1).reshape(-1, 3) * hs; m = len(b); f = np.array([[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(len(a) - 1) for j in range(m - 1)]); return c + p @ np.array(ax), f
rz = lambda y: float(np.interp(y, h["rim_y"], h["rim_z"])); e = V[B["skin_ears"] > .5]; er = e[e[:, 0] > 0]; ey0, ey1, ez0, ez1 = er[:, 1].min(), er[:, 1].max(), er[:, 2].min(), er[:, 2].max(); jaw = V[(np.abs(V[:, 0]) < .012) & (V[:, 1] > .05)]; lipz = V[B["skin_lips"] > .5][:, 2].mean(); jl = jaw[jaw[:, 2] < lipz - .022]; tip = jl[jl[:, 1].argmax()]; chin = np.array([0, tip[1], jaw[(jaw[:, 1] > tip[1] - .05) & (jaw[:, 1] < tip[1] - .02)][:, 2].min()]); print(WHO, "chin", chin, "ear", ey0, ey1, ez0, ez1)
sidex = lambda y, z, s: s * (np.abs(V[(np.abs(V[:, 1] - y) < .006) & (np.abs(V[:, 2] - z) < .006) & (B["skin_ears"] < .2)][:, 0]).max() + .004)
S = []; anchor = {}
for s in (1, -1):
    dv = np.array([0, (ey0 + ey1) / 2 + .004, ez0 - .020]); dv[0] = sidex(dv[1], dv[2], s); y1, y2 = ey1 + .030, ey0 - .022; a = [sidex(y1, rz(y1) + .006, s) + s * .003, y1, rz(y1) + .010]; b = [sidex(y2, rz(y2) + .004, s) + s * .003, y2, rz(y2) + .010]
    p1, n1 = taut([a, dv], .0016); p2, n2 = taut([b, dv], .0016); S += [ribbon(p1, n1, .0125, .0011), ribbon(p2, n2, .0125, .0011)]
    under = np.array([0, chin[1] - .036, chin[2] - .003]); p3, n3 = taut([p1[-1], [s * .045, (dv[1] + under[1]) / 2 + .01, (dv[2] + under[2]) / 2 - .012], under + [0, 0, -.004]], .0022, 80); S.append(ribbon(p3, n3, .0145, .0012)); anchor[s] = (p1[-1], n1[-1], p3, n3)
    ax = np.array([[0, 1, 0], np.cross(n1[-1], [0, 1, 0]), n1[-1]]); 
    tg = p1[-1] - p1[-6]; tg /= np.linalg.norm(tg); bx = np.cross(n1[-1], [0, 0, 1.]); bx /= np.linalg.norm(bx); uz = np.cross(bx, n1[-1]); c, f = box(p1[-1] + n1[-1] * .0015, [bx, uz, n1[-1]], [.0095, .0085, .0030]); OUT["div%d_v" % (s > 0)], OUT["div%d_q" % (s > 0)] = c, f
v, f, u = join(S); OUT.update(strap_v=v, strap_q=f, strap_uv=u)
# buckle under the jaw on the left side of the face, with a loose strap end
p3, n3 = anchor[-1][2], anchor[-1][3]; i = 52 if WHO == 'woman' else 40; tg = p3[i + 3] - p3[i - 3]; tg /= np.linalg.norm(tg); nn = n3[i] - (n3[i] @ tg) * tg; nn /= np.linalg.norm(nn); bn = np.cross(nn, tg); c1 = box(p3[i] + nn * .0035, [tg, bn, nn], [.017, .0105, .0042], .35); c2 = box(p3[i] + nn * .0035 + tg * .013, [tg, bn, nn], [.006, .0125, .0036], .4); c3 = box(p3[i] + nn * .0035 - tg * .016, [tg, bn, nn], [.004, .0118, .0036], .4); v, f, _ = join([c1, c2, c3]); OUT.update(buckle_v=v, buckle_q=f)
t = np.linspace(0, 1, 24)[:, None]; pe = p3[i] - tg * (.018 + (.022 if WHO == 'woman' else .010) * t) + nn * (.004 + (.003 if WHO == 'woman' else -.001) * t) + np.array([0, 0, -1.]) * ((.016 if WHO == 'woman' else .001) * t ** 1.6); v, f, u = ribbon(pe, np.tile(nn, (24, 1)), .0135, .0011); OUT.update(tail_v=v, tail_q=f, tail_uv=u)
# cradle: band around the back of the head and the dial
yb = V[(np.abs(V[:, 0]) < .02) & (V[:, 2] > -.03)][:, 1].min(); zc = rz(yb) - .013; th = np.radians(np.linspace(-112, 112, 121)); cy = .0; D = V - [0, cy, 0]; az = np.arctan2(D[:, 0], -D[:, 1]); rr = np.hypot(D[:, 0], D[:, 1]); pts = []
for a in th:
    z = zc + (.052) * (abs(a) / 1.95) ** 1.7; m = (np.abs(az - a) < .10) & (np.abs(V[:, 2] - z) < .010) & (B["skin_ears"] < .1); r = np.percentile(rr[m], 85) if m.sum() > 2 else np.nan; pts.append([a, z, r])
pts = np.array(pts); g = np.isfinite(pts[:, 2]); pts[:, 2] = np.interp(pts[:, 0], pts[g, 0], pts[g, 2]); k = np.exp(-(np.arange(-8, 9) / 4.) ** 2); r = np.convolve(np.pad(pts[:, 2], 8, mode="edge"), k / k.sum(), "valid") + .0055; p = np.stack([np.sin(th) * r, cy - np.cos(th) * r, pts[:, 1]], 1); nn = np.stack([np.sin(th), -np.cos(th), 0 * th], 1); wd = .009 + .010 * np.exp(-(th / .28) ** 2) + .004 * np.cos(th * 9) ** 2 * (np.abs(th) < 1.2); v, f, u = ribbon(p, nn, wd, .0022); OUT.update(band_v=v, band_q=f)
c = p[60] + [0, -.0022, 0]; R0 = .0135; n = 240; a = np.linspace(0, 2 * np.pi, n, endpoint=False); kn = .5 + .5 * np.tanh(3 * np.cos(a * 22)); pr = [(0, .0100, 0), (.45, .0100, 0), (.55, .0094, 0), (.62, .0100, 0), (.86, .0098, .3), (.97, .0088, .8), (1.0, .0070, 1), (1.0, .0025, 1), (.97, .0010, .6), (.9, .0, 0)]; v = np.concatenate([np.stack([np.sin(a) * R0 * (q + .055 * kf * kn), np.full(n, -y), np.cos(a) * R0 * (q + .055 * kf * kn)], 1) + c for q, y, kf in pr]); f = np.array([[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(pr) - 1) for j in range(n)]); OUT.update(dial_v=v, dial_q=f, dial_c=c)
# glasses: one curved lens (radius 82 mm around, 120 mm up and down), notch for the nose
E = (B["eyes_v"].min(0) + B["eyes_v"].max(0)) / 2; ez = E[2]; br = V[(np.abs(V[:, 0]) < .004) & (np.abs(V[:, 2] - ez - .002) < .006)][:, 1].max(); lm = .0
def lens(phi, hh, yG, R=.082, Rv=.120, tilt=-.10): z = hh; drop = Rv - np.sqrt(Rv ** 2 - z ** 2); r = R - drop; return np.stack([np.sin(phi) * r, yG - R + np.cos(phi) * r - tilt * z * -1, ez + .001 + z], -1)
P1 = np.radians(60); topf = lambda f: .0205 - .0045 * (f / P1) ** 2 - .003 * np.exp(-(f / .10) ** 2); 
def botf(f): af = np.abs(f); base = -.0275 + .0165 * np.clip((af - .42) / (P1 - .42), 0, 1) ** 1.8 + .004 * np.exp(-((af - .2) / .1) ** 2) * 0; notch = .0275 * np.exp(-(af / .155) ** 2.6); return base + notch
yG = br + .008
for it in range(60):
    f_ = np.linspace(-P1, P1, 90); G = np.concatenate([lens(f_, botf(f_) + (topf(f_) - botf(f_)) * w, yG) for w in np.linspace(0, 1, 16)]); d, i = T.query(G); s = ((G - Vo[i]) * No[i]).sum(1); lo = np.minimum(s, np.inf).min()
    if lo > .0035: break
    yG += .0006
print("lens front y %.4f bridge %.4f clearance %.4f" % (yG, br, lo)); nf, nh = 160, 30; f_ = np.linspace(-P1, P1, nf); 
def rnd(w): return w
grid = np.stack([lens(f_, botf(f_) + (topf(f_) - botf(f_)) * w, yG) for w in np.linspace(0, 1, nh)], 1); cen = np.array([0, yG - .082, ez]); nrm = grid - cen; nrm /= np.linalg.norm(nrm, axis=-1)[..., None]; fr, bk = grid + nrm * .0009, grid - nrm * .0009; ID = lambda k, i, j: k * nf * nh + i * nh + j; v = np.concatenate([fr.reshape(-1, 3), bk.reshape(-1, 3)]); f = []
for i in range(nf - 1):
    for j in range(nh - 1): f += [[ID(0, i, j), ID(0, i, j + 1), ID(0, i + 1, j + 1), ID(0, i + 1, j)], [ID(1, i, j), ID(1, i + 1, j), ID(1, i + 1, j + 1), ID(1, i, j + 1)]]
    f += [[ID(0, i, 0), ID(0, i + 1, 0), ID(1, i + 1, 0), ID(1, i, 0)], [ID(0, i, nh - 1), ID(1, i, nh - 1), ID(1, i + 1, nh - 1), ID(0, i + 1, nh - 1)]]
for j in range(nh - 1): f += [[ID(0, 0, j), ID(1, 0, j), ID(1, 0, j + 1), ID(0, 0, j + 1)], [ID(0, nf - 1, j), ID(0, nf - 1, j + 1), ID(1, nf - 1, j + 1), ID(1, nf - 1, j)]]
OUT.update(lens_v=v, lens_q=np.array(f))
def tube(p, n1, a, b, m=14, sq=.6):
    n = len(p); tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; n1 = n1 - (n1 * tg).sum(1)[:, None] * tg; n1 /= np.linalg.norm(n1, axis=1)[:, None]; b1 = np.cross(tg, n1); q = np.linspace(0, 2 * np.pi, m, endpoint=False); g = lambda x: np.sign(x) * np.abs(x) ** sq; a, b = np.broadcast_to(a, n), np.broadcast_to(b, n); v = np.concatenate([p + n1 * (a * g(np.cos(t)))[:, None] + b1 * (b * g(np.sin(t)))[:, None] for t in q]); f = np.array([[i * n + k, i * n + k + 1, ((i + 1) % m) * n + k + 1, ((i + 1) % m) * n + k] for i in range(m) for k in range(n - 1)]); return v, f
top = lens(f_, topf(f_) + .0004, yG); nt = top - cen; W_ = np.interp(np.abs(f_), [0, .25, P1 * .8, P1], [.0014, .0015, .0019, .0040]); fr1 = tube(top, nt, .0019, W_)
arms, hin = [], []
for s in (1, -1):
    st = lens(np.array([s * P1]), np.array([.004]), yG)[0]; ear = np.array([0, ey0 + .020, ez1 - .004]); ear[0] = sidex(ear[1] + .012, ear[2] + .010, s) + s * .001; end = np.array([ear[0] - s * .004, ey0 - .012, ez1 - .030]); mid = (st + ear) / 2; mid[0] = s * max(abs(mid[0]), abs(sidex(mid[1], min(mid[2], ez + .01), s))); hd = (mid - st) / np.linalg.norm(mid - st); hu = np.cross([s, 0, 0], hd); hu /= np.linalg.norm(hu); hin.append(box(st + hd * .0045 + np.array([s * .0004, 0, 0]), [hd, hu, np.cross(hd, hu)], [.0040, .0050, .0024], .45)); C = np.array([st, st + (mid - st) * .25 + [s * .003, 0, .001], mid + [s * .001, 0, .002], ear + [s * .001, .006, .003], ear + [0, -.014, -.002], end]); k = np.linspace(0, 1, 6); t = np.linspace(0, 1, 60); from_ = np.stack([np.interp(t, k, C[:, i]) for i in range(3)], 1)
    for _ in range(40): from_[1:-1] = .5 * from_[1:-1] + .25 * (from_[:-2] + from_[2:])
    q, _n = push(from_, .0022); q[:12] = from_[:12]
    for _ in range(12): q[1:-1] = .5 * q[1:-1] + .25 * (q[:-2] + q[2:])
    side = np.tile([s, 0, 0.], (60, 1)); arms.append(tube(q, side, .0014, np.interp(t, [0, .08, .5, .8, 1], [.0044, .0038, .0027, .0024, .0030])))
v, f, _ = join([fr1] + arms); OUT.update(frame_v=v, frame_q=f); v, f, _ = join(hin); OUT.update(hinge_v=v, hinge_q=f)
pads = []
for s in (1, -1):
    c = lens(np.array([s * .118]), np.array([.0035]), yG)[0] - [0, .0060, .001]; ax = np.array([[.6 * s, .25, .75], [0, 1, 0], [1, 0, 0]], float); ax[0] /= np.linalg.norm(ax[0]); ax[1] -= (ax[1] @ ax[0]) * ax[0]; ax[1] /= np.linalg.norm(ax[1]); ax[2] = np.cross(ax[0], ax[1]); pads.append(box(c, ax, [.0058, .0036, .0013], .7))
v, f, _ = join(pads); OUT.update(pads_v=v, pads_q=f)
# rain and mud on the lens
def drops(n, r0, r1, fl):
    P = []; a = np.linspace(0, np.pi / 2, 6); b = np.linspace(0, 2 * np.pi, 13)
    for i in range(n):
        f = rng.uniform(-.95, .95) * P1; z = botf(f) + (topf(f) - botf(f)) * rng.uniform(.08, .92); r = r0 * (r1 / r0) ** (rng.random() ** 2.2); c = lens(np.array([f]), np.array([z]), yG)[0]; n_ = (c - cen) / np.linalg.norm(c - cen); u = np.cross([0, 0, 1.], n_); u /= np.linalg.norm(u); w = np.cross(n_, u); wob = 1 + .12 * np.sin(b * 2 + rng.uniform(0, 6)) + .08 * np.sin(b * 3 + rng.uniform(0, 6)); sg = 1 + .35 * rng.random() * (r > .0009)
        g = np.array([c + n_ * (.00088 + r * fl * np.sin(q)) + u * r * np.cos(q) * np.cos(t) * k + w * r * np.cos(q) * np.sin(t) * k * sg for q in a for t, k in zip(b, wob)]); P.append((g, np.array([[x * 13 + y, x * 13 + y + 1, (x + 1) * 13 + y + 1, (x + 1) * 13 + y] for x in range(5) for y in range(12)])))
    return join(P)
v, f, _ = drops(46, .00035, .0019, .42); OUT.update(rain_v=v, rain_q=f); v, f, _ = drops(30, .0003, .0016, .25); OUT.update(dirt_v=v, dirt_q=f); OUT["lens_c"] = cen
# strap, buckle and divider follow the jaw: mean of the skin movement around each point
def follow(p, lim=14, sg=.011): d, i = T.query(p, lim); w = np.exp(-(d / sg) ** 2 / 2) + 1e-9; w /= w.sum(1)[:, None]; Dv = B["skin_d"][:, ok]; return (Dv[:, i] * w[None, ..., None]).sum(2).astype(np.float32)
def followt(p, lim=14, sg=.011): d, i = T.query(p, lim); w = np.exp(-(d / sg) ** 2 / 2) + 1e-9; w /= w.sum(1)[:, None]; return (B["skin_t"][ok][i] * w).sum(1).astype(np.float32)
OUT["strap_d"] = follow(OUT["strap_v"]); cb = OUT["buckle_v"].mean(0)[None]; db = follow(cb); OUT["buckle_d"] = np.repeat(db, len(OUT["buckle_v"]), 1); OUT["tail_d"] = np.repeat(db, len(OUT["tail_v"]), 1)
OUT["names"] = np.array(B["names"]); np.savez(L + "hd30_%s_parts%s.npz" % (WHO, AB.SUF), **{k: (a.astype(np.float32) if a.dtype == np.float64 else a) for k, a in OUT.items()}); print("parts", {k: a.shape for k, a in OUT.items() if k.endswith("_v")})
