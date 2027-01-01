"""hd30_sculpt.py who : own sculpted shapes added to lib/hd30_{who}_base.npz (run after hd30_base.py, before parts and hair): x_smile (lifted corners, cheek apples, folds from the nose past the mouth), x_eyes (crow's feet), x_breath (nostrils, throat)"""
import numpy as np, sys
WHO = sys.argv[1]; F = "/root/collie/lib/hd30_%s_base.npz" % WHO; B = dict(np.load(F)); names = [str(n) for n in B["names"]]; n0 = len([n for n in names if not n.startswith("x_")]); names = names[:n0]
if "raw_d" not in B: B["raw_d"] = B["skin_d"][:n0].copy()
D = B["raw_d"].copy(); V = B["skin_v"].astype(float); lt, lv = B["skin_lt"], B["skin_lv"]; st = np.concatenate([[0], np.cumsum(lt)[:-1]]); q4 = lv[st[:, None] + np.arange(4)]; E = np.unique(np.sort(np.concatenate([q4[:, [0, 1]], q4[:, [1, 2]], q4[:, [2, 3]], q4[:, [3, 0]]]), 1), axis=0); deg = np.bincount(E.ravel(), minlength=len(V)).astype(float)
Nn = np.zeros_like(V); fn = np.cross(V[q4[:, 2]] - V[q4[:, 0]], V[q4[:, 3]] - V[q4[:, 1]]); [np.add.at(Nn, q4[:, i], fn) for i in range(4)]; Nn /= np.linalg.norm(Nn, axis=1)[:, None] + 1e-12
def lap(d, it, w):
    for _ in range(it): s = np.zeros_like(d); np.add.at(s, E[:, 0], d[E[:, 1]]); np.add.at(s, E[:, 1], d[E[:, 0]]); d = d + w[:, None] * .6 * (s / deg[:, None] - d)
    return d
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); lips = V[B["skin_lips"] > .5]; mz = lips[np.abs(lips[:, 0]).argsort()[-30:], 2].mean(); mx = lips[:, 0].max(); my = lips[np.abs(lips[:, 0]).argsort()[-30:], 1].mean(); ey = (B["eyes_v"].min(0) + B["eyes_v"].max(0)) / 2; ex = (B["eyes_v"][:, 0].max() + B["eyes_v"][B["eyes_v"][:, 0] > 0][:, 0].min()) / 2; c = V[(np.abs(V[:, 0]) < .012) & (V[:, 2] < ey[2]) & (V[:, 2] > ey[2] - .06)]; nose = c[c[:, 1].argmax()]; print(WHO, "mouth corner", mx, my, mz, "nose", nose, "eye x", ex)
x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; sg = np.sign(V[:, 0]); front = ss((y - .035) / .02); g = lambda cx, cz, rx, rz: np.exp(-((x - cx) / rx) ** 2 - ((z - cz) / rz) ** 2) * front
dl = np.sqrt(np.maximum(x - mx, 0) ** 2 + (np.maximum(np.abs(z - mz) - .010, 0)) ** 2); far = ss((dl - .003) / .008)
for i, n in enumerate(names):
    if n.startswith(("mouthSmile", "mouthDimple", "mouthStretch", "cheekSquint")): D[i] = lap(D[i].astype(float), 60, far)          # the kit's hard creases beside the mouth
S = {}
def fold(P, x=x, z=z):
    """signed distance to a line in the front view: + = outer (cheek) side; t along it 0..1"""
    P = np.array(P); q = np.stack([x, z], 1); best = np.full(len(q), 9.); sd = best.copy(); tt = best * 0
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; ab = b - a; t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1); d = q - a - t[:, None] * ab; r = np.hypot(d[:, 0], d[:, 1]); s = np.sign(ab[0] * d[:, 1] - ab[1] * d[:, 0]); m = r < best; best[m] = r[m]; sd[m] = (r * s)[m]; tt[m] = (i + t[m]) / (len(P) - 1)
    return sd, tt
