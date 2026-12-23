"""Cover sheet (24 boards), page-edge strips. python extras.py covers|edges"""
import sys
from multiprocessing import Pool
from scipy.spatial import cKDTree
from common import *
CW, CH = 682, 1024
# kind, colours. Boards are drawn as (u from spine to fore-edge, v top to bottom)
KINDS = ['leather'] * 6 + ['marble'] * 9 + ['cloth'] * 5 + ['vellum'] * 2 + ['drab'] * 2
PAL = [[(58, 48, 52), (108, 46, 38), (176, 158, 126), (40, 52, 56)], [(44, 54, 62), (146, 128, 98), (94, 48, 40), (52, 44, 38)], [(104, 78, 52), (56, 42, 34), (168, 148, 112), (86, 56, 38)],
       [(58, 66, 54), (150, 134, 102), (82, 44, 38), (46, 46, 44)], [(112, 52, 42), (58, 40, 38), (174, 154, 120), (60, 66, 66)]]
CL = [(50, 68, 50), (88, 62, 46), (48, 58, 80), (92, 43, 41), (126, 104, 74)]


def worley(h, w, n, rng, dx=0, dy=0):
    p = rng.random((n, 2)) * [h * 1.2, w * 1.2] - [h * .1, w * .1]
    yy, xx = np.mgrid[0:h, 0:w]; d, i = cKDTree(p).query(np.stack([(yy + dy).ravel(), (xx + dx).ravel()], -1), k=2)
    return d[:, 0].reshape(h, w).astype(np.float32), d[:, 1].reshape(h, w).astype(np.float32), i[:, 0].reshape(h, w)


def marble(h, w, k, rng):
    P = [rgb(*c) for c in PAL[k % len(PAL)]]; n = fbm(h, w, 90, rng, 4)
    if k % 3 == 0:      # stone / spot marble: veined ground, thrown spots
        wx, wy = fbm(h, w, 30, rng, 3) * 16, fbm(h, w, 30, rng, 3) * 16
        col = np.ones((h, w, 3), np.float32) * P[3]
        for j, (num, r) in enumerate([(2600, 6.5), (1500, 9.5), (900, 12)]):
            d, d2, i = worley(h, w, num, rng, wx, wy); rr = r * (.35 + rng.random(num)[i] ** 1.5); m = 1 - ss(rr - 1.5, rr + .5, d)
            v = ss(0, 3, d2 - d); col = mix(col, P[j % 3] * (1 + .15 * n)[..., None], m * v)
    elif k % 3 == 1:    # combed nonpareil
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); x = xx + 5 * n; y = yy + 14 * fbm(h, w, 140, rng, 3)
        t = (y + 13 * np.abs(((x / 13) % 2) - 1) * 1.6 + 2.5 * fbm(h, w, 20, rng, 2)) / 9.
        idx = np.floor(t).astype(int); fr = t - idx; seq = rng.integers(0, 4, 400); A = np.stack(P)
        a, b = A[seq[idx % 400]], A[seq[(idx + 1) % 400]]; col = mix(a, b, ss(.86, 1, fr))
    else:               # Spanish wave / shell
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d, d2, i = worley(h, w, 3200, rng, fbm(h, w, 40, rng, 4) * 26, fbm(h, w, 40, rng, 4) * 26)
        A = np.stack(P); col = A[rng.integers(0, 3, 3200)[i]] * (.75 + .5 * ss(0, 14, d))[..., None]; col = mix(np.ones_like(col) * P[3], col, ss(.5, 2.6, d2 - d))
        col = col * (1 + .28 * np.sin((xx + yy) / 23. + 2.5 * n))[..., None]
    return col


