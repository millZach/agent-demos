"""Draws every printed or painted surface for the props. python art.py <name>  -> tex/PRP_art/*.png"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
OUT = '/root/work/alice/tex/PRP_art'; F = '/root/work/alice/tex/PRP_fonts/'
os.makedirs(OUT, exist_ok=True)
WK = 12


def font(n, s): return ImageFont.truetype(F + n + '.ttf', int(s))


def save(a, name):
    a = np.asarray(a)
    if a.dtype != np.uint8: a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(a).save(f'{OUT}/{name}.tmp.png', compress_level=3); os.replace(f'{OUT}/{name}.tmp.png', f'{OUT}/{name}.png')
    print(name, a.shape)


def fbm(h, w, beta=2.0, lo=1.5, hi=1e9, seed=0, aspect=1.0):
    """tileable noise, mean 0 std 1; lo/hi in cycles per image height"""
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h) * h; fx = np.fft.rfftfreq(w) * w * h / w * aspect
    k = np.hypot(fy[:, None], fx[None]); k[0, 0] = 1e9
    amp = np.where((k >= lo) & (k <= hi), k ** (-beta / 2 - .5), 0)
    s = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) * amp, s=(h, w))
    return ((s - s.mean()) / (s.std() + 1e-12)).astype(np.float32)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def cracks(h, w, ncell, seed, warp=.25, width=1.0):
    """tileable crack mask: thin curved lines between jittered cells, with varying width"""
    r = np.random.default_rng(seed); asp = w / h
    p = r.random((ncell, 2)) * [asp, 1]
    P = np.concatenate([p + [dx * asp, dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    keep = (P[:, 0] > -.3) & (P[:, 0] < asp + .3) & (P[:, 1] > -.3) & (P[:, 1] < 1.3); P = P[keep]
    s = math.sqrt(asp / ncell)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x = (x + .5) / h + warp * s * fbm(h, w, 3.0, .3 / s, 1.6 / s, seed + 1) * .42; y = (y + .5) / h + warp * s * fbm(h, w, 3.0, .3 / s, 1.6 / s, seed + 2) * .42
    d, i = cKDTree(P).query(np.stack([x, y], -1).reshape(-1, 2), k=2, workers=WK)
    a = P[i[:, 0]]; b = P[i[:, 1]]; e = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(a - b, axis=1) + 1e-9)
    lo, hi = np.minimum(i[:, 0], i[:, 1]), np.maximum(i[:, 0], i[:, 1]); hs = P[lo] + P[hi]; vis = (np.sin((hs[:, 0] % (2 * asp)) * 917.3 + (hs[:, 1] % 2) * 631.7) * 4373.1) % 1  # each line its own strength
    vis = (.25 + .75 * vis).reshape(h, w).astype(np.float32); vis = np.where(vis < .38, .08, vis)
    e = e.reshape(h, w) * h  # distance to the edge, pixels
    wd = width * (1 + .45 * fbm(h, w, 1.5, 3, 60, seed + 3))
    return (np.clip(1.2 - e / np.maximum(wd, .25), 0, 1) * vis).astype(np.float32)


def spots(h, w, n, rmin, rmax, seed, soft=.6):
    r = np.random.default_rng(seed); m = np.zeros((h, w), np.float32)
    for _ in range(n):
        R = rmin * (rmax / rmin) ** (r.random() ** 2.2); cx, cy = r.random() * w, r.random() * h; q = int(R * 2.5 + 3)
        yy, xx = np.mgrid[-q:q + 1, -q:q + 1]; a = r.uniform(0, 6.28); e = r.uniform(1, 1.5)
        u = (xx * math.cos(a) + yy * math.sin(a)) * e; v = -xx * math.sin(a) + yy * math.cos(a)
        s = np.clip((R - np.hypot(u, v)) / (R * soft + .5) + .3, 0, 1) * r.uniform(.35, 1)
        iy = (np.arange(-q, q + 1) + int(cy)) % h; ix = (np.arange(-q, q + 1) + int(cx)) % w
        m[np.ix_(iy, ix)] = np.maximum(m[np.ix_(iy, ix)], s)
    return m


# ---------- vector helpers on a PIL 'L' image where 255 = ink
def leaf(d, x, y, a, L, W, fill=255, line=0, veins=5, lw=2, curl=0.15, hatch=True):
    t = np.linspace(0, 1, 14); c, s = math.cos(a), math.sin(a)
    prof = np.sin(np.pi * t ** .8) ** .85 * W / 2; bend = curl * L * (t ** 2)
    up = [(L * u, bend[i] + prof[i]) for i, u in enumerate(t)]; dn = [(L * u, bend[i] - prof[i]) for i, u in enumerate(t)]
    f = lambda p: (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c)
    d.polygon([f(p) for p in up + dn[::-1]], fill=fill)
    d.line([f(p) for p in up], fill=line, width=lw, joint='curve'); d.line([f(p) for p in dn], fill=line, width=lw, joint='curve')
    d.line([f((L * u, bend[i])) for i, u in enumerate(t)], fill=line, width=lw)
    for k in range(1, veins + 1):
        i = int(1 + k * 11 / (veins + 1)); u = t[i]; j = min(i + 2, 13)
        d.line([f((L * u, bend[i])), f((L * t[j], bend[j] + prof[j] * .85))], fill=line, width=max(1, lw - 1))
        d.line([f((L * u, bend[i])), f((L * t[j], bend[j] - prof[j] * .85))], fill=line, width=max(1, lw - 1))
        if hatch:
            um = (t[i] + t[max(i - 1, 0)]) / 2; b = bend[i]
            for q in (.35, .6, .82): d.line([f((L * um, b - prof[i] * q)), f((L * min(1, um + .07), b - prof[i] * (q + .12)))], fill=line, width=max(1, lw - 1))


def flower(d, x, y, R, rot, fill, line, lw=2, n=5):
    for k in range(n):
        a = rot + k * 2 * math.pi / n; px, py = x + math.cos(a) * R * .55, y + math.sin(a) * R * .55; r = R * .47
        d.ellipse([px - r, py - r, px + r, py + r], fill=fill, outline=line, width=lw)
        for q in (-.35, 0, .35): d.line([(x + math.cos(a + q) * R * .3, y + math.sin(a + q) * R * .3), (x + math.cos(a + q * .8) * R * .72, y + math.sin(a + q * .8) * R * .72)], fill=line, width=max(1, lw - 1))
    r = R * .24; d.ellipse([x - r, y - r, x + r, y + r], fill=line, outline=fill, width=lw)


def spaced(d, xy, txt, f, sp, fill=255, anchor='mm', target=None):
    """text with letter spacing, centred"""
    ws = [f.getlength(c) for c in txt]; tot = sum(ws) + sp * (len(txt) - 1); x = xy[0] - tot / 2
    for c, w in zip(txt, ws): d.text((x, xy[1]), c, font=f, fill=fill, anchor='ls'); x += w + sp
    return tot


# ---------- the marmalade jar: 257.6 mm round, 129 mm up, 4096 x 2048 (15.9 px/mm), front at u = 0.5
def marm():
    H, W = 2048, 4096; mm = W / 257.6; S = 2
    im = Image.new('L', (int(92 * mm * S), int(80 * mm * S)), 0); d = ImageDraw.Draw(im); q = mm * S; cx = im.width / 2; cy = im.height / 2
    P = lambda x, y: (cx + x * q, cy + y * q)
    # cut-corner frame: heavy line, thin line
    def frame(hw, hh, c, lw):
        pts = [(-hw + c, -hh), (hw - c, -hh)]
        def arc(ax, ay, a0): return [(ax + c * math.cos(math.radians(a)), ay + c * math.sin(math.radians(a))) for a in np.linspace(a0, a0 - 90, 14)]
        pts = arc(-hw, -hh, 90)[::1] + arc(hw, -hh, 180) + arc(hw, hh, 270) + arc(-hw, hh, 360)
        pts = [P(*p) for p in pts]; d.line(pts + pts[:2], fill=255, width=int(lw * q), joint='curve')
    frame(38, 27.5, 5.2, .75); frame(36.6, 26.1, 5.2, .22); frame(35.9, 25.4, 5.2, .22)
    for sx in (-1, 1):
        for sy in (-1, 1):
            flower(d, *P(sx * 36.2, sy * 25.7), 2.9 * q, .3, 0, 255, int(.2 * q))
    # orange sprays above and below the words
    r = np.random.default_rng(4)
    def orange(x, y, R):
        X, Y = P(x, y); R *= q; d.ellipse([X - R, Y - R, X + R, Y + R], fill=0, outline=255, width=int(.28 * q))
        for k in range(150):
            a = r.uniform(0, 6.28); m = r.random() ** .5 * .92; px, py = math.cos(a) * m, math.sin(a) * m
            if px + py > r.uniform(-.7, .9): e = .09 * q * (1 + .8 * max(0, px + py)); d.ellipse([X + px * R - e, Y + py * R - e, X + px * R + e, Y + py * R + e], fill=255)
        for k in range(5): a = k * 1.256; d.line([(X - .1 * R, Y - .45 * R), (X - .1 * R + math.cos(a) * R * .2, Y - .45 * R + math.sin(a) * R * .2)], fill=255, width=int(.25 * q))
    for sy, y0 in ((-1, -18.6), (1, 18.9)):
        for sx in (-1, 1):
            pts = [(sx * u, y0 + sy * -1.2 * math.sin(u / 26 * math.pi) * 1.0) for u in np.linspace(3, 25, 30)]
            d.line([P(*p) for p in pts], fill=255, width=int(.35 * q), joint='curve')
            for k in range(8):
                u = 5 + k * 2.75; x = sx * u; y = y0 + sy * -1.2 * math.sin(u / 26 * math.pi); up = 1 if k % 2 else -1
                a = (0 if sx > 0 else math.pi) + up * sx * r.uniform(.5, .8); L = 5.2 * (1 - k * .045) * r.uniform(.9, 1.1)
                leaf(d, *P(x, y), a, L * q, L * .42 * q, 0, 255, 4, int(.2 * q), .1 * up)
        orange(0, y0 - .2 * sy, 3.1);
        for sx in (-1, 1): orange(sx * 4.9, y0 + .9 * sy, 2.1)
    f1 = font('abril', 13.6 * q); f2 = font('abril', 11.4 * q)
    def fit(txt, base, width, name, hmm):
        """draw text at cap height hmm mm, scaled to a width in mm"""
        f = font(name, 20 * q); bb = f.getbbox(txt, anchor='ls'); t = Image.new('L', (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), 0)
        ImageDraw.Draw(t).text((4 - bb[0], 4 - bb[1]), txt, font=f, fill=255, anchor='ls')
        t = t.crop(t.getbbox()).resize((int(width * q), int(hmm * q)), Image.LANCZOS); im.paste(255, (int(cx - t.width / 2), int(cy + base * q - t.height)), t)
    fit('ORANGE', -2.0, 47, 'abril', 10.6); fit('MARMALADE', 12.4, 65.5, 'abril', 10.4)
    for sx in (-1, 1):
        d.line([P(sx * 2, .1), P(sx * 29, .1)], fill=255, width=int(.25 * q)); d.polygon([P(sx * 3, -.7), P(0, .1), P(sx * 3, .9), P(sx * 9, .1)], fill=255)
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    # wrap it slightly crooked, then break it up as an old transfer is
    im = im.rotate(-.9, Image.BICUBIC, expand=False)
    ink = np.zeros((H, W), np.float32); lab = np.asarray(im, np.float32) / 255
    cyv = int((1 - 53 / 129) * H); y0 = cyv - lab.shape[0] // 2; x0 = W // 2 - lab.shape[1] // 2; ink[y0:y0 + lab.shape[0], x0:x0 + lab.shape[1]] = lab
    wx, wy = fbm(H, W, 2, 4, 40, 11) * 1.3, fbm(H, W, 2, 4, 40, 12) * 1.3; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ink = ndi.map_coordinates(ink, [yy + wy, xx + wx], order=1)
    ink = ndi.gaussian_filter(ink, .9); ink = sstep(.32, .62, ink + .07 * fbm(H, W, 1, 40, 700, 13))
    thin = sstep(-.2, 1.9, fbm(H, W, 1.9, 5, 300, 14)); pin = sstep(2.35, 3.0, fbm(H, W, .6, 80, 500, 15))
    worn = sstep(1.7, 2.6, fbm(H, W, 2.2, 6, 700, 16))
    ink *= (1 - .24 * thin) * (1 - .8 * pin) * (1 - .55 * worn)
    # tissue smudge: a faint second print
    ghost = ndi.shift(ink, (3, -7), order=1) * .10 * sstep(0, 1, fbm(H, W, 2, 3, 20, 17)); halo = ndi.gaussian_filter(ink, 5) * .10
    ink = np.clip(np.maximum(ink * .96, ghost) + halo * (1 - ink), 0, 1)
    # glaze body
    base = np.array([.62, .59, .52], np.float32); col = np.broadcast_to(base, (H, W, 3)).copy()
    m1 = fbm(H, W, 2.6, 1, 30, 21); m2 = fbm(H, W, 1.6, 20, 600, 22); v = 1 - yy / H
    col *= (1 + .025 * m1 + .012 * m2)[..., None]; col *= 1 + np.stack([.012 * m1, 0 * m1, -.035 * m1], -1)
    drip = fbm(H, W, 2.2, 2, 90, 23, aspect=.12); col *= (1 + .012 * drip)[..., None]
    # crazing: big network, fine network, uneven staining
    zone = sstep(-1.0, 1.2, fbm(H, W, 2.4, 1, 14, 31)); c1 = cracks(H, W, 1500, 32, .35, 1.0); c2 = cracks(H, W, 6500, 33, .35, .75); z2 = sstep(.1, 1.4, fbm(H, W, 2.2, 2, 20, 34))
    cr = np.clip(c1 * (.45 + .75 * zone) + c2 * .65 * z2, 0, 1); bleed = ndi.gaussian_filter(cr, 3.5)
    stain = sstep(.6, 2.2, fbm(H, W, 2.6, 1.5, 40, 35)); low = sstep(.17, .03, v + .015 * m1); top = sstep(.70, .80, v + .01 * m1)
    tea = np.array([.60, .42, .24], np.float32)
    k = np.clip(bleed * (.30 + 1.1 * stain) + .22 * stain + .20 * low + .10 * top, 0, .75)[..., None]; col = col * (1 - k) + col * tea[None, None] * 1.18 * k
    col = col * (1 - ink[..., None]) + np.array([.022, .021, .024]) * ink[..., None]
    crk = (cr * .85)[..., None]; col = col * (1 - crk) + np.array([.17, .10, .055]) * crk
    sp = spots(H, W, 420, 1.0, 7.5, 41); sh = ndi.gaussian_filter(sp, 2.5)
    col = col * (1 - .35 * sh[..., None]) ; col = col * (1 - .85 * sp[..., None]) + np.array([.09, .05, .028]) * .85 * sp[..., None]
    pits = spots(H, W, 260, 1.2, 4.0, 42, .3)
    # chips at rim and foot, knocks: bare biscuit body
    def chip(u, vmm, rx, ry, seed):
        X, Y = u * W, (1 - vmm / 129) * H; dd = np.hypot((xx - X) / (rx * mm), (yy - Y) / (ry * mm)) + .22 * fbm(H, W, 1.8, 20, 400, seed); return sstep(1.05, .93, dd), dd
    ch = np.zeros((H, W), np.float32); cin = np.zeros((H, W), np.float32)
    for u, vv, rx, ry, s in ((.352, 1.5, 4.2, 2.6, 51), (.72, .5, 2.6, 1.6, 52), (.61, 103.0, 1.0, .8, 54), (.12, 30, .9, 1.1, 55), (.585, 87.5, .8, .55, 56)):
        c, dd = chip(u, vv, rx, ry, s); ch = np.maximum(ch, c); cin = np.maximum(cin, sstep(1, .3, dd))
    bis = np.array([.60, .52, .41], np.float32) * (1 + .10 * fbm(H, W, 1.2, 30, 800, 57))[..., None]; bis *= (1 - .35 * sstep(.6, 1.0, 1 - cin) * ch)[..., None]
    col = col * (1 - ch[..., None]) + bis * ch[..., None]
    col *= (1 - .55 * pits * (1 - ch))[..., None]
    smear = sstep(-.3, 1.6, fbm(H, W, 1.8, 3, 300, 61, aspect=2.2)); fine = fbm(H, W, 1.0, 60, 900, 62)
    rough = .13 + .13 * smear + .02 * fine + .25 * cr + .6 * ch + .2 * low * smear + .3 * pits
    orange_peel = fbm(H, W, 2.0, 14, 90, 71); ht = .5 + .020 * orange_peel + .012 * drip - .035 * cr - .25 * ch - .10 * cin * ch - .10 * ndi.gaussian_filter(pits, .8) + .004 * ndi.gaussian_filter(ink, 1.5) + .01 * ch * fbm(H, W, 1.4, 30, 900, 72)
    col = np.clip(col, 0, 1); save(np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055), 'marm_col'); save(rough, 'marm_rough'); save_n(ht, 'marm_nrm', 26); save(ink, 'marm_ink')


def save_n(h, name, k):
    """normal map (gl) from a height map; k = pixels of height for 1.0"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * k
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); save(n * .5 + .5, name)


