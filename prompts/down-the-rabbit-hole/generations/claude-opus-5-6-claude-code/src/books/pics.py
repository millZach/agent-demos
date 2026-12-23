"""Pictures for the frames, one 4K sheet.  python pics.py <name>|all|pack"""
import sys, math, json
from common import *
# name: (px w, px h, x, y) in the 4096 sheet
from pics_cells import CELLS
TMP = OUT + '/pics/'


def paper(h, w, rng, base=(204, 184, 146), age=1.):
    big, mid, fine = fbm(h, w, 420, rng, 5), fbm(h, w, 90, rng, 4), fbm(h, w, 6, rng, 3); pg = surf('Paper001/Paper001_2K-JPG_Displacement.jpg', h, w, rng, .8) / 3
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); ed = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    c = np.ones((h, w, 3), np.float32) * rgb(*base) * (1 + .06 * big + .04 * mid + .02 * fine + .02 * pg)[..., None]; c = mix(c, c * rgb(200, 164, 118), ss(.1, 1., 1.0 * np.exp(-ed / 60) + .7 * big + .3 * mid) * .7 * age)
    return foxing(c, rng, age), fine


def foxing(c, rng, age=1.):
    """rusty spots in loose clusters: few large and soft, many tiny"""
    h, w = c.shape[:2]; m = np.zeros((h, w), np.float32); k = math.sqrt(h * w / 1.5e6)
    for _ in range(int(9 * k + 5)):
        cx, cy, sp = rng.random() * w, rng.random() * h, rng.uniform(60, 260)
        for _ in range(int(rng.integers(4, 26))):
            x, y = cx + rng.normal() * sp, cy + rng.normal() * sp; q = rng.exponential(1.7) + .9; a = rng.uniform(.15, .7)
            if q > 3.5: a *= .45
            cv2.circle(m, (int(x * 16), int(y * 16)), int(q * 16), a, -1, cv2.LINE_AA, 4)
            if rng.random() < .25: h2 = np.zeros((41, 41), np.float32); cv2.circle(h2, (20, 20), int(q + 3), .16, -1); h2 = cv2.GaussianBlur(h2, (0, 0), 3); x0, y0 = int(x) - 20, int(y) - 20; (x0 > 0 and y0 > 0 and x0 + 41 < w and y0 + 41 < h) and np.maximum(m[y0:y0 + 41, x0:x0 + 41], h2, out=m[y0:y0 + 41, x0:x0 + 41])
    return mix(c, c * rgb(178, 120, 74), cv2.GaussianBlur(m, (0, 0), .8) * age)


def hatch(tone, ang, pitch, warp_=0, soft=.18):
    """swelling engraved lines whose width follows tone 0..1"""
    h, w = tone.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); s = (xx * math.sin(ang) + yy * math.cos(ang)) / pitch + warp_; t = np.abs((s % 1) - .5) * 2; return ss(1 - tone - soft / 2, 1 - tone + soft / 2, t) * (tone > .02)


def engrave(tone, pitch=5., a=.0, w1=0, w2=0):
    k = hatch(np.clip(tone * 1.0, 0, .62), a, pitch, w1); k = np.maximum(k, hatch(np.clip((tone - .38) * 1.1, 0, .55), a + 1.05, pitch * 1.05, w2)); return np.maximum(k, hatch(np.clip((tone - .68) * 1.3, 0, .55), a - .75, pitch * 1.1, w1 * .5))


def ell(X, Y, cx, cy, a, b, rot=0, c=None, z=0.):
    """height of an ellipsoid over the picture plane; rot in degrees, y up"""
    r = math.radians(rot); u = (X - cx) * math.cos(r) + (Y - cy) * math.sin(r); v = -(X - cx) * math.sin(r) + (Y - cy) * math.cos(r); q = 1 - (u / a) ** 2 - (v / b) ** 2
    return np.where(q > 0, z + (c or min(a, b)) * np.sqrt(np.maximum(q, 0)), -1.)