def cover(i):
    k = KINDS[i]; rng = np.random.default_rng(seed('cover', i)); h, w = CH, CW; q = 4
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); ed = np.minimum(np.minimum(yy, h - yy), w - xx) / q; js = xx / q
    big, mid, fine = fbm(h, w, 170, rng, 4), fbm(h, w, 36, rng, 4), fbm(h, w, 6, rng, 3); n2 = fbm(h, w, 22, rng, 5, gain=.62)
    lg = np.clip(surf('Leather026/Leather026_2K-JPG_Displacement.jpg', h, w, rng, .5), -2.5, 2.5) / 2.5
    neutral = np.ones((h, w, 3), np.float32) * .80 * (1 + .20 * big + .22 * mid + .10 * fine + .08 * lg)[..., None]
    height = .5 + .10 * lg; rough = .52 + .05 * mid; tint = np.ones((h, w), np.float32); col = neutral
    corner = np.hypot(np.maximum(0, 30 - (w - xx) / q), np.maximum(0, 30 - np.minimum(yy, h - yy) / q))
    wear = ss(.65, 1.05, np.exp(-ed / 3.) + .75 * n2 + .9 * np.exp(-np.hypot((w - xx) / q, np.minimum(yy, h - yy) / q) / 10.))
    if k == 'leather':
        if i % 2: col = col * (1 - .4 * ss(.6, .95, noise(h, w, 4, rng) + .5 * noise(h, w, 9, rng)))[..., None]
        for e in ((5, 6.2) if i % 3 else (4,)):
            m = np.exp(-((np.minimum(ed, js - 3) - e) / .28) ** 2); col = col * (1 - .4 * m)[..., None]; height -= .15 * m
        sc = np.zeros((h, w), np.uint8)
        for _ in range(16): a = rng.random(2) * [w, h]; b = a + rng.normal(size=2) * 90; cv2.line(sc, tuple(int(v) for v in a), tuple(int(v) for v in b), int(rng.integers(60, 200)), 1, cv2.LINE_AA)
        sc = cv2.GaussianBlur(sc.astype(np.float32) / 255, (0, 0), .8); col = mix(col, np.ones_like(col) * 1.05, sc * .5)
    elif k == 'marble':
        m = marble(h, w, i - 6, rng); pg = surf('Paper001/Paper001_2K-JPG_Displacement.jpg', h, w, rng, .6) / 3
        m = m * (1 + .10 * mid + .04 * pg)[..., None]; grey = m.mean(2, keepdims=True); m = mix(m, grey * rgb(275, 250, 215), np.full((h, w), .42, np.float32))
        # leather spine strip and corners keep the tint of the spine
        c1 = ((w - xx) + np.minimum(yy, h - yy)) / q; lea = np.maximum(ss(33.3, 32.7, js), ss(33.3, 32.7, c1)); edge = np.exp(-((js - 33) / .9) ** 2) + np.exp(-((c1 - 33) / .9) ** 2)
        rubb = ss(.42, .95, .8 * n2 + .55 * np.exp(-ed / 9.) + .22); m = mix(m, np.ones_like(m) * rgb(150, 132, 104) * (1 + .15 * fine)[..., None], rubb * .75)
        col = mix(m, neutral, lea) * (1 - .3 * edge.clip(0, 1) * (1 - lea))[..., None]; tint = lea; rough = mix(np.full((h, w), .62, np.float32) + .2 * rubb, rough, lea); height = mix(.45 + .03 * pg, height + .05, lea)
    elif k == 'cloth':
        cg = np.clip(surf('book_pattern/book_pattern_disp_2k.jpg', h, w, rng, .5), -2.5, 2.5) / 2.5
        col = np.ones((h, w, 3), np.float32) * rgb(*CL[i - 15]) * (1 + .12 * big + .10 * mid + .10 * cg)[..., None]; tint *= 0; rough = .82 + .04 * mid; height = .5 + .14 * cg
        B = Image.new('L', (w, h), 0); d = ImageDraw.Draw(B); from spines import ornament
        for e, lw in ((26, 3), (36, 2), (60, 5)): d.rectangle([e + 24, e, w - e, h - e], outline=255, width=lw)
        ornament(d, w / 2 + 12, h / 2, 120, i % 6); [ornament(d, x, y, 34, 5) for x in (130, w - 106) for y in (106, h - 106)]
        b = cv2.GaussianBlur(np.asarray(B, np.float32) / 255, (0, 0), 1); col = col * (1 - .30 * b)[..., None]; height -= .2 * b; rough -= .15 * b
    else:
        c = rgb(204, 180, 138) if k == 'vellum' else rgb(132, 122, 104); pg = surf('Paper001/Paper001_2K-JPG_Displacement.jpg', h, w, rng, .6) / 3
        col = np.ones((h, w, 3), np.float32) * c * (1 + .10 * big + .07 * mid + .04 * pg)[..., None]; col = mix(col, col * rgb(190, 150, 100), ss(-.2, 1., big + .4 * mid) * .55); tint *= 0; rough = rough + (0 if k == 'vellum' else .3); height = .5 + .05 * pg
    wc = np.ones_like(col) * (1.15 if k == 'leather' or k == 'marble' else 1) * (rgb(255, 235, 205) if k in ('leather', 'marble') else rgb(168, 146, 112)) * (1 + .1 * fine)[..., None]
    col = mix(col, wc, wear * .6); rough = rough + .2 * wear; col = col * (1 - .22 * ss(.1, .9, -big) - .22 * np.exp(-js / 2.5))[..., None]
    return i, np.clip(col, 0, 1), np.stack([np.clip(rough, .2, .95), np.clip(height, 0, 1), tint], -1)


