"""Stand-ins for the pictures on the signs (plain python): ./W -m 2 -p src/city/standin.py. Used only for names that src/signs/lib.py does not have."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = "/root/worlds/cache/city"
FONTS = "/root/worlds/src/common/fonts/"
os.makedirs(OUT, exist_ok=True)
S = {   # name: w, h (metres), background top, bottom, words [(text, font, size of the height, y, colour)]
    "earth": (18, 10.125, (0, 0, 0), (0, 0, 0), [("Your world is ready.", "Inter.ttf", .062, .86, (235, 238, 242))]),
    "news": (19.4, 1.5, (4, 3, 2), (4, 3, 2), [('EDGE OF UNIVERSE IS "SURPRISINGLY STRAIGHT"', "BarlowCondensed-SemiBold.ttf", .72, .48, (255, 150, 20))]),
    "news2": (16, 1.4, (10, 14, 26), (10, 14, 26), [("LNR 41.20 +0.3   OLO 7.77 -1.1   MTH 118.02 +2.6", "BarlowCondensed-SemiBold.ttf", .6, .5, (225, 228, 230))]),
    "chips": (15.6, 8.2, (250, 196, 20), (240, 120, 10), [("NOW EVEN", "Anton-Regular.ttf", .2, .2, (190, 20, 10)), ("BIGGER CHIPS", "Anton-Regular.ttf", .33, .5, (255, 250, 235)), ("GRONKLE'S", "Pacifico-Regular.ttf", .16, .83, (160, 14, 8))]),
    "travel": (15, 9, (120, 170, 210), (232, 214, 180), [("ELSEWHERE", "Jost.ttf", .16, .4, (255, 255, 255)), ("by Wednesday", "Jost.ttf", .07, .58, (255, 255, 255))]),
    "top": (12, 12, (150, 12, 10), (110, 6, 6), [("ORBO", "ArchivoBlack-Regular.ttf", .25, .5, (255, 240, 230))]),
    "coat": (14, 9, (250, 240, 224), (238, 220, 196), [("HOLMWARD", "Jost.ttf", .105, .80, (40, 34, 30)), ("it is colder than it looks", "Jost.ttf", .036, .9, (70, 60, 52))]),
    "flame": (10.5, 13.5, (12, 7, 4), (90, 44, 12), [("FLAME", "CormorantGaramond.ttf", .13, .84, (245, 205, 140)), ("you know you shouldn't.", "CormorantGaramond.ttf", .034, .93, (220, 180, 120))]),
    "musical": (2.4, 8, (246, 190, 30), (226, 120, 16), [("N", "Limelight-Regular.ttf", .15, .12, (130, 10, 10)), ("E", "Limelight-Regular.ttf", .15, .28, (130, 10, 10)), ("S", "Limelight-Regular.ttf", .15, .44, (130, 10, 10)), ("T", "Limelight-Regular.ttf", .15, .60, (130, 10, 10)), ("!", "Limelight-Regular.ttf", .15, .78, (130, 10, 10))]),
    "soda": (9, 4.6, (196, 16, 12), (150, 8, 8), [("Fizzwick", "Pacifico-Regular.ttf", .42, .48, (255, 246, 235))]),
    "pizza": (1.3, 2.2, (190, 20, 12), (190, 20, 12), [("PIZZA", "Anton-Regular.ttf", .2, .35, (255, 240, 200)), ("$1.50", "Anton-Regular.ttf", .24, .7, (255, 220, 60))]),
    "phone": (3.2, 8.5, (30, 70, 170), (120, 190, 240), [("pane", "Jost.ttf", .09, .12, (255, 255, 255)), ("thinner", "Jost.ttf", .05, .86, (255, 255, 255)), ("than air", "Jost.ttf", .05, .91, (255, 255, 255))]),
    "watch": (8, 6, (10, 11, 14), (34, 36, 42), [("TARRANT", "LibreBaskerville.ttf", .12, .78, (210, 200, 180)), ("late since 1911", "LibreBaskerville.ttf", .05, .9, (170, 160, 140))]),
    "bank": (2.6, 7, (14, 82, 50), (8, 60, 38), [("FIRST", "BarlowCondensed-SemiBold.ttf", .09, .2, (240, 240, 230)), ("MUTUAL", "BarlowCondensed-SemiBold.ttf", .09, .3, (240, 240, 230)), ("Money.", "PlayfairDisplay.ttf", .07, .6, (240, 240, 230)), ("Probably.", "PlayfairDisplay.ttf", .07, .7, (240, 240, 230))]),
    "airline": (12, 8, (24, 70, 160), (190, 210, 230), [("AEROVANE", "Jost.ttf", .14, .26, (255, 255, 255)), ("up, mostly", "Jost.ttf", .07, .42, (255, 255, 255))]),
    "ink": (6.5, 4.4, (214, 200, 170), (190, 172, 138), [("INK", "AbrilFatface-Regular.ttf", .55, .42, (16, 14, 14)), ("TATTOO  2ND FLOOR", "BarlowCondensed-SemiBold.ttf", .11, .84, (30, 26, 24))]),
    "hotel": (2.2, 17, (26, 6, 6), (26, 6, 6), [(c, "Limelight-Regular.ttf", .085, .1 + i * .16, (255, 70, 40)) for i, c in enumerate("HOTEL")] + [("ODD", "Limelight-Regular.ttf", .05, .93, (255, 190, 90))]),
    "painted": (11, 10, (92, 74, 52), (80, 62, 44), [("BLOTTS", "AbrilFatface-Regular.ttf", .2, .25, (150, 130, 96)), ("Liniment", "Pacifico-Regular.ttf", .16, .48, (140, 118, 84)), ("FOR EVERY COMPLAINT", "Rye-Regular.ttf", .06, .72, (140, 120, 88))]),
    "deli": (7, 1.1, (12, 84, 44), (10, 70, 38), [("GOOD ENOUGH DELI  24 HRS", "BarlowCondensed-SemiBold.ttf", .62, .5, (250, 246, 225))]),
    "marquee": (9, 1.7, (250, 244, 226), (244, 234, 208), [("THE NEST WITHIN", "Anton-Regular.ttf", .42, .34, (20, 16, 16)), ("NOW IN ITS 9TH LEVEL", "BarlowCondensed-SemiBold.ttf", .28, .76, (170, 20, 14))]),
    "marqueeside": (3, 1.7, (250, 244, 226), (244, 234, 208), [("THE NEST", "Anton-Regular.ttf", .34, .32, (20, 16, 16)), ("8 PM", "Anton-Regular.ttf", .34, .74, (170, 20, 14))]),
    "play": (8.8, 1.8, (248, 240, 224), (240, 228, 200), [("ALL MY LIDS", "PlayfairDisplay.ttf", .46, .36, (22, 18, 20)), ("a play in one click", "PlayfairDisplay-Italic.ttf", .26, .78, (60, 40, 40))]),
    "playside": (3, 1.8, (248, 240, 224), (240, 228, 200), [("ALL MY", "PlayfairDisplay.ttf", .34, .3, (22, 18, 20)), ("LIDS", "PlayfairDisplay.ttf", .4, .7, (22, 18, 20))]),
    "sneakers": (10, 5.6, (236, 236, 232), (206, 210, 212), [("CLOMP", "ArchivoBlack-Regular.ttf", .34, .42, (18, 18, 20)), ("left. right. repeat.", "Inter.ttf", .09, .76, (30, 30, 34))]),
    "parking": (1.1, 2.6, (16, 50, 140), (12, 40, 120), [("P", "ArchivoBlack-Regular.ttf", .38, .3, (250, 250, 250)), ("PARK", "Anton-Regular.ttf", .12, .66, (250, 250, 250)), ("$38", "Anton-Regular.ttf", .14, .85, (255, 210, 50))]),
    "ticker": (24, 1.6, (6, 5, 4), (6, 5, 4), [("MOTHS ASKED TO STAY CALM ABOUT LAMPS  +++  RAIN EXPECTED", "BarlowCondensed-SemiBold.ttf", .68, .48, (255, 150, 20))]),
    "bar": (1.7, 5.2, (24, 8, 10), (24, 8, 10), [("B", "Limelight-Regular.ttf", .2, .2, (255, 120, 60)), ("A", "Limelight-Regular.ttf", .2, .44, (255, 120, 60)), ("R", "Limelight-Regular.ttf", .2, .68, (255, 120, 60)), ("downstairs", "Pacifico-Regular.ttf", .05, .88, (255, 220, 170))]),
    "loans": (8, 1.5, (10, 9, 8), (10, 9, 8), [("WE BUY GOLD & TIME", "BarlowCondensed-SemiBold.ttf", .62, .5, (255, 190, 70))]),
    "shoes": (9, 1.5, (240, 228, 200), (230, 214, 180), [("GRUBER'S  SHOES SINCE 1938", "Limelight-Regular.ttf", .5, .5, (110, 20, 16))]),
    "optic": (1.9, 3.4, (242, 242, 238), (226, 230, 232), [("OO", "ArchivoBlack-Regular.ttf", .24, .35, (20, 40, 60)), ("SEE", "Anton-Regular.ttf", .15, .64, (20, 40, 60)), ("BETTER", "Anton-Regular.ttf", .11, .8, (20, 40, 60))]),
    "news3": (14, 1.2, (4, 3, 2), (4, 3, 2), [("LOCAL CAT DENIES EVERYTHING, PLANT IN STABLE CONDITION", "BarlowCondensed-SemiBold.ttf", .7, .48, (255, 150, 20))]),
    "poster": (1.08, 1.8, (236, 224, 204), (214, 190, 160), [("SLEEP", "AbrilFatface-Regular.ttf", .14, .2, (30, 34, 60)), ("in 11 s", "Jost.ttf", .07, .34, (30, 34, 60))]),
}
r = np.random.default_rng(4)
for n, (w, h, a, b, words) in S.items():
    H = int(min(1100, 1900 * h / w)) if w > h else 1400
    W = int(H * w / h)
    y = np.linspace(0, 1, H)[:, None, None]
    im = np.array(a) * (1 - y) + np.array(b) * y
    im = np.broadcast_to(im, (H, W, 3)).copy()
    I = Image.fromarray(im.astype(np.uint8))
    D = ImageDraw.Draw(I)
    if n == "earth":
        yy, xx = np.mgrid[0:H, 0:W]
        R = H * .31
        X, Y = (xx - W / 2) / R, (H * .44 - yy) / R
        q = X ** 2 + Y ** 2
        Z = np.sqrt(np.clip(1 - q, 0, 1))
        f = sum(np.array(Image.fromarray((r.random((4 * 2 ** k, 6 * 2 ** k)) * 255).astype(np.uint8)).resize((W, H), 3), float) / 255 / 1.7 ** k for k in range(7))
        f = (f - f.min()) / (f.max() - f.min())
        c = sum(np.array(Image.fromarray((r.random((6 * 2 ** k, 6 * 2 ** k)) * 255).astype(np.uint8)).resize((W, H), 3), float) / 255 / 1.6 ** k for k in range(7))
        c = (c - c.min()) / (c.max() - c.min())
        l = np.clip(X * -.45 + Y * .35 + Z * .82, 0, 1) ** .8
        col = np.where(f[..., None] > .56, np.array([118, 104, 70]), np.array([14, 44, 96]))
        cl = np.clip((c - .5) * 5, 0, 1)[..., None]
        col = col * (1 - cl) + np.array([238, 240, 244]) * cl
        E = col * l[..., None] * (q < 1)[..., None] + np.array([60, 130, 240]) * (np.exp(-np.clip(np.sqrt(q) - 1, 0, 9) * 26) * (q >= 1) * np.clip(.6 - X * .5 + Y * .3, 0, 1))[..., None] * .7
        I = Image.fromarray(np.clip(E, 0, 255).astype(np.uint8))
        D = ImageDraw.Draw(I)
    if n == "coat":                                                          # somebody in a long coat, from behind
        cx = W * .5
        P = [(cx - 95, 90), (cx - 150, 170), (cx - 190, 420), (cx - 235, 730), (cx + 235, 730), (cx + 185, 420), (cx + 150, 170), (cx + 95, 90)]
        k = H / 1100
        D.polygon([(cx + (x - cx) * k * 1.15, yy * k + 60 * k) for x, yy in P], fill=(116, 78, 46))
        D.ellipse([cx - 62 * k, 20 * k, cx + 62 * k, 170 * k], fill=(44, 30, 24))
        D.line([(cx, 170 * k), (cx + 6, 780 * k)], fill=(86, 56, 32), width=5)
        I = I.filter(ImageFilter.GaussianBlur(1.5))
        D = ImageDraw.Draw(I)
    if n == "flame":
        k = H / 1400
        c = W / 2
        for q in range(60, 0, -1):
            D.ellipse([c - q * 7 * k, 480 * k - q * 6 * k, c + q * 7 * k, 480 * k + q * 8 * k], fill=(int(20 + 215 * (1 - q / 60) ** 1.6), int(10 + 140 * (1 - q / 60) ** 1.9), int(5 + 50 * (1 - q / 60) ** 2.4)))
        D.rounded_rectangle([c - 170 * k, 470 * k, c + 170 * k, 980 * k], 50 * k, fill=(150, 84, 22), outline=(255, 214, 140), width=int(6 * k))
        D.rectangle([c - 60 * k, 380 * k, c + 60 * k, 470 * k], fill=(36, 24, 14))
        for s in (-1, 1):
            D.polygon([(c, 420 * k), (c + s * 250 * k, 250 * k), (c + s * 290 * k, 420 * k), (c + s * 130 * k, 560 * k)], fill=(112, 74, 44), outline=(190, 140, 80))
        D.ellipse([c - 34 * k, 330 * k, c + 34 * k, 560 * k], fill=(84, 56, 36))
        I = I.filter(ImageFilter.GaussianBlur(2))
        D = ImageDraw.Draw(I)
    if n == "sneakers" or n == "chips" or n == "phone":
        D.ellipse([W * .1, H * .56, W * .9, H * 1.3] if n != "phone" else [W * .2, H * .25, W * .8, H * .75], fill=tuple(int(q * .82) for q in b))
    for t, f, s, yy, c in words:
        z = int(H * s)
        F = ImageFont.truetype(FONTS + f, z)
        x0, y0, x1, y1 = D.textbbox((0, 0), t, font=F)
        if x1 - x0 > W * .94:
            F = ImageFont.truetype(FONTS + f, int(z * W * .94 / (x1 - x0)))
            x0, y0, x1, y1 = D.textbbox((0, 0), t, font=F)
        D.text((W / 2 - (x0 + x1) / 2, H * yy - (y0 + y1) / 2), t, font=F, fill=c)
    I.save(f"{OUT}/stand_{n}.png")
    lin = (np.array(I, float) / 255) ** 2.2
    print(f'    "{n}": {lin.mean():.3f},')
