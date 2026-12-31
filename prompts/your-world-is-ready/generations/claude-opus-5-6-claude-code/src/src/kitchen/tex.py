"""Pictures that the kitchen needs, computed with numpy and Pillow, nothing from outside. Plain Python:  ./W -p -m 4 src/kitchen/tex.py [names]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = "/root/worlds"
T = ROOT + "/cache/kitchen/tex"
FONTS = ROOT + "/src/common/fonts/"
os.makedirs(T, exist_ok=True)


def font(n, s):
    return ImageFont.truetype(f"{FONTS}{n}.ttf", int(s))


def noise2(X, Y, seed=0):
    X, Y = X + seed * 13.7, Y + seed * 7.9
    i, j = np.floor(X).astype(np.int64), np.floor(Y).astype(np.int64)
    fx, fy = X - i, Y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(a, b):
        k = (a * 374761393 + b * 668265263 + seed * 974711) & 0xFFFFFFFF
        k = ((k ^ (k >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((k ^ (k >> 16)) & 0xFFFFFF) / 0xFFFFFF * 2 - 1
    return ((h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy).astype(np.float32)


def fbm(X, Y, o=4, seed=0, g=.5):
    s, a, n = 0, 1, 0
    for k in range(o):
        s = s + a * noise2(X * 2 ** k, Y * 2 ** k, seed + k)
        n += a
        a *= g
    return s / n


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(name, a, srgb=False):
    """a in 0..1. Heights and roughness in 16 bit"""
    a = np.clip(a, 0, 1)
    if a.ndim == 3:
        if srgb:
            a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
        Image.fromarray((a * 255 + np.random.RandomState(1).rand(*a.shape) * .999).clip(0, 255).astype(np.uint8)).save(f"{T}/{name}.png")
    else:
        Image.fromarray((a * 65535).astype(np.uint16)).save(f"{T}/{name}.png")
    print("made", name, a.shape, flush=True)


# ---------------------------------------------------------------- wood
def boards(W, H, ppm, cuts, seed, early, late, ring=.0032, deep=.35):
    """flat-sawn boards along x. cuts = joints across y in metres. Returns colour, height, earlywood mask, joint mask"""
    nx, ny = int(W * ppm), int(H * ppm)
    x, y = np.meshgrid((np.arange(nx) + .5) / ppm, (np.arange(ny) + .5) / ppm)
    col = np.zeros((ny, nx, 3), np.float32)
    hgt, joint, ear = np.zeros((ny, nx), np.float32), np.zeros((ny, nx), np.float32), np.zeros((ny, nx), np.float32)
    rs = np.random.RandomState(seed)
    for b, (y0, y1) in enumerate(zip(cuts, cuts[1:])):
        s = slice(int(y0 * ppm), int(y1 * ppm))
        X, Y = x[s], y[s] - y0
        w = y1 - y0
        c, d = rs.uniform(.1, .9) * w, rs.uniform(.012, .05)
        X = X + rs.uniform(0, 9)
        dep = d + .030 * noise2(X * 1.1, X * 0 + b, seed + b) + rs.uniform(-.03, .03) * X + .004 * noise2(X * 5, Y * 9, seed + 40 + b)
        cc = c + .02 * noise2(X * .8, X * 0 + 5.5, seed + 9 + b)
        r = np.sqrt((Y - cc) ** 2 + dep ** 2) + .0011 * fbm(X * 6, Y * 60, 3, seed + 20 + b)
        kn = [(rs.uniform(0, W), rs.uniform(.2, .8) * w, rs.uniform(.004, .010)) for _ in range(rs.randint(0, 2))]
        kk = np.zeros_like(r)
        for kx, ky, kr in kn:
            q = np.sqrt(((X - X[0, 0] - kx) * .55) ** 2 + (Y - ky) ** 2)
            r = r + .010 * np.exp(-(q / (kr * 2.2)) ** 2)
            an = np.arctan2(Y - ky, (X - X[0, 0] - kx) * .55)
            qn = q * (1 + .16 * noise2(an * 1.3 + kx * 50, an * 0, seed + 5) + .08 * noise2(X * 900, Y * 900, seed + 6))
            kk = np.maximum(kk, ss(kr * 1.15, kr * .75, qn) * (.55 + .30 * np.sin(qn / kr * 17) + .15 * noise2(an * 7, qn * 900, seed + 7)))
        rw = ring * (1 + .35 * noise2(r * 45, r * 0 + b, seed + 3))
        ph = np.mod(r / rw, 1)
        lw = ph ** 2.6 * ss(1.0, .93, ph)
        fib = fbm(X * 30, Y * 1500, 3, seed + 60 + b)
        fib2 = noise2(X * 9, Y * 420, seed + 70 + b)
        pore = ss(.50, .72, noise2(X * 210, Y * 3600, seed + 80 + b)) * ss(.75, .1, ph)
        tone = rs.uniform(.80, 1.14)
        m = np.clip(.12 + .75 * lw + .16 * fib + .12 * fib2, 0, 1)[..., None]
        a = (np.array(early) * (1 - m) + np.array(late) * m) * tone * (1 + .10 * noise2(X * 2, Y * 7, seed + 90 + b)[..., None])
        a = a * (1 - .55 * pore[..., None])
        a = a * (1 - kk[..., None]) + np.array(late) * .42 * kk[..., None]
        col[s] = a
        hgt[s] = .5 + .14 * lw - deep * pore + .05 * fib
        ear[s] = 1 - lw
        e = np.minimum(Y, w - Y)
        g = ss(.0012, .0002, e + .0003 * noise2(X * 60, Y * 0 + b, seed + 33))
        joint[s] = np.maximum(joint[s], g)
    return x, y, col, hgt, ear, joint


def table():
    W, H, ppm = 1.4, .84, 2600
    cuts = [0, .118, .262, .391, .548, .672, .84]
    x, y, c, h, ear, j = boards(W, H, ppm, cuts, 5, (.215, .105, .046), (.070, .027, .0105), deep=.11)          # pores: at .35 each one was a white line against the window
    rs = np.random.RandomState(8)
    r = .27 + .10 * fbm(x * 5, y * 5, 5, 3) + .05 * (1 - ear)
    # varnish rubbed off where her arms lie, along the front edge and in patches
    wear = ss(.10, .42, np.exp(-((y - .10) / .13) ** 2) * np.exp(-((x - .68) / .42) ** 2) * .9 + .55 * fbm(x * 4, y * 6, 5, 21) - .05)
    wear = np.maximum(wear, ss(.012, .001, y + .006 * fbm(x * 20, y * 20, 3, 77)))
    pale = c * .55 + c.mean((0, 1)) * .85 * np.array([1.05, 1.0, .92])
    c = c * (1 - .62 * wear[..., None]) + pale * .62 * wear[..., None]
    r = r + .25 * wear
    # rings of cups: white haze rings and dark ones
    for k in range(17):
        cx, cy, R = rs.uniform(.08, 1.32), rs.uniform(.08, .76), rs.choice([.036, .040, .044, .031])
        a = np.arctan2(y - cy, x - cx)
        d = np.abs(np.hypot(x - cx, y - cy) - R + .0008 * noise2(a * 3 + k, a * 0, 5 + k))
        m = ss(.0021, .0006, d) * ss(-.35, .45, noise2(a * 1.4 + k * 3, a * 0 + k, 50 + k)) * rs.uniform(.25, .8)
        m = m * (.6 + .4 * noise2(x * 300, y * 300, k))
        if rs.rand() < .45:
            c = c * (1 - .30 * m[..., None]) + np.array([.34, .27, .20]) * .30 * m[..., None]
            r = r + .12 * m
        else:
            c = c * (1 - .60 * m[..., None])
    # spots of fat, dull patches
    sp = ss(.30, .55, fbm(x * 9, y * 9, 5, 31))
    r = r - .09 * sp
    dull = ss(.25, .5, fbm(x * 14 + 3, y * 14, 4, 35))
    r = r + .11 * dull
    # scratches and cuts, drawn four times larger lines with Pillow
    im = Image.new("L", (x.shape[1], x.shape[0]), 0)
    dr = ImageDraw.Draw(im)
    for k in range(620):
        px, py, a = rs.uniform(0, W), rs.uniform(0, H), rs.normal(.2, .9)
        L = rs.exponential(.028) + .004
        n = 12
        bend = rs.normal(0, .5)
        pts = [((px + math.cos(a + bend * i / n) * L * i / n) * ppm, (py + math.sin(a + bend * i / n) * L * i / n) * ppm) for i in range(n)]
        dr.line(pts, fill=int(rs.uniform(40, 210)), width=1 if rs.rand() < .93 else 2)
    sc = np.asarray(im.filter(ImageFilter.GaussianBlur(.45)), np.float32) / 255
    c = c * (1 - .30 * sc[..., None]) + np.array([.30, .19, .11]) * .26 * sc[..., None]
    h = h - .8 * sc
    r = r + .2 * sc
    dn = np.zeros_like(h)
    for k in range(70):
        cx, cy, R = rs.uniform(0, W), rs.uniform(0, H), rs.uniform(.0012, .0045)
        s = np.s_[max(0, int((cy - .008) * ppm)):int((cy + .008) * ppm), max(0, int((cx - .008) * ppm)):int((cx + .008) * ppm)]
        dn[s] -= .9 * np.exp(-((np.hypot((x[s] - cx) * rs.uniform(.6, 1.6), y[s] - cy)) / R) ** 2)
    h = h + .5 * dn
    dirt = np.maximum(j, .8 * ss(.45, .7, fbm(x * 30, y * 90, 4, 61)) * ss(.02, .0, np.minimum.reduce([np.abs(y - q) for q in cuts[1:-1]])))
    c = c * (1 - .85 * j[..., None]) * (1 - .3 * dirt[..., None])
    h = h - .9 * j
    save("table2_col", c[::-1], True)
    save("table2_rgh", (r + .3 * j)[::-1])
    save("table2_hgt", (h * .4 + .5)[::-1])


# ---------------------------------------------------------------- glass of the screen: prints, wipes, dust
def screen():
    W, H, ppm = .345, .2155, 13000
    nx, ny = int(W * ppm), int(H * ppm)
    x, y = np.meshgrid((np.arange(nx) + .5) / ppm, (np.arange(ny) + .5) / ppm)
    rs = np.random.RandomState(3)
    a = np.clip(.10 + .10 * fbm(x * 40, y * 40, 5, 1), 0, 1)
    # a wipe with a sleeve: wide arcs
    for k in range(5):
        cx, cy, R = rs.uniform(0, W), rs.uniform(-.25, -.1), rs.uniform(.22, .36)
        d = np.hypot(x - cx, y - cy) - R
        a += .10 * np.exp(-(d / .016) ** 2) * (.5 + .5 * noise2(d * 1600, np.arctan2(y - cy, x - cx) * 6, 20 + k)) * ss(-.3, .5, noise2(x * 14, y * 14, 30 + k))
    spots = [(.030, .204, .3), (.318, .207, -.4), (.335, .195, -.9), (.012, .190, .7), (.262, .209, .1), (.075, .211, -.2), (.336, .118, 1.2), (.183, .155, .5), (.232, .058, -.3), (.103, .206, .2), (.33, .02, .6), (.292, .17, .3)]
    for k, (cx, cy, an) in enumerate(spots):
        s = np.s_[max(0, int((cy - .016) * ppm)):int((cy + .016) * ppm), max(0, int((cx - .016) * ppm)):int((cx + .016) * ppm)]
        X, Y = x[s] - cx, y[s] - cy
        u, v = X * math.cos(an) + Y * math.sin(an), -X * math.sin(an) + Y * math.cos(an)
        e = np.hypot(u / .0072, v / .0098)
        q = np.hypot(u - .001, (v + .0012) * .72) + .0009 * noise2(u * 180, v * 180, k) + .0016 * np.abs(u) * (v < 0) * 20 * .1
        rid = .5 + .5 * np.sin(q * 2 * math.pi / .00047 + 1.5 * noise2(u * 260, v * 260, k + 3))
        m = ss(1.0, .72, e + .18 * noise2(u * 300, v * 300, k + 8)) * (.35 + .65 * ss(-.4, .4, fbm(u * 240, v * 240, 3, k + 60)))
        a[s] = np.maximum(a[s], m * (.18 + .62 * ss(.35, .75, rid)) * rs.uniform(.55, 1.0))
        # the finger slid away a little
        a[s] += .16 * ss(1.1, .4, np.hypot(u / .007, (v + .006) / .012)) * (.5 + .5 * noise2(u * 2500, v * 60, k + 11)) * (k % 3 == 0)
    dust = np.zeros_like(a)
    im = Image.new("L", (nx, ny), 0)
    d = ImageDraw.Draw(im)
    for k in range(5200):
        px, py, r = rs.uniform(0, nx), rs.uniform(0, ny), rs.exponential(.42) + .35
        d.ellipse((px - r, py - r, px + r, py + r), fill=int(rs.uniform(60, 220)))
    for k in range(46):
        px, py, an, L, b = rs.uniform(0, nx), rs.uniform(0, ny), rs.uniform(0, 6.28), rs.uniform(10, 46), rs.normal(0, 1.6)
        d.line([(px + math.cos(an + b * i / 14) * L * i / 14, py + math.sin(an + b * i / 14) * L * i / 14) for i in range(15)], fill=int(rs.uniform(70, 170)), width=1)
    dust = np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255
    # three dried drops: ring with a clear middle
    for cx, cy, R in ((.055, .038, .0021), (.061, .031, .0011), (.274, .125, .0014)):
        q = np.hypot(x - cx, y - cy) / R
        a += .8 * np.exp(-((q - 1) / .13) ** 2) + .15 * (q < 1)
    save("screen_grease", a[::-1])
    save("screen_dust", dust[::-1])


# ---------------------------------------------------------------- printed things
def crumple(im, seed, amt=.10):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    x, y = np.meshgrid(np.arange(w) / w, np.arange(h) / w)
    a = a * (1 - amt * (.5 + .5 * fbm(x * 3, y * 3, 5, seed))[..., None]) * (1 - .03 * noise2(x * 300, y * 300, seed)[..., None])
    return a


def out(name, im, seed=1, amt=.10):
    Image.fromarray((crumple(im, seed, amt) * 255).clip(0, 255).astype(np.uint8)).save(f"{T}/{name}.png")
    print("made", name, im.size, flush=True)


def scribble(d, x, y, s, size, col, seed, f="Pacifico-Regular", w=None):
    rs = np.random.RandomState(seed)
    ft = font(f, size)
    for c in s:
        d.text((x, y + rs.normal(0, size * .035)), c, font=ft, fill=col)
        x += d.textlength(c, font=ft) * rs.uniform(.94, 1.02)
    return x


def prints():
    rs = np.random.RandomState(4)
    # clock face
    n = 1024
    im = Image.new("RGB", (n, n), (226, 219, 198))
    d = ImageDraw.Draw(im)
    for k in range(60):
        a = k * math.pi / 30
        r0 = .455 if k % 5 else .43
        d.line([(n / 2 + math.sin(a) * n * r0, n / 2 - math.cos(a) * n * r0), (n / 2 + math.sin(a) * n * .47, n / 2 - math.cos(a) * n * .47)], fill=(30, 28, 26), width=5 if k % 5 else 12)
    ft = font("Jost", 118)
    for k in range(1, 13):
        a = k * math.pi / 6
        d.text((n / 2 + math.sin(a) * n * .355, n / 2 - math.cos(a) * n * .355), str(k), font=ft, fill=(28, 26, 24), anchor="mm")
    d.text((n / 2, n * .67), "HOLLIS", font=font("Jost", 40), fill=(70, 60, 50), anchor="mm")
    out("clock", im, 3, .16)
    # shopping list
    im = Image.new("RGB", (620, 900), (240, 226, 140))
    d = ImageDraw.Draw(im)
    for k, s in enumerate(("cat food!!", "limes", "rice", "light bulbs", "call mom", "coffee")):
        x = scribble(d, 60 + rs.uniform(-8, 18), 70 + k * 128, s, 78, (38, 48, 96), k)
        if k in (1, 3):
            d.line([(48, 135 + k * 128), (x + 12, 122 + k * 128)], fill=(38, 48, 96), width=7)
    out("note_list", im, 5)
    im = Image.new("RGB", (600, 600), (236, 160, 150))
    d = ImageDraw.Draw(im)
    for k, s in enumerate(("super says", "NO heat", "til friday", "sorry :(")):
        scribble(d, 50, 50 + k * 122, s, 84, (40, 34, 40), 20 + k)
    out("note_pink", im, 6)
    # menu of a takeaway
    im = Image.new("RGB", (760, 1500), (238, 232, 218))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 760, 300), fill=(168, 34, 26))
    d.text((380, 110), "GOLDEN", font=font("AbrilFatface-Regular", 120), fill=(246, 214, 120), anchor="mm")
    d.text((380, 222), "NOODLE HOUSE", font=font("BarlowCondensed-SemiBold", 84), fill=(246, 214, 120), anchor="mm")
    y = 340
    for sec in ("SOUPS", "NOODLES", "RICE", "LUNCH"):
        d.text((50, y), sec, font=font("BarlowCondensed-SemiBold", 54), fill=(168, 34, 26))
        y += 64
        for k in range(6):
            w = rs.randint(180, 420)
            d.rectangle((50, y + 10, 50 + w, y + 20), fill=(90, 84, 78))
            d.rectangle((620, y + 10, 690, y + 20), fill=(90, 84, 78))
            y += 32
        y += 22
    out("menu", im, 7)
    # child's drawing of a cat on a windowsill
    im = Image.new("RGB", (900, 680), (238, 236, 228))
    d = ImageDraw.Draw(im)
    def wob(pts, col, w):
        q = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for i in range(12):
                q.append((x0 + (x1 - x0) * i / 12 + rs.normal(0, 2.2), y0 + (y1 - y0) * i / 12 + rs.normal(0, 2.2)))
        q.append(pts[-1])
        d.line(q, fill=col, width=w, joint="curve")
    for k in range(60):
        wob([(40 + k * 14, 60), (30 + k * 14 + rs.uniform(0, 30), 230)], (96, 140, 206), 7)
    ell = [(430 + 170 * math.cos(a), 440 + 110 * math.sin(a)) for a in np.linspace(0, 6.4, 24)]
    wob(ell, (208, 120, 30), 12)
    wob([(250 + 80 * math.cos(a), 340 + 74 * math.sin(a)) for a in np.linspace(0, 6.4, 20)], (208, 120, 30), 12)
    wob([(190, 290), (195, 200), (245, 265)], (208, 120, 30), 12)
    wob([(262, 265), (312, 205), (316, 296)], (208, 120, 30), 12)
    for q in (225, 278):
        d.ellipse((q - 11, 326, q + 11, 350), fill=(30, 30, 34))
    wob([(600, 440), (700, 360), (690, 270), (750, 250)], (208, 120, 30), 14)
    wob([(40, 570), (860, 575)], (120, 84, 50), 16)
    out("drawing", im, 8, .07)
    # envelopes
    for k, (tint, red) in enumerate((((233, 231, 224), None), ((226, 220, 204), "FINAL NOTICE"), ((236, 236, 232), None))):
        im = Image.new("RGB", (1200, 540), tint)
        d = ImageDraw.Draw(im)
        d.text((60, 44), ("EAST RIVER ELECTRIC", "HUDSON WATER BOARD", "HARBOR SAVINGS")[k], font=font("BarlowCondensed-SemiBold", 40), fill=(50, 60, 84))
        d.text((60, 92), "PO BOX 4471  NEW YORK", font=font("Inter-Regular", 20), fill=(90, 90, 96))
        if k != 1:
            d.rounded_rectangle((90, 270, 620, 440), 14, fill=(214, 216, 214), outline=(170, 170, 170), width=3)
        for i, s in enumerate(("CURRENT RESIDENT", "APT 5F", "NEW YORK NY 100__")):
            d.text((130, 296 + i * 42), s, font=font("IBMPlexMono-Medium", 30), fill=(30, 30, 34))
        d.rectangle((1030, 44, 1140, 170), outline=(120, 40, 40), width=4)
        for i in range(5):
            d.arc((820, 60 + i * 20, 1020, 100 + i * 20), 0, 180, fill=(70, 70, 80), width=3)
        if red:
            d.text((760, 350), red, font=font("BarlowCondensed-SemiBold", 74), fill=(190, 30, 24))
            d.rectangle((740, 345, 1130, 435), outline=(190, 30, 24), width=7)
        out(f"envelope{k}", im, 10 + k, .08)
    # side of the noodle box
    im = Image.new("RGB", (900, 900), (240, 238, 232))
    d = ImageDraw.Draw(im)
    R = (186, 30, 24)
    for k in range(4):
        w = 300 - k * 60
        y = 520 - k * 84
        d.polygon([(450 - w, y), (450 + w, y), (450 + w * .72, y - 46), (450 - w * .72, y - 46)], fill=R)
        d.rectangle((450 - w * .6, y, 450 + w * .6, y + 38), fill=R)
    d.rectangle((250, 556, 650, 580), fill=R)
    d.text((450, 660), "Enjoy", font=font("Pacifico-Regular", 120), fill=R, anchor="mm")
    out("box", im, 14, .05)
    # stickers on the lid (seen from above). alpha
    im = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 10, 790, 790), fill=(232, 226, 210, 255))
    d.ellipse((44, 44, 756, 756), fill=(34, 60, 66, 255))
    d.ellipse((250, 150, 550, 470), fill=(228, 190, 140, 255))
    for k in range(8):
        a = -.9 + k * .257
        q = [(400 + math.sin(a) * 60 * (1 + i * .32) + 16 * math.sin(i * .9 + k), 440 + i * 26) for i in range(10)]
        d.line(q, fill=(228, 190, 140, 255), width=24, joint="curve")
    for q in (330, 470):
        d.ellipse((q - 32, 290, q + 32, 350), fill=(20, 24, 26, 255))
        d.line([(q - 20, 312), (q - 8, 330), (q, 314), (q + 8, 330), (q + 20, 312)], fill=(232, 226, 210, 255), width=8)
    d.text((400, 712), "INK", font=font("BebasNeue-Regular", 86), fill=(232, 226, 210, 255), anchor="mm")
    im.save(f"{T}/sticker_ink.png")
    im = Image.new("RGBA", (1000, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, 994, 414), 50, fill=(236, 232, 220, 255))
    d.rounded_rectangle((30, 30, 970, 390), 36, fill=(172, 52, 38, 255))
    d.text((500, 122), "HELLO", font=font("ArchivoBlack-Regular", 120), fill=(240, 234, 220, 255), anchor="mm")
    d.rectangle((52, 196, 948, 366), fill=(240, 236, 226, 255))
    scribble(d, 210, 172, "world", 130, (28, 30, 40, 255), 3)
    a = np.asarray(im).copy()                                       # one corner is torn off
    yy, xx = np.mgrid[0:420, 0:1000]
    tear = (xx - 830) * .8 + (yy - 250) * 1.1 + 26 * fbm(xx / 40, yy / 40, 4, 3) > 90
    a[tear, 3] = 0
    edge = ((xx - 830) * .8 + (yy - 250) * 1.1 + 26 * fbm(xx / 40, yy / 40, 4, 3) > 70) & ~tear
    a[edge, :3] = (236, 232, 222)
    Image.fromarray(a).save(f"{T}/sticker_hello.png")
    # labels of the jars, one strip of eight
    im = Image.new("RGB", (1600, 260), (236, 228, 206))
    d = ImageDraw.Draw(im)
    names = ("cumin", "salt", "paprika", "bay", "chili", "oregano", "curry", "sugar")
    tints = ((228, 214, 180), (240, 238, 230), (190, 60, 34), (90, 116, 70), (170, 36, 26), (232, 226, 206), (204, 150, 40), (238, 236, 230))
    for k, s in enumerate(names):
        d.rectangle((k * 200, 0, k * 200 + 199, 259), fill=tints[k])
        dark = sum(tints[k]) > 420
        d.text((k * 200 + 100, 120), s, font=font("BarlowCondensed-SemiBold", 60), fill=(40, 34, 30) if dark else (240, 232, 214), anchor="mm")
        d.line((k * 200 + 30, 180, k * 200 + 170, 180), fill=(40, 34, 30) if dark else (240, 232, 214), width=4)
    out("labels", im, 15, .12)
    # calendar
    im = Image.new("RGB", (900, 1200), (238, 234, 224))
    d = ImageDraw.Draw(im)
    yy, xx = np.mgrid[0:560, 0:900]
    q = fbm(xx / 260, yy / 90, 5, 40)
    hill = np.where((yy / 560 > .55 + .12 * q)[..., None], np.array([52, 70, 62]), np.array([190, 170, 140]) - (yy / 560 * 60)[..., None])
    im.paste(Image.fromarray(hill.astype(np.uint8)), (0, 0))
    d.text((450, 640), "NOVEMBER", font=font("Jost", 74), fill=(150, 40, 30), anchor="mm")
    for k in range(30):
        cx, cy = 90 + (k + 2) % 7 * 120, 740 + (k + 2) // 7 * 92
        d.text((cx, cy), str(k + 1), font=font("Jost", 46), fill=(40, 38, 36), anchor="mm")
        if k in (4, 12, 18):
            d.ellipse((cx - 40, cy - 38, cx + 40, cy + 38), outline=(40, 60, 150), width=5)
    out("calendar", im, 16)


# ---------------------------------------------------------------- the smallest doll: her owner, painted with a small brush. u = angle, v = height
def doll():
    W, H = 2048, 1024
    im = Image.new("RGB", (W, H), (203, 160, 104))
    d = ImageDraw.Draw(im)
    Y = lambda v: H - v * H
    grey, dgrey, hair, skin, line = (164, 172, 176), (104, 114, 122), (84, 50, 30), (240, 196, 156), (34, 24, 20)
    rs = np.random.RandomState(2)
    d.rectangle((0, Y(.10), W, H), fill=(188, 48, 34))
    d.rectangle((0, Y(.60), W, Y(.10)), fill=grey)
    d.rectangle((0, 0, W, Y(.60)), fill=hair)
    for k in range(260):                                            # curls
        x, y, r = rs.uniform(0, W), rs.uniform(Y(1), Y(.58)), rs.uniform(12, 26)
        d.arc((x - r, y - r, x + r, y + r), rs.uniform(0, 360), rs.uniform(360, 620), fill=(140, 90, 54), width=4)
    c = W / 2
    d.polygon([(c - 470, Y(.55)), (c - 250, Y(.64)), (c + 250, Y(.64)), (c + 470, Y(.55)), (c, Y(.44))], fill=dgrey)
    d.ellipse((c - 250, Y(.90), c + 250, Y(.585)), fill=skin)
    for s in (-1, 1):                                               # hair at the temples, cheeks, glasses, eyes
        d.pieslice((c - 262 if s < 0 else c - 40, Y(.955), c + 40 if s < 0 else c + 262, Y(.76)), 180 if s < 0 else 270, 270 if s < 0 else 360, fill=hair)
        d.ellipse((c + s * 140 - 44, Y(.70), c + s * 140 + 44, Y(.655)), fill=(222, 128, 104))
        d.ellipse((c + s * 96 - 20, Y(.772), c + s * 96 + 20, Y(.733)), fill=(38, 26, 22))
        d.ellipse((c + s * 96 - 2, Y(.768), c + s * 96 + 8, Y(.758)), fill=(240, 236, 226))
        d.ellipse((c + s * 96 - 70, Y(.80), c + s * 96 + 70, Y(.705)), outline=line, width=9)
        d.arc((c + s * 96 - 52, Y(.84), c + s * 96 + 52, Y(.79)), 200, 340, fill=line, width=9)
        d.line([(c + s * 60, Y(.52)), (c + s * 66, Y(.36))], fill=(222, 216, 202), width=12)
        for k in range(26):
            q = rs.uniform(.12, .5)
            d.line([(c + s * (330 + q * 200), Y(q)), (c + s * (322 + q * 200), Y(q - .05))], fill=dgrey, width=5)
    d.line([(c - 26, Y(.757)), (c + 26, Y(.757))], fill=line, width=9)
    d.arc((c - 14, Y(.725), c + 14, Y(.70)), 20, 160, fill=(170, 100, 80), width=7)
    d.arc((c - 46, Y(.685), c + 46, Y(.635)), 25, 155, fill=(168, 40, 36), width=13)
    d.rectangle((c - 210, Y(.26), c + 210, Y(.11)), outline=dgrey, width=11)
    for k in range(3):                                              # nested squares as a pattern on the pocket
        r = (62, 40, 16)[k]
        d.rectangle((c - r, Y(.185) - r, c + r, Y(.185) + r), outline=(214, 170, 66), width=8)
    for k in range(9):
        x = c + 700 + k * 90
        y = Y(.12 + .05 * (k % 3))
        for a in range(5):
            q = a * 1.257
            d.ellipse((x + 22 * math.cos(q) - 13, y + 22 * math.sin(q) - 13, x + 22 * math.cos(q) + 13, y + 22 * math.sin(q) + 13), fill=(188, 60, 44))
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(220, 180, 80))
    im = im.filter(ImageFilter.GaussianBlur(1.6))
    a = np.asarray(im, np.float32) / 255
    y, x = np.mgrid[0:H, 0:W]
    a = a * (1 + .10 * fbm(x / 50, y / 9, 3, 4)[..., None])
    chip = ss(.52, .60, fbm(x / 70, y / 70, 5, 8))
    a = a * (1 - chip[..., None]) + np.array([.72, .56, .36]) * chip[..., None]
    Image.fromarray((a * 255).clip(0, 255).astype(np.uint8)).save(f"{T}/doll.png")
    print("made doll", flush=True)


ALL = dict(table=table, screen=screen, prints=prints, doll=doll)
for n in sys.argv[1:] or ALL:
    ALL[n]()
