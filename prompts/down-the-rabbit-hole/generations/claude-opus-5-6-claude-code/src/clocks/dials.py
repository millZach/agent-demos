"""Draws every dial, chapter ring, spandrel relief, painted panel and clock wood as textures. Plain Python (Pillow + numpy).
dials.py [name ...]   writes /root/work/alice/tex/clk_<name>/
"""
import sys, os, math, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
T = '/root/work/alice/tex'
FELL = T + '/clk_fonts/IMFeENrm28P.ttf'; FELLI = T + '/clk_fonts/IMFeENit28P.ttf'; SCRIPT = T + '/clk_fonts/PinyonScript-Regular.ttf'
N = 2048; S = 4096
A = np.asarray


def rs(a, n, how=Image.BICUBIC):
    return A(Image.fromarray(a.astype(np.float32), 'F').resize((n, n), how))


def noise(seed, base=4, octv=6, n=N, gain=.55, stretch=1):
    r = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); amp = 1; tot = 0
    for o in range(octv):
        k = base * 2 ** o
        if k > n: break
        g = r.random((k + 3, max(2, int(k / stretch)) + 3)).astype(np.float32)
        im = Image.fromarray(g, 'F').resize((n, n), Image.BICUBIC)
        out += amp * A(im); tot += amp; amp *= gain
    return out / tot


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, m):
    m = m[..., None] if a.ndim == 3 or (hasattr(b, 'ndim') and b.ndim == 3) else m
    return a * (1 - m) + b * m


def col(c, n=N):
    return np.ones((n, n, 3), np.float32) * A(c, np.float32)


