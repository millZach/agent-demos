"""trk48.py IN OUT A-B|f,f,f (trk26 = truck with a lighter bed; the inside of the bed also replaces the pitch-black one of the film until the leap, V0 to V1): takes the pickup out of the finished pictures raw/IN and puts the 3D one with its tailgate down in the same place (pictures: trk31.py, shift and tones: trkmeas.py, trkcurve.py), with the film's haze, darkness, softness and running blur.
From X0 to X1 it melts into the film's own truck, whose tailgate is down there as well.
env: BL = running blur (1 = like the film), SOFT = softness in points, GA = middle tones, GB = the same close by, SAT = colour, SP = strength of the shadow, X0 X1, IN0 = first picture (comes in over 6), N programs"""
import os, sys, json, cv2, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from multiprocessing import Pool
import trkmeas as T
E = os.environ.get; R = "/root/collie/raw/"; LUM = T.LUM; J = T.J; KY = 1088 / 704
BL, SOFT, GA, GB, SAT, SP, X0_, X1_, IN0, SF, V0, V1, WL = (float(E(k, d)) for k, d in (("BL", 1), ("SOFT", .9), ("GA", 1.2), ("GB", 1.5), ("SAT", 1), ("SP", 1.25), ("X0", 919), ("X1", 927), ("IN0", 800), ("SF", 1.7), ("V0", 935), ("V1", 939), ("WL", .6))); TG = E("TG", "t28")
import glob
for _p in glob.glob("/root/collie/cache/%s_?.json" % TG): J.update({int(k): v for k, v in json.load(open(_p)).items() if int(k) not in J})
M = np.load("/root/collie/cache/trkcurve.npy"); M = np.concatenate([M, np.repeat(M[-1:], 4, 0)]); M[-4:, 0] = M[-5, 0] + np.arange(1, 5)          # per picture: frame, shift x, shift y, dark, bright, haze blue, green, red
def blur(x, sx, sy=None): sy = sx if sy is None else sy; return cv2.GaussianBlur(x, (0, 0), sigmaX=max(sx, .01), sigmaY=max(sy, .01), borderType=cv2.BORDER_REPLICATE)
def fill(img, om, wy=.15):
    """the masked part drawn on from its edge, mostly sideways (so the line between road and trees stays level)"""
    H, W = om.shape; ys, xs = np.nonzero(om); n = len(ys); out = img.copy()
    if n == 0: return out
    o = 1 - om.astype(np.float32); soft = blur(img * o[..., None], 1.6) / (blur(o, 1.6)[..., None] + 1e-4); ix = -np.ones((H, W), np.int64); ix[ys, xs] = np.arange(n); dg = np.zeros(n); rh = np.zeros((n, 3)); A, B, V = [], [], []
    for dy, dx, w in ((0, 1, 1.), (0, -1, 1.), (1, 0, wy), (-1, 0, wy)):
        y, x = ys + dy, xs + dx; k = np.nonzero((y >= 0) & (y < H) & (x >= 0) & (x < W))[0]; dg[k] += w; j = ix[y[k], x[k]]; e = j < 0; np.add.at(rh, k[e], w * soft[y[k][e], x[k][e]]); A.append(k[~e]); B.append(j[~e]); V.append(np.full((~e).sum(), -w))
    G = sp.csc_matrix((np.concatenate([dg + 1e-9, *V]), (np.concatenate([np.arange(n), *A]), np.concatenate([np.arange(n), *B]))), shape=(n, n)); out[ys, xs] = sl.splu(G).solve(rh); return out
TN = np.load("/root/collie/cache/t30tone.npy")
def tone(f):
    cv2.setNumThreads(1); c, b, a, ai, _ = load(f, 2); l = blur(c, 1.2) @ LUM; k = a > .9; return [f, np.percentile(l[k], 3), np.percentile(l[k], 97)]
