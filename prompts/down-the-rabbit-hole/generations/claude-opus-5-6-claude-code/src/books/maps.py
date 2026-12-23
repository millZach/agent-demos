"""Four wall maps drawn as old copper engravings, 0.9 x 0.7 m at 4096 x 3186.  python maps.py 1|2|3|4"""
import sys, math
from common import *
W, H = 4096, 3186; S = 2; Q = W * S / 900.      # px per mm in the drawing


class Plate:
    def __init__(s, seed_): s.i = Image.new('L', (W * S, H * S), 0); s.d = ImageDraw.Draw(s.i); s.rng = np.random.default_rng(seed_)

    def line(s, pts, w=.22, f=255): s.d.line([(x * Q, y * Q) for x, y in pts], fill=f, width=max(1, round(w * Q * (1.45 if w < .5 else 1.1))), joint='curve')

    def circ(s, x, y, r, w=.22, f=255): s.line([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, max(24, int(r * 5)))], w, f)

    def dot(s, x, y, r, f=255): s.d.ellipse([(x - r) * Q, (y - r) * Q, (x + r) * Q, (y + r) * Q], fill=f)

    def poly(s, pts, f=255): s.d.polygon([(x * Q, y * Q) for x, y in pts], fill=f)

    def text(s, x, y, t, cap, fname='FellEng', track=0., ang=0., f=255, anchor='m'):
        cap *= 1.42 if cap < 2 else 1.28 if cap < 3.7 else 1.12; ft = capfit(fname, cap * Q); tr = track * Q; w = text_w(t, ft, tr)
        if not ang: draw_text(s.d, x * Q, y * Q, t, ft, f, tr, anchor); return w / Q
        im = Image.new('L', (int(w + 60), int(ft.size * 2)), 0); draw_text(ImageDraw.Draw(im), im.width / 2, ft.size * 1.2, t, ft, f, tr); im = im.rotate(ang, expand=True, resample=Image.BICUBIC)
        s.i.paste(255, (int(x * Q - im.width / 2), int(y * Q - im.height / 2)), im); return w / Q

    def arctext(s, cx, cy, r, t, cap, fname, a0, track=.4, inward=False):
        """centred on angle a0 (degrees, 90 = top)"""
        ft = capfit(fname, cap * Q); ws = [ft.getlength(c) / Q + track for c in t]; tot = sum(ws); a = math.radians(a0) + (tot / 2 / r) * (-1 if inward else 1)
        for c, w in zip(t, ws):
            m = a - (w / 2 / r) * (-1 if inward else 1); im = Image.new('L', (int(ft.size * 2.2),) * 2, 0); ImageDraw.Draw(im).text((im.width / 2, im.height / 2 + cap * Q / 2), c, font=ft, fill=255, anchor='ms')
            deg = math.degrees(m) - 90 + (180 if inward else 0); im = im.rotate(deg, resample=Image.BICUBIC); s.i.paste(255, (int((cx + r * math.cos(m)) * Q - im.width / 2), int((cy - r * math.sin(m)) * Q - im.height / 2)), im); a -= (w / r) * (-1 if inward else 1)

    def raster(s, m): s.i = Image.fromarray(np.maximum(np.asarray(s.i), (np.clip(m, 0, 1) * 255).astype(np.uint8))); s.d = ImageDraw.Draw(s.i)

    def erase(s, m): s.i = Image.fromarray((np.asarray(s.i) * (1 - np.clip(m, 0, 1))).astype(np.uint8)); s.d = ImageDraw.Draw(s.i)


