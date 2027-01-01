"""bark30.py: trunks with real relief: eight shapes, bark from scans (Poly Haven, CC0: height and colour), wrapped round a trunk that swells at the root, bends a little and tapers.
Every trunk gets the scan twice, shifted at random from metre to metre and mixed, so no knot comes back above itself.   ->  lib/bark30.npz
run in the venv:  ../cache/venv/bin/python bark30.py"""
import numpy as np, cv2, time
T = "/root/collie/dl/ph/tex/"; t0 = time.time()
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
SPAN = {}
def hgt(a):
    h = cv2.imread(T + a + "_disp_2k.jpg", 0).astype(np.float32); n = h.shape[1]; h = cv2.resize(h, (1024, 1024 * h.shape[0] // n), interpolation=cv2.INTER_AREA); k = h.shape[1] // 5 | 1; p = np.tile(h, (3, 3)); b = cv2.GaussianBlur(p, (0, 0), k / 3.); H, W = h.shape; d = (p - b)[H:2 * H, W:2 * W]; lo, hi = np.percentile(d, (1.5, 98.5)); SPAN[a] = float(hi - lo) / 255; return np.clip((d - lo) / (hi - lo), 0, 1.15)          # only the relief of the bark, without the swellings of the scan; 0 = bottom of a crack, 1 = ridge
def look(img, u, v):
    """u, v in repeats"""
    H, W = img.shape; x = (u % 1) * W; y = (-v % 1) * H; i, j = np.floor(y).astype(int), np.floor(x).astype(int); a, b = y - i, x - j; g = lambda p, q: img[p % H, q % W]; return (g(i, j) * (1 - b) + g(i, j + 1) * b) * (1 - a) + (g(i + 1, j) * (1 - b) + g(i + 1, j + 1) * b) * a
KNOT = {"bark_brown_02": [(38, 293, 32), (72, 150, 17), (205, 97, 19), (256, 228, 34), (333, 205, 31), (190, 300, 28), (190, 352, 25), (378, 365, 28), (72, 178, 14)], "bark_brown_01": [(28, 115, 36), (86, 142, 24), (318, 98, 32), (252, 165, 24), (347, 180, 34), (393, 165, 20)], "chinese_cedar_bark": [(150, 222, 36), (298, 255, 25), (20, 255, 34), (385, 285, 32), (310, 140, 30), (335, 305, 24)], "tree_bark_03": [(130, 120, 15), (146, 255, 17), (130, 340, 18)]}          # x, y, size in 400ths of the scan
def clean(a):
    """scan without knots -> NAME_ck_diff_2k.jpg, NAME_ck_disp_2k.jpg"""
    if a not in KNOT: return a
    im = [cv2.imread(T + a + "_%s_2k.jpg" % k, f).astype(np.float32) for k, f in (("diff", 1), ("disp", 0))]; im = [np.dstack([im[0], cv2.resize(im[1], im[0].shape[1::-1])])][0]; n = im.shape[0]; K = np.array(KNOT[a], float) * n / 400; soft = lambda v: cv2.resize(cv2.GaussianBlur(np.tile(cv2.resize(v, (256, 256), interpolation=cv2.INTER_AREA), (3, 3, 1)), (0, 0), 9.0)[250:518, 250:518], (n * 268 // 256, n * 268 // 256), interpolation=cv2.INTER_LINEAR)[6 * n // 256:6 * n // 256 + n, 6 * n // 256:6 * n // 256 + n]; low = soft(im); r = np.random.default_rng(7); src = im.copy(); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); per = lambda d: (d + n / 2) % n - n / 2
    for x, y, s in K:
        best = None
        for _ in range(900):
            dx, dy = r.normal(0, n * .10), r.uniform(-n / 2, n / 2); d = np.hypot(per(K[:, 0] - x - dx) , per(K[:, 1] - y - dy) / 1.25)
            if (d < (K[:, 2] + s) * 1.12).any(): continue
            t = np.linspace(0, 6.283, 24, endpoint=False); X, Y = (x + 1.25 * s * np.cos(t)).astype(int), (y + 1.5 * s * np.sin(t)).astype(int); e = np.abs(low[Y % n, X % n] - low[(Y + int(dy)) % n, (X + int(dx)) % n]).mean() + abs(dx) / n * 20
            if best is None or e < best[0]: best = (e, int(dx), int(dy))
        if best is None: print("no place for knot", a, x, y); continue
        _, dx, dy = best; q = np.hypot(per(xx - x), per(yy - y) / 1.25) / s; m = 1 - np.clip((q - .85) / .45, 0, 1); m = (m * m * (3 - 2 * m))[..., None]; g = np.roll(np.roll(src, -dy, 0), -dx, 1); im = im * (1 - m) + g * m
    cv2.imwrite(T + a + "_ck_diff_2k.jpg", np.clip(im[..., :3], 0, 255).astype(np.uint8), [1, 95]); cv2.imwrite(T + a + "_ck_disp_2k.jpg", np.clip(im[..., 3], 0, 255).astype(np.uint8), [1, 97]); print("cleaned", a, "%.1f s" % (time.time() - t0), flush=True); return a + "_ck"
#        scan, repeats round the trunk, metres a repeat is high, depth of the relief, root swelling (size, lobes), way of the ridges
KIND = [("bark_brown_02", 2, 1.05, .024, .10, 5, 0), ("bark_brown_02", 2, 1.15, .028, .14, 6, 1), ("bark_brown_01", 2, 1.10, .026, .08, 4, 0), ("bark_brown_01", 2, 1.00, .022, .12, 5, 1), ("metasequoia_bark", 2, 1.30, .022, .26, 7, 0), ("chinese_cedar_bark", 2, 1.25, .012, .22, 6, 0), ("tree_bark_03", 2, 1.05, .014, .09, 5, 1), ("pine_bark", 2, 1.05, .016, .07, 4, 0)]
z = np.concatenate([np.arange(-.6, 5.0, .0125), np.arange(5.0, 11.0, .03), np.arange(11.0, 40.2, .30)]); n = 176; w = np.linspace(0, 2 * np.pi, n, endpoint=False); Z, W = np.meshgrid(z, w, indexing="ij"); out = {}; H_ = {}
CK = {a: clean(a) for a in sorted({q[0] for q in KIND})}
for k, (a, rep, tall, deep, flare, lobes, flip) in enumerate(KIND):
    kind_ = a; a = CK[a]; r = np.random.default_rng(500 + k); H_.setdefault(a, hgt(a)); prof = np.interp(z, [-.6, .0, .15, .7, 2, 6, 14, 26, 40.2], [.40, .385, .365, .330, .300, .270, .220, .130, .015])
    lob = sum(r.uniform(.4, 1) * np.maximum(np.cos((W - r.uniform(0, 6.28)) * .5), 0) ** (2 * r.integers(5, 11)) for _ in range(lobes)); lob = lob * 2.2 / max(float(lob.max()), 1.0); R = prof[:, None] + flare * lob * np.exp(-np.maximum(Z, -.15) / .34) * .55          # root swelling
    R = R * (1 + .022 * np.sin(2 * W + r.uniform(0, 6) + Z * .7) + .014 * np.sin(3 * W + r.uniform(0, 6) - Z * 1.1) + .010 * np.sin(Z * 4.1 + r.uniform(0, 6)) * np.sin(W + r.uniform(0, 6)))          # never quite round
    if kind_ == "metasequoia_bark": R = R * (1 + .035 * np.sin(9 * W + 1.3 * np.sin(Z * .5 + 1)) * np.exp(-np.maximum(Z, 0) / 3.0))          # flutes of the cedar
    u = W / (2 * np.pi) * rep * (-1 if flip else 1); v = Z / tall; ra, rb = r.random(80), r.random(80); ia, ib = np.floor(v).astype(int) + 4, np.floor(v + .5).astype(int) + 4; ua, ub = u + ra[ia], u + rb[ib]; vb = v + .37; wa = sm((.5 - np.abs((v % 1) - .5)) / .5 * 1.6 - .3)          # share of the first copy: 0 where it jumps
    h = look(H_[a], ua, v) * wa + look(H_[a], ub, vb) * (1 - wa); h = np.where(Z > 11, .6, h); far = np.interp(z, [0, 9, 11], [1, 1, 0])[:, None]; R = R + deep * (h - .75) * far * np.interp(z, [0, 3, 12], [1.0, .85, .6])[:, None]
    for _ in range(r.integers(0, 3)):          # stubs of old branches: a swelling with a hollow
        zc, wc, s = r.uniform(1.2, 9), r.uniform(0, 6.28), r.uniform(.016, .034); dw = (W - wc + np.pi) % (2 * np.pi) - np.pi; q = (dw * .30 / s) ** 2 + ((Z - zc) / (1.35 * s)) ** 2; R = R + .40 * s * np.exp(-q) - .22 * s * np.exp(-q * 5)
    bx = sum(r.normal(0, .035) * np.sin(z / l + r.uniform(0, 6)) for l in (1.1, 2.3, 4.5)); by = sum(r.normal(0, .035) * np.sin(z / l + r.uniform(0, 6)) for l in (1.1, 2.3, 4.5)); g = sm(z / 3); b0 = np.argmin(np.abs(z)); bx, by = (bx - bx[b0]) * g, (by - by[b0]) * g
    P = np.stack([R * np.cos(W) + bx[:, None], R * np.sin(W) + by[:, None], Z], -1).reshape(-1, 3); m = len(z); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij"); j1 = (j + 1) % n; F = np.stack([i * n + j, i * n + j1, (i + 1) * n + j1, (i + 1) * n + j], -1).reshape(-1, 4)
    # picture places for every corner; a corner on the seam goes on past the last column, a corner on a jump keeps the shift of its own face
    sg = (-1 if flip else 1) * rep / n; uf = np.stack([j, j + 1, j + 1, j], -1).reshape(-1, 4) * sg; vf = np.stack([z[i], z[i], z[i + 1], z[i + 1]], -1).reshape(-1, 4) / tall; vm = vf.mean(1); UA = np.stack([uf + ra[np.floor(vm).astype(int) + 4][:, None], vf], -1); UB = np.stack([uf + rb[np.floor(vm + .5).astype(int) + 4][:, None], vf + .37], -1)
    out.update({"v%d" % k: P.astype(np.float32), "f%d" % k: F.astype(np.int32), "a%d" % k: UA.astype(np.float32), "b%d" % k: UB.astype(np.float32), "w%d" % k: wa.astype(np.float32).ravel(), "h%d" % k: h.astype(np.float32).ravel(), "s%d" % k: a, "d%d" % k: deep / SPAN[a]}); print(k, a, len(P), len(F), "%.1f s" % (time.time() - t0), flush=True)
np.savez("/root/collie/lib/bark30.npz", **out)