t = np.linspace(0, 1, 14); A, C1, C2, Bp = [np.array(q) for q in ((.0165, nose[2] + .0055), (.027, nose[2] - .001), (mx + .0175, mz + .013), (mx + .0165, mz - .011))]; crv = np.array([(1 - q) ** 3 * A + 3 * (1 - q) ** 2 * q * C1 + 3 * (1 - q) * q * q * C2 + q ** 3 * Bp for q in t])
zu = np.abs(x) < mx; sk = (y > my - .012)
# inner face of the closed lips, measured: how far forward the teeth may come
IX = np.arange(0, .027, .002); IY = np.array([np.quantile(y[(np.abs(x - a) < .0016) & (np.abs(z - mz) < .008) & (y > my - .012) & (Nn[:, 1] < .1)], .5) if ((np.abs(x - a) < .0016) & (np.abs(z - mz) < .008) & (y > my - .012) & (Nn[:, 1] < .1)).sum() > 2 else np.nan for a in IX]); IY = np.interp(IX, IX[~np.isnan(IY)], IY[~np.isnan(IY)]); print("lip inside y", (IY * 1000).round(1))
arcx = np.clip(1 - (x / (mx * 1.08)) ** 2, 0, 1); lz = z - mz; up2 = arcx * front * ss((y - np.interp(x, IX, IY) + .004) / .003) * ss((lz + .0010) / .0020) * ss((.0125 - lz) / .009); lo2 = arcx * front * ss((y - np.interp(x, IX, IY) + .004) / .003) * ss((-.0010 - lz) / .0020) * ss((.014 + lz) / .009)
def smile(side):
    f = ss((V[:, 0] * side + .010) / .020); d = np.zeros_like(V); co = g(mx, mz, .013, .011); d[:, 2] += .0034 * co; d[:, 0] += sg * .0040 * co; d[:, 1] -= .0036 * co
    ap = g(ex + .005, (ey[2] + mz) / 2 + .001, .019, .0135); d += Nn * (.0068 * ap)[:, None]; d[:, 2] += .0046 * ap; hol = g(mx + .020, mz - .004, .012, .014); d -= Nn * (.0016 * hol)[:, None]
    s, tt = fold(crv); e = ss(tt / .12) * ss((1 - tt) / .30); lipw = 1 - np.clip(B["skin_lips"] * 1.5, 0, 1); cr = np.exp(-(np.where(s > 0, s / .0026, s / .0036)) ** 2); ri = np.exp(-((s - .0085) / .0060) ** 2); d += Nn * (((-.0014 if WHO == 'woman' else -.0019) * cr + (.0016 if WHO == 'woman' else .0020) * ri) * e * lipw * front)[:, None]
    up = B["skin_lips"] * (z > mz - .001) * np.clip(1 - (x / (mx * 1.05)) ** 2, 0, 1); outer = ss((y - (np.interp(x, IX, IY) + .0015)) / .005); d[:, 2] += .0030 * up2; d[:, 1] -= (.0012 + .0016 * outer) * up2; d[:, 1] -= .0012 * outer * lo2; d[:, 2] -= .0006 * lo2; ch = g(0, mz - .028, .017, .009); d += Nn * (.0010 * ch)[:, None]; near = np.clip(up2 + lo2, 0, 1); d = lap(d, 8, near); return d * f[:, None]