def blur(a, r):
    lo, hi = float(a.min()), float(a.max()) + 1e-9
    k = max(1, int(r / 2))
    n = a.shape[0]
    if r > 6:
        q = Image.fromarray(a.astype(np.float32), 'F').resize((n // k, n // k), Image.BOX)
        q8 = Image.fromarray(np.uint8(np.clip((A(q) - lo) / (hi - lo), 0, 1) * 255)).filter(ImageFilter.GaussianBlur(r / k))
        return rs(A(q8, np.float32) / 255, n) * (hi - lo) + lo
    q8 = Image.fromarray(np.uint8((a - lo) / (hi - lo) * 255)).filter(ImageFilter.GaussianBlur(r))
    return A(q8, np.float32) / 255 * (hi - lo) + lo


yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
X = (xx + .5) / N * 2 - 1; Y = 1 - (yy + .5) / N * 2
R = np.sqrt(X * X + Y * Y)


def save(name, diff, rough, metal, height=None, relief=1.0, tag=''):
    """diff in linear reflectance; height in texture-width units * relief"""
    d = f'{T}/clk_{name}'; os.makedirs(d, exist_ok=True)
    s = np.clip(diff, 0, 1); s = np.where(s < .0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - .055)
    Image.fromarray(np.uint8(s * 255 + .5)).save(f'{d}/{tag}diff.png')
    rm = np.stack([np.clip(rough, 0, 1), np.clip(metal, 0, 1), np.zeros_like(rough)], -1)
    Image.fromarray(np.uint8(rm * 255 + .5)).save(f'{d}/{tag}rm.png')
    if height is not None:
        gy, gx = np.gradient(height * relief * height.shape[0])
        n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        Image.fromarray(np.uint8((n * .5 + .5) * 255 + .5)).save(f'{d}/{tag}nor.png')
    # small preview
    os.makedirs('/root/work/alice/out/clocks/dials', exist_ok=True)
    Image.fromarray(np.uint8(s * 255)).resize((700, 700), Image.LANCZOS).save(f'/root/work/alice/out/clocks/dials/{name}{tag}.png')


class Pen:
    """line art on a 4096 mask. centre 0,0, y up, half width = 1"""
    def __init__(s):
        s.im = Image.new('L', (S, S), 0); s.d = ImageDraw.Draw(s.im)

    def p(s, x, y): return ((x + 1) / 2 * S, (1 - y) / 2 * S)
    def poly(s, pts, v=255): s.d.polygon([s.p(*q) for q in pts], fill=v)

    def line(s, pts, w, v=255):
        q = [s.p(*a) for a in pts]; W = max(1, round(w / 2 * S)); s.d.line(q, fill=v, width=W, joint='curve')

    def circ(s, r, w, c=(0, 0), v=255):
        a = s.p(c[0] - r - w / 2, c[1] + r + w / 2); b = s.p(c[0] + r + w / 2, c[1] - r - w / 2)
        s.d.ellipse([a, b], outline=v, width=max(1, round(w / 2 * S)))

    def disc(s, r, c=(0, 0), v=255): s.d.ellipse([s.p(c[0] - r, c[1] + r), s.p(c[0] + r, c[1] - r)], fill=v)

    def ray(s, th, r0, r1, w, c=(0, 0), v=255, w1=None):
        a = math.radians(th); e = (math.sin(a), math.cos(a)); t = (e[1], -e[0]); w1 = w if w1 is None else w1
        s.poly([(c[0] + e[0] * r + t[0] * u, c[1] + e[1] * r + t[1] * u) for r, u in ((r0, -w / 2), (r1, -w1 / 2), (r1, w1 / 2), (r0, w / 2))], v)

    def roman(s, txt, th, r0, r1, wide=1., thick=.2, thin=.045, c=(0, 0), v=255, flip=False):
        H = r1 - r0; adv = {'I': .19 + thick, 'V': .80, 'X': .80}
        W = sum(adv[q] for q in txt); u = -W / 2; polys = []
        sf = thin * 1.05
        def serif(u0, w, v0): polys.append([(u0 - w, v0), (u0 + w, v0), (u0 + w, v0 + sf), (u0 - w, v0 + sf)])
        for q in txt:
            m = u + adv[q] / 2; t = thick / 2; n = thin / 2
            if q == 'I':
                polys.append([(m - t, 0), (m + t, 0), (m + t, 1), (m - t, 1)])
                for v0, d in ((0, 1), (1, -1)):
                    polys.append([(m - t * 1.75, v0), (m + t * 1.75, v0), (m + t * 1.75, v0 + d * sf), (m + t, v0 + d * sf * 2.6), (m - t, v0 + d * sf * 2.6), (m - t * 1.75, v0 + d * sf)])
            if q == 'V':
                polys.append([(m - .30 - t, 1), (m - .30 + t, 1), (m + t * .9, 0), (m - t * .5, 0)])
                polys.append([(m + .30 - n, 1), (m + .30 + n, 1), (m + n * 1.5, 0), (m - n * 1.5, 0)])
                serif(m - .30, t * 1.75, 1 - sf); serif(m + .30, t * 1.2, 1 - sf)
            if q == 'X':
                polys.append([(m - .27 - t, 1), (m - .27 + t, 1), (m + .27 + t, 0), (m + .27 - t, 0)])
                polys.append([(m + .27 - n, 1), (m + .27 + n, 1), (m - .27 + n, 0), (m - .27 - n, 0)])
                serif(m - .27, t * 1.7, 1 - sf); serif(m + .27, t * 1.2, 1 - sf); serif(m - .27, t * 1.2, 0); serif(m + .27, t * 1.7, 0)
            u += adv[q]
        a = math.radians(th); e = (math.sin(a), math.cos(a)); g = (e[1], -e[0])
        rm = (r0 + r1) / 2
        for P in polys:
            Q = []
            for u, w in P:
                r = r0 + w * H; k = u * H * wide * (.35 + .65 * r / rm)
                Q.append((c[0] + e[0] * r + g[0] * k, c[1] + e[1] * r + g[1] * k))
            s.poly(Q, v)

    def text(s, txt, x, y, h, font=FELL, rot=0, v=255, anchor='mm', track=0):
        f = ImageFont.truetype(font, max(8, int(h / 2 * S)))
        w = int(f.getlength(txt) + h * S + track * len(txt) * S); hh = int(h * S * 1.6)
        t = Image.new('L', (w, hh), 0); td = ImageDraw.Draw(t)
        if track:
            xx_ = (w - f.getlength(txt) - track / 2 * S * (len(txt) - 1)) / 2
            for ch in txt: td.text((xx_, hh / 2), ch, font=f, fill=v, anchor='lm'); xx_ += f.getlength(ch) + track / 2 * S
        else: td.text((w / 2, hh / 2), txt, font=f, fill=v, anchor='mm')
        t = t.rotate(-rot, expand=True, resample=Image.BICUBIC)
        px, py = s.p(x, y); s.im.paste(v, (int(px - t.width / 2), int(py - t.height / 2)), t)

    def spiral(s, x, y, r, a0, turns, w, sgn=1, v=255, leaf=True):
        pts = []
        for i in range(60):
            t = i / 59; a = math.radians(a0) + sgn * t * turns * 2 * math.pi; q = r * (1 - t) ** .8
            pts.append((x + q * math.cos(a), y + q * math.sin(a)))
        for i in range(59): s.line(pts[i:i + 2], w * (1.25 - i / 59 * .7), v)
        s.disc(w * 1.3, pts[-1], v)
        if leaf:
            for i in (6, 14, 23): s.petal(pts[i][0], pts[i][1], math.degrees(math.atan2(pts[i][1] - y, pts[i][0] - x)) + sgn * 40, r * .55, r * .13, v)

    def petal(s, x, y, a, l, w, v=255, line=0):
        a = math.radians(a); e = (math.cos(a), math.sin(a)); t = (-e[1], e[0]); L = []; Q = []
        for i in range(13):
            k = i / 12; b = math.sin(math.pi * k ** .75) * w
            L.append((x + e[0] * l * k + t[0] * b, y + e[1] * l * k + t[1] * b)); Q.append((x + e[0] * l * k - t[0] * b, y + e[1] * l * k - t[1] * b))
        if line: s.line(L + Q[::-1], line, v)
        else: s.poly(L + Q[::-1], v)

    def fleur(s, th, r0, r1, c=(0, 0), v=255):
        a = math.radians(th); H = r1 - r0; e = (math.sin(a), math.cos(a)); g = (e[1], -e[0]); dg = 90 - th
        q = lambda u, w: (c[0] + e[0] * (r0 + w * H) + g[0] * u * H, c[1] + e[1] * (r0 + w * H) + g[1] * u * H)
        s.petal(*q(0, .35), dg, H * .65, H * .11, v); s.petal(*q(0, .38), dg + 48, H * .42, H * .07, v); s.petal(*q(0, .38), dg - 48, H * .42, H * .07, v)
        s.ray(th, r0, r0 + H * .45, H * .07, c, v); s.line([q(-.2, .33), q(.2, .33)], H * .06, v)

    def arr(s): return A(s.im.resize((N, N), Image.LANCZOS), np.float32) / 255


ROM = 'XII I II III IIII V VI VII VIII IX X XI'.split()
BRASS = (.62, .40, .145); BRASSD = (.20, .115, .045); SILV = (.72, .68, .585)


def brass_coat(seed, dark=.5):
    n = noise(seed, 4, 7); n2 = noise(seed + 1, 40, 5)
    m = ss(n * .7 + n2 * .3, .36, .76) * dark
    d = mix(col(BRASS), col(BRASSD), m); d = mix(d, col((.33, .24, .11)), ss(n2, .62, .8) * .3)
    r = .24 + .28 * m + .12 * n2
    return d, r


def silver_coat(seed, wear=.5):
    n = noise(seed, 3, 7); f = noise(seed + 1, 60, 5); s = noise(seed + 2, 160, 3)
    d = mix(col(SILV), col((.47, .38, .25)), ss(n, .46, .68) * .75 * wear * 1.6)
    d = mix(d, col((.55, .39, .17)), ss(n * .5 + f * .5, .56, .66) * wear)
    d = mix(d, col((.10, .075, .05)), ss(s, .70, .80) * .55 * wear + ss(f, .66, .8) * .35 * wear)
    d *= (.90 + .2 * f)[..., None]
    r = .33 + .16 * n + .25 * ss(f, .5, .75)
    return d, r


def arcs(p, r0, r1, w, a0=0): pass


def chapter(p, ri, ro, hands=2, minnum=True, fell=.055, fleur=True):
    """a 1700 style chapter ring: roman hours, quarter ring inside, minute ladder and arabic fives outside"""
    w = .0042
    if hands == 2:
        k = (ro - ri)
        a = ro - k * .035; b = a - k * (.185 if minnum else .06)  # arabic minute band
        c = b - k * .085; q = ri + k * .10
        p.circ(a, w); p.circ(b, w * 1.1); p.circ(c, w * 1.1); p.circ(q, w); p.circ(ri + k * .02, w)
        for i in range(60): p.ray(i * 6, c, b, .004 if i % 5 else .011)
        for i in range(48): p.ray(i * 7.5, ri + k * .02, q, .0042 if i % 4 else .009)
        for i in range(12):
            p.roman(ROM[i], i * 30, q + k * .035, c - k * .035, wide=.60 if len(ROM[i]) > 3 else .66, thick=.185, thin=.035)
            if fleur: p.fleur(i * 30 + 15, q + k * .02, c - k * .12)
            if minnum:
                th = i * 30; rr = (a + b) / 2; t = math.radians(th); p.text(str(i * 5 or 60), math.sin(t) * rr, math.cos(t) * rr, k * .20, rot=th)
    else:
        k = ro - ri; q = ri + k * .13
        p.circ(ro - k * .04, w); p.circ(q, w * 1.2); p.circ(ri + k * .03, w)
        for i in range(48): p.ray(i * 7.5, ri + k * .03, q, .005 if i % 4 else .012)
        for i in range(12):
            p.roman(ROM[i], i * 30, q + k * .06, ro - k * .13, wide=.52 if len(ROM[i]) > 3 else .60, thick=.185); p.fleur(i * 30 + 15, q + k * .02, ro - k * .22)


def ring(r0, r1, c=(0, 0), e=.003):
    r = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2); return ss(r, r0 - e, r0 + e) * (1 - ss(r, r1 - e, r1 + e))


def brass_dial(name, seed, ri=.60, ro=.905, sec=True, sign='Tho. Merridew  London', mock=False):
    p = Pen(); chapter(p, ri, ro, minnum=True)
    if not mock:  # signature round the bottom of the ring between VII and V
        pass
    engr = Pen()   # engraving on the brass itself
    for sx in (-1, 1):
        engr.spiral(sx * .17, -.16, .105, 90 if sx > 0 else 90, 1.3, .007, -sx); engr.spiral(sx * .33, -.02, .07, 200 if sx > 0 else -20, 1.1, .006, sx)
        engr.spiral(sx * .10, .16, .05, 0 if sx > 0 else 180, 1.1, .005, sx)
        for a in (250, 285): engr.petal(sx * .05, -.26, a if sx > 0 else 180 - a, .13, .022, line=.006)
    engr.petal(0, -.24, 270, .16, .035, line=.007)
    for i in range(24): engr.ray(i * 15, .035, .10 if i % 2 else .13, .004)
    for i in range(12): a = math.radians(i * 30); engr.petal(math.sin(a) * .04, math.cos(a) * .04, 90 - i * 30, .13, .022, line=.005)
    secp = Pen(); sc = (0, .335); sr0, sr1 = .135, .215
    if sec:
        for r, w in ((sr1 - .006, .004), (sr1 - .028, .0035), (sr0 + .006, .0035)): secp.circ(r, w, sc)
        for i in range(60): secp.ray(i * 6, sr1 - .028, sr1 - .006, .0035 if i % 5 else .008, sc)
        for i in range(12):
            t = math.radians(i * 30); rr = (sr0 + sr1) / 2 - .010; secp.text(str(i * 5 or 60), sc[0] + math.sin(t) * rr, sc[1] + math.cos(t) * rr, .052, rot=i * 30)
    sg = Pen(); sg.text(sign, 0, -.955, .075, SCRIPT)
    ink = p.arr() * ring(ri, ro); e = engr.arr() * (R < ri); si = secp.arr(); sgn = sg.arr()
    bd, br = brass_coat(seed, .75); sd, sr = silver_coat(seed + 9)
    matt = (R < ri - .02) * (1.0 if not sec else 1 - ring(0, sr1 + .004, sc))
    g = noise(seed + 5, 1000, 2, gain=.8)
    keep = 1 - ss(blur((e > .3).astype(np.float32), 5), .02, .12)
    d = mix(bd, bd * .78 * (.7 + .6 * g)[..., None], matt * keep); r = mix(br, .42 + .25 * g, matt * keep)
    silv = ring(ri, ro) + (ring(sr0, sr1, sc) if sec else 0) + (ring(0, sr0 - .004, sc) * 0 if sec else 0)
    silv = np.clip(silv, 0, 1); d = mix(d, sd, silv); r = mix(r, sr, silv)
    chip = ss(noise(seed + 6, 120, 4), .18, .28)
    inkm = np.clip(ink + si + sgn * .95, 0, 1) * (.35 + .65 * chip)
    # dirt where parts meet
    edge = sum(np.exp(-np.abs(R - q) / .012) for q in (ri, ro)) + (np.exp(-np.abs(np.sqrt((X - sc[0]) ** 2 + (Y - sc[1]) ** 2) - sr1) / .008) if sec else 0)
    dirt = np.clip(edge * .55 + e * .8 + ss(np.maximum(abs(X), abs(Y)), .93, 1.0) * .5, 0, 1) * (.6 + .5 * noise(seed + 7, 10, 5))
    d = mix(d, col((.045, .03, .016)), np.clip(dirt, 0, .92)); r = mix(r, .7, dirt * .7)
    d = mix(d, col((.006, .0055, .005)), inkm); r = mix(r, .45, inkm)
    met = np.clip(1 - inkm * 1.0 - dirt * .6 - silv * .62, 0, 1)
    h = -.0012 * inkm - .0016 * e + .00030 * matt * keep * (g - .5) * 2 + .00010 * noise(seed + 8, 200, 3)
    # date square and winding holes
    ap = Pen(); ap.poly([(-.05, -.40), (.05, -.40), (.05, -.32), (-.05, -.32)]) if not mock else ap.poly([(q_ * math.sin(math.radians(t_)), q_ * math.cos(math.radians(t_))) for q_, rg_ in ((.385, range(-34, 35, 2)), (.295, range(34, -35, -2))) for t_ in rg_])
    for sx in (-1, 1): ap.disc(.028, (sx * .30, -.10))
    apm = ap.arr(); al = Pen()
    if not mock: al.text('23' if seed % 2 else '14', 0, -.36, .07)
    fr = Pen()
    for sx in (-1, 1): fr.circ(.045, .008, (sx * .30, -.10)); fr.circ(.060, .005, (sx * .30, -.10))
    f = fr.arr(); d = mix(d, col(BRASSD) * .5, f * .7); h -= .001 * f
    d = mix(d, col((.012, .009, .007)), apm); met = met * (1 - apm); r = mix(r, .8, apm)
    if not mock:
        dsk = ss(np.maximum(abs(X) / .043, abs(Y + .36) / .033), 1.02, .98) if False else ((abs(X) < .043) & (abs(Y + .36) < .034)).astype(np.float32)
        d = mix(d, sd * .8, dsk); d = mix(d, col((.015, .013, .012)), al.arr() * dsk); met = mix(met, .8, dsk); r = mix(r, .45, dsk)
    save(name, d, r, met, h)


def lantern():
    p = Pen(); chapter(p, .55, .985, hands=1)
    e = Pen()
    for i in range(6):  # tulips and leaves on the centre plate
        a = i * 60; t = math.radians(90 - a); x, y = math.cos(t) * .20, math.sin(t) * .20
        e.petal(x, y, 90 - a, .26, .05, line=.009); e.petal(x, y, 90 - a + 26, .22, .035, line=.008); e.petal(x, y, 90 - a - 26, .22, .035, line=.008)
        e.line([(0, 0), (x, y)], .009)
        t2 = math.radians(60 - a); e.spiral(math.cos(t2) * .31, math.sin(t2) * .31, .075, 60 - a, 1.2, .007, 1 if i % 2 else -1)
    for r in (.12, .14, .52): e.circ(r, .006)
    bd, br = brass_coat(71, .8); sd, sr = silver_coat(75, .95)
    sil = ring(.55, 1.0); d = mix(bd, sd, sil * .85); r = mix(br, sr, sil)
    ink = p.arr() * (.35 + .65 * ss(noise(77, 100, 4), .20, .30)) * sil; en = e.arr() * (R < .55)
    dirt = np.clip(np.exp(-abs(R - .55) / .02) * .8 + en, 0, 1) * .9
    d = mix(d, col((.04, .026, .014)), dirt); d = mix(d, col((.006, .0055, .005)), ink)
    save('lantern', d, mix(mix(r, .7, dirt * .6), .45, ink), np.clip(1 - ink - dirt * .6 - sil * .55, 0, 1), -.0018 * (ink + en) + .0002 * noise(78, 60, 5))


def cracks(seed, cells=26, w=.02, n=N, jitter=.95):
    """craquelure: distance to voronoi borders on a jittered grid, warped"""
    r = np.random.default_rng(seed); g = cells
    P = r.random((g + 4, g + 4, 2)) * jitter + (1 - jitter) / 2
    wx = (noise(seed + 1, 8, 5, n) - .5) * 1.6; wy = (noise(seed + 2, 8, 5, n) - .5) * 1.6
    yy_, xx_ = np.mgrid[0:n, 0:n].astype(np.float32); u = xx_ / n * g + wx; v = yy_ / n * g + wy
    iu = np.floor(u).astype(int); iv = np.floor(v).astype(int); d1 = np.full((n, n), 9, np.float32); d2 = d1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            ju = np.clip(iu + a, -1, g + 1) + 1; jv = np.clip(iv + b, -1, g + 1) + 1
            q = P[jv, ju]; d = np.hypot(iu + a + q[..., 0] - u, iv + b + q[..., 1] - v).astype(np.float32)
            d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return 1 - ss(d2 - d1, w * .3, w)


def paint_white(seed, base=(.74, .69, .56), yell=(.52, .41, .24), cr=30, amt=.5):
    n = noise(seed, 3, 7); f = noise(seed + 1, 30, 6); c = cracks(seed + 3, cr, .035) * ss(noise(seed + 4, 3, 4), .40, .62)
    d = mix(col(base), col(yell), ss(n, .4, .72) * amt); d *= (.93 + .14 * f)[..., None]
    d = mix(d, col((.22, .15, .08)), ss(noise(seed + 5, 70, 4), .68, .8) * .4)
    d = mix(d, col((.14, .10, .06)), c * .55)
    return d, .32 + .2 * f + .1 * n, c


def english():
    p = Pen(); p.circ(.90, .006); p.circ(.855, .006)
    for i in range(60): p.ray(i * 6, .855, .90, .006 if i % 5 else .022)
    for i in range(12): p.roman(ROM[i], i * 30, .575, .825, wide=.58 if len(ROM[i]) > 3 else .66, thick=.195, thin=.04)
    p.text('EDW. HOLLIN', 0, .36, .10, FELL, track=.012); p.text('Ludlow', 0, .255, .105, SCRIPT)
    d, r, c = paint_white(101, amt=.8); rim = ss(R, .86, 1.0)
    d = mix(d, col((.26, .17, .085)), rim * .55 * (.5 + noise(108, 6, 5)))
    # brown bloom round the hands arbor and the winding hole
    d = mix(d, col((.30, .21, .11)), np.exp(-(R / .06) ** 2) * .6)
    ink = p.arr() * (.55 + .45 * ss(noise(107, 90, 4), .15, .24)); wh = ring(0, .024, (.0, -.30)); wr = ring(.024, .040, (0, -.30))
    d = mix(d, col((.014, .013, .013)), ink); d = mix(d, col(BRASS) * .7, wr); d = mix(d, col((.01, .008, .006)), wh)
    save('english', d, mix(r, .38, ink), wr, -.0006 * c + .0002 * ink)


def regulator():
    p = Pen(); p.circ(.935, .0045); p.circ(.895, .0045)
    for i in range(60): p.ray(i * 6, .895, .935, .0045 if i % 5 else .013)
    for i in range(12): p.roman(ROM[i], i * 30, .625, .86, wide=.56 if len(ROM[i]) > 3 else .62, thick=.17, thin=.032)
    n = noise(131, 3, 6); d = mix(col((.80, .79, .74)), col((.66, .62, .52)), ss(n, .45, .75) * .5)
    # hairlines in enamel
    h = Pen(); r = np.random.default_rng(5)
    for a0, r0 in ((200, .95), (215, .93), (62, .96)):
        t = math.radians(a0); x, y = math.cos(t) * r0, math.sin(t) * r0; pts = [(x, y)]; b = t + math.pi + r.normal() * .5
        for i in range(26): b += r.normal() * .22; x += math.cos(b) * .02; y += math.sin(b) * .02; pts.append((x, y))
        h.line(pts, .0022)
    hl = h.arr(); step = np.exp(-abs(R - .55) / .006); ink = p.arr()
    d = mix(d, col((.20, .17, .13)), hl * .8 + step * .35); d = mix(d, col((.010, .010, .011)), ink)
    for c in ((-.0, -.30),):
        wh = ring(0, .035, c); wr = ring(.035, .055, c); d = mix(d, col(BRASS), wr); d = mix(d, col((.01, .008, .006)), wh)
    save('regulator', d, .10 + .05 * n + .1 * ink, wr, -.004 * ss(-R, -.555, -.545))


def pocket():
    p = Pen(); sc = (0, -.44); sr = .285
    p.circ(.955, .0045); p.circ(.905, .0045)
    for i in range(60): p.ray(i * 6, .905, .955, .0048 if i % 5 else .016)
    for i in range(12):
        if i != 6: p.roman(ROM[i], i * 30, .625, .865, wide=.54 if len(ROM[i]) > 3 else .62, thick=.19, thin=.032)
    q = Pen(); q.circ(sr - .012, .004, sc); q.circ(sr - .042, .004, sc)
    for i in range(60): q.ray(i * 6, sr - .042, sr - .012, .0035 if i % 5 else .010, sc)
    for i in range(6): t = math.radians(i * 60); rr = sr - .085; q.text(str(i * 10 or 60), sc[0] + math.sin(t) * rr, sc[1] + math.cos(t) * rr, .075, rot=0)
    p.text('41865', 0, .34, .072, FELLI, track=.006)
    rs_ = np.sqrt((X - sc[0]) ** 2 + (Y - sc[1]) ** 2)
    n = noise(141, 3, 6); f = noise(142, 90, 4)
    d = mix(col((.82, .81, .765)), col((.68, .64, .55)), ss(n, .42, .75) * .45); d *= (.985 + .03 * f)[..., None]
    h = Pen(); r = np.random.default_rng(11)
    for a0, r0, k in ((128, .98, 40), (140, .98, 30), (-30, .97, 34), (20, .30, 14)):
        t = math.radians(a0); x, y = math.cos(t) * r0, math.sin(t) * r0; pts = [(x, y)]; b = t + math.pi + r.normal() * .5
        for i in range(k): b += r.normal() * .16; x += math.cos(b) * .02; y += math.sin(b) * .02; pts.append((x, y))
        for i in range(len(pts) - 1): h.line(pts[i:i + 2], .0030 * (1 - i / len(pts)) + .0008)
    hl = h.arr(); step = np.exp(-abs(rs_ - sr) / .005); ink = np.clip(p.arr() * (rs_ > sr) + q.arr(), 0, 1)
    d = mix(d, col((.25, .20, .14)), np.clip(hl * .8 + step * .3 + np.exp(-(R / .035) ** 2) * .4, 0, 1)); d = mix(d, col((.009, .009, .011)), ink)
    sp = ss(noise(147, 220, 2), .80, .87); d = mix(d, col((.2, .15, .1)), sp * .5)
    save('pocket', d, .08 + .05 * n + .06 * ink, 0 * R, .006 * ss(rs_, sr - .006, sr + .006) + .00025 * ink, tag='')


def craq_lacquer(seed, cells):
    c = cracks(seed, cells, .06); c2 = cracks(seed + 20, cells * 3, .07) * ss(noise(seed + 9, 4, 4), .45, .6)
    k = np.clip(c + c2 * .6, 0, 1); n = noise(seed + 10, 3, 7); f = noise(seed + 11, 40, 5)
    d = mix(col((.0075, .0068, .006)), col((.030, .020, .012)), ss(n, .4, .7)); d = mix(d, col((.055, .038, .022)), k * .75)
    d = mix(d, col((.075, .034, .017)), ss(f * .6 + n * .4, .64, .72) * .5)   # rubbed through to the red-brown ground
    return d, .20 + .22 * f + .25 * k, k


GILT = (.66, .42, .13)


def gild(d, r, m, seed):
    w = (.30 + .70 * ss(noise(seed, 60, 5), .27, .42)); m = m * w; g = noise(seed + 1, 30, 5)
    gd = col(GILT) * (.65 + .6 * g)[..., None]
    return mix(d, gd, m), mix(r, .30 + .2 * g, m), np.clip(m, 0, 1)


def tavern():
    p = Pen(); p.circ(.965, .006); p.circ(.80, .005); p.circ(.765, .005); p.circ(.46, .004)
    for i in range(60): p.ray(i * 6, .765, .80, .006 if i % 5 else .018)
    for i in range(12):
        p.roman(ROM[i], i * 30, .50, .735, wide=.62 if len(ROM[i]) > 3 else .72, thick=.2, thin=.045); t = math.radians(i * 30); p.text(str(i * 5 or 60), math.sin(t) * .88, math.cos(t) * .88, .15, rot=i * 30)
    for i in range(8): a = math.radians(i * 45); p.petal(math.sin(a) * .07, math.cos(a) * .07, 90 - i * 45, .12, .018)
    d, r, k = craq_lacquer(161, 34); d, r, m = gild(d, r, p.arr(), 170)
    save('tavern', d, r, m * .95, -.0009 * k + .0004 * m)
    # trunk door panel: chinoiserie of my own. drawn 0.22 x 0.44 stretched to the square
    q = Pen(); L = lambda pts, w=.008: q.line(pts, w)
    for a, w in ((.93, .016), (.86, .006)): L([(-a, -a), (a, -a), (a, a), (-a, a), (-a, -a)], w)
    def pag(x, y, s, n):
        for i in range(n):
            w = s * (1 - i * .2); z = y + i * s * .40
            q.poly([(x - w * .5, z), (x + w * .5, z), (x + w * .5, z + s * .03), (x - w * .5, z + s * .03)])
            for u in (-.45, -.15, .15, .45): L([(x + u * w, z), (x + u * w, z + s * .24)], .010)
            c = [(x - w * .85, z + s * .29), (x - w * .5, z + s * .24), (x + w * .5, z + s * .24), (x + w * .85, z + s * .29), (x + w * .3, z + s * .40), (x - w * .3, z + s * .40)]; q.poly(c)
        L([(x, y + n * s * .4), (x, y + n * s * .4 + s * .2)], .012)
    pag(-.30, -.28, .5, 3); pag(.52, -.42, .3, 2)
    r_ = np.random.default_rng(8)
    x, y = .35, -.40; pts = [(x, y)]
    for i in range(16): x += .012 * r_.normal() - .008; y += .06; pts.append((x, y))
    for i in range(15): L(pts[i:i + 2], .03 - .0014 * i)
    for i in range(5, 16):
        bx, by = pts[i]
        for sx in (-1, 1):
            w = .10 + .20 * math.sin(math.pi * (i - 4) / 12); L([(bx, by), (bx + sx * w * .6, by + .05), (bx + sx * w, by - .01)], .006)
            for j in range(4):
                u = w * (.35 + .22 * j); dl = .10 + .16 * u / .3; L([(bx + sx * u, by + .03), (bx + sx * (u + .015), by + .03 - dl)], .004)
                for q_ in range(3): q.petal(bx + sx * (u + .005 * q_), by + .02 - dl * q_ / 3, 270 + sx * 35 * (1 if q_ % 2 else -1), .05, .008)
    for i in range(5): yb = -.55 - i * .055; L([(t_ / 10 - .75, yb + .012 * math.sin(t_ * 2.1 + i * 2)) for t_ in range(16)], .006)
    for bx, by, s in ((-.55, .62, .10), (-.35, .72, .08), (.02, .66, .07)): L([(bx - s, by + s * .5), (bx, by), (bx + s, by + s * .55)], .012)
    for i in range(26): bx = r_.uniform(-.75, .75); q.petal(bx, -.47 + r_.uniform(-.03, .03), r_.uniform(60, 120), .08, .008)
    d, r, k = craq_lacquer(181, 22); d, r, m = gild(d, r, q.arr(), 190); save('tavern', d, r, m * .95, -.0009 * k + .0008 * m, tag='panel_')
    d, r, k = craq_lacquer(201, 40); save('tavern', d, r, 0 * R, -.0009 * k, tag='plain_')


def rose(d, cx, cy, s, seed, hue=(.42, .05, .045)):
    r = np.random.default_rng(seed); im = Image.fromarray(np.uint8(np.clip(d, 0, 1) ** (1 / 2.2) * 255)); dr = ImageDraw.Draw(im, 'RGBA')
    g = lambda c, a=255: tuple(int(max(0, min(1, q)) ** (1 / 2.2) * 255) for q in c) + (a,)
    P = lambda x, y: ((x + 1) / 2 * N, (1 - y) / 2 * N)
    def pet(x, y, a, l, w, c, al=235):
        L = []; Q = []; e = (math.cos(a), math.sin(a))
        for i in range(12): k = i / 11; b = math.sin(math.pi * k ** .8) * w; L.append(P(x + e[0] * l * k - e[1] * b, y + e[1] * l * k + e[0] * b)); Q.append(P(x + e[0] * l * k + e[1] * b, y + e[1] * l * k - e[0] * b))
        dr.polygon(L + Q[::-1], fill=g(c, al))
    for i in range(9):
        a = i * .7 + r.normal() * .15; pet(cx + math.cos(a) * s * .7, cy + math.sin(a) * s * .7, a, s * 1.25, s * .30, (.07 + r.random() * .05, .11 + r.random() * .04, .04));
        pet(cx + math.cos(a) * s * .7, cy + math.sin(a) * s * .7, a + .06, s * 1.1, s * .06, (.17, .22, .08), 160)
    for k, (rr, nn) in enumerate(((1., 8), (.75, 7), (.5, 6), (.28, 4))):
        for i in range(nn):
            a = i / nn * 6.283 + k * .5; v = .65 + .5 * (math.sin(a + .8) * .5 + .5) + k * .12
            x, y = cx + math.cos(a) * s * rr * .62, cy + math.sin(a) * s * rr * .62; q = s * .42 * (.6 + rr * .4)
            dr.ellipse([*P(x - q, y + q), *P(x + q, y - q)], fill=g([c * v for c in hue], 225)); dr.arc([*P(x - q, y + q), *P(x + q, y - q)], 200, 340, fill=g((.62, .33, .28), 150), width=5)
    q = s * .2; dr.ellipse([*P(cx - q, cy + q), *P(cx + q, cy - q)], fill=g((.16, .02, .02)))
    return (A(im, np.float32) / 255) ** 2.2


def oak():
    """square 12 inch painted dial; the arch above is a second picture"""
    p = Pen(); p.circ(.93, .004); p.circ(.888, .004)
    for i in range(60): p.ray(i * 6, .888, .93, .004 if i % 5 else .012)
    for i in range(12): p.roman(ROM[i], i * 30, .63, .86, wide=.58 if len(ROM[i]) > 3 else .66, thick=.19, thin=.035)
    for i in range(12):
        if i % 3 == 0: pass
    sc = (0, .33); p.circ(.165, .004, sc); p.circ(.14, .0035, sc)
    for i in range(60): p.ray(i * 6, .14, .165, .0035 if i % 5 else .009, sc)
    for i in range(4): t = math.radians(i * 90); p.text(str(i * 15 or 60), sc[0] + math.sin(t) * .11, sc[1] + math.cos(t) * .11, .05)
    p.text('Jas. Pellow', 0, -.27, .125, SCRIPT); p.text('Bodmin', 0, -.39, .10, SCRIPT)
    d, r, c = paint_white(211, base=(.76, .74, .66), yell=(.56, .48, .33), cr=20, amt=.6)
    for i, (sx, sy) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
        d = rose(d, sx * .815, sy * .815, .062, 220 + i); d = rose(d, sx * .90, sy * .70, .035, 230 + i, (.35, .22, .06)); d = rose(d, sx * .70, sy * .90, .035, 240 + i, (.10, .13, .26))
    lum = d.mean(-1, keepdims=True); d = d * .74 + lum * .26 * A((1.04, 1., .90)); g = Pen()
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.line([(sx * .97, sy * .50), (sx * .97, sy * .97), (sx * .50, sy * .97)], .010); g.spiral(sx * .93, sy * .52, .035, 0, 1.2, .006, 1, leaf=False); g.spiral(sx * .52, sy * .93, .035, 0, 1.2, .006, 1, leaf=False)
    dirt = c * .5 + .35 * ss(np.maximum(abs(X), abs(Y)), .9, 1.0); d = mix(d, col((.16, .11, .06)), np.clip(dirt * .8, 0, 1))
    d, r, m = gild(d, r, g.arr(), 250); ink = p.arr() * (.6 + .4 * ss(noise(251, 90, 4), .17, .26)); d = mix(d, col((.016, .014, .013)), ink)
    for sx in (-1, 1): d = mix(d, col((.01, .008, .006)), ring(0, .026, (sx * .33, -.03))); d = mix(d, col(BRASS) * .6, ring(.026, .036, (sx * .33, -.03)))
    save('oak', d, r, m * .9, -.0006 * c + .0003 * ink)


def skeleton():
    p = Pen(); chapter(p, .62, .985, minnum=True, fleur=False); sd, r = silver_coat(261, .55); ink = p.arr()
    d = mix(sd, col((.012, .011, .011)), ink); save('skeleton', d, mix(r, .45, ink), np.clip(.42 - ink, 0, 1), -.0015 * ink)


# ---------------------------------------------------------------- cast spandrel relief
def spandrel(name, cherub=True):
    n = 420; U = .66; h = np.zeros((n, n), np.float32); yy_, xx_ = np.mgrid[0:n, 0:n]; px = (xx_ + .5) / n * U; py = (yy_ + .5) / n * U

    def stamp(x, y, rad, ht, base=0):
        nonlocal h
        i0, i1 = max(0, int((x - rad) / U * n)), min(n, int((x + rad) / U * n) + 2); j0, j1 = max(0, int((y - rad) / U * n)), min(n, int((y + rad) / U * n) + 2)
        if i1 <= i0 or j1 <= j0: return
        q = 1 - ((px[j0:j1, i0:i1] - x) ** 2 + (py[j0:j1, i0:i1] - y) ** 2) / rad ** 2
        h[j0:j1, i0:i1] = np.maximum(h[j0:j1, i0:i1], np.where(q > 0, base + ht * np.sqrt(np.maximum(q, 0)), 0))

    def both(f):
        f(lambda x, y: (x, y)); f(lambda x, y: (y, x))

    def spir(m, x, y, r, a0, turns, w, sg, ht):
        for i in range(150):
            t = i / 149; a = a0 + sg * t * turns * 6.283; q = r * (1 - t) ** .85; stamp(*m(x + q * math.cos(a), y + q * math.sin(a)), w * 1.35 * (1.1 - .5 * t), ht * (1 - .3 * t))
        stamp(*m(x, y), w * 1.9, ht * 1.15)

    def leaf(m, x, y, a, l, w, ht):
        w *= 1.25; l *= 1.12
        for k in range(-3, 4):
            for i in range(34):
                t = i / 33; b = a + k * .20 * (1 - t * .3); wd = w * (.35 + .65 * math.sin(math.pi * min(1, t * .9 + .1))); stamp(*m(x + l * t * (1 - abs(k) * .13) * math.cos(b), y + l * t * (1 - abs(k) * .13) * math.sin(b)), wd * .46, ht * (.6 + .4 * math.sin(math.pi * t)) * (1 - abs(k) * .12))

    def half(m):
        spir(m, .27, .085, .062, 2.6, 1.5, .012, -1, .022); spir(m, .42, .066, .046, 3.0, 1.4, .010, 1, .018); spir(m, .53, .050, .030, 2.8, 1.3, .008, -1, .014)
        leaf(m, .17, .07, .10, .17, .030, .020); leaf(m, .32, .05, .35, .14, .024, .016); leaf(m, .44, .045, .05, .16, .02, .014)
        leaf(m, .28, .14, .55, .10, .022, .016); leaf(m, .20, .05, .02, .14, .026, .017); leaf(m, .36, .10, .30, .11, .020, .015); leaf(m, .47, .075, .05, .09, .016, .013); leaf(m, .13, .035, -.05, .10, .020, .015)
        for q in (.12, .20, .28, .36, .44, .52): stamp(*m(q, .042), .017, .013)
        for i in range(60): t = i / 59; stamp(*m(.05 + t * .56, .030 + .012 * math.sin(t * 9)), .010 * (1.1 - .6 * t), .014)
    both(half)
    if cherub:
        c = .165
        for m in (lambda x, y: (x, y), lambda x, y: (y, x)):
            for j in range(5): leaf(m, c + .02, c - .03, -.55 + j * .27, .15 - j * .014, .020, .018)
        stamp(c, c, .058, .050); e = .7071
        q = lambda u, v: (c + (u - v) * e, c + (u + v) * e)   # v along the diagonal towards the centre... feet inward
        for s_ in (-1, 1): stamp(*q(s_ * .021, .004), .015, .012, .038); stamp(*q(s_ * .030, .034), .016, .014, .034); stamp(*q(s_ * .044, .018), .014, .012, .030)
        stamp(*q(0, -.006), .009, .013, .043); stamp(*q(0, -.022), .010, .008, .040); stamp(*q(0, .042), .018, .014, .034)
    else:
        for a in (0.2, .5, .785, 1.07, 1.37): leaf(lambda x, y: (x, y), .07, .07, a, .20 if abs(a - .785) > .1 else .26, .032, .026)
        stamp(.11, .11, .034, .035)
    # broken casting surface
    q = Image.fromarray(np.uint8(np.clip(h / .07, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(1.1)); h = A(q, np.float32) / 255 * .07
    os.makedirs(f'{T}/clk_{name}', exist_ok=True); np.save(f'{T}/clk_{name}/spandrel.npy', h)


# ---------------------------------------------------------------- woods, graded to old varnish
def lin(path, n=N):
    a = A(Image.open(path).convert('RGB').resize((n, n), Image.LANCZOS), np.float32) / 255; return a ** 2.2


def grade(a, dark, light, gamma=1.):
    l = a.mean(-1); lo, hi = np.percentile(l, (1, 99)); t = np.clip((l - lo) / (hi - lo), 0, 1) ** gamma
    return mix(col(dark), col(light), t), t


def sample(a, u, v):
    n = a.shape[0]; u = (u % 1) * n; v = (v % 1) * n; i = u.astype(int) % n; j = v.astype(int) % n; f = (u - np.floor(u))[..., None]; g = (v - np.floor(v))[..., None]
    i2 = (i + 1) % n; j2 = (j + 1) % n
    return (a[j, i] * (1 - f) + a[j, i2] * f) * (1 - g) + (a[j2, i] * (1 - f) + a[j2, i2] * f) * g


def finish(name, d, t, seed, base=.24):
    """old polish: grime in the pores, scuffs, dull patches"""
    f = noise(seed, 8, 6); s = noise(seed + 1, 3, 6, stretch=1); streak = noise(seed + 2, 256, 3).T
    d = d * (.82 + .36 * s)[..., None]; d = mix(d, d * .45, ss(f, .60, .75) * .6)
    r = base + .22 * ss(s, .4, .7) + .10 * (1 - t) + .10 * f
    save(name, d, r, 0 * R, .0004 * t + .0002 * streak)


def wood(which):
    if which == 'walnut':     # straight grained walnut for mouldings and sides
        a = lin(f'{T}/walnut_veneer_02/walnut_veneer_02_diff_2k.jpg'); d, t = grade(a, (.028, .011, .004), (.215, .093, .030), 1.15); finish('w_walnut', d, t, 301)
    if which == 'burr':       # figured veneer: the same boards sampled through heavy domain warping, like cuts from a stump
        a = lin(f'{T}/european_walnut_veneer_05/european_walnut_veneer_05_diff_2k.jpg'); b = lin(f'{T}/walnut_veneer_02/walnut_veneer_02_diff_2k.jpg')
        n1 = noise(311, 3, 4) - .5; n2 = noise(312, 3, 4) - .5; n3 = noise(313, 9, 4) - .5; n4 = noise(314, 9, 4) - .5
        u = X * .30 + n1 * 1.15 + n3 * .22; v = Y * .30 + n2 * 1.15 + n4 * .22
        q = .55 * sample(a, u, v) / a.mean() + .45 * sample(b, v * .8 + .3, u * .8 + .1) / b.mean()
        d, t = grade(q, (.016, .0068, .0028), (.235, .112, .040), 1.2)
        e = noise(315, 70, 3); eyes = ss(e, .69, .78) * ss(noise(316, 5, 4), .45, .6); d = mix(d, col((.018, .007, .003)), eyes * .8)
        finish('w_burr', d, t, 321, .20)
    if which == 'mahog':
        a = lin(f'{T}/dark_wood/dark_wood_diff_2k.jpg'); d, t = grade(a, (.018, .0045, .0022), (.18, .052, .018), 1.0); finish('w_mahog', d, t, 331, .20)
    if which == 'oak':
        a = lin(f'{T}/oak_veneer_03/oak_veneer_03_diff_2k.jpg'); p = noise(341, 512, 2).T * .5 + noise(342, 300, 2).T * .5
        d, t = grade(a, (.040, .017, .006), (.175, .088, .032), 1.25); d = mix(d, col((.02, .009, .004)), ss(p, .6, .75) * .55); finish('w_oak', d, t, 343, .34)
    if which == 'ebon':
        a = lin(f'{T}/walnut_veneer_02/walnut_veneer_02_diff_2k.jpg'); d, t = grade(a, (.0055, .0045, .004), (.017, .012, .009)); finish('w_ebon', d, t, 351, .17)


def lid():
    """inside of the watch lid: maker's punches, case number and a worn presentation line"""
    p = Pen(); p.text('E. H.', 0, .30, .30, SCRIPT); p.text('from her Father', 0, .02, .235, SCRIPT); p.text('1859', 0, -.24, .19, SCRIPT); p.text('41865', 0, -.70, .085, FELL, track=.01)
    p.spiral(-.40, .30, .10, 0, 1.3, .010, 1); p.spiral(.40, .30, .10, 180, 1.3, .010, -1); p.circ(.86, .006); p.circ(.835, .004)
    q = Pen()
    for x, ch in ((-.17, 'M'), (0, 'S'), (.17, 'd')): q.poly([(x - .055, -.56), (x + .055, -.56), (x + .055, -.47), (x, -.44), (x - .055, -.47)]); q.text(ch, x, -.51, .085, v=0)
    n = noise(501, 3, 7); f = noise(502, 70, 5); ln = p.arr(); hm = q.arr(); t = np.clip(ss(R, .55, 1.0) * .8 + ss(n, .5, .72) * .5, 0, 1)
    d = mix(col((.80, .775, .73)), col((.50, .38, .24)), t * .75); d = mix(d, col((.20, .17, .20)), ss(R + n * .2, .98, 1.12) * .7); d = mix(d, col((.10, .08, .065)), np.clip(ln * .75 + hm * .25, 0, 1) + 0 * R)
    save('lid', d, .13 + .22 * t + .12 * f + .2 * ln, .97 - ln * .3, -.0022 * ln - .003 * hm + .00012 * noise(503, 300, 2))


def carriage():
    p = Pen(); c0 = (0, .22); 
    for r, w in ((.70, .006), (.655, .006)): p.circ(r, w, c0)
    for i in range(60): p.ray(i * 6, .655, .70, .006 if i % 5 else .018, c0)
    for i in range(12): p.roman(ROM[i], i * 30, .44, .625, wide=.60 if len(ROM[i]) > 3 else .68, thick=.18, thin=.035, c=c0)
    p.text('Lefroy & Son', 0, -.66, .12, SCRIPT); p.text('LONDON', 0, -.80, .07, FELL, track=.02); n = noise(511, 3, 6)
    d = mix(col((.80, .785, .73)), col((.64, .59, .48)), ss(n, .45, .75) * .5); d = mix(d, col((.011, .010, .012)), p.arr()); save('carriage', d, .10 + .06 * n, 0 * R, .0002 * p.arr())


def shield():
    """painted wooden wall clock front: chalky ground, flowers in the arch and corners"""
    p = Pen(); c0 = (0, -.31)
    for r, w in ((.62, .008), (.56, .006)): p.circ(r, w, c0)
    for i in range(60): p.ray(i * 6, .56, .62, .007 if i % 5 else .022, c0)
    for i in range(12): p.roman(ROM[i], i * 30, .36, .53, wide=.62 if len(ROM[i]) > 3 else .74, thick=.21, thin=.05, c=c0)
    d, r, c = paint_white(521, base=(.66, .61, .47), yell=(.44, .32, .17), cr=16, amt=.8); r0 = np.hypot(X, Y + .31); field = ss(r0, .665, .675); g = noise(527, 6, 6)
    d = mix(d, col((.085, .125, .105)) * (.75 + .6 * g)[..., None], field)
    for i, (x, y, s, h) in enumerate(((-.30, .66, .10, (.42, .06, .045)), (.06, .74, .12, (.50, .30, .10)), (.38, .62, .10, (.42, .06, .045)), (-.52, .47, .055, (.16, .18, .34)), (.56, .44, .055, (.16, .18, .34)), (-.68, -.86, .062, (.42, .06, .045)), (.68, -.86, .062, (.42, .06, .045)), (-.70, .22, .050, (.5, .30, .1)), (.70, .22, .050, (.5, .30, .1)))): d = rose(d, x, y, s, 530 + i, h)
    lum = d.mean(-1, keepdims=True); d = (d * .62 + lum * .38) * A((.92, .82, .62)); f2 = noise(545, 24, 6); chip = np.clip(ss(f2 * .55 + noise(546, 4, 4) * .45, .635, .655) + ss(np.maximum(np.abs(X) / .84, np.abs(Y)) + (f2 - .5) * .35, .985, 1.02) * .9, 0, 1); d = mix(d, d * .82, c * .6 * field); d = mix(d, col((.115, .066, .034)) * (.7 + .6 * f2)[..., None], chip); ink = p.arr() * (.5 + .5 * ss(noise(547, 80, 4), .28, .38)) * (1 - field); d = mix(d, col((.018, .015, .013)), ink)
    d = mix(d, col((.06, .04, .025)), ss(noise(548, 3, 6), .5, .8) * .45); save('shield', d, .48 + .2 * f2 + .1 * chip, 0 * R, -.0006 * c - .0012 * chip + .0003 * ink)


J = dict(hooded=lambda: brass_dial('hooded', 67, .60, .90, sec=False, sign='Wm. Tregarth  London'), ebony=lambda: brass_dial('ebony', 54, .66, .90, sec=False, sign='Josh. Penhale  London'), lid=lid, carriage=carriage, shield=shield, walnut=lambda: (brass_dial('walnut', 11), spandrel('walnut')), bracket=lambda: (brass_dial('bracket', 32, .575, .90, sec=False, mock=True, sign='Danl. Ashcombe  London'), spandrel('bracket', False)),
         lantern=lantern, english=english, regulator=regulator, pocket=pocket, tavern=tavern, oak=oak, skeleton=skeleton,
         w_walnut=lambda: wood('walnut'), w_burr=lambda: wood('burr'), w_mahog=lambda: wood('mahog'), w_oak=lambda: wood('oak'), w_ebon=lambda: wood('ebon'))


def run(k):
    J[k](); print('done', k, flush=True)


if __name__ == '__main__':
    ks = sys.argv[1:] or list(J)
    with Pool(8) as p: p.map(run, ks, chunksize=1)
    d = '/root/work/alice/out/clocks/dials'; fs = sorted(os.listdir(d)); fs = [f for f in fs if f != 'sheet.jpg']
    c = 6; sh = Image.new('RGB', (c * 400, math.ceil(len(fs) / c) * 400))
    for i, f in enumerate(fs): sh.paste(Image.open(f'{d}/{f}').resize((400, 400), Image.LANCZOS), (i % c * 400, i // c * 400))
    sh.save(f'{d}/../dials_sheet.jpg', quality=88)