def tiles():
    """shared glaze maps, 2048 square, 0.16 m: R crackle, G iron spots, B mottle"""
    n = 2048; a = cracks(n, n, 420, 101, .35, 1.2); b = cracks(n, n, 1700, 102, .35, .8); z = sstep(-.8, 1.2, fbm(n, n, 2.4, 1, 10, 103)); z2 = sstep(.2, 1.4, fbm(n, n, 2.2, 2, 16, 104))
    cr = np.clip(a * (.2 + .7 * z) + .5 * b * z2, 0, 1); cr = np.maximum(cr, ndi.gaussian_filter(cr, 3) * .5)
    sp = spots(n, n, 900, 1.2, 9, 105); mo = .5 + .17 * fbm(n, n, 2.2, 1, 300, 106); save(np.stack([cr, sp, mo], -1), 'glaze')
    # tarnish / dirt map: R soft blotch, G fine speck, B smears and scratches
    sc = np.zeros((n, n), np.float32); im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(5)
    for _ in range(900):
        x, y = r.random(2) * n; a = r.normal(.3, .6); L = 20 + 260 * r.random() ** 3; d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=int(r.uniform(40, 220)), width=int(r.integers(1, 3)))
    save(np.stack([.5 + .2 * fbm(n, n, 2.4, 1, 200, 111), .5 + .2 * fbm(n, n, .9, 8, 900, 112), np.asarray(im) / 255 * .7 + .3 * sstep(0, 2, fbm(n, n, 1.8, 2, 200, 113, aspect=4))], -1), 'dirt')
    fx = spots(n, n, 1500, 1.5, 26, 121, .9); yy, xx = np.mgrid[0:n, 0:n] / n; ed = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy)) + .035 * fbm(n, n, 2, 2, 200, 122)
    fx = np.clip(fx * sstep(.24, .0, ed + .05 * fbm(n, n, 2, 2, 40, 123)) * 1.4 + sstep(.05, .0, ed) + .7 * sstep(1.9, 2.6, fbm(n, n, 2.2, 3, 300, 124)) * sstep(.35, .1, ed), 0, 1); save(np.stack([fx, sstep(-.5, 2, fbm(n, n, 2, 2, 60, 125)), fx * 0], -1), 'fox')