def border(p, m=22, deg=True, n=(36, 28)):
    for e, w in ((m, .9), (m + 1.8, .2), (m + 7.5, .2), (m + 9.2, .35)): p.line([(e, e), (900 - e, e), (900 - e, 700 - e), (e, 700 - e), (e, e)], w)
    if not deg: return
    e0, e1 = m + 5.2, m + 7.5
    p.line([(e0, e0), (900 - e0, e0), (900 - e0, 700 - e0), (e0, 700 - e0), (e0, e0)], .2)
    for k, N, L in ((0, n[0], 900), (1, n[1], 700)):
        for i in range(N * 5):
            a = e1 + (L - 2 * e1) * i / (N * 5); b = e1 + (L - 2 * e1) * (i + 1) / (N * 5)
            if i % 2 == 0:
                for c in ((e0, e1), (((700 if k == 0 else 900) - e1), ((700 if k == 0 else 900) - e0))):
                    q = [(a, c[0]), (b, c[0]), (b, c[1]), (a, c[1])]; p.poly(q if k == 0 else [(y, x) for x, y in q], 235)
        for i in range(1, N):
            a = e1 + (L - 2 * e1) * i / N; t = str(abs(i - N // 2) * 5)
            if k == 0: p.text(a, m + 4.5, t, 1.7, 'FellPica'); p.text(a, 700 - m - 2.3, t, 1.7, 'FellPica')
            else: p.text(m + 3.4, a + .8, t, 1.7, 'FellPica'); p.text(900 - m - 3.4, a + .8, t, 1.7, 'FellPica')


def rose(p, x, y, r, rhumbs=0, clip=None):
    if rhumbs:
        for i in range(32): a = i * math.pi / 16; p.line([(x + r * 1.05 * math.sin(a), y - r * 1.05 * math.cos(a)), (x + rhumbs * math.sin(a), y - rhumbs * math.cos(a))], .10, 150)
    for rr, w in ((r, .35), (r * .95, .15), (r * .62, .15), (r * .30, .2)): p.circ(x, y, rr, w)
    for lv, (n, off, R, wd) in enumerate([(16, .5, .60, .06), (8, .5, .78, .09), (4, .5, .90, .13), (4, 0, 1.12, .16)]):
        for i in range(n):
            a = (i + off) * 2 * math.pi / n; tip = (x + r * R * math.sin(a), y - r * R * math.cos(a)); b = r * wd * 1.4; h = a + math.pi / n if n < 8 else a + math.pi / 8
            L = (x + b * math.sin(a - .8), y - b * math.cos(a - .8)); Rr = (x + b * math.sin(a + .8), y - b * math.cos(a + .8)); p.poly([(x, y), L, tip, Rr], 0); p.poly([(x, y), tip, Rr], 255); p.line([(x, y), L, tip, (x, y)], .16)
    f = r * .16; yy = y - r * 1.22; p.poly([(x, yy - f * 1.6), (x + f * .4, yy - f * .5), (x, yy + f * .5), (x - f * .4, yy - f * .5)])
    for sg in (-1, 1): p.line([(x, yy + f * .4), (x + sg * f * .8, yy - f * .2), (x + sg * f * 1.1, yy - f * .8), (x + sg * f * .7, yy - f * .9)], .5)
    p.line([(x - f * .7, yy + f * .2), (x + f * .7, yy + f * .2)], .4)


def scroll(p, x, y, r, sx=1, sy=1, w=.5, turns=1.6):
    pts = [(x + sx * r * (1 - t) * math.cos(t * turns * 2 * math.pi), y + sy * r * (1 - t) * math.sin(t * turns * 2 * math.pi)) for t in np.linspace(0, .88, 50)]; p.line(pts, w); p.dot(*pts[-1], r * .09)
    q = [(x + sx * r * (1.14 - t) * math.cos(t * turns * 2 * math.pi), y + sy * r * (1.14 - t) * math.sin(t * turns * 2 * math.pi)) for t in np.linspace(0, .55, 34)]; p.line(q, w * .5)
    for t in np.linspace(.02, .5, 26):
        c, s = math.cos(t * turns * 2 * math.pi), math.sin(t * turns * 2 * math.pi); p.line([(x + sx * r * (1 - t) * c, y + sy * r * (1 - t) * s), (x + sx * r * (1.13 - t) * c, y + sy * r * (1.13 - t) * s)], .14)


def acanthus(p, x, y, L, ang, k=1):
    """a leaf spray with hatched shade"""
    for i in range(7):
        a = ang + (i - 3) * .33; l = L * (1 - abs(i - 3) * .13); mid = [(x + l * t * math.cos(a + k * .5 * t * t), y + l * t * math.sin(a + k * .5 * t * t)) for t in np.linspace(0, 1, 12)]; wv = [l * .13 * math.sin(math.pi * t ** .8) for t in np.linspace(0, 1, 12)]
        n = (-math.sin(a), math.cos(a)); A = [(q[0] + n[0] * w, q[1] + n[1] * w) for q, w in zip(mid, wv)]; B = [(q[0] - n[0] * w, q[1] - n[1] * w) for q, w in zip(mid, wv)]; p.poly(A + B[::-1], 0); p.line(A, .28); p.line(B, .28); p.line(mid, .16)
        for j in range(2, 11): p.line([mid[j], ((mid[j - 1][0] + B[j][0]) / 2, (mid[j - 1][1] + B[j][1]) / 2)], .13)


def cartouche(p, x, y, w, h, lines):
    """lines: (text, cap, font, track)"""
    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        acanthus(p, x + sx * w * .50, y + sy * h * .46, h * .30, math.atan2(sy * .5, sx * 1), sx * sy)
    n = 220; pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; e = 3.2; c, s = math.cos(a), math.sin(a); r = (abs(c) ** e + abs(s) ** e) ** (-1 / e); wob = 1 + .025 * math.cos(6 * a) + .02 * math.cos(10 * a); pts.append((x + w / 2 * r * c * wob, y + h / 2 * r * s * wob))
    p.poly(pts, 0)
    for k, lw in ((1., .7), (.975, .2), (.93, .35)): p.line([(x + (u - x) * k, y + (v - y) * k) for u, v in pts] + [(x + (pts[0][0] - x) * k, y + (pts[0][1] - y) * k)], lw)
    for i in range(0, n):      # shaded moulding, heavier toward the lower right
        u, v = pts[i]; sh = (u - x) / w + (v - y) / h
        if sh > -.2: p.line([(x + (u - x) * .932, y + (v - y) * .932), (x + (u - x) * (.932 + .045 * min(1, .4 + sh)), y + (v - y) * (.932 + .045 * min(1, .4 + sh)))], .17)
    for sx in (-1, 1):
        for sy in (-1, 1): scroll(p, x + sx * w * .47, y + sy * h * .44, h * .13, -sx, sy, .5)
        scroll(p, x + sx * w * .10, y - h * .52, h * .09, sx, 1, .45)
    acanthus(p, x, y - h * .52, h * .22, -math.pi / 2, 0)
    tot = sum(l[1] for l in lines); gap = (h * .78 - tot) / (len(lines) + 1); yy = y - h * .39
    for t, cap, f, tr in lines: yy += gap + cap; p.text(x, yy, t, cap, f, tr)


def land(rng, sz=(700, 900), scale=300, oct=8, gain=.55): return fbm(sz[0], sz[1], scale, rng, oct, gain=gain)


def coast(p, F, level, lines=True, reach=6.5, clip=None, up=None):
    """F height field at 1 px/mm.. drawn at full size. Returns full-size land mask"""
    big = cv2.resize(F, (W * S, H * S), interpolation=cv2.INTER_CUBIC); n = fbm(H * S // 2, W * S // 2, 26, p.rng, 5, gain=.6); big = big + .030 * cv2.resize(n, (W * S, H * S)); m = (big > level).astype(np.uint8)
    k = np.ones((5, 5), np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    if clip is not None: m = m * clip
    e = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); ink = e.astype(np.float32)
    if clip is not None: ink *= cv2.erode(clip, np.ones((7, 7), np.uint8))
    if lines:      # horizontal hachures off the shore
        d = cv2.distanceTransform(1 - m, cv2.DIST_L2, 3) / Q; pitch = int(round(.95 * Q)); rows = np.arange(0, H * S, pitch); L = np.zeros_like(ink)
        ln = reach * (.45 + .55 * p.rng.random((len(rows), W * S // 60 + 2)).astype(np.float32));
        for i, r in enumerate(rows):
            lim = np.repeat(ln[i], 60)[:W * S]; on = (d[r] < lim) & (m[r] == 0)
            for t in range(2 if i % 2 == 0 else 1): L[min(r + t, H * S - 1)][on] = .95
        if clip is not None: L *= clip
        ink = np.maximum(ink, L)
    p.raster(ink); return m, big


def molehill(p, x, y, r):
    r = r * 1.35
    p.line([(x - r, y), (x - r * .45, y - r * .62), (x - r * .05, y - r * .95), (x + r * .35, y - r * .72), (x + r * .95, y + r * .05)], .22)
    for i in range(6): t = i / 6; a, b = x + r * (.02 + .75 * t), y - r * (.88 - .75 * t); p.line([(a, b), (a + r * .10, b + r * (.62 - .4 * t)), (a + r * .02, b + r * (.85 - .5 * t))], .15)
    for i in range(2): p.line([(x - r * (.6 - .25 * i), y - r * (.35 + .25 * i)), (x - r * (.55 - .2 * i), y - r * .1)], .12)


def tree(p, x, y, r):
    p.line([(x, y), (x, y - r)], .22); p.circ(x, y - r * 1.5, r * .62, .18)
    for i in range(3): p.line([(x + r * .15 * i, y - r * 1.0), (x + r * .15 * i + .1, y - r * (1.9 - .2 * i))], .14)


def town(p, x, y, name, big=False, font_='FellPica'):
    p.d.ellipse([(x - .9) * Q, (y - .9) * Q, (x + .9) * Q, (y + .9) * Q], fill=0); p.circ(x, y, .9, .25)
    if big:
        for dx in (-1.6, 0, 1.4): p.poly([(x + dx - .7, y - .6), (x + dx - .7, y - 2.4), (x + dx, y - 3.6 - (dx == 0)), (x + dx + .7, y - 2.4), (x + dx + .7, y - .6)], 235)
    p.text(x + 2.4, y + 1, name, 1.9 if big else 1.5, font_ if not big else 'FellEng', .1, anchor='l')


_rv = {}


def river(p, big, m, x, y, w1=.9):
    """follow the cheapest path to the sea; tributaries meet and share a bed"""
    import heapq
    key = id(m); G = 4
    if key not in _rv:
        gh, gw = 700 // G, 900 // G; F = cv2.resize(big, (gw, gh), interpolation=cv2.INTER_AREA); M = cv2.resize(m, (gw, gh), interpolation=cv2.INTER_NEAREST) > 0; n = p.rng.random((gh, gw)); lo, hi = F[M].min(), F[M].max(); cost = 1 + 5 * (F - lo) / (hi - lo) + 2.6 * n; D = np.full((gh, gw), 1e9); par = {}; q = []
        for j, i in np.argwhere(~M): D[j, i] = 0; q.append((0., int(j), int(i)))
        heapq.heapify(q)
        while q:
            d, j, i = heapq.heappop(q)
            if d > D[j, i]: continue
            for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                a, b = j + dj, i + di
                if 0 <= a < gh and 0 <= b < gw and M[a, b]:
                    nd = d + cost[a, b] * (1.414 if dj and di else 1)
                    if nd < D[a, b]: D[a, b] = nd; par[(a, b)] = (j, i); heapq.heappush(q, (nd, a, b))
        _rv[key] = (par, M, {}, p.rng.normal(size=(gh, gw, 2)) * 1.2, m)
    par, M, flow, jit, _ = _rv[key]; c = (int(y) // G, int(x) // G); P = []; near = False
    while c in par and len(P) < 900:
        P.append(c); near = near or c in flow; c = par[c]
    P.append(c)
    if len(P) < 9 or P[0] in flow: return None
    k = next((i for i, c in enumerate(P) if c in flow), len(P) - 1)
    if k < 6: return None
    for i, c in enumerate(P): flow[c] = flow.get(c, 0) + (1 if i >= k else i / k)
    pts = [((c[1] + .5) * G + jit[c][0], (c[0] + .5) * G + jit[c][1]) for c in P[:k + 1]]; from pics import catmull; pts = catmull(pts, 5, False)
    for i in range(0, len(pts) - 1, 3): p.line(pts[i:i + 4], .13 + w1 * .34 * i / len(pts))
    return True


def finish(p, idx, tint=None, dissect=(4, 2), tone=1.0):
    rng = p.rng; ink = cv2.resize(np.asarray(p.i), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; h, w = H, W
    # each section keeps all its engraving: the sheet was cut and the pieces laid a little apart
    def lay(L, n, g=6.):
        x = np.arange(L, dtype=np.float32); e = L / n; i = np.minimum(np.floor(x / e), n - 1); t = x - i * e; return i * e + np.clip((t - g) / (e - 2 * g), 0, 1) * (e - 1)
    mx, my = np.meshgrid(lay(w, dissect[0]).astype(np.float32), lay(h, dissect[1]).astype(np.float32)); ink = cv2.remap(ink, mx, my, cv2.INTER_LINEAR); gx_, gy_ = np.arange(w) % (w / dissect[0]), np.arange(h) % (h / dissect[1]); ink *= ((gx_ > 6) & (gx_ < w / dissect[0] - 6))[None] * ((gy_ > 6) & (gy_ < h / dissect[1] - 6))[:, None]; tint = None if tint is None else cv2.remap(tint, mx, my, cv2.INTER_LINEAR); del mx, my
    ink = np.clip(np.maximum(ink * 1.15, cv2.GaussianBlur(ink, (0, 0), 1.25) * 1.55), 0, 1)      # a well-inked plate: lines must hold at a metre and more
    if tint is not None: tint = np.clip(tint, 0, 1) ** 1.7
    big, mid, fine = fbm(h, w, 900, rng, 5), fbm(h, w, 130, rng, 5), fbm(h, w, 9, rng, 3); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); ed = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / w * 900
    pg = surf('Paper001/Paper001_2K-JPG_Displacement.jpg', h, w, rng, 1.) / 3
    col = np.ones((h, w, 3), np.float32) * rgb(196, 172, 128) * tone * .80; col *= (1 + .10 * big + .06 * mid + .025 * fine + .018 * pg)[..., None]
    col = mix(col, col * rgb(196, 158, 112), ss(.0, .8, .9 * np.exp(-ed / 40) + .8 * big + .35 * mid) * .75)              # brown varnish, deeper to the edges
    if tint is not None: col = col * (1 - (1 - cv2.GaussianBlur(tint, (0, 0), 2.2)) * (1 + .35 * mid + .3 * fine)[..., None].clip(0, 1.3))
    from pics import foxing; col = foxing(col, rng, .9)
    for _ in range(3):      # tide marks from old damp
        cx, cy, r = rng.random() * w, (0 if rng.random() < .5 else h), rng.uniform(250, 700); d = np.hypot(xx - cx, (yy - cy) * 1.2) + 110 * cv2.GaussianBlur(mid, (0, 0), 14) + 3 * fine; col = mix(col, col * rgb(222, 200, 164), ss(r + 4, r - 90, d) * .42); col *= (1 - .15 * np.exp(-((d - r) / 5) ** 2) * (d < r + 2))[..., None]
    ink = cv2.GaussianBlur(ink, (0, 0), .45) * np.clip(.90 + .28 * fine + .1 * mid, 0, 1); col = mix(col, np.ones_like(col) * rgb(32, 25, 20), ink * .96)
    hgt = .5 + .05 * pg + .04 * mid
    # cut into sections and laid on linen: gaps show the cloth; folds have cracked and picked up dirt
    lin_ = surf('rough_linen/rough_linen_diff_2k.jpg', h, w, rng, .5) / 3; cloth = np.ones((h, w, 3), np.float32) * rgb(108, 91, 66) * (1 + .22 * lin_ + .1 * mid)[..., None]; gap = np.zeros((h, w), np.float32); near = gap.copy()
    for n, L, C in ((dissect[0], w, xx), (dissect[1], h, yy)):
        for i in range(1, n):
            c = L * i / n + rng.normal() * 3; d = np.abs(C - c - 2.0 * noise(h, w, 500, rng)); gap = np.maximum(gap, ss(6.2 + 1.5 * fine.mean(), 4.4, d + 1.6 * fine)); near = np.maximum(near, np.exp(-np.maximum(d - 5, 0) / 16.))
    tears = ss(3.2, 2.0, ed + 2.4 * mid + 1.2 * fine); gap = np.maximum(gap, tears)
    crack = (1 - ss(0, .012, np.abs(fbm(h, w, 260, rng, 5, gain=.6)))) * ss(.1, .7, mid + near); col = mix(col, col * .62, crack * .32)
    col = mix(col, col * rgb(196, 170, 138), near * np.clip(.55 + .5 * mid, 0, 1)); col = mix(col, cloth, gap); hgt = hgt * (1 - gap) + (.25 + .05 * lin_) * gap - .06 * crack - .05 * near
    save(f'{OUT}/map{idx}_c.png', col); save(f'{OUT}/map{idx}_h.png', cv2.resize(np.clip(hgt, 0, 1), (2048, 1593), interpolation=cv2.INTER_AREA)); cv2.imwrite(f'/root/work/alice/out/books/map{idx}.jpg', (np.clip(cv2.resize(col, (1800, 1400), interpolation=cv2.INTER_AREA), 0, 1)[..., ::-1] * 255).astype(np.uint8))
    cv2.imwrite(f'/root/work/alice/out/books/map{idx}_z.jpg', (np.clip(col[900:1800, 500:1900], 0, 1)[..., ::-1] * 255).astype(np.uint8))


SEA = ['THE GREAT SOUTHERN OCEAN', 'Sea of Tears', 'Marmalade Bay', 'The Still Water']
CTRY = ['ANTIPATHIA', 'DINAHLAND', 'TERRA INCOGNITA', 'NEW HOLLAND', 'LONGITUDIA', 'CURTSEY LAND', 'LOWER CHESHIRE', 'DORMOUSE LAND', 'MARY ANN LAND', 'LATITUDINA']
TOWNS = ['Headlong', 'Nether End', 'Port Dinah', 'Treacle', 'Thimble', 'Saucer', 'Little Bill', 'Whisker Pt.', 'Comfit', 'Cape Curtsey', 'Drowsy', 'Elsie', 'Lacie', 'Tillie', 'Fender', 'Hearthrug', 'Up-end', 'Downe', 'Lory Is.', 'Eaglet', 'Dodo Rk.', 'Mouse R.', 'Tortoise', 'Porpoise B.', 'Snail Pt.', 'Whiting', 'Gryphon', 'Lobster Cove']
TINTS = [rgb(236, 190, 176), rgb(196, 214, 176), rgb(240, 214, 140), rgb(196, 208, 206), rgb(226, 186, 140)]


def globe(p, cx, cy, R, flip):
    """one hemisphere, globular projection, noise continents wrapped on a sphere"""
    yy, xx = np.mgrid[0:700, 0:900].astype(np.float32); u, v = (xx - cx) / R, (yy - cy) / R; r2 = u * u + v * v; z = np.sqrt(np.clip(1 - r2, 0, 1)); g = p.rng; n = np.zeros_like(u)
    for k, (f, a) in enumerate(((1.5, 1), (3, .55), (6, .33), (12, .2), (24, .11))):
        for j in range(5): d = g.normal(size=3); d /= np.linalg.norm(d); n += a * np.sin(f * 2.2 * (d[0] * u + d[1] * v + d[2] * z) + g.random() * 6.28 + 1.3 * np.sin(f * 1.7 * (d[1] * u - d[2] * v) + j)) / 2.2
    clip = np.zeros((H * S, W * S), np.uint8); cv2.circle(clip, (int(cx * Q), int(cy * Q)), int(R * Q), 1, -1); return n, clip


def sea_name(p, D, t, cap):
    y, x = np.unravel_index(D.argmax(), D.shape); r = D[y, x]; c = min(cap, r * 2.0 / len(t) / .62); p.text(float(x), float(y), t, c, 'FellEngIt', c * .35, float(p.rng.uniform(-8, 8))); cv2.circle(D, (int(x), int(y)), int(r * 1.3), 0, -1)


def map1():
    p = Plate(11); tint = np.ones((H, W, 3), np.float32); border(p)
    R = 196; both = []; k = 0
    for s, cx in enumerate((238, 662)):
        cy = 372; F, clip = globe(p, cx, cy, R, s); m, big = coast(p, F, float(np.quantile(F[(np.hypot(*np.meshgrid(np.arange(900) - cx, np.arange(700) - cy)) < R)], .62)), clip=clip)
        # graticule only on the water side would be fussy: draw it light over all
        for i in range(-8, 9):
            a = i / 9.; ph = np.linspace(-math.pi / 2, math.pi / 2, 60); p.line([(cx + R * a * math.cos(t) ** 1.0, cy + R * math.sin(t)) for t in ph], .11 if i else .3, 150 if i else 255)
            y0 = R * a; hw = math.sqrt(R * R - y0 * y0); sag = -y0 * .14; p.line([(cx + hw * t, cy + y0 + sag * (1 - t * t)) for t in np.linspace(-1, 1, 50)], .11 if i else .3, 150 if i else 255)
        for f in (.2605, -.2605, .737, -.737): hw = math.sqrt(1 - f * f) * R; xs = np.linspace(-1, 1, 90); [p.line([(cx + hw * xs[j], cy + R * f - R * f * .14 * (1 - xs[j] ** 2)), (cx + hw * xs[j + 1], cy + R * f - R * f * .14 * (1 - xs[j + 1] ** 2))], .22) for j in range(0, 88, 2)]
        for rr, w in ((R, .8), (R + 1.6, .2), (R + 8, .2), (R + 9.6, .6)): p.circ(cx, cy, rr, w)
        for i in range(180):
            a = 2 * math.pi * i / 180
            if i % 2: p.poly([(cx + (R + q) * math.cos(b), cy + (R + q) * math.sin(b)) for q, b in ((1.6, a), (3.4, a), (3.4, a + .0349), (1.6, a + .0349))], 235)
        for i in range(36): a = 90 - i * 10; p.arctext(cx, cy, R + 4.4, str(min(i, 36 - i) * 10), 1.8, 'FellPica', a, .1)
        lab, cnt, st, cen = cv2.connectedComponentsWithStats(cv2.resize(m, (900, 700), interpolation=cv2.INTER_NEAREST)); order = np.argsort(-st[1:, 4])[:7] + 1; full = cv2.resize(cnt.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST); small = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)
        dist = cv2.distanceTransform((small > 0).astype(np.uint8), cv2.DIST_L2, 3) / (W / 900.)
        for j, o in enumerate(order):
            if st[o, 4] < 250: continue
            msk = (full == o) & (small > 0); c = TINTS[(j + s * 2) % 5]; tint[msk] = 1 - (1 - c) * (.30 + .70 * np.exp(-dist[msk] / 2.6))[:, None]
            dd = cv2.distanceTransform((cnt == o).astype(np.uint8), cv2.DIST_L2, 3); y, x = np.unravel_index(dd.argmax(), dd.shape)
            if dd.max() > 9 and k < len(CTRY):
                nm = CTRY[k]; k += 1; wd = min(3.8, dd.max() * .17); up = 180 if s == 0 and j % 2 == 0 else 0      # half the names stand on their heads
                q = cv2.GaussianBlur((np.zeros((H * S, W * S), np.float32)), (0, 0), 1) if 0 else None
                p.text(x, y, nm, wd, 'FellEng', wd * .7, up + float(p.rng.uniform(-9, 9)) + .01)
            pts = np.argwhere(dd > 2.2)
            for q in range(int(min(16, st[o, 4] / 350))):
                y, x = pts[p.rng.integers(len(pts))]
                if q % 3 == 0: town(p, x, y, TOWNS[p.rng.integers(len(TOWNS))])
                else: [molehill(p, x + 3.4 * z + p.rng.normal(), y + p.rng.normal() * 1.2, 1.9) for z in range(int(p.rng.integers(2, 5)))]
            for q in range(4): y, x = pts[p.rng.integers(len(pts))]; river(p, big, m, float(x), float(y), .6)
        gy, gx = np.mgrid[0:700, 0:900]; both.append(cv2.distanceTransform(((cv2.resize(m, (900, 700), interpolation=cv2.INTER_NEAREST) == 0) & (np.hypot(gx - cx, gy - cy) < R - 4)).astype(np.uint8), cv2.DIST_L2, 3))
        p.arctext(cx, cy, R + 15, ('THE HEMISPHERE ABOVE OUR FEET' if s == 0 else 'THE HEMISPHERE BENEATH OUR FEET'), 4.0, 'FellEng', 90, 1.6)
    [sea_name(p, both[a], t, c) for a, t, c in ((0, 'The GREAT SOUTHERN OCEAN', 3.2), (1, 'The SEA of TEARS', 3.4), (0, 'Marmalade Bay', 2.6), (1, 'The Still Water', 2.6))]
    # smaller figures between and below the globes
    for (x, y, r, t) in ((450, 200, 26, 'The Earth fallen through'), (450, 545, 27, 'Heads downward')):
        p.circ(x, y, r, .5); p.circ(x, y, r + 1, .15); p.line([(x, y - r * 1.25), (x, y + r * 1.25)], .3); p.dot(x, y, 1.1); [p.circ(x, y, r * q, .12) for q in (.25, .5, .75)]
        for i in range(40): a = -math.pi / 2 + i * math.pi / 40; p.line([(x + r * .97 * math.cos(a), y + r * .97 * math.sin(a)), (x + r * (.80 - .1 * math.cos(a)) * math.cos(a), y + r * (.80 - .1 * math.cos(a)) * math.sin(a))], .14)
        for sg in (-1, 1): p.line([(x, y + sg * r), (x, y + sg * (r + 3))], .5); p.dot(x, y + sg * (r + 4), 1); p.line([(x - 1.6, y + sg * (r + 2.4)), (x + 1.6, y + sg * (r + 2.4))], .3)
        p.text(x, y + r + 12, t, 1.9, 'FellPicaIt', .2)
    cartouche(p, 450, 92, 330, 92, [('A New & Accurate Map of', 5.0, 'FellDPIt', .3), ('THE ANTIPATHIES', 15.5, 'FellGP', 3.4), ('or the Countries where the People walk with their Heads downward', 3.1, 'FellPicaIt', .25), ('Drawn from the best Authorities, corrected for the Latitude & Longitude', 2.4, 'FellPicaIt', .2)])
    p.text(450, 652, 'LONDON: Printed for the Proprietors, at the Globe in Paternoster Row. Price, coloured & mounted on Rollers, 10s. 6d.', 2.3, 'FellPicaIt', .25); rose(p, 90, 610, 26); rose(p, 810, 610, 26); finish(p, 1, tint)


def map2():
    p = Plate(22); border(p, deg=False); cx, cy, R = 330, 372, 262; tint = np.ones((H, W, 3), np.float32); q1 = Q / S; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); rr = np.hypot(xx / q1 - cx, yy / q1 - cy); th = np.arctan2(yy / q1 - cy, xx / q1 - cx); del yy, xx; print('polar', flush=True)
    wb = lambda a, s: s * (np.sin(a * 7 + s) + .6 * np.sin(a * 13 + 2 * s) + .4 * np.sin(a * 23 + 3 * s) + .25 * np.sin(a * 41 + s))
    shells = [(1., 0), (.945, .7), (.88, 1.1), (.79, 1.4), (.67, 1.6), (.53, 1.7), (.38, 1.5), (.235, 1.2), (.115, .6)]; ink = np.zeros_like(rr); rng = p.rng
    for i, (f, s) in enumerate(shells):
        r0 = R * f + wb(th, s); r1 = R * shells[i + 1][0] + wb(th, shells[i + 1][1]) if i + 1 < len(shells) else 0 * th; b = (rr < r0) & (rr >= r1); ink = np.maximum(ink, 1 - ss(.10, .34, np.abs(rr - r0)))
        t = [1, .85, .55, .42, .60, .35, .72, .5, .0][i]; k = i % 4        # each layer has its own ruling
        if k == 0: L = np.abs(((rr / .95) % 1) - .5) * 2
        elif k == 1: L = np.abs(((th * r0 / 1.25 + rr / 2.2) % 1) - .5) * 2
        elif k == 2: L = np.abs((((rr + .9 * np.sin(th * 60)) / 1.5) % 1) - .5) * 2
        else: L = np.abs(((th * r0 / 1.7 - rr / 1.4) % 1) - .5) * 2
        sh = t * (.45 + .55 * ((np.cos(th - .8) + 1) / 2) ** .7) * (.65 + .35 * (rr - r1) / (r0 - r1 + 1e-3)); ink = np.maximum(ink, b * ss(1 - .62 * sh, 1 - .62 * sh + .16, L) * .92)
        c = [rgb(214, 196, 150), rgb(214, 186, 140), rgb(200, 200, 176), rgb(224, 190, 152), rgb(196, 200, 196), rgb(228, 196, 146), rgb(222, 172, 134), rgb(226, 156, 112), rgb(246, 210, 140)][i]; bb = cv2.resize(b.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0; tint[bb] = 1 - (1 - c) * .75
    # fire at the centre
    fl = (rr < R * .115 * (1.15 + .35 * np.sin(th * 14) + .2 * np.sin(th * 29))) & (rr > R * .03); ink = np.where(fl, (np.abs(((th * 22 / math.pi * 3) % 1) - .5) * 2 > .62) * .9, ink); ink[rr < R * .028] = 0; ink[np.abs(rr - R * .028) < .25] = 1
    # sea caves and rivers under the ground
    for i in range(9):
        a = rng.random() * 6.28; f = rng.uniform(.45, .9); x, y = cx + R * f * math.cos(a), cy + R * f * math.sin(a); n = 0; d = np.hypot((rr * np.cos(th - a) - R * f) / 1., rr * np.sin(th - a) / 2.8) + 1.4 * np.sin(th * 90) * .4; r = rng.uniform(4, 9); m = d < r; ink[m] = 0; ink[np.abs(d - r) < .3] = 1; wv = m & (rr < R * f) & (np.abs(((rr / .8) % 1) - .5) < .13); ink[wv] = .9
    # the well: a straight shaft from the surface to the centre, a hedge above it
    ang = -math.pi / 2; w = np.abs(rr * np.cos(th)); up = th < 0; sh = up & (rr < R + 3) & (rr > R * .03); ink[sh & (w < 2.7)] = 0; ink[sh & (np.abs(w - 2.7) < .28)] = 1; tick = sh & (w < 2.7) & (w > 1.6) & (np.abs((((R - rr) / 3.2) % 1) - .5) < .06); ink[tick] = 1; b = cv2.resize((sh & (w < 2.7)).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0; tint[b] = 1
    print('shells', flush=True); p.raster(cv2.resize(ink.astype(np.float32), (W * S, H * S), interpolation=cv2.INTER_CUBIC)); del ink, rr, th
    for i in range(170):        # surface: tufts, trees, hills
        a = rng.random() * 6.28; x, y = cx + (R + 1) * math.cos(a), cy + (R + 1) * math.sin(a); L = rng.uniform(1.5, 4.5)
        if abs(math.cos(a)) < .02 and y < cy: continue
        for j in range(3): b = a + (j - 1) * .3; p.line([(x, y), (x + L * math.cos(b), y + L * math.sin(b))], .18)
        if i % 4 == 0: p.dot(x + 5 * math.cos(a), y + 5 * math.sin(a), 1.7); p.line([(x, y), (x + 5 * math.cos(a), y + 5 * math.sin(a))], .4)
    miles = [(1, 'the Surface'), (.945, 'Clay & Chalk'), (.88, 'Coal & Slate'), (.79, 'the Subterranean Waters'), (.67, 'Granite'), (.53, 'Unknown Rock'), (.38, 'Metals'), (.235, 'the Molten Region'), (.115, 'the Central Fire')]
    for i, (f, n) in enumerate(miles):      # leaders to a table at the right
        y = 262 + i * 30 + (12 if i > 2 else 0); a = -.62 + i * .155; x0, y0 = cx + R * (f - .035) * math.cos(a), cy + R * (f - .035) * math.sin(a); p.line([(x0, y0), (606, y), (622, y)], .16); p.dot(x0, y0, .8); p.text(626, y + 1.3, n, 4.0, 'FellEngIt', .2, anchor='l'); p.text(842, y + 1.3, '%d' % round((1 - f) * 4000 / 10) + '0' if f < 1 else '0', 3.8, 'FellEng', .3, anchor='r'); p.line([(626, y + 5), (842, y + 5)], .1, 170)
    p.text(842, 247, 'Miles down', 2.7, 'FellPicaIt', .2, anchor='r'); p.line([(626, 250), (842, 250)], .4); p.line([(626, 534), (842, 534)], .4)
    for i, t in enumerate(['The WELL, if it were continued to the Centre, would be 4000 Miles', 'deep; & a Body let fall into it would be, by the Computation of the', 'Learned, some Nineteen Minutes in falling to the middle of the Earth,', 'where it would weigh nothing at all.']): p.text(734, 552 + i * 7.4, t, 2.7, 'FellPica', .06)
    x0, x1, y = 630, 838, 606; p.line([(x0, y), (x1, y)], .3); p.line([(x0, y + 2.4), (x1, y + 2.4)], .3)
    for i in range(17): x = x0 + (x1 - x0) * i / 16; p.line([(x, y - 1.2), (x, y + 2.4)], .25); [p.poly([(x, y), (x + 13 / 2, y), (x + 13 / 2, y + 2.4), (x, y + 2.4)])] if i % 2 == 0 and i < 16 else None
    p.text(734, y + 9, 'A Scale of English Miles', 2.7, 'FellPicaIt', .2); [p.text(x0 + (x1 - x0) * i / 4, y - 2.4, str(i * 500), 1.9, 'FellPica') for i in range(5)]
    cartouche(p, 711, 134, 244, 142, [('A SECTION', 11.5, 'FellGP', 2.6), ('of the', 4., 'FellDPIt', .3), ('EARTH', 17, 'FellGP', 5.), ('shewing the CENTRE thereof', 4.6, 'FellDPIt', .3), ('with the several Strata & subterraneous Waters', 2.9, 'FellPicaIt', .2)])
    p.arctext(cx, cy, R + 13, 'THE UPPER SIDE', 3.6, 'FellEng', 52, 1.8); p.arctext(cx, cy, R + 16, 'THE UNDER SIDE', 3.6, 'FellEng', -90, 1.8, True); finish(p, 2, tint, tone=.96)


def region(p, frac, scale, seed_, mask=None, tint=None, towns=40, rivers=40, hills=90, names=5):
    rng = p.rng; F = land(rng, scale=scale); yy, xx = np.mgrid[0:700, 0:900]
    if mask is not None: F = F + mask(xx, yy)
    clip = np.zeros((H * S, W * S), np.uint8); e = int(31.3 * Q); clip[e:-e, e:-e] = 1; lv = float(np.quantile(F, 1 - frac)); m, big = coast(p, F, lv, clip=clip); small = cv2.resize(m, (900, 700), interpolation=cv2.INTER_NEAREST); d = cv2.distanceTransform(small, cv2.DIST_L2, 3); hi = np.argwhere(d > 6); n = 0
    for i in range(rivers * 6):
        y, x = hi[rng.integers(len(hi))]
        if F[y, x] > lv + .10 and river(p, big, m, float(x), float(y), 1.1): n += 1
        if n > rivers: break
    crest = np.argwhere((F > np.quantile(F, 1 - frac * .30)) & (d > 6))
    for i in range(hills): y, x = crest[rng.integers(len(crest))]; molehill(p, x, y, rng.uniform(1.8, 3.6))
    for i in range(hills): y, x = hi[rng.integers(len(hi))]; [tree(p, x + rng.normal() * 3, y + rng.normal() * 1.5, 1.1) for _ in range(3)]
    return F, m, small, d, hi, big


def map3():
    p = Plate(35); border(p, n=(30, 24)); rose(p, 640, 470, 44, 700); clip = np.zeros((H * S, W * S), np.float32); e = int(31 * Q); clip[e:-e, e:-e] = 1; p.erase(0 * clip)
    # rhumb lines must not run over the margin: redraw the border over a cleared frame
    a = np.asarray(p.i) * clip.astype(np.uint8); p.i = Image.fromarray(a); p.d = ImageDraw.Draw(p.i); border(p, n=(30, 24))
    F, m, small, d, hi, big = region(p, .33, 240, 3, lambda x, y: .55 * np.exp(-((x - 250) / 190.) ** 2 - ((y - 330) / 200.) ** 2) + .25 * np.exp(-((x - 760) / 70.) ** 2 - ((y - 250) / 60.) ** 2) - .7 * np.exp(-((x - 640) / 90.) ** 2 - ((y - 470) / 90.) ** 2), towns=30, rivers=26, hills=70)
    p.erase((cv2.resize(m, (W * S, H * S)) > 0) * 0.)
    sea = np.argwhere((small == 0)); D2 = cv2.distanceTransform(1 - small, cv2.DIST_L2, 3); rng = p.rng
    for i in range(520):     # soundings
        y, x = sea[rng.integers(len(sea))]
        if 38 < x < 862 and 38 < y < 662 and math.hypot(x - 640, y - 470) > 62 and D2[y, x] > 7: p.text(x, y, str(int(3 + D2[y, x] * .5 + rng.integers(0, 6))), 1.5, 'FellPicaIt')
    edge = np.argwhere((d > 1) & (d < 2.5))
    for i in range(34): y, x = edge[rng.integers(len(edge))]; (40 < x < 830 and 40 < y < 660) and town(p, x, y, TOWNS[i % len(TOWNS)], i % 7 == 0)
    dd = d.copy();
    for nm in ('THE ISLE of DINAH', 'NETHERLAND', 'COMFIT ISLE', 'LORY ISLAND'):
        y, x = np.unravel_index(dd.argmax(), dd.shape); r = dd[y, x]
        if r > 9: p.text(x, y, nm, min(6, r * .14), 'FellEng', min(6, r * .14) * .6, rng.uniform(-12, 12)); cv2.circle(dd, (int(x), int(y)), int(r * 1.8), 0, -1)
    D3 = D2.copy(); D3[:45] = 0; D3[-45:] = 0; D3[:, :45] = 0; D3[:, -45:] = 0; D3[:200, 545:] = 0; D3[:80] = 0; D3[:, :110] = 0; D3[:, -110:] = 0; cv2.circle(D3, (640, 470), 75, 0, -1); [sea_name(p, D3, t, c) for t, c in (('The POOL of TEARS', 6.), ('Comfit Sound', 4.), ('Lory Channel', 4.), ('Marmalade Bay', 4.))]; tint = np.ones((H, W, 3), np.float32); sm = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA); ds = cv2.distanceTransform((sm > 0).astype(np.uint8), cv2.DIST_L2, 3) / (W / 900.); k = sm > 0; tint[k] = 1 - (1 - rgb(226, 200, 142)) * (.25 + .75 * np.exp(-ds[k] / 4.))[:, None]
    cartouche(p, 708, 116, 236, 116, [('A CHART', 10.5, 'FellGP', 2.6), ('of the SEAS about', 4, 'FellDPIt', .3), ('DINAH ISLAND', 8.5, 'FellEng', 1.4), ('with the Soundings in Fathoms', 3.2, 'FellPicaIt', .2)]); finish(p, 3, tint, (3, 2), 1.02)


def map4():
    p = Plate(48); border(p, n=(40, 30)); F, m, small, d, hi, big = region(p, .80, 300, 4, lambda x, y: -.8 * np.exp(-((x - 860) / 150.) ** 2 - ((y - 640) / 170.) ** 2), rivers=36, hills=260); rng = p.rng; T_ = []
    tint = np.ones((H, W, 3), np.float32); c = rng.random((9, 2)) * [620, 820] + 40; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); k = W / 900.; w1, w2 = fbm(H, W, 420, rng, 5) * 150, fbm(H, W, 420, rng, 5) * 150
    ds = np.stack([np.hypot((yy + w1) / k - a, (xx + w2) / k - b) for a, b in c]); o = np.sort(ds, 0); who = ds.argmin(0); gap = o[1] - o[0]; sm = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA) > 0
    for i in range(9): q = (who == i) & sm; tint[q] = 1 - (1 - TINTS[i % 5]) * (.12 + .84 * np.exp(-gap[q] / 7.))[:, None]
    b = (gap < .9 / np.maximum(1, .0)) & sm & (((xx + yy) / k % 3.2) < 1.9) & (noise(H, W, 30, rng) > -2); e = cv2.morphologyEx(who.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0; b = cv2.dilate(e.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; b = b & sm & (((xx + yy) / k % 3.2) < 1.9); p.raster(cv2.resize(b.astype(np.uint8) * .9, (W * S, H * S), interpolation=cv2.INTER_NEAREST)); del ds, o
    names = ['Nether Warren', 'Hedge End', 'Long Drop', 'Marmalade', 'Daisybank', 'Great Hatfield', 'Little Hatfield', 'Rabbit Hole', 'Lower Down', 'Upper Down', 'Curtsey', 'Thinking', 'Muchness', 'Wellbottom', 'Treacle Well', 'Dormer', 'Pinchwell', 'Riversend', 'Teaford', 'Saucer Mill', 'Whitegate', 'Cat Hill', 'Oldlock', 'Threadle', 'Fallow', 'Bankside', 'Sistern', 'Sleepy Nook', 'Latchet', 'Brokenwell']
    for i in range(400):
        y, x = hi[rng.integers(len(hi))]
        if 45 < x < 835 and 45 < y < 655 and all(math.hypot(x - a, (y - b) * 1.6) > 40 for a, b, _ in T_) and not (x < 330 and y > 470): T_.append((x, y, names[len(T_) % len(names)]))
        if len(T_) >= 60: break
    for i, (x, y, _) in enumerate(T_):      # roads
        for j in sorted(range(len(T_)), key=lambda j: math.hypot(T_[j][0] - x, T_[j][1] - y))[1:3]:
            if j > i or rng.random() < .3:
                a, bb = T_[j][0], T_[j][1]; w = rng.normal(size=2) * 9; ts = np.linspace(0, 1, 22); pts = [(x + (a - x) * t + w[0] * math.sin(3.14 * t) + 1.1 * math.sin(t * 17 + i), y + (bb - y) * t + w[1] * math.sin(3.14 * t) + .9 * math.cos(t * 13)) for t in ts]
                p.line([(q[0], q[1] - .45) for q in pts], .16); p.line([(q[0], q[1] + .45) for q in pts], .16)
    for i, (x, y, n) in enumerate(T_): town(p, x, y, n, i % 6 == 0)
    for i, n in enumerate(['EAST WARREN', 'THE CHACE', 'WEST WARREN', 'THE DOWNS', 'HUNDRED of WELLS']): a, b_ = c[i]; (small[int(np.clip(a, 80, 620)), int(np.clip(b_, 150, 750))] > 0 and not (b_ < 360 and a > 470)) and p.text(float(np.clip(b_, 150, 750)), float(np.clip(a, 80, 620)), n, 4.6, 'FellEng', 3.6, float(rng.uniform(-14, 14)))
    cartouche(p, 196, 566, 256, 134, [('A MAP of the COUNTY of', 4.4, 'FellEng', .7), ('WARREN', 15.5, 'FellGP', 4.6), ('with its Rivers, Roads & Wells,', 3.6, 'FellDPIt', .2), ('from an Actual SURVEY', 3.4, 'FellPicaIt', .3), ('MDCCLXXXIII', 2.8, 'FellPica', .6)]); rose(p, 812, 606, 30); finish(p, 4, tint, (4, 3), .98)


if __name__ == '__main__':
    for a in sys.argv[1].split(','): globals()['map' + a]()