def covers():
    C = np.zeros((4096, 4096, 3), np.float32); T = C.copy()
    with Pool(6) as p:
        for i, c, t in p.imap_unordered(cover, range(24)):
            x, y = i % 6 * CW, i // 6 * CH; C[y:y + CH, x:x + CW] = c; T[y:y + CH, x:x + CW] = t
    save(OUT + '/cover_c.png', C); save(OUT + '/cover_d.png', T)


def edges():
    """8 strips, 512 px (60 mm of leaves) by 2048 px (300 mm along the leaf)"""
    out = np.zeros((2048, 4096, 3), np.float32); hg = np.zeros((2048, 4096), np.float32)
    B = [(196, 176, 138), (178, 154, 114), (204, 188, 154), (158, 134, 100), (186, 164, 126), (172, 150, 118), (150, 112, 88), (190, 168, 124)]
    for s in range(8):
        rng = np.random.default_rng(seed('edge', s)); h, w = 2048, 512
        lines = np.repeat(rng.random((1, w)).astype(np.float32) * 2 - 1, h, 0); wob = fbm(h, w, 500, rng, 3, sx=60) * 5
        l1 = warp(lines, wob, wob * 0); l2 = warp(np.repeat(cv2.GaussianBlur(rng.random((1, w)).astype(np.float32) * 2 - 1, (0, 0), 2.), h, 0) * 2.2, wob, wob * 0)
        sig = np.abs((((np.arange(w) + rng.random() * 40)[None] + wob) / 38.) % 1 - .5) * 2; sig = np.exp(-(1 - sig) / .05)
        streak = fbm(h, w, 160, rng, 4, sx=1.6)
        big, mid = fbm(h, w, 260, rng, 4), fbm(h, w, 40, rng, 4)
        t = 1 + .10 * l1 + .075 * l2 + .07 * streak - .16 * sig + .14 * big + .06 * mid
        col = np.ones((h, w, 3), np.float32) * rgb(*B[s]) * t[..., None]
        if s in (3, 6):        # sprinkled red / blue edges, mostly faded
            sp = ss(.5, .8, noise(h, w, 5, rng) + .4 * noise(h, w, 11, rng)); col = mix(col, col * (rgb(190, 90, 76) if s == 3 else rgb(120, 122, 128)), sp * .55)
        if s == 7: col = mix(col, rgb(172, 134, 76) * t[..., None], .7 * ss(-.4, .3, mid + .5 * streak + .2))
        col = mix(col, col * rgb(170, 140, 104), ss(-.2, 1.2, big + .5 * mid) * .35)
        out[:, s * 512:s * 512 + 512] = col; hg[:, s * 512:s * 512 + 512] = .5 + .2 * l1 + .2 * l2 - .3 * sig
    save(OUT + '/edges_c.png', out); save(OUT + '/edges_h.png', np.clip(hg, 0, 1))


if __name__ == '__main__': globals()[sys.argv[1]]()