# ---------- blue transfer patterns, 255 = cobalt
def foliage(d, r, x, y, R, n, s, dark=.6):
    for _ in range(n):
        a = r.uniform(0, 6.283); m = R * r.random() ** .5; px, py = x + math.cos(a) * m * 1.15, y + math.sin(a) * m * .8; q = s * r.uniform(.6, 1.3)
        lit = (px - x) / R * .5 + (py - y) / R * .8 + r.normal(0, .35)
        d.pieslice([px - q, py - q, px + q, py + q], r.uniform(150, 230), r.uniform(330, 420), fill=255 if lit > -dark * .3 else 0, outline=255)


def scene(n, seed):
    """a small engraved landscape in a square"""
    r = np.random.default_rng(seed); im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); k = n / 1000; lw = max(1, int(1.6 * k))
    for i in range(34):  # sky and clouds: broken ruled lines
        y = (60 + i * 11) * k; x = 0
        while x < n:
            L = r.uniform(30, 160) * k; dens = .35 + .4 * math.sin(x / n * 9 + i * .5) * math.cos(i * .3 + x / n * 4)
            if r.random() < dens: d.line([(x, y), (x + L, y + r.normal(0, 1) * k)], fill=150, width=lw)
            x += L + r.uniform(6, 50) * k
    for h, amp, fl, st in ((430, 60, 90, 9), (470, 45, 150, 6)):  # hills
        pts = [(x * n / 60, (h - amp * (math.sin(x * .13 + h) + .5 * math.sin(x * .31 + h * 2)) - 15) * k) for x in range(61)]
        d.polygon(pts + [(n, 560 * k), (0, 560 * k)], fill=0)
        for (x, y) in pts[::1]:
            for j in range(14): yy = y + j * st * k * 1.2; d.line([(x, yy), (x + 13 * k, yy - 6 * k)], fill=fl + 40, width=lw)
        d.line(pts, fill=255, width=lw + 1)
    d.rectangle([0, 545 * k, n, 760 * k], fill=0)  # water
    for i in range(46):
        y = (548 + i * 4.6) * k
        for _ in range(9): x = r.uniform(0, n); L = r.uniform(30, 170) * k; d.line([(x, y), (x + L, y)], fill=int(r.uniform(110, 230)), width=lw)
    def house(x, y, w, h, tower=False):
        x, y, w, h = [v * k for v in (x, y, w, h)]
        d.rectangle([x, y - h, x + w, y], fill=0, outline=255, width=lw + 1); d.polygon([(x - .08 * w, y - h), (x + .16 * w, y - h * 1.7), (x + .84 * w, y - h * 1.7), (x + 1.08 * w, y - h)], fill=190, outline=255)
        for i in range(9): yy = y - h - i * .075 * h; d.line([(x, yy), (x + w, yy)], fill=60, width=lw)
        for i in range(3): wx = x + w * (.14 + i * .3); d.rectangle([wx, y - h * .75, wx + w * .13, y - h * .4], fill=255)
        for i in range(10): d.line([(x + w * .78 + i * w * .022, y - h), (x + w * .78 + i * w * .022, y)], fill=200, width=1)
        d.rectangle([x + w * .66, y - h * 2.05, x + w * .75, y - h * 1.6], fill=255)
        if tower:
            t = x - w * .3; d.rectangle([t, y - h * 2.6, t + w * .28, y], fill=0, outline=255, width=lw + 1); d.polygon([(t - 3 * k, y - h * 2.6), (t + w * .14, y - h * 4.1), (t + w * .28 + 3 * k, y - h * 2.6)], fill=210, outline=255)
            d.rectangle([t + w * .1, y - h * 2.3, t + w * .18, y - h * 1.9], fill=255)
    foliage(d, r, 610 * k, 500 * k, 70 * k, 260, 9 * k); house(500, 552, 120, 48, True); foliage(d, r, 690 * k, 520 * k, 55 * k, 240, 8 * k); foliage(d, r, 390 * k, 528 * k, 45 * k, 160, 7 * k)
    pts = [(700 * k, 640 * k), (1000 * k, 560 * k), (1000 * k, 720 * k)]  # near bank, bridge
    bx = np.linspace(380, 760, 40); arc = [(x * k, (640 - 52 * math.sin((x - 380) / 380 * math.pi)) * k) for x in bx]
    d.polygon(arc + [(760 * k, 690 * k), (380 * k, 690 * k)], fill=0, outline=255)
    for cx, R in ((470, 34), (570, 46), (670, 34)): d.pieslice([(cx - R) * k, (690 - R * 1.6) * k, (cx + R) * k, (690 + R * 1.6) * k], 180, 360, fill=235, outline=255, width=lw)
    d.line([(a, b - 14 * k) for a, b in arc], fill=255, width=lw + 1); d.line(arc, fill=255, width=lw)
    for a, b in arc[::2]: d.line([(a, b), (a, b - 14 * k)], fill=255, width=lw)
    g = [(x * 25 * k, (735 - 40 * math.sin(x * .16 + .4) + 10 * math.sin(x * .7)) * k) for x in range(41)]; d.polygon(g + [(n, n), (0, n)], fill=0); d.line(g, fill=255, width=lw + 1)
    for _ in range(2300):
        x = r.uniform(0, n); y = r.uniform(700, 1000) * k
        if y > np.interp(x, [p[0] for p in g], [p[1] for p in g]): L = r.uniform(8, 34) * k; d.line([(x, y), (x + r.uniform(-9, 9) * k, y - L)], fill=int(r.uniform(140, 255)), width=lw + (1 if y > 850 * k else 0))
    # framing trees
    def tree(x, y, h, w, m):
        x, y, h, w = [v * k for v in (x, y, h, w)]; pts = [(x + math.sin(t * 5) * w * .7 + t * w * m, y - t * h) for t in np.linspace(0, 1, 16)]
        for i in range(15): a, b = pts[i], pts[i + 1]; ww = int(w * (1 - i / 17) + 2); d.line([a, b], fill=255, width=ww); d.line([(a[0] - ww * .22, a[1]), (b[0] - ww * .22, b[1])], fill=30, width=max(1, ww // 4))
        for _ in range(9):
            i = int(r.integers(6, 16)); a = r.uniform(-2.9, -.2); L = r.uniform(60, 170) * k; q = (pts[i][0] + math.cos(a) * L, pts[i][1] + math.sin(a) * L * .7); d.line([pts[i], q], fill=255, width=int(w * .2) + 1)
            foliage(d, r, q[0], q[1], r.uniform(55, 95) * k, 420, 11 * k)
    tree(150, 860, 560, 34, 1.6); tree(880, 830, 420, 26, -1.8)
    for bxx, byy in ((430, 190), (470, 165), (520, 205)): d.line([((bxx - 16) * k, (byy - 8) * k), (bxx * k, byy * k), ((bxx + 16) * k, (byy - 9) * k)], fill=255, width=lw + 1)
    for _ in range(22): foliage(d, r, r.uniform(0, n), r.uniform(880, 990) * k, 45 * k, 60, 10 * k)
    return im


def border(w, h, rep, seed, ground=True):
    """repeating flower border; top of the strip is the rim"""
    cw = w // rep; im = Image.new('L', (cw * 3, h), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); lw = max(2, h // 160)
    y0, y1 = int(h * .06), int(h * .82)
    if ground:
        d.rectangle([0, y0, cw * 3, y1], fill=235); st = max(6, h // 34)
        for x in range(-h, cw * 3 + h, st): d.line([(x, y0), (x + h, y0 + h)], fill=130, width=max(1, lw // 2)); d.line([(x, y0), (x - h, y0 + h)], fill=130, width=max(1, lw // 2))
        d.rectangle([0, y1, cw * 3, h], fill=0)
        for i in range(rep and 3 * 12): x = (i + .5) * cw / 12; R = cw / 26; d.pieslice([x - R, y1 - R, x + R, y1 + R], 0, 180, fill=235)
    d.rectangle([0, 0, cw * 3, int(h * .035)], fill=255); d.line([(0, h * .93), (cw * 3, h * .93)], fill=255, width=lw * 2); d.line([(0, h * .975), (cw * 3, h * .975)], fill=255, width=lw)
    items = []
    for i in range(9): items.append(('l', r.uniform(0, 1), r.uniform(.2, .7), r.uniform(0, 6.28), r.uniform(.2, .3)))
    items += [('f', .27, .42, .4, .30), ('f', .72, .47, 1.1, .25), ('f', .5, .22, .2, .13), ('f', .98, .28, .2, .15), ('f', .93, .66, .7, .12), ('f', .47, .68, .7, .14)]
    for i in range(7): items.insert(9, ('l', .27 + .25 * math.cos(i * .9), .42 + .1 * math.sin(i * .9), i * .9, .24)); items.insert(9, ('l', .72 + .22 * math.cos(i * .9 + .4), .47 + .1 * math.sin(i * .9 + .4), i * .9 + .4, .2))
    for c in range(-1, 4):
        for t, x, y, a, s in items:
            X, Y = (c + x) * cw, y0 + (y1 - y0) * y
            if t == 'l': leaf(d, X, Y, a, s * h, s * h * .42, 0, 255, 4, lw)
            else: flower(d, X, Y, s * h * .8, a, 0, 255, lw, 5 if s < .28 else 7)
    one = im.crop((cw, 0, 2 * cw, h)); out = Image.new('L', (cw * rep, h))
    for i in range(rep): out.paste(one, (i * cw, 0))
    return out.resize((w, h), Image.LANCZOS)


def disc(n, strip, centre, r0, r1):
    """strip mapped to the ring r0..r1 (fractions of radius), centre image inside"""
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x = (xx - n / 2) / (n / 2); y = (yy - n / 2) / (n / 2); rr = np.hypot(x, y); th = (np.arctan2(y, x) / (2 * np.pi)) % 1
    s = np.asarray(strip, np.float32) / 255; h, w = s.shape
    ring = ndi.map_coordinates(s, [np.clip((r1 - rr) / (r1 - r0), 0, 1) * (h - 1), th * (w - 1)], order=1, mode='nearest') * ((rr <= r1) & (rr >= r0))
    out = ring
    if centre is not None:
        c = np.asarray(centre.resize((int(n * r0 * 1.0), int(n * r0 * 1.0)), Image.LANCZOS), np.float32) / 255; m = c.shape[0]; o = (n - m) // 2; e = np.zeros((n, n), np.float32); e[o:o + m, o:o + m] = c
        out = np.where(rr < r0 * .94 + .012 * np.sin(th * 2 * np.pi * 36), e, ring); out = np.maximum(out, (np.abs(rr - r0 * .965) < .004) * .9)
    return out


def flow(a, seed, blur=1.3):
    """cobalt bleeds a little into the glaze and prints unevenly"""
    h, w = a.shape; a = ndi.gaussian_filter(a, blur * .6); a = a * .82 + ndi.gaussian_filter(a, blur * 4) * .26
    return np.clip(a * (1 + .10 * fbm(h, w, 2, 2, 60, seed) + .06 * fbm(h, w, 1, 60, 700, seed + 1)) - .5 * sstep(2.2, 3, fbm(h, w, 1.2, 20, 400, seed + 2)), 0, 1)


def plate_a(): save(flow(disc(2048, border(6144, 330, 7, 3), scene(2000, 7), .66, .965), 1), 'plate_a')


def plate_b():
    n = 2048; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x = (xx - n / 2) / (n / 2); y = (yy - n / 2) / (n / 2); rr = np.hypot(x, y); th = np.arctan2(y, x)
    f = np.abs(np.sin(th * 52 + rr * 9)); a = sstep(.86, .99, rr + .035 * f + .008 * fbm(n, n, 2, 3, 60, 5)) * (.55 + .45 * f); save(flow(a, 3, 2.2), 'plate_b')


def plate_c():
    n = 2048; im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(9)
    def sprig(x, y, a, s):
        for k in (-.7, -.35, .35, .7, 0): leaf(d, x, y, a + k + 3.14, s * (1.25 - .3 * abs(k)), s * .4, 0, 255, 4, 3)
        flower(d, x + math.cos(a) * s * .5, y + math.sin(a) * s * .5, s * .62, a, 0, 255, 4, 6); flower(d, x + math.cos(a + 1.2) * s * .95, y + math.sin(a + 1.2) * s * .95, s * .3, a, 0, 255, 3)
    for i in range(6): a = i * math.pi / 3; sprig(n / 2 + math.cos(a) * n * .395, n / 2 + math.sin(a) * n * .395, a + 1.2, 88)
    sprig(n / 2, n / 2, -1.2, 190)
    for i in range(24): a = i * math.pi / 12 + .1; flower(d, n / 2 + math.cos(a) * n * .30, n / 2 + math.sin(a) * n * .30, 13, 0, 0, 255, 3)
    st = border(6144, 90, 40, 13, True); save(flow(np.maximum(np.asarray(im, np.float32) / 255, disc(n, st, None, .91, .975)), 7), 'plate_c')


def strips():
    """cylinder patterns, u round, v up (0..1): a = border over landscape, b = sprigs, c = plain bands"""
    w, h = 4096, 1024; b = border(w, 330, 5, 21); im = Image.new('L', (w, h), 0); sc = scene(1400, 17)
    for i in range(4): im.paste(sc.crop((100, 330, 1300, 1130)).resize((1024, 684), Image.LANCZOS), (i * 1024, 340))
    im.paste(b, (0, 0)); save(flow(np.asarray(im, np.float32) / 255, 11), 'strip_a')
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for i in range(10):
        x = (i + .5) * w / 10; y = 560 + 90 * (-1) ** i
        for X in (x,):
            for k in range(5): leaf(d, X, y + 60, -1.57 + (k - 2) * .55, 150 - 14 * abs(k - 2), 48, 0, 255, 4, 4)
            flower(d, X, y - 40, 66, .3, 0, 255, 5, 6); flower(d, X + 70, y + 20, 30, .3, 0, 255, 4)
    im.paste(border(w, 150, 16, 23), (0, 0)); save(flow(np.asarray(im, np.float32) / 255, 13), 'strip_b')
    yy = np.linspace(0, 1, h)[:, None] + .004 * fbm(h, w, 2, 2, 30, 31); a = np.zeros((h, w), np.float32)
    for y, t in ((.09, .035), (.16, .008), (.82, .02), (.55, .10), (.47, .008), (.63, .008)): a = np.maximum(a, sstep(t / 2 + .004, t / 2 - .004, np.abs(yy - y)))
    save(flow(a * (.8 + .12 * fbm(h, w, 1.6, 2, 200, 33, aspect=.2)), 15, 2), 'strip_c')


def bouquet(d, x, y, S, seed, lw=4):
    """loose spray of garden flowers, light tones like a stipple print"""
    r = np.random.default_rng(seed); ink = lambda lo, hi: int(r.uniform(lo, hi))
    for i in range(15):
        a = i / 15 * 6.283 + r.normal(0, .12); L = S * r.uniform(.62, 1.0); X, Y = x + math.cos(a) * L, y + math.sin(a) * L * .85; m = (x + math.cos(a + .25) * L * .55, y + math.sin(a + .25) * L * .5); d.line([(x, y), m, (X, Y)], fill=230, width=lw)
        for u in (.45, .7, .92):
            for sg in (-1, 1): leaf(d, x + math.cos(a) * L * u, y + math.sin(a) * L * u * .85, a + sg * r.uniform(.5, .9), S * r.uniform(.17, .27), S * .085, ink(60, 170), 255, 4, max(2, lw // 2))
        if i % 3 == 0: flower(d, X, Y, S * r.uniform(.10, .15), r.uniform(0, 6), ink(20, 90), 255, max(2, lw // 2), 5)
        elif i % 3 == 1:
            for j in range(5): q = S * .022 * (1.5 - j * .15); u = 1 + j * .05; d.ellipse([x + math.cos(a) * L * u - q, y + math.sin(a) * L * u * .85 - q, x + math.cos(a) * L * u + q, y + math.sin(a) * L * u * .85 + q], fill=150, outline=255)
    for px, py, R, n in ((-.30, .10, .27, 8), (.28, -.16, .24, 7), (.10, .30, .20, 6), (-.12, -.30, .18, 6)):
        for k, f in ((1, 40), (.68, 95), (.38, 20)): flower(d, x + px * S, y + py * S, S * R * k, r.uniform(0, 6), f, 255, max(2, lw // 2), n)


def second():
    """a second transfer pattern (garden flowers), for plates and for cups and jugs"""
    n = 2048; im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); bouquet(d, n / 2, n / 2, n * .27, 41)
    for i in range(5): a = i * 6.283 / 5 + .5; bouquet(d, n / 2 + math.cos(a) * n * .392, n / 2 + math.sin(a) * n * .392, n * .068, 50 + i, 2)
    st = border(6144, 90, 40, 13, True); save(flow(np.maximum(np.asarray(im, np.float32) / 255, disc(n, st, None, .92, .975)), 9), 'plate_d')
    w, h = 4096, 1024; im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for i in range(6): bouquet(d, (i + .5) * w / 6, 600, 250 - 70 * (i % 2), 60 + i, 3)
    im.paste(border(w, 120, 20, 27), (0, 0)); save(flow(np.asarray(im, np.float32) / 255, 19), 'strip_d')


# ---------- maps
LAND = {  # lon, lat outlines drawn by hand from memory, as an old map-maker would have had them
 'eurasia': '-9,38 -9,43 -2,44 -2,47 -5,48.5 1,50 4,52 8,54 9,57 11,56 12,54 20,55 24,58 30,60 22,60 21,64 24,66 18,61 16,57 13,55 11,59 6,58 5,62 12,67 20,70 28,71 40,68 42,66 35,66 38,64 44,67 55,69 68,69 72,73 80,72 88,75 104,78 113,74 130,72 140,73 160,70 180,69 190,66 180,63 170,60 163,58 162,54 157,51 156,57 162,61 155,59 142,59 136,54 141,52 140,47 132,43 128,40 129,36 126,34 125,38 121,39 118,38 122,37 119,34 122,31 119,26 114,22 108,21 106,18 109,13 106,9 102,13 100,13 99,9 103,4 104,1 101,3 98,9 97,17 94,16 91,22 87,21 80,15 80,10 77,8 73,17 72,21 67,25 57,26 56,27 50,30 48,30 51,26 56,24 60,22 55,17 45,13 43,13 39,21 35,28 34,31 36,36 30,36 27,37 27,40 32,41 41,41 37,45 39,47 33,46 28,44 27,41 23,40 24,38 22,36 19,41 14,45 12,44 18,40 16,38 11,43 8,44 3,42 0,39 -2,37 -6,36',
 'africa': '-6,36 -10,31 -17,21 -17,14 -13,9 -8,4 4,6 9,4 9,-1 13,-6 12,-15 15,-23 18,-34 26,-34 33,-28 35,-22 40,-15 39,-6 43,0 51,11 43,12 37,20 33,28 32,31 20,31 19,30 11,33 10,37',
 'namerica': '-168,66 -156,71 -140,70 -125,70 -110,68 -95,68 -94,72 -85,69 -82,67 -94,61 -93,58 -83,55 -80,51 -78,57 -77,62 -70,60 -65,59 -60,54 -56,51 -66,50 -64,47 -61,46 -66,44 -70,43 -74,40 -76,35 -81,31 -80,25 -83,29 -90,29 -97,27 -97,22 -94,18 -90,21 -87,21 -88,16 -83,15 -83,10 -77,8 -80,7 -86,11 -94,16 -105,20 -109,26 -114,31 -110,23 -115,29 -121,35 -124,41 -124,48 -132,55 -145,60 -152,59 -162,55 -157,59 -165,61 -161,64',
 'samerica': '-77,8 -72,12 -62,10 -51,4 -50,0 -40,-3 -35,-7 -39,-14 -41,-22 -48,-26 -54,-34 -58,-38 -65,-42 -66,-47 -69,-52 -68,-55 -74,-51 -74,-42 -72,-30 -70,-19 -76,-14 -81,-5 -80,1',
 'newholland': '114,-22 122,-18 129,-15 131,-11 136,-12 136,-15 141,-17 143,-11 146,-19 153,-26 150,-37 144,-38 138,-34 131,-31 124,-33 116,-35',
 'greenland': '-55,60 -44,60 -40,65 -22,70 -18,77 -30,83 -60,82 -72,78 -55,70 -53,66', 'madagascar': '49,-12 50,-16 47,-25 44,-24 44,-17', 'britain': '-5,50 1,51 1,53 -2,56 -3,58.5 -6,57 -3,54 -5,52', 'ireland': '-10,52 -6,52 -6,55 -9,54',
 'iceland': '-24,65 -18,63.5 -14,65 -18,66.5', 'japan': '130,32 136,34 141,36 142,40 141,44 139,39 133,35', 'borneo': '109,1 113,-3 117,-3 119,5 116,7', 'sumatra': '95,5 104,-2 106,-6 101,-3', 'java': '105,-7 114,-8 111,-7', 'guinea': '131,-1 141,-3 150,-10 143,-8 138,-8 133,-4', 'zealand': '173,-35 178,-38 175,-41 170,-46 167,-46 172,-41', 'cuba': '-85,22 -75,20 -80,23', 'hispaniola': '-74,18 -69,18 -70,20', 'ceylon': '80,9 82,7 80,6', 'luzon': '120,15 124,13 122,18', 'celebes': '120,-5 121,1 125,1 122,-1', 'novaz': '52,71 58,71 68,76 60,76'}


def smooth_poly(p, seed, it=5, rough=.17):
    r = np.random.default_rng(seed); p = np.array(p, float)
    for _ in range(it):
        q = np.roll(p, -1, 0); e = q - p; L = np.linalg.norm(e, axis=1, keepdims=True); m = (p + q) / 2 + np.stack([-e[:, 1], e[:, 0]], 1) * r.normal(0, rough, (len(p), 1)); z = np.empty((2 * len(p), 2)); z[::2] = p; z[1::2] = m; p = z
    return p


def aged(col, seed, k=1.0):
    h, w = col.shape[:2]; a = fbm(h, w, 2.4, 1, 40, seed); b = fbm(h, w, 1.4, 20, 700, seed + 1); st = sstep(1.0, 2.6, fbm(h, w, 2.2, 2, 200, seed + 2))
    col = col * (1 + k * (.05 * a + .035 * b))[..., None] * (1 - k * st[..., None] * np.array([.12, .22, .32])); rub = sstep(1.7, 2.6, fbm(h, w, 1.7, 6, 700, seed + 3)); return np.clip(col * (1 - .25 * k * rub[..., None]) + .25 * k * rub[..., None] * np.array([.6, .47, .30]), 0, 1)


def globe():
    W, H = 6144, 3072; im = Image.new('RGB', (W, H), (205, 190, 146)); d = ImageDraw.Draw(im); ink = (62, 44, 28); X = lambda lo, la: ((lo + 180) / 360 * W, (90 - la) / 180 * H)
    tint = {'eurasia': (203, 178, 118), 'africa': (196, 160, 104), 'namerica': (184, 176, 116), 'samerica': (206, 164, 112), 'newholland': (190, 172, 120)}; land = Image.new('L', (W, H), 0); ld = ImageDraw.Draw(land); polys = []
    for i, (n, s) in enumerate(LAND.items()):
        p = smooth_poly([[float(v) for v in q.split(',')] for q in s.split()], i, 5 if len(s) > 60 else 4)
        for sh in (0, -360, 360):
            q = [X(a + sh, b) for a, b in p]
            if max(a for a, b in q) > 0 and min(a for a, b in q) < W: ld.polygon(q, fill=255); polys.append((q, tint.get(n, (200, 170, 112))))
    ax = [X(lo, -72 + 3 * math.sin(lo * .05) + 2 * math.sin(lo * .21)) for lo in range(-180, 181, 3)]
    L = np.asarray(land, np.float32) / 255; sea = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(sea)
    dist = ndi.distance_transform_edt(L < .5); coast = ((dist > 0) & (dist < 40) & ((np.arange(H)[:, None] % 9) < 3)) * (1 - dist / 40)  # ruled shore lines
    for q, t in polys: d.polygon(q, fill=t)
    a = np.asarray(im, np.float32) / 255; rim = ndi.gaussian_filter(L, 16); a = a * (1 - (L * (1 - rim) * .9)[..., None] * np.array([.10, .28, .42])); a = a * (1 - .62 * coast[..., None]); im = Image.fromarray((a * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for q, t in polys: d.line(q + q[:1], fill=ink, width=5)
    for lo in range(-180, 180, 10): d.line([X(lo, -80), X(lo, 80)], fill=(140, 112, 76), width=3 if lo % 30 else 5)
    for la in range(-80, 81, 10): d.line([X(-180, la), X(180, la)], fill=(140, 112, 76), width=3)
    for la, c in ((0, (120, 50, 34)), (23.5, (120, 50, 34)), (-23.5, (120, 50, 34)), (66.5, ink), (-66.5, ink)): d.line([X(-180, la), X(180, la)], fill=c, width=7)
    for lo in range(-180, 180, 1): d.line([X(lo, 0), X(lo, 1.2 if lo % 5 else 2)], fill=ink, width=4)
    d.line([X(lo, 23.5 * math.sin(math.radians(lo + 80))) for lo in range(-180, 181, 2)], fill=(120, 50, 34), width=7)
    r = np.random.default_rng(3)
    def rng(x0, y0, x1, y1, n):
        for i in range(n):
            t = i / n; x, y = X(x0 + (x1 - x0) * t + r.normal(0, .5), y0 + (y1 - y0) * t + r.normal(0, .5)); s = r.uniform(9, 17); d.line([(x - s, y + s), (x, y - s), (x + s, y + s)], fill=ink, width=3); d.line([(x + s * .3, y - s * .1), (x + s * .5, y + s)], fill=ink, width=3)
    for q in ((-122, 48, -106, 34, 24), (-104, 30, -99, 18, 10), (-78, 2, -70, -40, 34), (75, 35, 97, 28, 24), (60, 66, 60, 52, 14), (6, 46, 14, 47, 8), (-5, 33, 8, 35, 10), (36, 10, 38, -2, 10), (90, 50, 115, 55, 18), (-82, 36, -72, 43, 9), (147, -22, 149, -36, 10), (42, 43, 48, 41, 6)): rng(*q)
    def river(p):
        p = smooth_poly(np.array(p + p[::-1][1:-1], float), len(p), 3, .12)[:len(p) * 8 - 8]; d.line([X(*q) for q in p], fill=ink, width=4)
    for p in ([(32, 31), (32, 22), (33, 14), (32, 3)], [(-50, 0), (-60, -3), (-73, -4)], [(-90, 29), (-91, 38), (-95, 47)], [(122, 31), (110, 30), (100, 30)], [(12, -6), (18, 1), (26, -4)], [(5, 5), (4, 13), (-8, 12)], [(48, 46), (45, 51), (40, 57)], [(28, 45), (19, 45), (10, 48)], [(88, 22), (80, 27)], [(72, 72), (68, 58), (80, 50)], [(-58, -34), (-58, -20)], [(-65, 49), (-78, 43)]): river(p)
    def lab(t, lo, la, s, f='fell', sp=0, c=ink):
        ff = font(f, s); w = sum(ff.getlength(ch) for ch in t) + sp * (len(t) - 1); x, y = X(lo, la); x -= w / 2
        for ch in t: d.text((x, y), ch, font=ff, fill=c, anchor='ls'); x += ff.getlength(ch) + sp
    for t in (('EUROPE', 24, 50, 74, 'fell', 22), ('ASIA', 88, 44, 120, 'fell', 120), ('AFRICA', 20, 8, 110, 'fell', 70), ('NORTH  AMERICA', -100, 45, 78, 'fell', 14), ('SOUTH  AMERICA', -59, -13, 64, 'fell', 8), ('NEW HOLLAND', 133, -25, 60, 'fell', 10), ('GREENLAND', -42, 74, 50, 'fell', 8), ('ATLANTIC  OCEAN', -38, 30, 70, 'felli', 26), ('PACIFIC  OCEAN', -148, 8, 84, 'felli', 44), ('INDIAN  OCEAN', 78, -22, 70, 'felli', 26), ('SOUTHERN  OCEAN', -100, -52, 70, 'felli', 40), ('ETHIOPIC  SEA', -10, -26, 56, 'felli', 14), ('FROZEN  OCEAN', 60, 80, 54, 'felli', 24), ('Tartary', 75, 54, 60, 'felli', 10), ('CHINA', 108, 32, 56, 'fell', 14), ('INDIA', 79, 21, 46, 'fell', 5), ('PERSIA', 56, 32, 42, 'fell', 4), ('ARABIA', 47, 21, 46, 'fell', 5), ('Barbary', 6, 28, 46, 'felli', 5), ('Negroland', 4, 15, 44, 'felli', 4), ('BRAZIL', -49, -8, 44, 'fell', 5), ('Peru', -74, -9, 38, 'felli', 2), ('Chili', -69, -33, 36, 'felli', 2), ('Russia', 45, 60, 58, 'felli', 14), ('Louisiana', -96, 36, 42, 'felli', 3), ('Hudsons Bay', -86, 59, 36, 'felli', 1), ('Siberia', 112, 63, 66, 'felli', 16), ('Tropic of Cancer', -150, 24.2, 40, 'felli', 6), ('Tropic of Capricorn', -130, -22.8, 40, 'felli', 6), ('Equinoctial Line', -120, 2.6, 40, 'felli', 6), ('Caffraria', 26, -25, 36, 'felli', 1), ('Unknown Parts', -118, 62, 44, 'felli', 4)): lab(*t)
    x, y = X(-125, -35); d.ellipse([x - 330, y - 190, x + 330, y + 190], fill=(214, 198, 152), outline=ink, width=6); d.ellipse([x - 312, y - 174, x + 312, y + 174], outline=ink, width=3)
    for t, s, dy, f in (('A New', 50, -100, 'felli'), ('TERRESTRIAL', 64, -40, 'fell'), ('GLOBE', 78, 34, 'fell'), ('drawn from the latest Discoveries', 34, 80, 'felli'), ('1783', 50, 134, 'fell')): d.text((x, y + dy), t, font=font(f, s), fill=ink, anchor='ms')
    for i in range(10): x0, y0 = X(-165 + r.uniform(-9, 150), r.uniform(-60, -10))
    a = np.asarray(im, np.float32) / 255
    seam = np.abs(((np.arange(W) + W / 24) % (W / 12)) - W / 24)[None] / (1 + 0 * np.arange(H)[:, None]); seam = np.clip(1 - np.abs(seam - 0) / 5, 0, 1); a = a * (1 - .45 * seam[..., None])
    a = aged(a, 40, 1.2); a = a * np.array([.92, .80, .60]); save(a, 'globe')


def celestial():
    W, H = 4096, 2048; r = np.random.default_rng(8); im = Image.new('RGB', (W, H), (66, 78, 74)); d = ImageDraw.Draw(im); c = (206, 184, 128); X = lambda ra, de: ((1 - ra / 24) * W, (90 - de) / 180 * H)
    for h in range(24): d.line([X(h, -90), X(h, 90)], fill=(110, 112, 92), width=2)
    for la in range(-75, 90, 15): d.line([X(0, la), X(24, la)], fill=(110, 112, 92), width=2)
    d.line([X(h / 4, 23.4 * math.sin(h / 4 / 24 * 2 * math.pi)) for h in range(97)], fill=(176, 92, 62), width=8); d.line([X(0, 0), X(24, 0)], fill=c, width=6)
    con = {'ORION': [[(5.92, 7.4), (5.42, 6.3), (5.53, -.3), (5.6, -1.2), (5.68, -1.9), (5.8, -9.7), (5.24, -8.2), (5.53, -.3)], [(5.92, 7.4), (5.68, -1.9)]], 'URSA MAJOR': [[(11.06, 61.7), (11.03, 56.4), (11.9, 53.7), (12.26, 57), (11.06, 61.7)], [(12.26, 57), (12.9, 56), (13.4, 54.9), (13.79, 49.3)]], 'CASSIOPEIA': [[(.15, 59), (.67, 56.5), (.95, 60.7), (1.43, 60.2), (1.9, 63.7)]], 'LEO': [[(10.14, 12), (10.12, 16.8), (10.33, 19.8), (10.28, 23.4), (9.88, 26), (9.76, 23.8)], [(10.33, 19.8), (11.24, 20.5), (11.82, 14.6), (11.24, 15.4), (10.14, 12)]], 'CYGNUS': [[(20.69, 45.3), (20.37, 40.3), (19.5, 28)], [(20.77, 34), (20.37, 40.3), (19.75, 45.1)]], 'LYRA': [[(18.62, 38.8), (18.75, 37.6), (18.83, 33.4), (18.98, 32.7), (18.9, 36.9), (18.75, 37.6)]], 'SCORPIO': [[(16.09, -19.8), (16, -22.6), (16.49, -26.4), (16.84, -34.3), (16.9, -38), (17.2, -43), (17.62, -43), (17.56, -37.1)]], 'TAURUS': [[(5.44, 28.6), (4.6, 16.5), (4.33, 15.6), (4.48, 19.2), (5.63, 21.1)]], 'GEMINI': [[(7.58, 31.9), (6.73, 25.1), (6.38, 22.5)], [(7.76, 28), (7.07, 20.6), (6.63, 16.4)]], 'PEGASUS': [[(23.08, 15.2), (23.06, 28.1), (.14, 29.1)], [(23.08, 15.2), (21.74, 9.9)]], 'AQUILA': [[(19.77, 10.6), (19.85, 8.9), (19.92, 6.4)], [(19.85, 8.9), (19.1, 13.9)]], 'BOOTES': [[(14.26, 19.2), (14.75, 27.1), (15.26, 33.3), (15.03, 40.4), (14.53, 38.3), (14.26, 19.2)]], 'CANIS MAJ': [[(6.75, -16.7), (7.14, -26.4), (6.98, -29), (7.4, -29.3)], [(6.75, -16.7), (6.38, -18)]], 'CRUX': [[(12.44, -63.1), (12.52, -57.1)], [(12.8, -59.7), (12.25, -58.7)]], 'VIRGO': [[(13.42, -11.2), (12.69, -1.4), (12.93, 3.4), (13.04, 11)]], 'ARIES': [[(2.12, 23.5), (1.91, 20.8)]], 'SAGITTA': [[(18.4, -34.4), (18.35, -29.8), (18.47, -25.4), (18.92, -26.3), (19.04, -29.9), (18.4, -34.4)]]}
    def star(x, y, s):
        d.polygon([(x + math.cos(k * math.pi / 6 - 1.57) * (s if k % 2 == 0 else s * .42), y + math.sin(k * math.pi / 6 - 1.57) * (s if k % 2 == 0 else s * .42)) for k in range(12)], fill=(226, 208, 150))
    for _ in range(900): x, y = r.random() * W, math.acos(1 - 2 * r.random()) / math.pi * H; star(x, y, r.uniform(3, 8))
    for n, ls in con.items():
        P = [p for l in ls for p in l]
        for l in ls:
            for a, b in zip(l, l[1:]):
                if abs(a[0] - b[0]) < 12: d.line([X(*a), X(*b)], fill=c, width=4)
            for p in l: star(*X(*p), r.uniform(13, 22))
        q = np.mean([X(*p) for p in P if abs(p[0] - P[0][0]) < 12], axis=0); d.text((q[0], q[1] + 66), n, font=font('fell', 44), fill=c, anchor='ms')
    a = np.asarray(im, np.float32) / 255; save(aged(a, 60, 1.6) * np.array([.95, .86, .66]), 'celestial')


# ---------- cards
def pip(d, s, x, y, R, c, flip=False):
    t = np.linspace(0, 2 * np.pi, 60)
    if s == 'H': p = np.stack([16 * np.sin(t) ** 3, -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))], 1) / 17
    elif s == 'D': p = np.array([(0, -1.05), (.72, 0), (0, 1.05), (-.72, 0)])
    elif s == 'S': p = np.stack([16 * np.sin(t) ** 3, (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) - 2], 1) / 17.5
    else: p = None
    g = -1 if flip else 1; T = lambda q: [(x + a * R * g, y + b * R * g) for a, b in q]
    if p is not None: d.polygon(T(p), fill=c)
    else:
        for a, b in ((0, -.5), (-.5, .22), (.5, .22), (0, .1)): e = .46 if (a, b) != (0, .1) else .25; X, Y = T([(a, b)])[0]; d.ellipse([X - e * R, Y - e * R, X + e * R, Y + e * R], fill=c)
    if s in 'SC': d.polygon(T([(-.06, .3), (.06, .3), (.34, 1.02), (-.34, 1.02)]), fill=c)


def court(kind, suit, w=640, h=904):
    S = 3; W, H = w * S, h * S; red, blu, yel, blk, skin, pap = (164, 40, 34), (38, 60, 104), (206, 160, 62), (28, 24, 24), (232, 214, 184), (229, 217, 190)
    im = Image.new('RGB', (W, H), pap); fr = (int(.10 * W), int(.075 * H)); hw = W - 2 * fr[0]; hh = H // 2 - fr[1]
    t = Image.new('RGB', (hw, hh), pap); d = ImageDraw.Draw(t); lw = 7; cx = hw * .5; u = hw / 100; r = np.random.default_rng(ord(kind[0])); P = lambda x, y: (x * u, y * u)
    rb, ct, lz = dict(king=(blu, red, blu), knave=(red, yel, blu)).get(kind, (red, blu, red)); base = hh / u  # bottom in units (~ 75)
    def poly(p, f, w=lw): p = [P(*q) for q in p]; d.polygon(p, fill=f); d.line(p + p[:2], fill=blk, width=w, joint='curve')
    # robe: broad shoulders, bands and lozenges
    poly([(4, base + 30), (8, 58), (24, 47), (40, 43), (60, 43), (76, 47), (92, 58), (96, base + 30)], rb)
    for i in range(12):
        x = 6 + i * 8; poly([(x, 60 + 2 * (i % 2)), (x + 3.4, 64), (x, 69), (x - 3.4, 64)], yel, 4)
    poly([(36, 43), (64, 43), (72, base + 30), (28, base + 30)], ct)
    for y in np.arange(46, base + 20, 7):
        for x in (39, 50, 61): poly([(x, y), (x + 4, y + 3.5), (x, y + 7), (x - 4, y + 3.5)], (yel if kind != 'knave' else red) if (int(y) + x) % 2 else lz, 4)
    for s in (-1, 1):
        for k, c in enumerate((yel, blk, yel, red)): x = 50 + s * (15 + k * 3.0); d.line([P(x, 43), P(x + s * 6.5, base + 10)], fill=c, width=int(2.4 * u)); d.line([P(x + s * 1.5, 43), P(x + s * 8, base + 10)], fill=blk, width=5)
        for k in range(8): x = 50 + s * (28 + k * 1.8); d.arc([*P(x - 14, 46 + k * 4), *P(x + 14, 66 + k * 4)], 200 if s < 0 else 260, 280 if s < 0 else 340, fill=blk, width=5)
    poly([(30, 47), (50, 56), (70, 47), (64, 41), (36, 41)], yel)  # ermine or collar
    for k in range(9): x = 34 + k * 4; d.ellipse([*P(x - .8, 45.5 + 3 * (1 - abs(k - 4) / 4)), *P(x + .8, 49 + 3 * (1 - abs(k - 4) / 4))], fill=blk)
    # head, three-quarter
    hx = 50 if kind != 'knave' else 48
    for s in (-1, 1):
        for k in range(6): y = 17 + k * 4.4; x = hx + s * (12.5 + 1.2 * math.sin(k)); rr = 4.4; d.ellipse([*P(x - rr, y - rr), *P(x + rr, y + rr)], fill=yel, outline=blk, width=lw); d.arc([*P(x - rr * .5, y - rr * .5), *P(x + rr * .5, y + rr * .5)], 0, 270, fill=blk, width=5)
    d.ellipse([*P(hx - 11.5, 11), *P(hx + 11.5, 42)], fill=skin, outline=blk, width=lw)
    for s in (-1, 1):
        ex = hx + s * 4.6 + 1; d.arc([*P(ex - 3, 22), *P(ex + 3, 27)], 190, 350, fill=blk, width=lw); d.arc([*P(ex - 3.4, 18.6), *P(ex + 3.4, 25)], 200, 340, fill=blk, width=5); d.ellipse([*P(ex - .4, 22.8), *P(ex + 1.4, 24.8)], fill=blk); d.arc([*P(ex - 2.6, 22.5), *P(ex + 2.8, 26)], 20, 160, fill=blk, width=4)
    d.line([P(hx + 2.4, 23), P(hx + 4.0, 30), P(hx + 1.6, 31)], fill=blk, width=5, joint='curve'); d.line([P(hx - 1.4, 34.4), P(hx + 1, 33.8), P(hx + 4, 34.4)], fill=red, width=11); d.arc([*P(hx - 1, 33), *P(hx + 4, 37)], 30, 150, fill=blk, width=4)
    if kind == 'king':
        for k in range(9): x = hx - 10 + k * 2.6; poly([(x - 1.4, 33 + 2 * abs(k - 4) * -.5), (x + 1.4, 33 - abs(k - 4)), (x + (k - 4) * -.3, 48 - abs(k - 4) * 1.4)], (214, 196, 160), 4)
        d.line([P(hx - 7, 33), P(hx - 2, 31.8), P(hx + 1.4, 33), P(hx + 5, 31.8), P(hx + 9, 33)], fill=blk, width=9)
    if kind == 'knave':
        poly([(hx - 17, 14), (hx - 13, 4), (hx + 12, 3), (hx + 17, 14)], blu); d.rectangle([*P(hx - 18, 12), *P(hx + 18, 16)], fill=red, outline=blk, width=lw)
        for k in range(8): d.line([P(hx + 14, 10), P(hx + 20 + k * 1.2, -4 + k * 2.4)], fill=blk if k % 2 else yel, width=10)
    else:
        poly([(hx - 14, 15), (hx - 16, 1), (hx - 8, 8), (hx, -1), (hx + 8, 8), (hx + 16, 1), (hx + 14, 15)], yel); d.rectangle([*P(hx - 14.5, 11.5), *P(hx + 14.5, 16)], fill=red, outline=blk, width=lw)
        for k in range(5): x = hx - 11 + k * 5.5; d.ellipse([*P(x - 1.2, 12.5), *P(x + 1.2, 15)], fill=yel, outline=blk, width=4)
        for x, y in ((-16, 1), (0, -1), (16, 1)): d.ellipse([*P(hx + x - 1.8, y - 1), *P(hx + x + 1.8, y + 2.6)], fill=red, outline=blk, width=5)
    # hand and what it holds
    if kind == 'queen':
        d.line([P(82, 62), P(80, 34)], fill=(60, 84, 60), width=14); flower(d, 80 * u, 30 * u, 7.5 * u, .3, red, blk, 6, 6); leaf(d, 81 * u, 46 * u, -.5, 9 * u, 4 * u, (70, 92, 66), blk, 3, 5)
    else:
        d.line([P(85, 72), P(85, 4)], fill=blk, width=int(3.6 * u)); d.line([P(85, 72), P(85, 4)], fill=(176, 176, 170) if kind == 'king' else yel, width=int(2.4 * u))
        if kind == 'king': d.line([P(78, 50), P(92, 50)], fill=blk, width=int(3.4 * u)); d.line([P(78.6, 50), P(91.4, 50)], fill=yel, width=int(2 * u))
    d.ellipse([*P(76, 55), *P(90, 64)], fill=skin, outline=blk, width=lw)
    for k in range(3): d.line([P(79 + k * 3.2, 55.5), P(79.6 + k * 3.2, 60)], fill=blk, width=5)
    sc = red if suit in 'HD' else blk; pip(d, suit, 12 * u, 13 * u, 9.5 * u, sc)
    im.paste(t, (fr[0], fr[1])); im.paste(t.rotate(180), (fr[0], H // 2)); d = ImageDraw.Draw(im); d.line([(fr[0], H // 2), (W - fr[0], H // 2)], fill=blk, width=7); d.rectangle([fr[0], fr[1], W - fr[0], H - fr[1]], outline=blk, width=7)
    return im.resize((w, h), Image.LANCZOS)


def cards():
    w, h = 640, 904; pap = (229, 217, 190); red, blk = (160, 38, 34), (30, 26, 26); A = Image.new('RGB', (w * 4, h * 2), pap)
    for i, (k, s) in enumerate((('queen', 'H'), ('king', 'S'), ('knave', 'H'))): A.paste(court(k, s), (i * w, 0))
    def num(s, pos, R):
        im = Image.new('RGB', (w * 2, h * 2), pap); d = ImageDraw.Draw(im)
        for x, y in pos: pip(d, s, x * w * 2, y * h * 2, R * 2, red if s in 'HD' else blk, y > .52)
        return im.resize((w, h), Image.LANCZOS)
    a, b = .27, .73; A.paste(num('D', [(a, .17), (b, .17), (a, .5), (b, .5), (a, .83), (b, .83), (.5, .335)], 62), (3 * w, 0)); A.paste(num('S', [(.5, .5)], 150), (0, h)); A.paste(num('C', [(a, .17), (b, .17), (a, .83), (b, .83), (.5, .5)], 62), (w, h)); A.paste(num('H', [(a, .17), (b, .17), (a, .39), (b, .39), (a, .61), (b, .61), (a, .83), (b, .83), (.5, .28)], 60), (2 * w, h))
    bk = Image.new('RGB', (w * 2, h * 2), pap); d = ImageDraw.Draw(bk); red2, dk = (122, 44, 38), (84, 26, 26); d.rectangle([44, 44, 2 * w - 44, 2 * h - 44], fill=red2); st = 116; W2, H2 = 2 * w, 2 * h
    for q in range(-H2, W2 + H2, st): d.line([(q, 0), (q + H2, H2)], fill=pap, width=5); d.line([(q + 12, 0), (q + 12 + H2, H2)], fill=dk, width=3); d.line([(q, 0), (q - H2, H2)], fill=pap, width=5); d.line([(q + 12, 0), (q + 12 - H2, H2)], fill=dk, width=3)
    for iy in range(-1, H2 // (st // 2) + 2):
        for ix in range(-1, W2 // st + 2):
            x, y = ix * st + (iy % 2) * st / 2, iy * st / 2
            if iy % 2 == 0: flower(d, x + st / 2, y, 27, .3 * ix, pap, dk, 3, 6)
            else:
                for a in (.785, 2.356, 3.927, 5.498): leaf(d, x + st / 2, y, a, 30, 13, pap, dk, 0, 2)
    for a_, c_, t_ in ((0, pap, 44), (44, dk, 6), (54, pap, 10), (70, red2, 26), (100, pap, 8)): d.rectangle([a_, a_, W2 - a_, H2 - a_], outline=c_, width=t_)
    for x in range(110, W2 - 90, 40):
        for y in (83, H2 - 83): d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=pap)
    for y in range(110, H2 - 90, 40):
        for x in (83, W2 - 83): d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=pap)
    bk = bk.resize((w, h), Image.LANCZOS)
    A.paste(bk, (3 * w, h)); a = np.asarray(A, np.float32) / 255; a = aged(a, 80, .8); g = sstep(.0, .07, np.minimum(np.minimum(*np.meshgrid(*(np.minimum(np.arange(n) % m, m - 1 - np.arange(n) % m) / w for n, m in ((w * 4, w), (h * 2, h))))), 1)); a *= (.88 + .12 * g)[..., None]; save(a, 'cards')


def script(im, x, y, txt, f, r, ink, sl=0.):
    """one written line: letters wander a little, the pen runs dry and is dipped again"""
    d = ImageDraw.Draw(im); dip = r.uniform(.2, 1)
    for wd in txt.split(' '):
        L = d.textlength(wd, font=f); t = Image.new('L', (int(L) + 80, int(f.size * 2.4)), 0); ImageDraw.Draw(t).text((40, f.size * 1.4), wd, font=f, fill=255, anchor='ls'); t = t.rotate(r.normal(0, .8) - sl, resample=Image.BICUBIC); k = .72 + .28 * dip; dip = dip - .11 if dip > .2 else 1.
        im.paste(Image.new('RGB', t.size, ink), (int(x) - 40, int(y - f.size * 1.4 + r.normal(0, 2.2))), t.point(lambda v: int(v * k))); x += L + f.size * r.uniform(.26, .40)


def letters():
    """atlas 2 x 2: a letter, a receipt for marmalade, a page of accounts, and the back of a sheet with the writing showing through"""
    w, h = 1200, 1500; pap = (226, 214, 184); ink = (34, 22, 18); F1 = lambda n: font('pinyon', n); A = Image.new('RGB', (2 * w, 2 * h), pap); r = np.random.default_rng(12); P = []
    T = [('Tuesday evening', None, 'My dear Aunt,', 'We were all so glad to have your letter, and', 'the parcel of seed came safely by the carrier.', 'The garden has been too wet for walking, but', 'the roses by the south wall are in bud, and the', 'white rabbit has got in among the lettuces again.', 'Papa says it must be seen to. I think he is', 'rather fond of it, for he left the gate open.', 'Pray tell Cousin Ned that I have finished the', 'book he lent me. There were no pictures in it,', 'and very little conversation.', 'Believe me, dear Aunt,', '        your affectionate niece'),
         ('To make Orange Marmalade', None, 'Take of Seville oranges twelve, of lemons three.', 'Pare them thin, and cut the rind in fine shreds.', 'Squeeze out all the juice and lay the pips in a', 'cup of water until the morning.', 'To every pound of fruit allow three pints of', 'water, and let it stand one night.', 'Boil gently until the peel is quite tender, then', 'add loaf sugar, a pound to the pint, and boil', 'again very quick until it will set upon a plate.', 'Put up in stone jars while it is hot, and tie', 'down with paper dipped in brandy.', '     Keep in a dry cupboard.')]
    for k, t in enumerate(T):
        im = Image.new('RGB', (w, h), pap); y = 170
        for i, l in enumerate(t):
            if l is None: y += 34; continue
            script(im, (620 if k == 0 else 250) if i == 0 else 120 + (70 if i == 3 and k == 0 else 0) + r.normal(0, 7), y, l, F1(72 if i == 0 and k else 57), r, ink, r.normal(.35, .15)); y += 92 + r.normal(0, 2.5)
        P.append(im)
    im = Image.new('RGB', (w, h), pap); d = ImageDraw.Draw(im)
    for i in range(16): d.line([(60, 210 + i * 78), (w - 60, 210 + i * 78)], fill=(170, 176, 180), width=2)
    for x in (820, 930, 1030): d.line([(x, 120), (x, h - 70)], fill=(176, 92, 84), width=3)
    script(im, 320, 150, 'Household, October', F1(76), r, ink)
    for i, l in enumerate(('Candles, wax, 6 lb.', 'Lamp oil, one gallon', 'Loaf sugar, 14 lb.', 'Tea, black, 2 lb.', 'Seville oranges', 'Sweep, two chimneys', 'Mending of clock', 'Ribbon, blue, 3 yds.', 'Flour, one sack', 'Carrier', 'Mousetrap', 'Ink and pens')):
        y = 282 + i * 78; script(im, 90 + r.normal(0, 5), y, l, F1(62), r, ink)
        for x, m in ((850, 3), (950, 20), (1060, 12)): script(im, x + r.normal(0, 4), y, str(int(r.integers(0, m))), F1(60), r, ink)
    d.line([(800, 1235), (1140, 1230)], fill=ink, width=4); script(im, 560, 1300, 'Carried over', F1(60), r, ink); P.append(im)
    b = ndi.gaussian_filter(np.asarray(P[0].transpose(Image.FLIP_LEFT_RIGHT), np.float32), (2.2, 2.2, 0)); P.append(Image.fromarray((np.array(pap) * .86 + b * .14).clip(0, 255).astype(np.uint8)))
    for k, im in enumerate(P): A.paste(im, (k % 2 * w, k // 2 * h))
    a = aged(np.asarray(A, np.float32) / 255, 91, .9); hh, ww = a.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww]; ex = np.minimum(xx % w, w - 1 - xx % w); ey = np.minimum(yy % h, h - 1 - yy % h); e = np.minimum(ex, ey) + 9 * fbm(hh, ww, 2.6, 4, 60, 92); a *= (.90 + .10 * sstep(-10, 60, e))[..., None]
    for c in (1 / 3, 2 / 3): a *= (1 - .16 * np.exp(-((yy % h - c * h) / 3.2) ** 2))[..., None]   # fold lines
    save(a, 'letters')


def small():
    """compass dial; tin decoration; paper labels"""
    n = 1024; im = Image.new('RGB', (n, n), (214, 204, 176)); d = ImageDraw.Draw(im); c = n / 2; ink = (38, 32, 28)
    for R, w in ((490, 6), (430, 4), (300, 3), (120, 3)): d.ellipse([c - R, c - R, c + R, c + R], outline=ink, width=w)
    for k in range(180): a = math.radians(k * 2); R = 430; q = 490 if k % 5 else 478; d.line([(c + math.cos(a) * R, c + math.sin(a) * R), (c + math.cos(a) * q, c + math.sin(a) * q)], fill=ink, width=3 if k % 5 else 7)
    for k in list(range(1, 16, 2)) + list(range(2, 16, 4)) + list(range(0, 16, 4)):
        a = k * math.pi / 8; R = 400 if k % 4 == 0 else 330 if k % 2 == 0 else 240; q = a + math.pi / 8 * (1 if k % 4 == 0 else .7); p = a - math.pi / 8 * (1 if k % 4 == 0 else .7); r0 = 95; T = (c + math.cos(a) * R, c + math.sin(a) * R)
        d.polygon([T, (c, c), (c + math.cos(q) * r0, c + math.sin(q) * r0)], fill=ink); d.polygon([T, (c, c), (c + math.cos(p) * r0, c + math.sin(p) * r0)], fill=(222, 212, 184), outline=ink)
    for t, a in (('N', -90), ('E', 0), ('S', 90), ('W', 180)): d.text((c + math.cos(math.radians(a)) * 362, c + math.sin(math.radians(a)) * 362), t, font=font('fell', 90), fill=(130, 40, 30) if t == 'N' else ink, anchor='mm', stroke_width=5, stroke_fill=(214, 204, 176))
    save(aged(np.asarray(im, np.float32) / 255, 90), 'dial')
    w, h = 2048, 1024; im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)  # gilt on japan, two panels round the tin
    for i in range(4):
        x = (i + .5) * 512; q = 222; d.rounded_rectangle([x - q, 110, x + q, 900], 50, outline=255, width=9); d.rounded_rectangle([x - q + 20, 130, x + q - 20, 880], 36, outline=255, width=3)
        for sx in (-1, 1):
            for sy, y in ((1, 220), (-1, 790)): leaf(d, x + sx * 30, y, 0 if sx > 0 else math.pi, 130, 50, 255, 0, 5, 3, .3 * sy * sx); leaf(d, x + sx * 30, y, (0 if sx > 0 else math.pi) + .5 * sy * sx, 100, 40, 255, 0, 5, 3)
        if i % 2 == 0: d.text((x, 545), 'TEA', font=font('abril', 170), fill=255, anchor='mm')
        else: flower(d, x, 505, 120, .3, 255, 0, 6, 7)
    a = np.asarray(im, np.float32) / 255; wr = sstep(.2, 1.2, fbm(h, w, 1.7, 3, 400, 92)); save(np.clip(a * (1 - .75 * wr), 0, 1), 'tin')
    W, H = 512, 320; A = Image.new('RGB', (W * 4, H * 2), (214, 196, 156)); it = [('Damson', '1861', 'hand'), ('Raspberry', 'July', 'hand'), ('SALT', '', 'abril'), ('Quince', 'jelly', 'hand'), ('PEARL BARLEY', 'best', 'oldstdb'), ('GINGER', 'preserved', 'abril'), ('Honey', "Mich'mas", 'hand'), ('CLOVES', '', 'oldstdb')]
    for i, (t, u, f) in enumerate(it):
        x0, y0 = i % 4 * W, i // 4 * H; d = ImageDraw.Draw(A); s = 104
        while font(f, s).getlength(t) > W * .78: s -= 3
        d.text((x0 + W / 2, y0 + H * (.44 if u else .52)), t, font=font(f, s), fill=(44, 32, 26), anchor='mm')
        if u: d.text((x0 + W / 2, y0 + H * .74), u, font=font('hand' if f == 'hand' else 'oldstdi', 44), fill=(52, 38, 30), anchor='mm')
        d.rectangle([x0 + 20, y0 + 20, x0 + W - 20, y0 + H - 20], outline=(60, 44, 36), width=5); d.rectangle([x0 + 31, y0 + 31, x0 + W - 31, y0 + H - 31], outline=(60, 44, 36), width=2)
    a = aged(np.asarray(A, np.float32) / 255, 95, 1.7); g = np.minimum(np.minimum(*np.meshgrid(*(np.minimum(np.arange(n) % m, m - 1 - np.arange(n) % m) for n, m in ((W * 4, W), (H * 2, H))))), 60) / 60; save(a * (.72 + .28 * g)[..., None], 'labels')


for n in sys.argv[1:]: globals()[n]()