def load(f, s):
    """like trkmeas.load, but the truck from raw/<TG>c, the inside of its bed from raw/<TG>i; place without truck and outline from t25 as long as they exist (until 936)"""
    j = J[f]; z = j["z"]; x0, y0, x1, y1 = j["box"]; kx, ky = 1.5 / z, KY / z; X0, Y0, X1, Y1 = int(np.floor(x0 * kx)), int(np.floor(y0 * ky)), int(np.ceil(x1 * kx)), int(np.ceil(y1 * ky)); W, H = (X1 - X0) * s, (Y1 - Y0) * s; o = []; A = np.array([[kx * s, 0, (x0 * kx - X0) * s + kx * s / 2 - .5], [0, ky * s, (y0 * ky - Y0) * s + ky * s / 2 - .5]], np.float32)
    for q in (TG + "c", TG + "b", TG + "a", TG + "i"):
        i = cv2.imread(R + q + "/%04d.png" % f, -1 if q[-1] in "ai" else 1); i = np.zeros((y1 - y0, x1 - x0) + ((3,) if q[-1] == "b" else ()), np.float32) if i is None else (i[..., 3] if q[-1] in "ai" else i).astype(np.float32); i = cv2.GaussianBlur(i, (0, 0), .4 / (kx * s)) if kx * s < 1 else i; o.append(cv2.warpAffine(i, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    o[2] = np.maximum(o[2], o[3]); return o[0], o[1], o[2] / 255, o[3] / 255, (X0, Y0)
def at(Q, f): x = min(max(f, Q[0, 0]), Q[-1, 0]) - Q[0, 0]; i = min(int(x), len(Q) - 2); return Q[i] * (1 - (x - i)) + Q[i + 1] * (x - i)
def make(kk, P):
    f = kk / 2; s = 3; m = at(M, f); dx, dy, D, W = m[1:5]; c, b, a, ai, (X0, Y0) = load(kk, s); h, w = a.shape; h1, w1 = h // s, w // s; t = J[kk]["truck"]; gx0, gx1 = t[0] * 1.5 - X0 + dx, t[2] * 1.5 - X0 + dx; gy0, gy1 = t[1] * KY - Y0 + dy, t[3] * KY - Y0 + dy; gw, gh = gx1 - gx0, gy1 - gy0
    # ---- the truck with the film's running blur: a short shutter at double rate (.28 of a step) and the half added afterwards (.36)
    ref = np.array(J[kk]["ref"], np.float32) * np.array([1.5 * s, KY * s], np.float32) - np.array([X0 * s, Y0 * s], np.float32); cen = (ref[:, 0] + ref[:, 1]) * .3 + ref[:, 2] * .4; bar = ref[:, 1] - ref[:, 0]; sz = np.linalg.norm(bar, axis=1); an = np.arctan2(bar[:, 1], bar[:, 0])
    lin = lambda x: (x / 255) ** 2.2; cl, bl = lin(c), lin(b); A3 = a[..., None]; us = np.linspace(-.32 * BL, .32 * BL, 21); ws = np.clip((.32 - np.abs(us) / max(BL, 1e-3)) / .28, 0, 1) + 1e-3; ws /= ws.sum(); cp = al = ii = 0
    for u, wu in zip(us, ws):
        g = 1 + (sz[2] - sz[0]) / (2 * sz[1]) * u; r = (an[2] - an[0]) / 2 * u; A = np.array([[g * np.cos(r), -g * np.sin(r), 0], [g * np.sin(r), g * np.cos(r), 0]], np.float32); A[:, 2] = cen[1] + (cen[2] - cen[0]) / 2 * u + (cen[2] + cen[0] - 2 * cen[1]) / 2 * u * u + np.array([dx * s, dy * s]) - A[:, :2] @ cen[1]
        cp = cp + wu * cv2.warpAffine(cl * A3, A, (w, h), flags=cv2.INTER_LINEAR); al = al + wu * cv2.warpAffine(a, A, (w, h), flags=cv2.INTER_LINEAR); ii = ii + wu * cv2.warpAffine(ai, A, (w, h), flags=cv2.INTER_LINEAR)
    dn = lambda x: cv2.resize(blur(x, SOFT * s), (w1, h1), interpolation=cv2.INTER_AREA); al = dn(al); ii = np.minimum(dn(ii), al); tr = np.clip(dn(cp) / np.maximum(al, 1e-3)[..., None], 0, 1) ** (1 / 2.2) * 255
    # ---- its shadow on the ground (share of the light that is left)
    k = cv2.erode((a < .03).astype(np.float32), np.ones((5, 5), np.uint8)); sd = np.clip(((cl @ LUM) + .002) / ((bl @ LUM) + .002), .02, 1); sd = blur(sd * k, 2 * s, .8 * s) / (blur(k, 2 * s, .8 * s) + 1e-3); far = blur(k, 2 * s, .8 * s) < .02; sd[far] = .5
    sd = cv2.warpAffine(sd, np.array([[1, 0, dx * s], [0, 1, dy * s]], np.float32), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); sd = dn(sd); pm = 933 * KY / 1.5 / (J[kk]['dist'] + 1.5); sd = cv2.warpAffine(sd, np.array([[1, 0, 0], [0, 1, -.035 * pm]], np.float32), (w1, h1), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); yy, xx = np.mgrid[0:h1, 0:w1].astype(np.float32); sd = 1 + (sd - 1) * np.clip((yy - (gy0 + .70 * gh)) / (.10 * gh), 0, 1); ft = al * np.clip((yy - (gy1 - .055 * gh)) / (.02 * gh), 0, 1); ct = np.clip(blur(ft, .022 * gw, .014 * gw) * 2.2, 0, 1); sd = sd * (1 - .6 * ct)
    # ---- the film picture around it, and what of the old truck stands out in it
    q = np.zeros((h1, w1, 3), np.float32); ya, xa = max(0, -Y0), max(0, -X0); src = P[max(0, Y0):Y0 + h1, max(0, X0):X0 + w1].astype(np.float32); q[ya:ya + src.shape[0], xa:xa + src.shape[1]] = src; L = q @ LUM
    col = lambda u0, u1: np.median(L[:, int(np.clip(u0, 0, w1 - 3)):int(np.clip(u1, 3, w1))], 1); lb, rb = blur(col(gx0 - .62 * gw, gx0 - .22 * gw)[:, None].astype(np.float32), .01, 1.5), blur(col(gx1 + .22 * gw, gx1 + .62 * gw)[:, None].astype(np.float32), .01, 1.5); v = np.clip((xx - gx0) / gw, 0, 1); bg = lb * (1 - v) + rb * v
    box = (xx > gx0 - .18 * gw - 4) & (xx < gx1 + .18 * gw + 4) & (yy > gy0 - .05 * gh - 2) & (yy < gy1 + .15 * gh + 4); old = (((L < D + .70 * (bg - D)) | ((q[..., 2] - q[..., 1] > 9) & (L < bg * 1.02))) & box) | ((L > bg + .30 * (255 - bg) + 8) & (yy > gy0 - .08 * gh - 2) & (yy < gy0 + .42 * gh) & (xx > gx0 - .05 * gw) & (xx < gx1 + .08 * gw)); old = old.astype(np.uint8); old = cv2.morphologyEx(old, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); nn, lab, st, _ = cv2.connectedComponentsWithStats(old, connectivity=8)
    if nn > 1: old = np.isin(lab, 1 + np.nonzero(st[1:, 4] > .08 * st[1:, 4].max())[0]).astype(np.uint8)
    mv = np.abs(cen[2] - cen[0]) / 2 / s; ex, ey = int(round(3 + .16 * BL * mv[0])), int(round(3 + .16 * BL * mv[1])); old = cv2.dilate(old, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ex + 1, 2 * ey + 1))).astype(bool); pl = fill(q, old)
    # ---- grain of the forest and the road beside it, mirrored at the edge of the filled part
    full = P.astype(np.float32); fo = np.ones(full.shape[:2], np.float32); fo[max(0, Y0):max(0, Y0) + src.shape[0], max(0, X0):max(0, X0) + src.shape[1]] = 1 - old[ya:ya + src.shape[0], xa:xa + src.shape[1]].astype(np.float32); sg = max(3., .06 * gw); hp = (full - blur(full * fo[..., None], sg) / (blur(fo, sg)[..., None] + 1e-3)) * blur(fo, 1.0)[..., None] ** 2; hp = np.clip(hp, -14, 14); rows = old.any(1)
    if rows.any():
        eL = np.where(rows, old.argmax(1), np.nan); eR = np.where(rows, w1 - 1 - old[:, ::-1].argmax(1), np.nan); i = np.arange(h1); ok = np.isfinite(eL); eL, eR = np.interp(i, i[ok], eL[ok]), np.interp(i, i[ok], eR[ok]); eL, eR = [blur(e_.astype(np.float32)[:, None], .01, 3) for e_ in (eL, eR)]
        rm = lambda e_: cv2.remap(hp, (2 * e_ - xx + X0).astype(np.float32), (yy + Y0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); wr = np.clip((xx - (eL + eR) / 2) / (.3 * gw) + .5, 0, 1)[..., None]; pl = pl + (rm(eL) * (1 - wr) + rm(eR) * wr) * .8 * np.clip((cv2.distanceTransform(old.astype(np.uint8), cv2.DIST_L2, 5) - 1.5) / 4, 0, 1)[..., None]
    om = np.clip(blur(cv2.erode(old.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), 1.3) * 1.15, 0, 1)[..., None]; base = q * (1 - om) + pl * om
    # ---- haze lies over the shadow and over the dark parts of the truck
    hz = m[5:8] / max(m[5:8].mean(), 1); Hz = D * (1 + .5 * (hz - 1)); base = np.minimum(base, Hz + np.maximum(base - Hz, 0) * np.clip(sd, .02, 1)[..., None] ** SP)
    l = tr @ LUM; core = al > .9; Dg, Wg = at(TN, f)[1:3]; v = np.clip((l - Dg) / max(Wg - Dg, 8), 0, 1.1); near = np.clip((f - 895) / 25, 0, 1); l2 = D + (W - D) * v ** (GA + (GB - GA) * near); cc = (tr - l[..., None]) * ((W - D) / max(Wg - Dg, 8)) * (SAT + (SF - SAT) * np.clip((912 - f) / 30, 0, 1)); rd = np.clip((cc[..., 2] - cc[..., 1]) / 14, 0, 1)[..., None]; cc = cc * (.25 + .75 * rd); new = l2[..., None] + cc + (Hz - D) * (1 - v[..., None].clip(0, 1)); cl_ = float(np.clip((f - 915) / 22, 0, 1)); wall = np.clip((95 - l2) / 40, 0, 1) * np.clip(ii / np.maximum(al, .02), 0, 1); new = new * (1 - (1 - WL) * cl_ * wall)[..., None]          # walls of the bed get darker towards the leap, where the film shows them dark; blanket and box stay light
    return base * (1 - al[..., None]) + new.clip(0, 255) * al[..., None], (X0, Y0, xa, ya, src.shape[1], src.shape[0]), base, old, new.clip(0, 255), ii
def share(f): u = float(np.clip((X1_ - f) / (X1_ - X0_), 0, 1)); return u * u * (3 - 2 * u) * float(np.clip((f - IN0 + 1) / 6, 0, 1))
def one(kk):
    f = kk / 2; cv2.setNumThreads(1); P = cv2.imread(R + I_ + "/%04d.jpg" % kk); u = share(f); v = float(np.clip((V1 - f) / (V1 - V0), 0, 1)) * float(np.clip((f - IN0 + 1) / 6, 0, 1)); v = v * v * (3 - 2 * v)
    if u > 0 or v > 0:
        out, (X0, Y0, xa, ya, ww, hh), base, old, new, ii = make(kk, P); sl_ = (slice(max(0, Y0), max(0, Y0) + hh), slice(max(0, X0), max(0, X0) + ww)); c_ = (slice(ya, ya + hh), slice(xa, xa + ww)); z = P[sl_].astype(np.float32); z = z + (out[c_] - z) * u; i_ = (ii[c_] * v * (1 - u))[..., None]; z = z * (1 - i_) + new[c_] * i_; P[sl_] = (z + .5).clip(0, 255).astype(np.uint8)
    cv2.imwrite(R + O_ + "/%04d.jpg" % kk, P, [1, 97]); return kk
if __name__ == "__main__" and sys.argv[1] == "tone":
    with Pool(int(E("N", 14))) as p: G = np.array(p.map(tone, range(800, 937)), float)
    n = len(G); md = lambda v: np.array([np.median(v[max(0, i - 4):i + 5]) for i in range(n)]); x = np.arange(n); K = np.exp(-((x[:, None] - x[None]) / 4) ** 2 / 2); K /= K.sum(1, keepdims=True); G[:, 1], G[:, 2] = K @ md(G[:, 1]), K @ md(G[:, 2]); np.save("/root/collie/cache/%stone.npy" % TG, G); print("dark and bright of the 3D truck", np.round(G[::17], 0).tolist())
elif __name__ == "__main__":
    I_, O_ = sys.argv[1:3]; os.makedirs(R + O_, exist_ok=True); F = [int(x) for x in sys.argv[3].split(",")] if "," in sys.argv[3] else list(range(int(sys.argv[3].split("-")[0]), int(sys.argv[3].split("-")[-1]) + 1, 2))
    with Pool(int(E("N", 14))) as p: r = p.map(one, F, chunksize=1)
    print(O_, len(r), "pictures")
