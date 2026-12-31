"""Flat pictures that lie on things: can, bag of chips, dial of the watch, screen of the phone. ./W -m 2 -t 2 -p src/signs/labels.py [name ...]
They are surface colours (sRGB, no film colours turned back)."""
import glob
import os
import sys

import numpy as np
from PIL import Image

from signs.kit import Art, CACHE, fbm, lin, save, ss
from signs.art_small import rect, ANT, BAR, PAC, JOST, ARCH, LIME, BASK, ABR


def keep(a, name):
    save(name, a.a, gain=0)


def can():
    a = Art("can", "#c80f0c", px=(3000, 2000))                               # 360 degrees round
    X, Y = a.xy
    k = a.W / a.H
    a.grad([(0, "#d51410"), (1, "#a90a09")])
    for c in (.25, .75):
        u = (X - c * k)
        wave = .30 + .10 * np.sin(u * 5.2 + .8)
        a.over("#fff2dd", np.clip((Y - .70 - wave * .35) * a.H / 2, 0, 1) * np.clip((.84 + wave * .30 - Y) * a.H / 2, 0, 1))
        a.over("#f4b52c", np.clip((Y - .845 - wave * .30) * a.H / 2, 0, 1) * np.clip((.865 + wave * .30 - Y) * a.H / 2, 0, 1))
        a.text("Fizzwick", PAC, .235, c, .52, "#7a0605", rot=9, fit=.40)
        a.text("Fizzwick", PAC, .235, c - .003, .508, "#fff6e6", rot=9, fit=.40)
        a.text("ORIGINAL IMITATION", BAR, .035, c, .185, "#fff2dd", track=.12)
    for i in range(70):
        x, y, r = a.r.uniform(0, 1), a.r.uniform(.12, .95), a.r.uniform(.004, .016)
        d = np.hypot(X - x * k, Y - y)
        a.over("#ff8a78", np.exp(-((d - r) / .0016) ** 2) * .5)
    a.text("NET 12 FL OZ OF AIR AND SUGAR", BAR, .020, .5, .955, "#7a0605", track=.05)
    keep(a, "label_can")


def bag():
    a = Art("bag", "#c8140c", px=(1500, 2100))
    X, Y = a.xy
    k = a.W / a.H
    an = np.arctan2(X - .5 * k, Y - .46)
    ray = ss(np.sin(an * 14), -.1, .1)
    a.a = lin("#cf160d") * (1 - ray[..., None]) + lin("#e22a14") * ray[..., None]
    a.over("#ffcf23", rect(a, 0, 1, 0, .115) + rect(a, 0, 1, .90, 1))
    d = np.hypot((X - .5 * k) / 1.12, Y - .665)
    a.over("#ffcf23", np.clip((.185 - d) * a.H / 2, 0, 1))
    a.over("#fff3d2", np.clip((.168 - d) * a.H / 2, 0, 1))
    if os.path.exists(f"{CACHE}/parts/chip.npy"):
        a.part("chip", .5, .66, .60, rot=-14, shadow=(.004, .008, .008, .5), gain=1.0)
    for dx, dy, c in ((.006, .008, "#5c0604"), (0, 0, "#fff3d2")):
        a.text("Gronkle's", PAC, .108, .5 + dx, .315 + dy, c, rot=7, fit=.86)
    a.text("POTATO CHIPS", ANT, .040, .5, .405, "#ffcf23", track=.05)
    a.over("#ffcf23", rect(a, .12, .88, .845, .885, .01))
    a.text("93% CHIP", ANT, .024, .5, .876, "#b0120a", track=.06)
    keep(a, "label_bag")


def dial():
    a = Art("dial", "#0b1420", px=(2000, 2000))
    X, Y = a.xy
    x, y = X - .5, .5 - Y
    r, an = np.hypot(x, y), np.arctan2(x, y)
    n = fbm(2000, 2000, 6, 2, .5, 4)
    ray = np.zeros_like(r)
    rr = np.random.default_rng(3).random(1440)
    idx = ((an / 2 / np.pi) % 1) * 1440
    i = idx.astype(int) % 1440
    f = idx % 1
    ray = rr[i] * (1 - f) + rr[(i + 1) % 1440] * f                               # sunburst brushing
    a.a = lin("#122436") * (.65 + .7 * ray)[..., None]
    for q in range(60):
        t = q * np.pi / 30
        u, v = x * np.sin(t) + y * np.cos(t), x * np.cos(t) - y * np.sin(t)
        big = q % 5 == 0
        a.over("#e9dfc8", np.clip((.0011 * (1.6 if big else 1) - np.abs(v)) * 2000 / 1.5 + .5, 0, 1) * (u > .468 - .012 * big) * (u < .482))
    a.text("TARDY & SONS", BASK, .024, .5, .345, "#efe6d2", track=.10, wght=400)
    a.text("late since 1911", "PlayfairDisplay-Italic.ttf", .0135, .5, .385, "#d8cdb6", wght=400)
    a.text("AUTOMATIC, MOSTLY", BASK, .0085, .5, .68, "#d8cdb6", track=.12)
    keep(a, "label_dial")


def screen():
    """the phone looks at the square: newest picture of the city, upright"""
    f = sorted(glob.glob("/root/worlds/out/city/*.jpg"), key=os.path.getmtime)
    f = [x for x in f if Image.open(x).size[0] >= 1280 and Image.open(x).size[0] / Image.open(x).size[1] > 1.7]
    im = Image.open(f"{CACHE}/square.jpg" if os.path.exists(f"{CACHE}/square.jpg") else f[-1]).convert("RGB")
    W, H = im.size
    w = int(H * 9 / 19.5)
    x = int(W * .5 - w / 2)
    im = im.crop((x, 0, x + w, H)).resize((1080, 2340), Image.LANCZOS)
    im.save(f"{CACHE}/label_screen.png")
    print("screen from", f[-1])


if __name__ == "__main__":
    for n in sys.argv[1:] or ("can", "bag", "dial", "screen"):
        globals()[n]()