S["x_smileLeft"], S["x_smileRight"] = smile(-1), smile(1)
d = np.zeros_like(V)
for k, (a, l) in enumerate(((.35, .016), (.02, .018), (-.35, .017))): p0 = np.array([ex + .0195, ey[2] + .001 + (1 - k) * .004]); s, tt = fold([p0, p0 + l * np.array([np.cos(a), np.sin(a)])]); d -= Nn * (.0008 * np.exp(-(s / .0020) ** 2) * ss(tt / .2) * ss((1 - tt) / .4))[:, None]
bag = np.exp(-((x - ex) / .013) ** 2 - ((z - ey[2] + .014) / .0045) ** 2) * front; d += Nn * (.0014 * bag)[:, None]; S["x_eyes"] = d
d = np.zeros_like(V); nw = np.exp(-((x - .0135) / .005) ** 2 - ((z - nose[2] + .002) / .006) ** 2) * ss((y - nose[1] + .035) / .01); d[:, 0] += sg * .0011 * nw; thr = np.exp(-((x - .018) / .012) ** 2) * ss((mz - .055 - z) / .02); d += Nn * (.0016 * thr)[:, None]; S["x_breath"] = d
B["skin_d"] = np.concatenate([D, np.stack(list(S.values())).astype(np.float32)]).astype(np.float32); B["names"] = np.array(names + list(S))
if "raw_teeth" not in B: B["raw_teeth"] = B["teeth_d"][:n0].copy()
if "raw_tv" not in B: B["raw_tv"] = B["teeth_v"].copy()
tv = B["raw_tv"].astype(float).copy(); jw = np.linalg.norm(B["raw_teeth"][names.index("jawOpen")], axis=1) > .002; tl, tq = B["teeth_lt"], B["teeth_lv"]; ts = np.concatenate([[0], np.cumsum(tl)[:-1]]); nx = np.arange(len(tq)) + 1; nx[ts + tl - 1] = ts
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; nc, cid = connected_components(coo_matrix((np.ones(len(tq)), (tq, tq[nx])), (len(tv), len(tv))), False); gum = cid == np.bincount(cid).argmax(); rg = np.random.default_rng(5 if WHO == "woman" else 6); tax = np.abs(tv[:, 0]); front_y = np.quantile(tv[~gum & ~jw & (tax < .006)][:, 1], .98); F0 = IY[1] - .0013 - front_y; print("teeth forward %.1f mm" % (F0 * 1000)); bow = np.clip(1 - (tax / .0235) ** 2, 0, 1); tone = np.ones(len(tv))
tv[~jw, 1] += (F0 * bow)[~jw]; tv[jw, 1] += ((F0 - .0010) * bow)[jw]
for i in range(nc):
    m = cid == i
    if m.sum() > 1000: continue
    c0 = tv[m].mean(0); lower = jw[m].mean() > .5; a = rg.normal(0, .028); r2 = rg.normal(0, .035); q = tv[m] - c0; q = np.stack([q[:, 0] * np.cos(a) - q[:, 2] * np.sin(a), q[:, 1], q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)], 1); q = np.stack([q[:, 0] * np.cos(r2) - q[:, 1] * np.sin(r2), q[:, 0] * np.sin(r2) + q[:, 1] * np.cos(r2), q[:, 2]], 1); q[:, 0] *= .965; fr_ = np.clip(1 - (abs(c0[0]) / .026) ** 2, 0, 1); gr = (.0018 if not lower else .0008) * (.35 + .65 * fr_) + rg.normal(0, .00016); q[:, 2] = (q[:, 2].max() - (q[:, 2].max() - q[:, 2]) * (1 + gr / np.ptp(q[:, 2]))) if not lower else (q[:, 2].min() + (q[:, 2] - q[:, 2].min()) * (1 + gr / np.ptp(q[:, 2]))); tv[m] = c0 + q + [0, rg.normal(0, .00018), 0]; tone[m] = rg.uniform(.90, 1.0) * (1 - .14 * ss((abs(c0[0]) - .010) / .012))
gu = gum & ~jw; edge_z = np.quantile(tv[gu & (tax < .012) & (tv[:, 1] > front_y + F0 - .006)][:, 2], .04); tv[gu, 1] -= .75 * (F0 * bow)[gu] * ss((tv[gu, 2] - edge_z - .002) / .006); tv[gu, 2] += .0022 * np.exp(-((tv[gu, 2] - edge_z) / .0045) ** 2) * ss((tv[gu, 1] - front_y - F0 + .040) / .020); gl_ = gum & jw; ez_ = np.quantile(tv[gl_ & (tax < .012) & (tv[:, 1] > front_y + F0 - .009)][:, 2], .96); tv[gl_, 2] -= .0012 * np.exp(-((tv[gl_, 2] - ez_) / .0045) ** 2)
B["teeth_v"] = tv.astype(np.float32); B["teeth_tone"] = tone.astype(np.float32); B["teeth_gum"] = gum.astype(np.float32)
td = B["raw_teeth"].copy(); jo = names.index("jawOpen"); low = np.linalg.norm(td[jo], axis=1) > .002; td[jo][low] += np.array([0, -.0020, -.0046], np.float32); B["teeth_d"] = td          # lower teeth stay behind the lip
for p in [q for q in ("eyes", "teeth", "tongue", "lash") if q + "_d" in B]: B[p + "_d"] = np.concatenate([B[p + "_d"][:n0], np.zeros((len(S),) + B[p + "_d"].shape[1:], np.float32)])
np.savez(F, **B); print("shapes", len(B["names"]))