def smax(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return np.where((a < -.5) | (b < -.5), np.maximum(a, b), b * (1 - h) + a * h + k * h * (1 - h))


def shade(Z, L=(-.5, .62, .6), sc=1.):
    gy, gx = np.gradient(Z); n = np.stack([-gx * sc, gy * sc, np.ones_like(Z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); L = np.array(L) / np.linalg.norm(L); return np.clip((n * L).sum(-1), 0, 1), n


def caption(d, w, y, l1, l2, cap=22):
    draw_text(d, w / 2, y, l1, capfit('FellEng', cap), 255, cap * .3); draw_text(d, w / 2, y + cap * 1.9, l2, capfit('FellPicaIt', cap * .72), 255, 1)


def hare():
    w, h, *_ = CELLS['hare']; rng = np.random.default_rng(5); S = 2; W, H = w * S // 1, h * S // 1; W2, H2 = w, h
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = (xx - 250) / 1080.; v = (1085 - yy) / 1080.      # unit square, y up, ground at v=.08
    P = [  # far side first: cx cy a b rot depth z flow blend
        ('farleg', .345, .215, .030, .150, 6, .030, -.05, 95, 0), ('farfoot', .325, .085, .050, .017, 4, .016, -.05, 0, .01), ('farear', .400, .722, .150, .030, 62, .02, -.02, 62, 0),
        ('haunch', .690, .315, .180, .205, 0, .17, .02, -50, 0), ('body', .520, .360, .235, .160, -8, .13, .02, -12, .05), ('chest', .355, .400, .115, .160, 14, .10, .03, -62, .05),
        ('neck', .315, .488, .088, .110, 24, .070, .03, -60, .04), ('head', .232, .556, .104, .070, 24, .062, .06, 22, .02), ('muzzle', .152, .514, .050, .042, 20, .042, .068, 20, .02), ('cheek', .272, .536, .058, .056, 0, .058, .07, 10, .015),
        ('tail', .872, .235, .060, .036, 38, .035, .03, 38, .01), ('thigh', .665, .235, .135, .115, -28, .13, .10, -60, .03), ('hindfoot', .640, .098, .140, .025, 1, .03, .15, 0, .01),
        ('leg', .392, .215, .034, .150, 5, .035, .08, 95, .012), ('foot', .365, .088, .056, .020, 4, .022, .09, 0, .008), ('ear', .360, .736, .160, .034, 70, .022, .05, 70, .008)]
    Z = np.full(u.shape, -1., np.float32); fl = np.zeros_like(Z)
    for n, cx, cy, a, b, r, c, z, f, k in P:
        e = ell(u, v, cx, cy, a, b, r, c, z).astype(np.float32); new = smax(e, Z, k) if k else np.maximum(e, Z); fl = np.where(e >= Z - .005, f, fl); Z = new
    # flow blended across the joins
    ca, sa = [cv2.GaussianBlur(np.where(Z > -.5, q(np.radians(fl)), 0).astype(np.float32), (0, 0), 22) for q in (np.cos, np.sin)]; ang = np.arctan2(sa, ca); M = (Z > -.5)
    Zs = cv2.GaussianBlur(np.where(M, Z, -.02).astype(np.float32), (0, 0), 3) * 1080; lit, _ = shade(Zs, sc=.9); mott = fbm(h, w, 60, rng, 4); tone = np.clip(1.08 - lit * 1.0 + .16 * mott, .05, 1)
    belly = np.exp(-((v - .16) / .07) ** 2) * (u > .42) * (u < .62); tone = np.where(M, tone * (1 - .5 * belly), 0)
    for (cx, cy, a, b, r, f) in ((.360, .736, .125, .017, 70, .35), (.424, .852, .045, .03, 66, .4), (.276, .624, .02, .02, 0, .1), (.210, .579, .034, .024, 20, .25)): q = ell(u, v, cx, cy, a, b, r) > 0; tone[q & M] += f
    ink = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(ink); pts = np.argwhere(M); pr = tone[M]; pick = pts[rng.random(len(pts)) < pr ** 1.25 * .105]; rng.shuffle(pick)
    for y, x in pick:
        a = ang[y, x] + rng.normal() * .22; L = rng.uniform(9, 24) * (.6 if x < 620 and y < 620 else 1); t = tone[y, x]; k = rng.normal() * .25
        p0 = (x * S, y * S); p1 = ((x + L * .55 * math.cos(a)) * S, (y - L * .55 * math.sin(a)) * S); p2 = ((x + L * math.cos(a + k)) * S, (y - L * math.sin(a + k)) * S); d.line([p0, p1, p2], fill=int(150 + 105 * min(1, t)), width=2 if t < .55 else 3)
    ed = cv2.Canny((M * 255).astype(np.uint8), 50, 150); e2 = np.argwhere(ed > 0)      # fur over the outline
    for y, x in e2[::3]: a = ang[y, x] + rng.normal() * .3; L = rng.uniform(5, 15); d.line([(x * S, y * S), ((x + L * math.cos(a)) * S, (y - L * math.sin(a)) * S)], fill=235, width=2)
    X = lambda a, b: ((250 + a * 1080) * S, (1085 - b * 1080) * S)
    ex, ey = X(.206, .584); d.ellipse([ex - 32, ey - 28, ex + 32, ey + 28], fill=0); d.ellipse([ex - 28, ey - 24, ex + 28, ey + 24], fill=255); d.ellipse([ex - 16, ey - 16, ex - 4, ey - 6], fill=0); d.arc([ex - 40, ey - 38, ex + 42, ey + 36], 190, 350, fill=255, width=5)
    nx, ny = X(.108, .516); d.polygon([(nx - 6, ny - 12), (nx + 18, ny - 16), (nx + 8, ny + 10)], fill=255); d.line([X(.110, .502), X(.128, .484), X(.160, .479)], fill=255, width=5)
    for i in range(9): a = rng.uniform(-.35, .5); s = X(.140, .514 - .003 * i); L = rng.uniform(150, 290); d.line([s, (s[0] - L * .55, s[1] + L * .3 * a), (s[0] - L, s[1] + L * .75 * a + 14)], fill=200, width=2)
    # ground, grasses, a bank with a hole behind
    g = np.clip(.62 * np.exp(-((v - .055) / .045) ** 2) * np.exp(-((u - .55) / .42) ** 2) + .28 * np.exp(-((v - .03) / .05) ** 2) * (u > -.15) * (u < 1.05), 0, .85) * (~M); bank = (ell(u, v, 1.0, .08, .42, .40) > 0) & (u < 1.12); hole = (ell(u, v, 1.035, .165, .066, .105) > 0) & (v > .10 + .02 * np.sin(u * 90))
    b2 = np.clip(.30 + .22 * fbm(h, w, 40, rng, 4) + .42 * hole, 0, 1) * bank * (~M) * (v > .06); tone2 = cv2.GaussianBlur((g + b2).astype(np.float32), (0, 0), 2); k = engrave(tone2, 6., .12, 1.2 * fbm(h, w, 60, rng, 3), 0)
    ink = np.maximum(np.asarray(ink.resize((w, h), Image.LANCZOS), np.float32) / 255, k * (~M)); im = Image.fromarray((ink * 255).astype(np.uint8)).resize((w * S, h * S)); d = ImageDraw.Draw(im)
    for i in range(520):
        a0 = rng.uniform(-.12, 1.20); base = .05 + rng.normal() * .018 + (.36 * math.sqrt(max(0, 1 - ((a0 - 1.0) / .42) ** 2)) if rng.random() < .55 and a0 > .6 else 0); L = rng.uniform(.03, .11); bend = rng.normal() * .04
        if .3 < a0 < .82 and base > .075: continue
        d.line([X(a0, base), X(a0 + bend * .3, base + L * .6), X(a0 + bend, base + L)], fill=245, width=int(rng.integers(2, 5)))
    ink = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; L_ = Image.new('L', (w, h), 0); caption(ImageDraw.Draw(L_), w, 1165, 'THE HARE', 'Lepus timidus. Drawn from Nature, & engraved for the Proprietor, 1791.', 26); ImageDraw.Draw(L_).rectangle([60, 40, w - 60, h - 45], outline=60, width=2)
    ink = np.maximum(ink, np.asarray(L_, np.float32) / 255); c, fine = paper(h, w, rng); plate = np.zeros((h, w), np.float32); cv2.rectangle(plate, (60, 40), (w - 60, h - 45), 1, 3); c *= (1 - .12 * cv2.GaussianBlur(plate, (0, 0), 2))[..., None]
    return mix(c, np.ones_like(c) * rgb(44, 36, 30), np.clip(ink * (.92 + .2 * fine), 0, 1) * .95)


def foliage(h, w, blobs, rng):
    """many small lit leaf-masses; blobs: (cx, cy, r) px"""
    Z = np.full((h, w), -1e3, np.float32)
    for cx, cy, r in blobs:
        x0, x1, y0, y1 = max(0, int(cx - r)), min(w, int(cx + r + 1)), max(0, int(cy - r)), min(h, int(cy + r + 1))
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; q = 1 - ((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2; z = np.where(q > 0, r * np.sqrt(np.maximum(q, 0)) + r * .3, -1e3); Z[y0:y1, x0:x1] = np.maximum(Z[y0:y1, x0:x1], z)
    return Z


def leaves(d, msk, lit, rng, dens, size):
    """little scalloped pen strokes, thick in the shade and open in the light"""
    pts = np.argwhere(msk); n = int(len(pts) * dens / size ** 2); pts = pts[rng.integers(0, len(pts), n)]
    for y, x in pts:
        t = 1.05 - lit[y, x]
        if rng.random() > .20 + t * 1.1: continue
        q = size * rng.uniform(.6, 1.2); a = rng.normal() * .7 + (.5 if x % 2 else -.5); P = []
        for j in range(3):
            cx, cy = x + (j - 1) * q * .8 * math.cos(a), y + (j - 1) * q * .8 * math.sin(a); P += [(cx + q * .45 * math.cos(b + a), cy + q * .5 * math.sin(b + a)) for b in np.linspace(math.pi * 1.05, math.pi * 1.95, 5)]
        d.line(P, fill=255 if t > .35 else 190, width=2 if t < .75 else 3)


def landscape():
    w, h, *_ = CELLS['landscape']; rng = np.random.default_rng(8); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); M = 110; H1 = h - 230      # picture ends above the caption
    n = lambda s, o=5, sx=None: fbm(h, w, s, rng, o, sx=sx); cl = n(260, 6, 520); tone = .14 + .30 * (1 - yy / 800).clip(0, 1) * ss(-.1, .4, cl) + .05 * cl; warp_ = .8 * n(300, 3)
    hor = 860
    ridge = lambda base, amp, s, o=5: base - amp * fbm(1, w, s, rng, o, sx=s)[0]
    tone = np.where(yy > hor, .20, tone)
    for base, amp, s, t in ((820, 110, 700, .22), (850, 70, 420, .33)): r = ridge(base, amp, s); sl = np.clip(.5 + .5 * n(80, 3, 260), 0, 1); tone = np.where(yy > r[None], t * (.7 + .6 * sl), tone)
    # meadow with a river winding to the front
    m = yy > hor; dep = (yy - hor) / (H1 - hor); ctr = 1180 + 300 * np.sin(dep * 4.4 + .4) * (.25 + dep) + 30 * n(100, 2); wid = 26 + 330 * dep.clip(0, 1) ** 1.5; riv = m & (np.abs(xx - ctr) < wid); bankd = np.abs(np.abs(xx - ctr) - wid)
    tone = np.where(m, .26 + .16 * n(60, 4, 220) + .30 * np.exp(-bankd / (8 + 26 * dep.clip(0, 1))) * (xx < ctr), tone); tone = np.where(riv, .10 + .30 * np.exp(-(xx - ctr + wid).clip(0) / (30 + 110 * dep.clip(0, 1))) + .08 * np.sin(yy * .5 / (1 + 2 * dep.clip(0, 1))), tone)
    trees = []     # hedges and trees growing nearer
    def tree(cx, by, r, k=70):
        a = rng.random(k) * 6.28; q = np.sqrt(rng.random(k)); return [(cx + r * q[i] * math.cos(a[i]) * 1.05 * (1 + .12 * math.sin(a[i] * 5 + cx)), by - r * 1.25 + r * .9 * q[i] * math.sin(a[i]) * (1 + .12 * math.cos(a[i] * 4 + cx)), r * rng.uniform(.07, .24)) for i in range(k)]
    lay = []
    for i in range(46): x = rng.random() * w; lay.append((hor + 6 + rng.random() * 40, x, rng.uniform(22, 48)))
    for x, y, r in ((180, 1010, 120), (420, 980, 85), (640, 960, 66), (1820, 1000, 110), (2020, 1040, 140), (2230, 1010, 120), (1640, 950, 60), (820, 940, 48)): lay.append((y, x, r))
    lay.sort(); trunk = []; LV = []; jag = fbm(h, w, 9, rng, 2) * 9
    # church among the trees
    def build(x, y, s):
        nonlocal tone
        def rect(x0, y0, x1, y1, t): q = (xx > x0) & (xx < x1) & (yy > y0) & (yy < y1); tone[q] = t
        rect(x - 16 * s, y - 74 * s, x + 8 * s, y, .38); rect(x + 8 * s, y - 74 * s, x + 18 * s, y, .75); q = (yy > y - 118 * s) & (yy < y - 74 * s) & (np.abs(xx - x - s) < (yy - (y - 118 * s)) * .36); tone[q] = .5
        rect(x + 18 * s, y - 30 * s, x + 86 * s, y, .20); q = (yy > y - 52 * s) & (yy < y - 28 * s) & (xx > x + 18 * s + (y - 28 * s - yy) * .3) & (xx < x + 90 * s - (y - 28 * s - yy) * .3); tone[q] = .62
        for k in range(4): rect(x + (28 + 15 * k) * s, y - 22 * s, x + (33 + 15 * k) * s, y - 8 * s, .8)
        rect(x - 7 * s, y - 60 * s, x - 1 * s, y - 46 * s, .8)
    done = False
    for y, x, r in lay:
        if y > hor + 34 and not done: build(1000, hor + 34, 1.5); done = True
        Z = foliage(h, w, tree(x, y, r, 170 if r > 60 else 60), rng); msk = Z > -500; Z = np.where(msk, Z, 0); lit, _ = shade(cv2.GaussianBlur(Z, (0, 0), max(1.5, r * .05)) + jag * .35, (-.6, .7, .45), .7); LV.append((msk, lit, .55 if r > 60 else .35, 8 if r > 60 else 5)); far = np.clip((y - hor) / 200, .25, 1); tone = np.where(msk, np.clip(.10 + (1.05 - lit) * .72 * (.45 + .55 * far), 0, 1), tone); LV = [(a & ~msk, b, c, e) for a, b, c, e in LV[:-1]] + LV[-1:]; t = (np.abs(xx - x) < r * .07) & (yy > y - r * .5) & (yy < y + r * .06) & ~msk; tone[t] = .8
    # a dark bank and a big tree close to the left
    fr = 1330 - 260 * np.exp(-((xx[0] - 60) / 520) ** 2) - 150 * np.exp(-((xx[0] - w + 40) / 380) ** 2) + 26 * fbm(1, w, 90, rng, 4, sx=90)[0]; b = yy > fr[None]; tone = np.where(b, .62 + .25 * n(34, 4) - .12 * n(200, 2), tone)
    tk = 330 + 40 * np.sin(yy / 210.) ; tw = 48 + 40 * np.exp((yy - 1180) / 90.).clip(0, 3) - 10 * (1200 - yy).clip(0) / 500; q = (np.abs(xx - tk) < tw) & (yy > 420) & (yy < 1260); tone = np.where(q, .45 + .5 * ss(-1, 1, (xx - tk) / tw) + .1 * n(16, 2, 6), tone)
    bl = []
    for (cx, cy, r) in ((330, 330, 250), (120, 420, 190), (560, 430, 180), (300, 560, 170), (680, 300, 110), (60, 240, 150)): bl += [(cx + r * a * math.cos(t), cy + r * .8 * a * math.sin(t), r * rng.uniform(.05, .17)) for a, t in zip(np.sqrt(rng.random(230)), rng.random(230) * 6.28)]
    Z = foliage(h, w, bl, rng); msk = Z > -500; lit, _ = shade(cv2.GaussianBlur(np.where(msk, Z, 0), (0, 0), 4) + jag * .8, (-.6, .7, .45), .8); tone = np.where(msk, np.clip(.16 + (1.05 - lit) * .72, 0, 1), tone); LV = [(a & ~msk, b, c, e) for a, b, c, e in LV] + [(msk, lit, .62, 13)]
    # a small sitting figure on the bank by the river
    fig = Image.new('L', (w, h), 0); d = ImageDraw.Draw(fig); d.polygon([(1560, 1330), (1580, 1262), (1604, 1252), (1628, 1268), (1690, 1318), (1700, 1338)], fill=255); d.ellipse([1580, 1218, 1612, 1254], fill=255); f = np.asarray(fig) > 0; tone[f] = np.where(yy[f] < 1254, .75, np.where(xx[f] < 1612, .45, .30))
    ink = engrave(np.clip(tone, 0, 1).astype(np.float32), 5.4, .0, warp_ + .5 * n(40, 3), 1.2 * n(120, 3)); leaf = np.any([a for a, *_ in LV], 0); edges = (~cv2.dilate(leaf.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)) * cv2.Canny((np.clip(cv2.GaussianBlur(tone.astype(np.float32), (0, 0), 1), 0, 1) * 255).astype(np.uint8), 45, 110).astype(np.float32) / 255; ink = np.maximum(ink, cv2.GaussianBlur(edges, (0, 0), .7) * 1.1)
    im = Image.fromarray((ink.clip(0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); [leaves(d, a, b, rng, c, e) for a, b, c, e in LV if a.any()]
    for i in range(700): x = rng.random() * w; y = fr[int(x)] + rng.random() ** 2 * 140; L = rng.uniform(14, 46); b = rng.normal() * 12; d.line([(x, y), (x + b * .3, y - L * .6), (x + b, y - L)], fill=int(rng.choice([0, 255, 255])), width=2)
    ink = np.asarray(im, np.float32) / 255; box = (xx > M) & (xx < w - M) & (yy > 80) & (yy < H1); ink = ink * box; fr_ = np.zeros((h, w), np.float32); cv2.rectangle(fr_, (M, 80), (w - M, H1), 1, 4); cv2.rectangle(fr_, (M - 12, 68), (w - M + 12, H1 + 12), .8, 2)
    L_ = Image.new('L', (w, h), 0); caption(ImageDraw.Draw(L_), w, H1 + 85, 'A VIEW on the RIVER near GODSTOW', 'taken from the Bank, in the heat of the Day', 30); ink = np.maximum(np.maximum(ink, fr_), np.asarray(L_, np.float32) / 255); c, fine = paper(h, w, rng)
    return mix(c, np.ones_like(c) * rgb(48, 38, 30), np.clip(ink * (.9 + .25 * fine), 0, 1) * .94)


class Wash:
    """watercolour over ink on paper"""
    def __init__(s, w, h, rng): s.w, s.h, s.rng = w, h, rng; s.c, s.fine = paper(h, w, rng, (208, 192, 158)); s.ink = Image.new('L', (w * 2, h * 2), 0); s.d = ImageDraw.Draw(s.ink); s.n = fbm(h, w, 40, rng, 5)

    def fill(s, pts, col, shade_=None, edge=.30, line=2, amp=.25):
        pts = np.asarray(pts, float); m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [np.round(pts * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); x0, y0 = np.maximum(pts.min(0).astype(int) - 3, 0); x1, y1 = pts.max(0).astype(int) + 4; k = np.s_[y0:y1, x0:x1]; a = m[k].astype(np.float32) / 255
        dt = cv2.distanceTransform((a > .5).astype(np.uint8), cv2.DIST_L2, 3); t = 1 + amp * s.n[k] - edge * np.exp(-dt / 3.)
        if shade_ is not None: t = t * shade_(np.mgrid[y0:y0 + a.shape[0], x0:x0 + a.shape[1]].astype(np.float32))
        s.c[k] = mix(s.c[k], np.clip(rgb(*col) * t[..., None], 0, 1), a * .93); s._erase(pts)
        if line: s.d.line([tuple(p) for p in np.vstack([pts, pts[:1]]) * 2], fill=200, width=line)

    def _erase(s, pts): s.d.polygon([tuple(p) for p in np.asarray(pts) * 2], fill=0)

    def line(s, pts, w=2, f=190): s.d.line([(x * 2, y * 2) for x, y in pts], fill=f, width=w, joint='curve')

    def stem(s, pts, w0, w1, col):
        P = np.asarray(pts, float); t = np.gradient(P, axis=0); n = np.stack([-t[:, 1], t[:, 0]], -1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; ww = np.linspace(w0, w1, len(P))[:, None] / 2; s.fill(np.vstack([P + n * ww, (P - n * ww)[::-1]]), col)

    def leaf(s, x, y, L, ang, wid, col, curl=.4, veins=9, serr=0., fold=.16):
        """ang degrees, 90 = up"""
        t = np.linspace(0, 1, 40); a = math.radians(ang) + curl * t; dx = np.cumsum(np.cos(a)) * L / 40; dy = -np.cumsum(np.sin(a)) * L / 40; M = np.stack([x + dx, y + dy], -1); n = np.stack([np.sin(a), np.cos(a)], -1); wv = wid * np.sin(math.pi * t ** .75) ** .85; sr = serr * wid * (np.arange(40) % 2)
        A, B = M + n * (wv + sr)[:, None], M - n * (wv + sr)[:, None]; dark = tuple(c * .80 for c in col); s.fill(np.vstack([M, A[::-1]]), dark, line=0, edge=.1); s.fill(np.vstack([M, B[::-1]]), col, line=0, edge=.1); s.line(np.vstack([A, B[::-1], A[:1]]), 3, 210); s.line(M, 3, 200)
        for i in np.linspace(5, 34, veins).astype(int): j = min(39, i + 4); s.line([M[i], (M[j] + A[j]) / 2 + (A[j] - M[j]) * .3], 2, 105); s.line([M[i], (M[j] + B[j]) / 2 + (B[j] - M[j]) * .3], 2, 105)

    def done(s, l1, l2, cap=20):
        L = Image.new('L', (s.w, s.h), 0); caption(ImageDraw.Draw(L), s.w, s.h - 120, l1, l2, cap); k = np.maximum(np.asarray(s.ink.resize((s.w, s.h), Image.LANCZOS), np.float32), np.asarray(L, np.float32)) / 255; return mix(s.c, np.ones_like(s.c) * rgb(58, 44, 34), np.clip(k * (.9 + .3 * s.fine), 0, 1) * .85)


def foxglove():
    w, h, *_ = CELLS['foxglove']; rng = np.random.default_rng(12); W = Wash(w, h, rng); t = np.linspace(0, 1, 80); sx = 600 + 46 * np.sin(t * 2.4) - 70 * t ** 3; sy = 1420 - 1270 * t; P = np.stack([sx, sy], -1); G = (108, 116, 74)
    for a, L, wd, c in ((168, 330, 62, .5), (22, 350, 66, -.6), (140, 380, 70, .7), (48, 360, 64, -.7), (196, 260, 52, -.1), (-6, 270, 54, .1)): K = rng.uniform(.85, 1.12); W.leaf(sx[2], 1395 - 20 * abs(math.sin(a)), L, a, wd, tuple(q * K for q in G), c, 11, .05)
    W.stem(P, 17, 5, (122, 124, 78))
    for i, f in enumerate((.30, .36)): x, y = P[int(f * 80)]; W.leaf(x, y, 190 - 60 * i, 150 if i else 30, 34 - 8 * i, G, .5 if i else -.5, 8)
    N = 23
    for i in range(N):      # bells from the top down so the lower ones overlap
        f = 1 - i / N; q = .44 + .55 * f; k = int(q * 79); x, y = P[k]; s = [(-1), 1, -.35, .5][i % 4]; g = np.clip((1 - f) * 1.55, .10, 1); L = 30 + 118 * g; r = 9 + 37 * g; dirn = math.radians(-90 + 62 * s + rng.normal() * 5) if g > .3 else math.radians(-60 * s + (90 if s < 0 else 90))
        ax = np.array([math.cos(dirn), -math.sin(dirn)]); nn = np.array([-ax[1], ax[0]]); tt = np.linspace(0, 1, 16); prof = r * (.36 + .62 * tt ** .8 - .10 * np.exp(-((tt - .82) / .1) ** 2) + .16 * ss(.88, 1, tt)); base = np.array([x, y]) + ax * 8; bend = np.outer(tt ** 2 * L * .16, [0, 1])
        M = base + np.outer(tt * L, ax) + bend; A, B = M + nn * prof[:, None], M - nn * prof[:, None]; e = np.linspace(0, math.pi, 13)[1:-1]; lip = [M[-1] + nn * prof[-1] * math.cos(v) + ax * (r * .34 * math.sin(v) + 3 * math.sin(4 * v)) for v in e]; K = rng.uniform(.92, 1.08); col = (158, 112, 120) if g > .3 else (150, 146, 100); col = tuple(c * K for c in col)
        W.fill(np.vstack([A, lip, B[::-1]]), col, lambda c, b=base, a=nn, rr=r: 1.10 - .30 * np.clip(((c[1] - b[0]) * a[0] + (c[0] - b[1]) * a[1]) / rr, -1, 1), .25, 3)
        if g > .35:
            mth = [M[-1] + nn * prof[-1] * .86 * math.cos(v) + ax * r * .24 * math.sin(v) for v in np.linspace(0, 2 * math.pi, 20)]; W.fill(mth, (206, 170, 168), None, .5, 2)
            for z in range(int(9 * g)): p = M[-1] + nn * prof[-1] * rng.uniform(-.55, .55) + ax * r * rng.uniform(-.13, .17); W.d.ellipse([p[0] * 2 - 4, p[1] * 2 - 4, p[0] * 2 + 4, p[1] * 2 + 4], fill=190)
        for sg in (-1, 1): W.leaf(x, y, 26 + 14 * g, math.degrees(dirn) + sg * 34, 7 + 4 * g, G, 0, 2)
    # dissected flower and seed vessel at the foot, as plates have
    for x, lab in ((180, 'a'), (985, 'b')):
        W.fill([(x - 32, 1330), (x - 44, 1250), (x - 18, 1190), (x + 18, 1190), (x + 44, 1250), (x + 32, 1330), (x, 1346)], (186, 132, 140) if lab == 'a' else (134, 128, 84)); W.line([(x, 1200), (x - 8, 1260), (x, 1325)], 3); W.line([(x - 14, 1205), (x - 24, 1260), (x - 14, 1320)], 2); W.line([(x + 14, 1205), (x + 24, 1260), (x + 14, 1320)], 2); W.d.text((x * 2 + 100, 2660), lab, font=font('FellPicaIt', 50), fill=220)
    W.d.text((w * 2 - 330, 130), 'Pl. XLII.', font=font('FellPica', 48), fill=210); return W.done('DIGITALIS purpurea', 'Common Fox-glove.', 22)


def tea():
    w, h, *_ = CELLS['tea']; rng = np.random.default_rng(21); W = Wash(w, h, rng); G = (98, 108, 70); t = np.linspace(0, 1, 60); sx = 380 + 330 * t + 60 * np.sin(t * 3); sy = 1420 - 1180 * t; P = np.stack([sx, sy], -1); br = []
    W.stem(P, 22, 6, (128, 104, 74))
    for q, a, L in ((.28, 152, 330), (.45, 18, 330), (.62, 160, 270)):
        x, y = P[int(q * 59)]; u = np.linspace(0, 1, 30); A = math.radians(a) + (.5 if a < 90 else -.5) * u; B = np.stack([x + np.cumsum(np.cos(A)) * L / 30, y - np.cumsum(np.sin(A)) * L / 30], -1); W.stem(B, 12, 5, (128, 108, 74)); br.append(B)
    def flower(x, y, r):
        for k in range(6):
            a = k * math.pi / 3 + rng.normal() * .1; e = np.linspace(0, 2 * math.pi, 26); c = np.array([x + math.cos(a) * r * .55, y + math.sin(a) * r * .5]); q = np.stack([c[0] + np.cos(e) * r * .52 * (1 + .06 * np.sin(5 * e + k)), c[1] + np.sin(e) * r * .47 * (1 + .05 * np.cos(4 * e))], -1); W.fill(q, (226, 214, 186), lambda g, X=x, Y=y, R=r: .80 + .22 * np.clip(np.hypot(g[1] - X, g[0] - Y) / R, 0, 1), .22, 3)
            for j in (-.2, 0, .2): W.line([(x + math.cos(a + j) * r * .3, y + math.sin(a + j) * r * .27), (x + math.cos(a + j * .8) * r * .82, y + math.sin(a + j * .8) * r * .75)], 2, 70)
        for k in range(60): a = rng.random() * 6.28; q = r * .36 * math.sqrt(rng.random()); X, Y = x + math.cos(a) * q, y + math.sin(a) * q; W.line([(x, y), (X, Y)], 2, 120); W.fill([(X + 4.5 * math.cos(v), Y + 4.5 * math.sin(v)) for v in np.linspace(0, 6.28, 9)], (206, 160, 66), None, .1, 2)
    for B in [P] + br:
        n = 9 if B is P else 5
        for i in range(n): k = int((.32 + .66 * i / n) * (len(B) - 1)); x, y = B[k]; d = B[min(k + 1, len(B) - 1)] - B[k - 1]; a = math.degrees(math.atan2(-d[1], d[0])); K = rng.uniform(.82, 1.15); sg = 1 if i % 2 else -1; L = (230 - 95 * i / n) * rng.uniform(.85, 1.1); W.leaf(x, y, L, a + sg * rng.uniform(42, 70), L * .20, tuple(q * K for q in G), -sg * rng.uniform(.2, .7), 9, .035)
        x, y = B[-1]; d = B[-1] - B[-4]; W.leaf(x, y, 120, math.degrees(math.atan2(-d[1], d[0])), 22, (140, 142, 88), .2, 7)
    for x, y, r in ((455, 900, 92), (742, 640, 98), (330, 610, 78)): flower(x, y, r)
    for x, y in ((850, 850), (560, 480), (250, 800)): W.fill([(x + 26 * math.cos(v), y + 24 * math.sin(v)) for v in np.linspace(0, 6.28, 24)], (214, 200, 160), None, .4, 3); W.fill([(x - 14, y + 18), (x, y + 12), (x + 14, y + 18), (x + 7, y + 30), (x - 7, y + 30)], G, None, .3, 3)
    W.d.text((w * 2 - 330, 130), 'Pl. VII.', font=font('FellPica', 48), fill=210); return W.done('THEA viridis', 'The Green Tea Tree, from China.', 22)


GL = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', ['7C1211127C', '7F49494936', '3E41414122', '7F4141413E', '7F49494941', '7F09090901', '3E41415173', '7F0808087F', '00417F4100', '2040413F01', '7F08142241', '7F40404040', '7F021C027F', '7F0408107F', '3E4141413E', '7F09090906', '3E4151215E', '7F09192946', '2649494932', '03017F0103', '3F4040403F', '1F2040201F', '3F4038403F', '6314081463', '0304780403', '6159494D43',
     '3E5149453E', '00427F4000', '7249494946', '2141494D33', '1814127F10', '2745454539', '3C4A494931', '4121110907', '3649494936', '464949291E']))


def sampler():
    w, h, *_ = CELLS['sampler']; rng = np.random.default_rng(31); q = 10; gw, gh = w // q, h // q; g = np.zeros((gh, gw), int); C = [None, (74, 84, 58), (132, 62, 52), (70, 84, 98), (160, 128, 70), (92, 70, 50), (112, 122, 86), (168, 112, 96), (44, 40, 38)]
    def put(x, y, c):
        if 0 <= x < gw and 0 <= y < gh: g[y, x] = c
    def text(s, x, y, c):
        for ch in s:
            if ch in GL:
                for i in range(5):
                    b = int(GL[ch][2 * i:2 * i + 2], 16)
                    for j in range(7):
                        if b >> j & 1: put(x + i, y + j, c)
            x += 6 if ch != ' ' else 4
        return x
    tw = lambda s: sum(6 if c != ' ' else 4 for c in s) - 1; mid = lambda s, y, c: text(s, (gw - tw(s)) // 2, y, c)
    def bmp(rows, x, y, m, flip=False):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r[::-1] if flip else r):
                if ch in m: put(x + i, y + j, m[ch])
    m0 = 6
    for i in range(m0, gw - m0):      # strawberry vine border
        for (yy, s) in ((m0 + 4, 1), (gh - m0 - 5, -1)): put(i, yy + round(2.4 * math.sin(i * .42)), 1); (i % 15 == 7) and [put(i + a, yy + s * (b - 1) * 1 + (3 if math.sin(i * .42) < 0 else -4), 2) for a in range(3) for b in range(3) if not (b == 2 and a != 1)]
    for i in range(m0 + 6, gh - m0 - 6):
        for (xx, s) in ((m0 + 4, 1), (gw - m0 - 5, -1)): put(xx + round(2.4 * math.sin(i * .42)), i, 1); (i % 15 == 7) and [put(xx + (b - 1) + (3 if math.sin(i * .42) < 0 else -4), i + a, 2) for a in range(3) for b in range(3) if not (b == 2 and a != 1)]
    def band(y, c1, c2, k=0):
        for i in range(m0 + 11, gw - m0 - 11): (k == 0 and put(i, y + abs(i % 8 - 4) // 2, c1)); (k == 1 and [put(i, y, c1), put(i, y + 2, c1), (i % 4 < 2) and put(i, y + 1, c2)]); (k == 0 and i % 8 == 4 and [put(i, y + 3, c2), put(i, y + 4, c2)])
    mid('ABCDEFGHIJKLMNOP'[:18], 19, 3); mid('QRSTUVWXYZ', 29, 2); band(39, 1, 2); mid('1234567890', 46, 5); band(56, 4, 1, 1)
    mid('DOWN DOWN DOWN', 62, 8); mid('THE DAYS GO BY', 72, 8); mid('AND NEVER TOUCH', 82, 8); mid('THE GROUND', 92, 8); band(102, 1, 2)
    hx, hy = 56, 110      # the house
    for j in range(28):
        for i in range(38):
            if j < 9:
                if abs(i - 18.5) < 10.5 + j: put(hx + i, hy + j, 5 if (i + j) % 7 else 4)
            else: put(hx + i, hy + j, 7 if (j % 3 or (i + 2 * (j // 3)) % 5) else 2)
    for wx in (4, 13, 23, 31):
        for wy in (11, 20):
            for i in range(4):
                for j in range(5): put(hx + wx + i - 1, hy + wy + j, 3 if i in (1, 2) else 4)
    for i in range(6):
        for j in range(8): put(hx + 16 + i, hy + 20 + j, 1)
    for i in (7, 29):
        for j in range(8):
            for k in range(3): put(hx + i + k, hy - 4 + j, 2)
    T_ = ['....a....', '...aaa...', '...aaa...', '..aaaaa..', '..aabaa..', '.aaaaaaa.', '.abaaaaa.', 'aaaaaaaaa', 'aaaabaaaa', '....t....', '....t....', '....t....', '....t....']
    for x in (24, 38, 102, 118): bmp(T_, x, 124, {'a': 1, 'b': 2, 't': 5}); bmp(T_, x + 1, 113, {'a': 6, 'b': 4})
    R_ = ['.r.r.......', '.r.r.......', '.rrr.......', 'rrrr..rrr..', 'rerrrrrrrr.', '.rrrrrrrrrr', '..rrrrrrrrr', '..r.r..rr.r', '..rr..rrr..']
    bmp(R_, 26, 154, {'r': 5, 'e': 2}); bmp(R_, 113, 154, {'r': 5, 'e': 2}, True)
    for i in range(m0 + 11, gw - m0 - 11): put(i, 138, 1); (i % 3 == 0) and put(i, 137, 6)
    mid('MARY ANN HER WORK', 145, 3); mid('AGED 9 1791', 155, 3)
    r2 = [(k, y) for k in (74, 90) for y in (109,)]
    cloth = surf('rough_linen/rough_linen_diff_2k.jpg', h, w, rng, .75) / 3; big = fbm(h, w, 500, rng, 5); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); weave = .5 * np.sin(xx * 2 * math.pi / 5) * np.sin(yy * 2 * math.pi / 5)
    c = np.ones((h, w, 3), np.float32) * rgb(186, 164, 122) * (1 + .10 * cloth + .07 * weave + .09 * big)[..., None]; c = mix(c, c * rgb(196, 160, 112), ss(.1, .8, big) * .5)
    for j, i in np.argwhere(g > 0):
        if rng.random() < .02: continue
        col = rgb(*C[g[j, i]]) * (1 + .10 * rng.normal()) * (1 + .25 * big[j * q, i * q]); x, y = i * q, j * q
        for (a, b) in (((1, 1), (9, 9)), ((9, 1), (1, 9))):
            jt = rng.normal(size=4) * .5; p0, p1 = (int((x + a[0] + jt[0]) * 8), int((y + a[1] + jt[1]) * 8)), (int((x + b[0] + jt[2]) * 8), int((y + b[1] + jt[3]) * 8)); cv2.line(c, (p0[0] + 8, p0[1] + 12), (p1[0] + 8, p1[1] + 12), tuple(float(v) for v in col * .42), 4, cv2.LINE_AA, 3); cv2.line(c, p0, p1, tuple(float(v) for v in col), 3, cv2.LINE_AA, 3); cv2.line(c, (p0[0] - 4, p0[1] - 5), (p1[0] - 4, p1[1] - 5), tuple(float(v) for v in col * 1.3), 1, cv2.LINE_AA, 3)
    return c


def catmull(P, n=14, closed=True):
    P = np.asarray(P, float); N = len(P); out = []
    for i in range(N if closed else N - 1):
        p0, p1, p2, p3 = [P[(i + k) % N] if closed else P[int(np.clip(i + k, 0, N - 1))] for k in (-1, 0, 1, 2)]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)


# profile faces looking right; unit = head height, origin at the ear, y down
FACE_M = [(.06, -.52), (.22, -.50), (.335, -.40), (.375, -.27), (.372, -.185), (.352, -.135), (.375, -.085), (.440, .035), (.452, .066), (.425, .092), (.372, .098), (.366, .122), (.392, .152), (.396, .178), (.362, .198), (.383, .226), (.380, .256), (.345, .280), (.352, .330), (.345, .375), (.300, .412), (.22, .418), (.13, .40), (.085, .43)]
FACE_L = [(.06, -.50), (.21, -.48), (.310, -.39), (.345, -.27), (.345, -.18), (.325, -.125), (.345, -.075), (.402, .012), (.414, .040), (.388, .066), (.340, .076), (.338, .100), (.366, .126), (.368, .150), (.336, .168), (.354, .194), (.348, .222), (.315, .244), (.318, .290), (.305, .328), (.26, .355), (.19, .352), (.11, .34), (.075, .40)]
FACE_C = [(.06, -.50), (.20, -.49), (.318, -.40), (.352, -.27), (.342, -.17), (.314, -.110), (.330, -.065), (.372, .012), (.376, .036), (.348, .058), (.312, .066), (.312, .088), (.342, .112), (.340, .136), (.310, .152), (.326, .176), (.318, .202), (.288, .220), (.290, .262), (.268, .298), (.22, .318), (.15, .312), (.09, .31), (.065, .37)]


def silhouette(kind):
    w, h, *_ = CELLS[kind]; rng = np.random.default_rng(seed(kind)); S = 4; W, H = w * S, h * S; im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); s = {'man': 285, 'lady': 285, 'child': 300}[kind] * S; ox, oy = (.47 * W, {'man': .41, 'lady': .43, 'child': .44}[kind] * H); T_ = lambda P: [(ox + x * s, oy + y * s) for x, y in P]; blob = lambda P, f=255, n=14: d.polygon(T_(catmull(P, n)), fill=f)
    def curl(x, y, r, a0=0): d.line(T_([(x + r * (1 - t * .8) * math.cos(a0 + t * 8), y + r * (1 - t * .8) * math.sin(a0 + t * 8)) for t in np.linspace(0, 1, 40)]), fill=255, width=int(.016 * s))
    def bust(front, back, low): blob([(.09, .34), (.10, .46), (front * .55, .60), (front, .78), (front * .96, .96), (front * .55, low), (0, low + .05), (-.25, low - .02), (back * .85, .95), (back, .80), (back * .75, .66), (-.16, .56), (-.13, .40), (-.10, .20)])
    if kind == 'man':
        bust(.38, -.46, 1.10); blob(FACE_M + [(.02, .40), (-.16, .30), (-.26, .10), (-.29, -.15), (-.22, -.38), (-.08, -.50)])
        blob([(.05, -.55), (.20, -.53), (.29, -.44), (.18, -.40), (.02, -.30), (.00, -.10), (-.03, .05), (-.16, .16), (-.30, .10), (-.34, -.10), (-.31, -.34), (-.16, -.51)])      # dressed hair
        for i in range(2): blob([(-.02, -.02 + i * .10), (-.08, -.07 + i * .10), (-.17, -.05 + i * .10), (-.19, .01 + i * .10), (-.12, .05 + i * .10), (-.04, .04 + i * .10)])
        blob([(-.24, .12), (-.31, .16), (-.36, .34), (-.38, .56), (-.35, .70), (-.31, .58), (-.29, .36), (-.22, .20)]); blob([(-.28, .16), (-.42, .10), (-.44, .20), (-.32, .20), (-.40, .30), (-.33, .31), (-.27, .22), (-.18, .24), (-.19, .16)])
        blob([(.08, .40), (.19, .44), (.21, .52), (.15, .58), (-.10, .58), (-.14, .46)]); blob([(.17, .55), (.30, .58), (.28, .64), (.38, .68), (.34, .74), (.42, .80), (.36, .86), (.20, .88), (.12, .70)])
    elif kind == 'lady':
        bust(.36, -.36, 1.02); blob([(.12, .60), (.30, .64), (.42, .76), (.40, .90), (.20, .96), (.02, .80)]); blob(FACE_L + [(.02, .36), (-.12, .26), (-.20, .05), (-.23, -.15), (-.16, -.38), (-.04, -.48)])
        blob([(.10, -.50), (.24, -.47), (.28, -.38), (.16, -.30), (.08, -.12), (.02, .02), (-.08, .10), (-.22, .10), (-.34, -.05), (-.40, -.26), (-.36, -.46), (-.22, -.60), (-.04, -.61)]); n = 26      # mob cap with a frill
        for i in range(n): a = -1.35 - 3.0 * i / n; r = .335 + .01 * (i % 2); cx, cy = -.10 + math.cos(a) * r * 1.02, -.22 + math.sin(a) * r * 1.12; q = .046; d.ellipse([ox + (cx - q) * s, oy + (cy - q) * s, ox + (cx + q) * s, oy + (cy + q) * s], fill=255)
        for i in range(9): x, y = .205 - i * .024, -.42 + i * .052; q = .042; d.ellipse([ox + (x - q) * s, oy + (y - q) * s, ox + (x + q) * s, oy + (y + q) * s], fill=255)
        blob([(-.30, -.44), (-.46, -.52), (-.50, -.40), (-.38, -.36), (-.50, -.28), (-.44, -.20), (-.32, -.28)]); curl(-.10, .16, .05); curl(-.14, .24, .045, 1)
        for i in range(6): blob([(.12 + .05 * i, .60 + .035 * i), (.18 + .05 * i, .55 + .035 * i), (.22 + .05 * i, .62 + .035 * i), (.15 + .05 * i, .68 + .035 * i)], 255, 5)
    else:
        blob([(.09, .28), (.09, .40), (.20, .50), (.30, .64), (.27, .84), (.10, .92), (-.12, .92), (-.28, .82), (-.30, .64), (-.18, .50), (-.11, .38), (-.10, .20)]); blob(FACE_C + [(.02, .32), (-.14, .24), (-.24, .05), (-.27, -.15), (-.20, -.38), (-.06, -.49)])
        blob([(.05, -.53), (.20, -.51), (.27, -.42), (.10, -.38), (-.02, -.25), (-.05, -.05), (-.08, .16), (-.12, .36), (-.18, .56), (-.30, .66), (-.40, .60), (-.38, .40), (-.36, .15), (-.35, -.10), (-.32, -.34), (-.16, -.50)])      # long hair, combed back under a band
        for i in range(8): x = -.16 - i * .032; blob([(x, .30), (x - .02, .52), (x - .045 + .02 * math.sin(i * 2), .70 + .02 * (i % 3)), (x - .055, .52), (x - .04, .30)], 255, 6)
        blob([(-.02, -.56), (-.08, -.66), (-.16, -.65), (-.12, -.57), (-.20, -.54), (-.16, -.49), (-.05, -.52)])
    if kind == 'man': [d.line(T_([(-.05 - .03 * i, -.42 + .04 * i), (-.16 - .02 * i, -.36 + .05 * i), (-.24, -.16 + .06 * i)]), fill=0, width=int(.005 * s)) for i in range(3)]
    m = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; c, fine = paper(h, w, rng, (206, 188, 150)); sh = cv2.GaussianBlur(np.roll(m, (2, 2), (0, 1)), (0, 0), 1.6); c = c * (1 - .45 * sh)[..., None]; blk = np.ones_like(c) * rgb(30, 27, 26) * (1 + .2 * fine + .3 * fbm(h, w, 60, rng, 4))[..., None]; c = mix(c, blk, m)
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); draw_text(d, w / 2 + 40, h - 42, {'man': 'Revd. Mr. D— 1788', 'lady': 'Mrs. Liddel 1791', 'child': 'A. aged 7'}[kind], font('Petit', 19), 190); return mix(c, np.ones_like(c) * rgb(70, 50, 36), np.asarray(im, np.float32) / 255 * .8)


man = lambda: silhouette('man'); lady = lambda: silhouette('lady'); child = lambda: silhouette('child')


def pack():
    A = np.full((4096, 4096, 3), .5, np.float32)
    for n, (w, h, x, y) in CELLS.items():
        p = TMP + n + '.png'
        if os.path.exists(p):
            q = cv2.imread(p)[..., ::-1].astype(np.float32) / 255
            if n in ('hare', 'landscape'): g = q.mean(-1, keepdims=True); q = q * np.clip(g / np.percentile(g, 85), .1, 1) ** .7 * rgb(255, 246, 226)      # printed darker: the glass pales them
            A[y:y + h, x:x + w] = q
    save(OUT + '/pics_c.png', A)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'pack': pack()
    else:
        for n in (CELLS if a == 'all' else a.split(',')): save(TMP + n + '.png', globals()[n]()); im = cv2.imread(TMP + n + '.png'); k = 1300 / max(im.shape); cv2.imwrite(f'/root/work/alice/out/books/pic_{n}.jpg', cv2.resize(im, None, fx=min(1, k), fy=min(1, k), interpolation=cv2.INTER_AREA)); print(n)
