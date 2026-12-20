"""Paints every texture of the park for one look: ramps, the three tops, wear, floor markings, stickers, scenery.

run (system Python, after park_build.py): python blender/park_paint.py A [B C] [--only=ramps,floor,wear,set,decals]

Writes game/assets/tex/park_<look>_*.webp, the paint half of game/assets/park_<look>.json, and for the light bake
work/park_<look>_{ramps,set}.png and the mean colour of each top. What goes where is a rule (a chart's kind, how near an edge,
how much traffic), not a position, so it carries over to a new layout. Only PAINT below names pieces, with a fallback for names it does not know.
"""
import hashlib
import inspect
import json
import math
import os
import sys
import time

import cv2
import numpy as np
from numba import njit
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import atlas  # noqa: E402
import stickers  # noqa: E402
from park_looks import LOOKS, SWATCHES  # noqa: E402
from park_materials import (  # noqa: E402
    Traffic, birch, board_tile, col, concrete_tile, detail_tile, glass_tile, lerp, mat_tile, noise, normal_from, osb_tile, plank_tile, ply_layers, slate_tile, step, strip_tile, terrazzo_tile,
)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
WORK, ASSETS = os.path.join(ROOT, "work"), os.environ.get("PARK_OUT", os.path.join(ROOT, "game", "assets"))
TEX = os.path.join(ASSETS, "tex")
os.makedirs(TEX, exist_ok=True)
LOOK = "A"  # the look being painted
geo = np.load(os.path.join(WORK, "park_geo.npz"))
plan = json.load(open(os.path.join(WORK, "park_charts.json")))


def save(name, a, quality=82, alpha=False, size=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA" if alpha else "RGB")
    if size:
        im = im.resize(size, Image.LANCZOS)
    path = os.path.join(TEX, name)
    im.save(path, quality=quality, method=6, **({"use_sharp_yuv": True} if not alpha else {"alpha_quality": 80}))
    print(f"  {name} {im.width}x{im.height} {os.path.getsize(path) // 1024} KB")


def save_relief(name, a, size=None):
    """Slopes (red, green) and roughness (blue) of a shiny top, kept without loss: wood is only a step or two deep, which the lossy kind
    turns into square blocks that show in the reflection of a lamp. Half a step of noise keeps slow slopes from turning into bands."""
    a = np.clip(a, 0, 1).astype(np.float32)
    if size:
        a = np.clip(cv2.resize(a, size, interpolation=cv2.INTER_AREA), 0, 1)
    a = a * 255
    a[..., :2] += np.random.default_rng(5).uniform(-0.5, 0.5, a[..., :2].shape)
    a[..., 2] = np.round(a[..., 2] / 3) * 3  # roughness may be coarser: it packs better
    path = os.path.join(TEX, name)
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGB").save(path, lossless=True, quality=100, method=6)
    print(f"  {name} {os.path.getsize(path) // 1024} KB")


@njit(cache=True)
def raster(uv, val, w, h, out, hit):
    for t in range(len(uv) // 3):
        a, b, c = uv[3 * t], uv[3 * t + 1], uv[3 * t + 2]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9:
            continue
        x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(w - 1, math.ceil(max(a[0], b[0], c[0]))))
        y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(h - 1, math.ceil(max(a[1], b[1], c[1]))))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5, y + 0.5
                wb = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d
                wc = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d
                wa = 1 - wb - wc
                if wa < -0.002 or wb < -0.002 or wc < -0.002:
                    continue
                hit[y, x] = True
                for k in range(val.shape[1]):
                    out[y, x, k] = wa * val[3 * t, k] + wb * val[3 * t + 1, k] + wc * val[3 * t + 2, k]


class Chart:
    """One sheet of a ramp in its own pixels: where each texel is on the piece, in the world, and how far from the edges."""

    def __init__(self, cid, c):
        self.__dict__.update(c)
        self.id = cid
        self.sloped = any(a["name"] == self.piece and k == "slab" for k, a in plan["pieces"])
        x, y, w, h = self.rect
        self.box = np.s_[y:y + h, x:x + w]
        self.k = (h if self.turned else w) / (self.size[0] * 1000)  # px per mm
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        a, b = (yy + 0.5) / h, (xx + 0.5) / w
        s, t = (a, b) if self.turned else (b, a)
        self.S, self.T = s * self.size[0] * 1000, t * self.size[1] * 1000  # mm from the corner of the sheet
        self.W, self.H = self.size[0] * 1000, self.size[1] * 1000
        m = geo["ramps_chart"] == cid
        uv = geo["ramps_uv0"][m] * np.array(plan["atlas"]) - np.array([x, y])
        out, hit = np.zeros((h, w, 6), np.float64), np.zeros((h, w), np.bool_)
        raster(uv.astype(np.float64), np.concatenate([geo["ramps_pos"][m], geo["ramps_nor"][m]], 1).astype(np.float64), w, h, out, hit)
        if not hit.all():
            near = ndimage.distance_transform_edt(~hit, return_distances=False, return_indices=True)
            out = out[near[0], near[1]]
        self.hit = hit
        self.X, self.Y, self.Z = (out[:, :, k].astype(np.float32) for k in range(3))
        self.N = out[:, :, 3:].astype(np.float32)
        self.up = np.clip(self.N[:, :, 1], 0, 1)
        self.out, self.inn, self.foot = (self.near(kind) for kind in ("out", "in", "foot"))
        self.frame()

    def near(self, kind):
        """Millimetres to the closest edge of one kind."""
        h, w = self.S.shape
        lay = np.ones((h, w), np.uint8)
        any_ = False
        for s0, t0, s1, t1, k in self.edges:
            if k != kind:
                continue
            any_ = True
            q = []
            for s, t in ((s0, t0), (s1, t1)):
                a, b = (s - self.low[0]) * 1000 * self.k, (t - self.low[1]) * 1000 * self.k
                q.append((b, a) if self.turned else (a, b))
            q = np.clip(np.array(q), 0, [w - 1, h - 1])
            cv2.line(lay, *[tuple(int(round(v)) for v in p) for p in q], 0, 1)
        if not any_:
            return np.full((h, w), 999.0, np.float32)
        return cv2.distanceTransform(lay, cv2.DIST_L2, 5) / self.k

    def frame(self):
        """U to the right and V down, as somebody in front of the sheet reads it. What is ridden keeps U along the run and V across it:
        a picture turned 90 there reads upright to somebody riding up the run, turned -90 to somebody coming the other way."""
        if self.kind == "unrolled" or self.part in ("top", "rim", "base"):
            rs, down = 1, 1
        else:
            rs, down = (-1 if self.part == "back" or self.part == "left" and not self.sloped else 1), -1
        self.U = self.S if rs > 0 else self.W - self.S
        self.V = self.T if down > 0 else self.H - self.T
        self.rs, self.down = rs, down

    def stamp(self, art, u, v, width, turn=0.0):
        """Lay a picture on the sheet, its middle at (u, v) mm and width mm wide. Returns RGBA at the sheet's own pixels."""
        h, w = art.shape[:2]
        k = w / width
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        du, dv = self.U - u, self.V - v
        mx, my = (du * c + dv * s) * k + w / 2 - 0.5, (-du * s + dv * c) * k + h / 2 - 0.5
        shrink = k / self.k
        if shrink > 1.2:  # keep the picture from sparkling when it is made smaller
            art = cv2.GaussianBlur(art, (0, 0), 0.42 * shrink)
        pre = np.dstack([art[:, :, :3] * art[:, :, 3:], art[:, :, 3]]).astype(np.float32)
        got = cv2.remap(pre, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        got[:, :, :3] /= np.maximum(got[:, :, 3:], 1e-4)
        return np.clip(got, 0, 1)


# ---------------------------------------------------------------- paint designs
class Coat:
    """Paint on a sheet: a colour everywhere and how much of it there is (0 is bare wood)."""

    def __init__(self, ch, base, full=1.0):
        self.ch = ch
        self.c = np.ones((*ch.S.shape, 3), np.float32) * col(base)
        self.a = np.full(ch.S.shape, full, np.float32)
        self.aa = 0.6 / ch.k

    def lay(self, mask, colour):
        self.c = lerp(self.c, np.ones_like(self.c) * col(colour), np.clip(mask, 0, 1))
        self.a = np.maximum(self.a, mask)
        return self

    def band(self, v, lo, hi, colour):
        return self.lay(step(lo - self.aa, lo + self.aa, v) * (1 - step(hi - self.aa, hi + self.aa, v)), colour)

    def disc(self, u, v, r, colour, u0=None, v0=None):
        d = np.hypot((self.ch.U if u0 is None else u0) - u, (self.ch.V if v0 is None else v0) - v)
        return self.lay(1 - step(r - self.aa, r + self.aa, d), colour)

    def checks(self, size, colour, where=1.0):
        a = np.sin(self.ch.U / size * math.pi) * np.sin(self.ch.V / size * math.pi)
        return self.lay(step(-0.05, 0.05, a * np.sign(a) ** 0 * 1.0) * (a > 0) * where, colour)

    def art(self, picture, u, v, width, turn=0.0, only_if_free=False):
        """Lay a picture. What it covers is kept in ch.written, so that nothing laid later makes it unreadable.
        only_if_free: lay it only where nothing is written yet; returns None when there is no room."""
        got = self.ch.stamp(picture, u, v, width, turn)
        ink = (got[:, :, 3] > 0.3).astype(np.uint8)
        reach = int(6 * self.ch.k) | 1  # the gaps between letters belong to the word
        room = cv2.dilate(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((reach, reach), np.uint8)), np.ones((5, 5), np.uint8)) > 0
        written = getattr(self.ch, "written", np.zeros(ink.shape, np.bool_))
        if only_if_free and (room & written).any():
            return None
        self.ch.written = written | room
        self.c = lerp(self.c, got[:, :, :3], got[:, :, 3])
        self.a = np.maximum(self.a, got[:, :, 3])
        return self


def lettering(text, colour, ratio, pen, outline=None, wob=0.8, seed=1):
    """Hand-painted letters on nothing."""
    w = 1200
    a = stickers.Art(w, int(w * ratio))
    H = a.H
    if outline is not None:
        a.text(text, 50, H * 0.16, H * 0.68, outline, pen * 1.9, gap=0.36, wob=wob, seed=seed, fit=97)
    a.text(text, 50, H * 0.16, H * 0.68, colour, pen, gap=0.36, wob=wob, seed=seed, fit=97 - (pen * 0.9 if outline is not None else 0))
    return a.done()


def lip_of(ch):
    """Where the top of a ramp begins, in mm along the sheet: the first point at full height."""
    top = max(p[2] for p in ch.profile)
    return next(p[0] for p in ch.profile if p[2] >= top - 1e-5) * 1000


def end_of_top(ch):
    top = max(p[2] for p in ch.profile)
    return [p[0] for p in ch.profile if p[2] >= top - 1e-5][-1] * 1000


# Motifs. S runs up the sheet, T across it. p is the look's paint; colours are its names.
def edge_of(ch):
    return np.minimum(ch.T, ch.H - ch.T)


def top_off(ch, c, p, deck, line):
    """The deck behind the coping, and the thin line along it."""
    lip = lip_of(ch)
    if deck:
        c.lay(step(lip - c.aa, lip + c.aa, ch.S), p[deck])
    return c.band(ch.S, lip + 9, lip + 12.5, p[line]) if line else c


def m_rings(ch, p, base, rings, deck=None, line=None, at=0.5, centre=None):
    """Half circles round a point on the lip. rings: (radius, colour) from the outside in."""
    c, s0 = Coat(ch, p[base]), lip_of(ch) if centre is None else centre
    for r, k in rings:
        c.lay(1 - step(r - c.aa, r + c.aa, np.hypot(ch.S - s0, ch.T - ch.H * at)), p[k])
    return top_off(ch, c, p, deck, line)


def m_slant(ch, p, base, stripes, start=70, wide=26, lean=0.57, deck=None, line=None):
    c, d = Coat(ch, p[base]), ch.S * math.sqrt(1 - lean * lean) + ch.T * lean
    for k, shade in enumerate(stripes):
        c.band(d, start + k * wide, start + (k + 1) * wide + 0.4, p[shade])
    return top_off(ch, c, p, deck, line)


def m_waves(ch, p, base, stripes, start=10, wide=17, amp=13, wave=115, deck=None, line=None):
    c, d = Coat(ch, p[base]), ch.S + amp * np.sin(ch.T / wave * 2 * math.pi)
    for k, shade in enumerate(stripes):
        c.band(d, start + k * wide, start + (k + 1) * wide + 0.4, p[shade])
    return top_off(ch, c, p, deck, line)


def m_rays(ch, p, base, ray, sun, n=17, centre=None, deck=None, line=None, r=44, halo=None):
    """A sun rising from the foot of the ramp."""
    c, s0 = Coat(ch, p[base]), lip_of(ch) if centre is None else centre
    a = np.arctan2(ch.T - ch.H / 2, np.abs(ch.S - s0) + 1e-3) / math.pi + 0.5
    d = np.hypot(ch.S - s0, ch.T - ch.H / 2)
    w = np.abs(np.mod(a * n, 1) - 0.5) * 2  # 0 in the middle of a ray
    soft = np.clip(n / (math.pi * np.maximum(d, 4)) * 1.2, 0.01, 0.4)
    c.lay(1 - step(0.5 - soft, 0.5 + soft, w), p[ray])
    if halo:
        c.lay(1 - step(r + 10 - c.aa, r + 10 + c.aa, d), p[halo])
    c.lay(1 - step(r - c.aa, r + c.aa, d), p[sun])
    return top_off(ch, c, p, deck, line)


def m_chevrons(ch, p, base, ink, n=4, start=6, gap=24, wide=11, lean=0.8, down=False):
    c = Coat(ch, p[base])
    s = (ch.W - ch.S if down else ch.S) - np.abs(ch.T - ch.H / 2) * lean
    for k in range(n):
        c.band(s, start + k * gap, start + wide + k * gap, p[ink])
    return c


def m_bend(ch, p, base, stripes, wide=19, run=150, inner=26):
    """Four stripes that run up the ramp and swing off to one side, as on a camper van."""
    c = Coat(ch, p[base])
    r = np.where(ch.S < run, ch.H - ch.T, np.hypot(ch.S - run, ch.H - ch.T))
    for k, shade in enumerate(stripes):
        c.band(r, inner + k * wide, inner + (k + 1) * wide + 0.4, p[shade])
    return c


def m_border(ch, p, base, line, inset=9, wide=3, dots=None):
    c = Coat(ch, p[base])
    e = np.minimum(edge_of(ch), np.minimum(ch.S, ch.W - ch.S) if ch.kind != "unrolled" else 999)
    if dots:
        for k, r in enumerate(np.linspace(7.5, 1.5, 7)):
            u, v = np.mod(ch.S + (k % 2) * 0, 20) - 10, np.mod(ch.T, 20) - 10
            row = np.floor(ch.S / 20)
            c.lay((1 - step(r - c.aa, r + c.aa, np.hypot(u, v))) * (row == k + 1), p[dots])
    return c.band(e, inset, inset + wide, p[line])


def m_checks(ch, p, base, dark, light, size=7, band=14):
    a = (np.floor(ch.S / size) + np.floor(ch.T / size)) % 2
    e = edge_of(ch)
    return Coat(ch, p[base]).lay((e < band) * (a > 0.5), p[dark]).lay((e < band) * (a < 0.5), p[light])


def m_target(ch, p, base, rings, centre, at=0.5):
    c = Coat(ch, p[base])
    d = np.hypot(ch.S - centre, ch.T - ch.H * at)
    for r, k in rings:
        c.lay(1 - step(r - c.aa, r + c.aa, d), p[k])
    return c


def m_fans(ch, p, base, ink, size=44, deck=None, line=None):
    """Rows of overlapping fans in thin lines, as on an old cinema wall."""
    c = Coat(ch, p[base])
    for row in range(int(ch.W / (size / 2)) + 2, -2, -1):
        s0 = row * size / 2
        t = np.mod(ch.T + (row % 2) * size / 2, size) - size / 2
        d = np.hypot(ch.S - s0, t)
        inside = (d < size / 2 + c.aa) * (ch.S <= s0 + c.aa)
        c.lay(inside, p[base])
        for r in (0.48, 0.36, 0.24, 0.12):
            c.lay((1 - step(0.8, 0.8 + 2 * c.aa, np.abs(d - size * r))) * (ch.S <= s0), p[ink])
    return top_off(ch, c, p, deck, line)


def m_rungs(ch, p, tread, risers):
    """Stairs: every riser its own colour."""
    c = Coat(ch, p[tread])
    rise = step(0.5, 0.6, np.hypot(ch.N[:, :, 0], ch.N[:, :, 2]))
    h = ch.Y - ch.Y.min()
    steps = round(next(a["steps"] for k, a in plan["pieces"] if a["name"] == ch.piece))
    k = np.clip(np.floor((h - 0.0004) / (h.max() / steps)), 0, steps - 1)
    for i in range(steps):
        c.lay(rise * (k == i), p[risers[i * len(risers) // steps]])
    return c


def m_table(ch, p, base, bank, chev, lane, core, dark, light, end_c):
    lip, end, mid = lip_of(ch), end_of_top(ch), ch.H / 2
    c = Coat(ch, p[base])
    up = 1 - step(lip - c.aa, lip + c.aa, ch.S)
    c.lay(up, p[bank])
    for k in range(3):
        v = ch.S - np.abs(ch.T - mid) * 0.45
        c.lay(up * step(20 + k * 22 - c.aa, 20 + k * 22 + c.aa, v) * (1 - step(31 + k * 22 - c.aa, 31 + k * 22 + c.aa, v)), p[chev])
    for half, shade in ((40, lane), (32, core)):
        c.lay((ch.S > lip) * (1 - step(half - c.aa, half + c.aa, np.abs(ch.T - ch.H * 0.68))), p[shade])
    a = (np.floor((ch.S - end) / 10) + np.floor(ch.T / 10)) % 2
    c.lay((ch.S > end - 30) * (ch.S < end) * (a > 0.5), p[dark]).lay((ch.S > end - 30) * (ch.S < end) * (a < 0.5), p[light])
    return c.lay(step(end, end + c.aa * 2, ch.S), p[end_c])


def m_slab(ch, p, ends, sides, line, top, badge):
    if ch.part == "top":
        c = Coat(ch, p[top])
        return c.art(stickers.draw(badge, 500, 500, LOOKS[LOOK]["prints"]), ch.W / 2, ch.H / 2, min(ch.W, ch.H) * 0.62, 12) if badge else c
    return Coat(ch, p[ends if ch.part in ("left", "right") else sides]).band(ch.out, 6, 9, p[line])


def m_panel(ch, p, base, stripes, word=None, ink=None, shade=None, size=0.62, ratio=0.11, pen=2.0):
    """A long low board: stripes along it and a word over them."""
    c = Coat(ch, p[base])
    v0, wide = ch.H * 0.30, ch.H * 0.40 / max(1, len(stripes))
    for k, s in enumerate(stripes):
        c.band(ch.V, v0 + k * wide, v0 + (k + 1) * wide + 0.3, p[s])
    if word:
        w = ch.W * size
        pad = np.maximum(np.abs(ch.U - ch.W / 2) - w / 2 - 6, 0)
        c.lay(1 - step(9 - c.aa, 9 + c.aa, pad + 0.0), p[base])
        if shade:
            c.art(lettering(word, p[shade], ratio, pen), ch.W / 2 + 2.4, ch.H / 2 + 2.4, w)
            ch.written = np.zeros(ch.S.shape, np.bool_)
        c.art(lettering(word, p[ink], ratio, pen), ch.W / 2, ch.H / 2, w)
        ch.written = ch.written | (pad < 9)  # nobody puts a sticker over the name
    return c


# what each piece looks like. A name ending in + holds for the ride sheet only; words: text, colour, how far up (0..1), how far across, width mm, turn
PAINT = {
    "A": {
        "quarter_right": (m_rings, dict(base="cream", rings=[(128, "coral"), (103, "mustard"), (78, "cream"), (72, "teal"), (46, "cream"), (40, "coral")], deck="teal", line="cream")),
        "quarter_left": (m_slant, dict(base="teal", stripes=["cream", "coral", "mustard", "sky"], deck="coral", line="cream")),
        "quarter_table": (m_rays, dict(base="sky", ray="cream", sun="coral", halo="mustard", deck="mustard", line="ink", n=21)),
        "quarter_back": (m_waves, dict(base="coral", stripes=["cream", "mustard", "cream", "sky", "teal"], deck="cream", line="coral")),
        "fun_table": (m_table, dict(base="cream", bank="mustard", chev="cream", lane="sky", core="teal", dark="ink", light="cream", end_c="coral")),
        "fun_stairs": (m_rungs, dict(tread="cream", risers=["coral"])),
        "fun_bank": (m_chevrons, dict(base="coral", ink="cream", start=14, gap=28, wide=13, lean=0.6, down=True)),
        "pyramid": (m_slab, dict(ends="teal", sides="mustard", line="cream", top="cream", badge="star")),
        "front_pad": (m_checks, dict(base="sky", dark="ink", light="cream")),
        "laptop_bank": (m_chevrons, dict(base="mustard", ink="ink", n=3, start=12, gap=26, wide=12)),
        "gap_kicker": (m_chevrons, dict(base="coral", ink="cream", n=5)),
        "sill_ramp": (m_bend, dict(base="cream", stripes=["teal", "sky", "mustard", "coral"], run=205, inner=22, wide=24)),
        "big_stairs": (m_rungs, dict(tread="cream", risers=["teal", "teal", "sky", "cream", "mustard", "mustard", "coral", "coral"])),
        "launch": (m_chevrons, dict(base="teal", ink="mustard", n=5)),
        "landing": (m_target, dict(base="sky", rings=[(112, "cream"), (92, "coral"), (68, "cream"), (48, "coral"), (24, "cream")], centre=300)),
        "table_pyramid": (m_slab, dict(ends="coral", sides="cream", line="teal", top="mustard", badge="wheel")),
        "table_pad": (m_border, dict(base="mustard", line="cream", dots="coral")),
        "sill_front_a": (m_panel, dict(base="teal", stripes=["cream", "mustard", "coral"])),
        "sill_front_b": (m_panel, dict(base="teal", stripes=["cream", "mustard", "coral"], word="DESK PARK", ink="cream", shade="ink", size=0.60, ratio=0.112, pen=2.1)),
        "sill_front_c": (m_panel, dict(base="teal", stripes=["cream", "mustard", "coral"])),
        "sill_right": (m_panel, dict(base="mustard", stripes=[], word="8 CM OF NOTHING", ink="ink", size=0.86, ratio=0.12, pen=1.5)),
        "sill_left": (m_panel, dict(base="coral", stripes=["cream", "mustard"])),
        "backs": {"quarter_right_back": ("mustard", "BONKO", "coral", "teal"), "quarter_left_back": ("cream", "HELLO", "teal", "coral"), "quarter_table_back": ("coral", "BIG PLANS", "cream", "teal"), "quarter_back_back": ("teal", "SOFT LANDING", "mustard", "sky")},
        "words": {"landing": [("LAND HERE", "ink", 0.22, 0.5, 150, 90)], "sill_ramp": [("UP", "coral", 0.16, 0.17, 44, 90)], "launch": [], "laptop_bank": []},
        "bridge": ("cream", "coral"), "kerb": ("coral", "cream"), "curb_tips": "coral",
    },
    "B": {
        "quarter_right": (m_fans, dict(base="coral", ink="mustard", deck="ink", line="mustard")),
        "quarter_left": (m_rings, dict(base="teal", rings=[(96, "cream"), (92, "teal"), (82, "cream"), (78, "teal"), (68, "cream"), (64, "teal"), (54, "mustard")], deck="ink", line="mustard")),
        "quarter_table": (m_rays, dict(base="ink", ray="sky", sun="mustard", deck="coral", line="cream", n=23, r=40)),
        "quarter_back": (m_fans, dict(base="ink", ink="cream", size=56, deck="teal", line="mustard")),
        "fun_table": (m_table, dict(base="ink", bank="sky", chev="cream", lane="mustard", core="ink", dark="ink", light="cream", end_c="coral")),
        "fun_stairs": (m_rungs, dict(tread="ink", risers=["mustard"])),
        "fun_bank": (m_chevrons, dict(base="coral", ink="cream", n=3, start=16, gap=32, wide=5, down=True)),
        "pyramid": (m_slab, dict(ends="sky", sides="teal", line="cream", top="cream", badge="cat")),
        "front_pad": (m_border, dict(base="teal", line="mustard")),
        "laptop_bank": (m_chevrons, dict(base="mustard", ink="ink", n=3, start=12, gap=26, wide=12)),
        "gap_kicker": (m_chevrons, dict(base="mustard", ink="ink", n=4, start=10, gap=28, wide=11)),
        "sill_ramp": (m_bend, dict(base="ink", stripes=["cream", "mustard", "coral", "teal"], run=205, inner=22, wide=24)),
        "big_stairs": (m_rungs, dict(tread="ink", risers=["mustard", "mustard", "coral", "coral"])),
        "launch": (m_chevrons, dict(base="coral", ink="mustard", n=5, wide=6)),
        "landing": (m_target, dict(base="teal", rings=[(110, "mustard"), (106, "teal"), (84, "mustard"), (80, "teal"), (58, "mustard"), (54, "teal"), (30, "mustard")], centre=300)),
        "table_pyramid": (m_slab, dict(ends="coral", sides="ink", line="mustard", top="mustard", badge="bolt")),
        "table_pad": (m_border, dict(base="sky", line="cream", dots="cream")),
        "sill_front_a": (m_panel, dict(base="ink", stripes=["mustard", "ink", "mustard"])),
        "sill_front_b": (m_panel, dict(base="ink", stripes=["mustard", "ink", "mustard"], word="DESK PARK", ink="mustard", shade="coral", size=0.60, ratio=0.112, pen=1.9)),
        "sill_front_c": (m_panel, dict(base="ink", stripes=["mustard", "ink", "mustard"])),
        "sill_right": (m_panel, dict(base="coral", stripes=[], word="8 CM OF NOTHING", ink="cream", size=0.86, ratio=0.12, pen=1.4)),
        "sill_left": (m_panel, dict(base="teal", stripes=["mustard"])),
        "backs": {"quarter_right_back": ("ink", "LATE SHOW", "mustard", "teal"), "quarter_left_back": ("ink", "BONKO", "cream", "teal"), "quarter_table_back": ("teal", "NO ENCORE", "cream", "ink"), "quarter_back_back": ("coral", "OPEN TILL THREE", "cream", "ink")},
        "words": {"landing": [("LAND HERE", "cream", 0.22, 0.5, 150, 90)]},
        "bridge": ("mustard", "ink"), "kerb": ("mustard", "ink"), "curb_tips": "mustard",
    },
    "C": {"backs": {}, "words": {}, "bridge": ("mustard", "ink"), "kerb": ("coral", "cream"), "curb_tips": None},
}


def design(ch, key, p, look):
    """Paint for one sheet of one piece, from the table above."""
    table, n, part = PAINT[key], ch.piece, ch.part
    if ch.kind == "side":
        return Coat(ch, p["cream"], 0.0)  # bare plywood
    if n in table["backs"]:
        base, word, ink, behind = table["backs"][n]
        if part != "left":
            return Coat(ch, p[behind])
        wide = ch.W * (0.86 if len(word) < 7 else 0.80)
        ratio = min(0.17, 0.66 / len(word) ** 0.85 if len(word) > 6 else 0.17)
        return Coat(ch, p[base]).art(lettering(word, p[ink], ratio, 2.9 if len(word) < 7 else 2.0), ch.W / 2, 27, wide)
    got = table.get(n)
    if not got:
        return Coat(ch, p[("teal", "coral", "cream", "mustard", "sky")[ch.id % 5]])
    c = got[0](ch, p, **got[1])
    for text, ink, s, t, wide, turn in table["words"].get(n, []):
        c.art(lettering(text, p[ink], 0.2 if len(text) > 4 else 0.46, 2.6 if len(text) > 4 else 7.5), s * ch.W, t * ch.H, wide, turn)
    return c


def design_video(ch, key, p, look):
    """Raw plywood that has been sprayed, tagged and sprayed over again."""
    n, part = ch.piece, ch.part
    c = Coat(ch, p["cream"], 0.0)
    r = np.random.default_rng(100 + ch.id)
    mist = noise(ch.U, ch.V, 46, 61, 0.2, lo=40, hi=512)
    ride = part == "ride"
    if n.startswith("quarter") and ride:  # a faded coat, rolled on long ago
        c = Coat(ch, p[{"quarter_left": "teal", "quarter_right": "sky", "quarter_table": "cream", "quarter_back": "mustard"}.get(n, "sky")], 0.92)
    elif n in ("fun_table", "sill_ramp", "table_pad") and ride:
        c = Coat(ch, p[{"fun_table": "cream", "sill_ramp": "coral"}.get(n, "teal")], 0.95)
        c.lay((ch.S > end_of_top(ch)) * 1.0, p["ink"])
    elif n.endswith("stairs") and ride:
        c = Coat(ch, p["ink"], 0.9)
        c.lay((ch.up > 0.6) * 1.0, p["cream"])
    elif n == "landing" and ride:
        c = Coat(ch, p["cream"], 0.9)
    elif n.endswith("_back") and n != "quarter_back":
        c = Coat(ch, p["ink" if "right" in n or "table" in n else "coral"], 0.95)
    elif n.startswith("sill_"):
        c = Coat(ch, p["cream"], 0.96)
    area = ch.W * ch.H
    shades = ["coral", "ink", "mustard", "teal", "cream"]
    if n == "sill_front_b":  # big letters from a paint roller, over older ones
        c.art(lettering("NOTHING TO DO", p["sky"], 0.085, 1.5, wob=1.0, seed=4), ch.W / 2, ch.H * 0.55, ch.W * 0.9)
        ch.written = np.zeros(ch.S.shape, np.bool_)
        c.art(lettering("DESK PARK", p["ink"], 0.125, 2.7, wob=1.2, seed=9), ch.W / 2, ch.H * 0.5, ch.W * 0.56)
    if n == "landing" and ride:
        c.art(lettering("COMMIT", p["coral"], 0.26, 4.4, wob=1.5, seed=5), 260, ch.H / 2, 205, 90)
    if n == "sill_ramp" and ride:
        c.art(lettering("UP", p["cream"], 0.55, 9, wob=1.5, seed=5), 120, ch.H / 2, 120, 90)
    if area > 2500:
        for k in range(int(1 + area / 11000)):  # clouds from a spray can
            u, v, rad = r.uniform(0, ch.W), r.uniform(0, ch.H), r.uniform(14, 40)
            d = np.hypot(ch.U - u, (ch.V - v) * r.uniform(1, 1.8)) / rad
            soft = np.clip(1.25 - d, 0, 1) ** 1.3
            keep = 1 - 0.8 * getattr(ch, "written", np.zeros(ch.S.shape)).astype(np.float32)
            c.lay(np.clip(soft * 1.2 - mist * (1 - soft) * 1.2, 0, 1) * keep * r.uniform(0.5, 0.95), p[shades[int(r.integers(0, 5))]])
        tags = ["BONKO", "KNUKL", "SLOW", "NUB", "WOBL", "OK!", "HOP", "LEDGE?", "MOP", "94", "ASK MUM", "YES"]
        for k in range(int(1 + area / 16000)):
            word = tags[int(r.integers(0, len(tags)))]
            size = min(ch.W * 0.7, ch.H * 2.2, r.uniform(46, 110))
            tag = lettering(word, p[shades[int(r.integers(0, 4))]], 0.36 if len(word) < 6 else 0.26, r.uniform(2.2, 4.2), wob=1.6, seed=int(r.integers(0, 99)))
            turn = r.uniform(-24, 24) if ch.H > 60 else r.uniform(-5, 5)
            if ch.kind == "unrolled" and ch.H > 110:
                turn += r.choice([90, -90, 0])
            for _ in range(12):  # look for a clear place, smaller each time
                if c.art(tag, r.uniform(0.25, 0.75) * ch.W, r.uniform(0.25, 0.75) * ch.H, size, turn, only_if_free=True):
                    break
                size *= 0.95
    return c


# ---------------------------------------------------------------- what a sheet is made of
def painted_wood(ch, key, look, traffic):
    p, wear = look["paint"], look["wear"]
    S, T, U, V = ch.S, ch.T, ch.U, ch.V
    side = ch.kind == "side"
    ox, oy = (ch.id * 37.7) % 240, (ch.id * 61.3) % 240
    across = ch.kind == "unrolled" and ch.piece.startswith("quarter")  # veneer bends across its grain
    gu, gv = (T, S) if across else (S, T)
    wood, w_rough, w_h = birch(gu + ox, gv + oy, look["wood"], 10)
    coat = (design_video if key == "C" else design)(ch, key, p, look)
    use = traffic.at(traffic.use, ch.X, ch.Z) * step(0.25, 0.5, ch.up)
    rub = traffic.at(traffic.rub, ch.X, ch.Z) * step(0.25, 0.5, ch.up)
    scr = traffic.at(traffic.scr, ch.X, ch.Z) * step(0.25, 0.5, ch.up)

    if side:  # the edge of the bent sheet on top, then the panel under it, with the burn a laser leaves
        layers, edge = ply_layers(ch.out, look["wood"], 0.9, 3)
        style = look["side"]
        panel = wood * 0.97
        if style == "stained":
            panel = wood * col(p["ink"]) * 2.3 + 0.012
        elif style == "sprayed":
            panel = lerp(wood * 0.86, np.ones_like(wood) * col(p["ink"]), np.clip(noise(U, V, 130, 71, 1.5) * 1.8 - 0.55, 0, 0.94))
        burn = np.exp(-np.maximum(ch.out - 2.7, 0) / 0.8) * 0.45 if style == "raw" else np.exp(-np.maximum(ch.out - 2.7, 0) / 0.5) * 0.35
        wood = np.where(edge[..., None], layers, panel * (1 - burn[..., None] * np.array([0.75, 0.95, 1.1], np.float32)))

    # --- how much paint is still there
    fine = noise(U + ox, V + oy, 34, 81, 0.75, lo=3)
    blot = noise(U + oy, V + ox, 90, 82, 1.3)
    drag = noise(S if not across else S, T, 70, 83, 0.7, stretch=9, lo=3)
    reach = (0.55 + 0.95 * blot) * wear  # mm: how far chips run in from an edge
    chip = step(0.20, 0.42, np.exp(-ch.out / np.maximum(reach * 1.5, 0.15)) * (0.45 + 0.9 * fine))
    worn = step(0.74, 0.90, use * 0.52 * min(1.35, wear + 0.25) + 0.46 * drag * step(0.15, 0.6, use) * min(1.2, wear) + 0.22 * fine)
    nick = step(0.988 - 0.012 * wear, 0.997, noise(U + 3, V + 7, 52, 84, 0.9, lo=10)) * (0.4 + 0.6 * use)
    left = coat.a * (1 - np.clip(chip + worn + nick, 0, 1))
    tone = 0.94 + 0.10 * noise(U, V, 160, 85, 1.5) + 0.03 * (fine - 0.5)
    paint = coat.c * tone[..., None]
    # thin paint lets the grain through where it has been polished
    paint = lerp(paint, paint * 0.72 + wood * 0.28, np.clip(use * 0.7, 0, 0.7))
    c = lerp(wood, paint, left)
    rough = lerp(w_rough[..., None], (look["gloss"] + 0.12 * (blot - 0.5) + 0.06 * (fine - 0.5))[..., None], left)[..., 0]
    rough = rough + 0.10 * use * left
    h = w_h * (1 - 0.7 * left) + 0.055 * left + 0.008 * fine * left
    metal = np.zeros_like(rough)
    bare = 1 - left
    c = lerp(c, c * np.array([0.80, 0.76, 0.72], np.float32), bare * use * 0.6)  # bare wood goes grey with use

    # --- screws along the long edges of what is ridden
    if not side and ch.W > 60 and ch.H > 55 and (ch.kind == "unrolled" or ch.piece.endswith("_back") or ch.piece.startswith("sill_")):
        c, rough, metal, h = screws(ch, c, rough, metal, h)
    return c, rough, metal, h, rub, scr, use


def screws(ch, c, rough, metal, h):
    spots = []
    top = [q for q in ch.profile] if ch.kind == "unrolled" else None
    ends = (9, ch.W - 9) if ch.W < 420 else np.linspace(9, ch.W - 9, int(ch.W / 160) + 1)
    if top:  # only where the sheet is wide enough and near its supports
        flat = [q[0] * 1000 for q in top]
        lip, end = lip_of(ch), end_of_top(ch)
        ends = sorted({10.0, max(10.0, lip - 8), lip + 7, end - 6, *([0.5 * (10 + lip)] if lip > 70 else [])})
        ends = [e for e in ends if 5 < e < max(flat) - 4]
    for s in ends:
        for t in (6.5, ch.H / 2, ch.H - 6.5) if ch.H > 150 else (6.5, ch.H - 6.5):
            spots.append((s, t))
    r = np.random.default_rng(ch.id)
    for s, t in spots:
        d = np.hypot(ch.S - s, ch.T - t)
        if d.min() > 3:
            continue
        a = r.uniform(0, math.pi)
        x, y = (ch.S - s) * math.cos(a) + (ch.T - t) * math.sin(a), -(ch.S - s) * math.sin(a) + (ch.T - t) * math.cos(a)
        head = 1 - step(1.45, 1.75, d)
        cross = (1 - step(0.18, 0.34, np.minimum(np.abs(x), np.abs(y)))) * (1 - step(0.75, 1.0, np.maximum(np.abs(x), np.abs(y))))
        ring = np.exp(-((d - 1.85) / 0.28) ** 2)
        c = lerp(c, np.ones_like(c) * 0.66, head)
        c = c * (1 - 0.82 * (cross * head)[..., None]) * (1 - 0.55 * ring[..., None])
        rough, metal = rough * (1 - head) + 0.34 * head, np.maximum(metal, head * (1 - cross))
        h = h * (1 - head) + head * (-0.05 - 0.35 * cross) - 0.10 * ring
    return c, rough, metal, h


def steel(ch, look, traffic, kind):
    """Coping, ledge edges and painted rails: polished on top where trucks slide, wax smeared along it, dull below."""
    S, T = ch.S, ch.T
    top = step(0.35, 0.85, ch.N[:, :, 1])
    along = noise(S, T * 1.0, 80, 91, 0.6, stretch=20, lo=4)
    spot = noise(S, T, 40, 92, 1.0, lo=3)
    c = np.ones((*S.shape, 3), np.float32) * col(look["steel"])
    rough = 0.30 + 0.16 * spot
    metal = np.ones_like(rough)
    h = 0.003 * along
    grime = (1 - top) * step(0.35, 0.8, spot)
    c = c * (1 - 0.45 * grime[..., None] * np.array([0.8, 0.95, 1.1], np.float32))
    rough = rough + 0.25 * grime - 0.14 * top * step(0.4, 0.8, along)
    if kind in ("rail_a", "rail_b"):
        gone = step(0.52, 0.66, top * (0.50 + 0.16 * look["wear"]) * (0.45 + 0.75 * along) + 0.16 * spot)
        ends = step(0.75, 0.92, noise(S + 9, T, 22, 93, 0.9, lo=4)) * 0.8
        left = 1 - np.clip(gone + ends * look["wear"] * 0.6, 0, 1)
        c = lerp(c, np.ones_like(c) * col(look[kind]) * (0.94 + 0.1 * spot[..., None]), left)
        metal, rough, h = 1 - left, lerp(rough[..., None], np.full((*rough.shape, 1), 0.30, np.float32), left)[..., 0], h + 0.05 * left
    else:
        wax = top * step(0.50, 0.72, noise(S, T, 130, 94, 1.3)) * 0.7
        c = lerp(c, np.ones_like(c) * np.array([0.86, 0.83, 0.76], np.float32), wax * 0.45)
        metal, rough = metal * (1 - 0.55 * wax), rough * (1 - wax) + 0.42 * wax
    z = np.zeros_like(rough)
    return c, np.clip(rough, 0.12, 1), metal, h, z, z, z


def concrete(ch, look, traffic):
    U, V = ch.U, ch.V
    base = noise(U, V, 70, 95, 1.2)
    sand = noise(U, V, 20, 96, 0.1, lo=40, hi=512)
    pore = step(0.972, 0.992, noise(U + 5, V, 26, 97, 0.5, lo=12))
    c = np.ones((*U.shape, 3), np.float32) * col(look["concrete"]) * (0.88 + 0.16 * base + 0.12 * (sand - 0.5))[..., None]
    c = c * (1 - 0.45 * pore[..., None])
    slid = step(0.4, 0.9, ch.up) * step(0.30, 0.75, noise(U, V, 120, 98, 1.0, stretch=8)) * min(1.0, 0.45 + 0.3 * look["wear"])
    c = lerp(c, c * np.array([0.50, 0.49, 0.50], np.float32), slid * 0.65)  # wax and truck metal rubbed in along the top
    rough = np.clip(0.82 + 0.10 * (sand - 0.5) - 0.42 * slid, 0.2, 1)
    side = (1 - step(0.4, 0.9, ch.up)) * step(0.55, 0.85, noise(U, V, 60, 99, 1.1, stretch=3)) * 0.35
    c = c * (1 - side[..., None] * 0.6)
    table, p = PAINT[LOOK], look["paint"]
    if ch.kind != "round" and (ch.surface == "kerb" or table["curb_tips"]):  # painted blocks, rubbed off where boards slide
        a = (np.floor(ch.S / 40) % 2) if ch.surface == "kerb" else (np.minimum(ch.S, ch.W - ch.S) < 34).astype(np.float32)
        one, two = table["kerb"] if ch.surface == "kerb" else (table["curb_tips"],) * 2
        coat = np.where((a > 0.5)[..., None], np.ones_like(c) * col(p[one]), np.ones_like(c) * col(p[two]))
        there = (1.0 if ch.surface == "kerb" else a) * (1 - np.clip(step(0.50, 0.72, noise(U, V, 60, 101, 0.8, lo=3) * 0.75 + 0.35 * slid + 0.10 * look["wear"] * np.exp(-ch.out / 1.2)) + 1.4 * pore, 0, 1))
        c = lerp(c, coat * (0.92 + 0.12 * base)[..., None], np.clip(there, 0, 1) * 0.94)
        rough = lerp(rough[..., None], np.full((*rough.shape, 1), 0.5, np.float32), there)[..., 0]
    z = np.zeros_like(rough)
    return np.clip(c, 0, 1), rough, z.copy(), 0.03 * sand - 0.16 * pore + 0.02 * base, z, z, z


def plainly(ch, colour, rough, metal=0.0, grain=0.04, size=30, seed=120, stretch=1.0):
    """One colour with a little life in it."""
    n = noise(ch.U, ch.V, size, seed, 0.8, stretch=stretch, lo=3)
    c = np.ones((*ch.S.shape, 3), np.float32) * col(colour) * (1 + grain * 2 * (n - 0.5))[..., None]
    return np.clip(c, 0, 1), np.full(ch.S.shape, rough, np.float32) + 0.08 * (n - 0.5), np.full(ch.S.shape, metal, np.float32), 0.003 * n


def oak(ch, look):
    """An oiled hardwood beam."""
    c, rough, h = birch(ch.S, ch.T, {"A": "#c08a4e", "B": "#8a5a30", "C": "#a97f4c"}[LOOK], 130)
    dark = step(0.35, 0.8, noise(ch.S, ch.T, 90, 131, 1.0, stretch=8)) * step(0.4, 0.9, ch.up) * 0.35
    return np.clip(c * (1 - dark[..., None]), 0, 1), rough * 0.75, np.zeros_like(rough), h


def laptop(ch, look):
    """The lid of a closed laptop: blasted metal, a mark of its own in the middle, stickers on top (add_stickers does that)."""
    c, rough, metal, h = plainly(ch, {"A": "#cdd0d3", "B": "#3c434b", "C": "#a7abae"}[LOOK], 0.42, 0.55, 0.02, 24, 140)
    d = np.hypot(ch.S - ch.W / 2, ch.T - ch.H / 2)
    ring = np.maximum((np.abs(d - 10.5) < 1.3), (d < 5.2)).astype(np.float32)  # a ring and a dot: nobody's logo
    ring = cv2.GaussianBlur(ring, (0, 0), 0.6)
    c = lerp(c, c * (0.55 if LOOK != "B" else 1.8), ring)
    scr = step(0.975, 0.995, noise(ch.S + 0.35 * ch.T, ch.T, 160, 141, 0.5, stretch=30, lo=12))
    return np.clip(c + 0.10 * scr[..., None], 0, 1), rough - 0.14 * ring + 0.1 * scr, metal, h - 0.01 * scr


def keyboard(ch, look):
    """Key by key: the caps stand up, so each only needs its colour, its letter and a little shine where fingers have been."""
    p = look["paint"]
    caps = {"A": ("#f0e7d2", "#d7cbb0", "#e0523b", "#12706c", "#efe6d3"), "B": ("#23262b", "#2f343b", "#b98a3c", "#8e3022", "#15171a"), "C": ("#2a2c2e", "#202224", "#a9382c", "#c2a53a", "#141516")}[LOOK]
    c, rough, metal, h = plainly(ch, caps[4], 0.5, 0.0, 0.03, 24, 150)
    c = c * np.float32(0.62 if LOOK == "A" else 0.8)
    edge = np.minimum(np.minimum(ch.S, ch.W - ch.S), np.minimum(ch.T, ch.H - ch.T))
    c = np.where((edge < 5.0)[..., None], np.ones_like(c) * col(caps[4]), c)
    ink = col("#2a2c2e") if LOOK == "A" else col("#e9e2d0")
    for u0, w0, u1, w1, label in ch.keys:
        u0, w0, u1, w1 = (v * 1000 for v in (u0, w0, u1, w1))
        d = np.minimum(np.minimum(ch.S - u0, u1 - ch.S), np.minimum(ch.T - w0, w1 - ch.T))
        on = step(-0.2, 0.2, d)
        wide, row = (u1 - u0) > 22, label.startswith("F") and label[1:].isdigit()
        shade = caps[2] if label in ("esc", "enter") else caps[3] if label == "" and LOOK != "B" or label in ("up", "dn", "home", "end") else caps[1] if wide or row or len(label) > 1 else caps[0]
        sides = 1 - step(0.6, 1.5, d)
        one = col(shade)[None, None] * (1 - 0.22 * sides[..., None])
        c = lerp(c, np.broadcast_to(one, c.shape).astype(np.float32), on)
        rough = rough * (1 - on) + on * (0.46 - 0.12 * step(3, 7, d))
        if label and label not in ("^", "v", "<", ">"):
            size = 4.4 if len(label) == 1 else 2.6
            a = stickers.Art(240, 120)
            a.text(label, 50, 25 - 11, 22, ink if shade in (caps[0], caps[1]) else col("#f4efe2"), 4.4 if len(label) == 1 else 3.6, gap=0.36, fit=96)
            got = ch.stamp(a.done(), u0 + 1.6 + size * 1.1, w0 + 1.9 + size * 0.45, size * 4.4 if len(label) == 1 else 12.5)
            c = lerp(c, got[:, :, :3], got[:, :, 3] * (0.9 if LOOK != "C" else 0.55) * (d > 0.5))
    return np.clip(c, 0, 1), rough, metal, h


def ruler(ch, look):
    """A school ruler: lacquered beech with ticks and numbers."""
    c, rough, h = birch(ch.S, ch.T, {"A": "#ecc46f", "B": "#b98642", "C": "#cfa860"}[LOOK], 160)
    if ch.part == "top":
        ink = col("#2b2320")
        s = ch.S
        for every, long in ((1, 2.6), (5, 3.8), (10, 5.2)):
            d = np.abs(np.mod(s + every / 2, every) - every / 2)
            c = lerp(c, np.ones_like(c) * ink, (1 - step(0.10, 0.26, d)) * (ch.H - ch.T < long) * 0.85)
        for k in range(1, int(ch.W / 10)):
            a = stickers.Art(160, 100)
            a.text(str(k), 50, 14, 34, ink, 6, gap=0.3)
            got = ch.stamp(a.done(), k * 10, 5.4, 7.2)
            c = lerp(c, got[:, :, :3], got[:, :, 3] * 0.9)
    worn = step(0.6, 0.9, noise(ch.S, ch.T, 90, 161, 1.0, stretch=8)) * 0.3
    return np.clip(c * (1 - 0.5 * worn[..., None]), 0, 1), rough * 0.6 + 0.2 * worn, np.zeros_like(rough), h


def braid(ch, look):
    """Woven sleeve of a cable: two threads crossing."""
    a, b = {"A": ("#e0523b", "#f3e6cb"), "B": ("#b98a3c", "#20242b"), "C": ("#1c1d1f", "#8d8f8c")}[LOOK]
    u, v = ch.S / 1.5, ch.T / 1.15
    one, two = np.sin((u + v) * math.pi), np.sin((u - v) * math.pi)
    t = step(-0.25, 0.25, one * two)
    c = lerp(np.ones((*u.shape, 3), np.float32) * col(a), np.ones((*u.shape, 3), np.float32) * col(b), t)
    h = 0.05 * np.abs(one * two)
    c = c * (0.72 + 0.28 * step(0.0, 0.5, np.abs(one * two)))[..., None]
    return np.clip(c, 0, 1), np.full(u.shape, 0.55, np.float32), np.zeros(u.shape, np.float32), h


def hardboard(ch, look):
    """Brown pressed board with arrows painted on it, paint gone in the wheel tracks."""
    c, rough, metal, h = plainly(ch, {"A": "#8a5c38", "B": "#4f3423", "C": "#7a5638"}[LOOK], 0.5, 0.0, 0.06, 14, 170)
    if ch.part != "top":
        return c * np.float32(0.8), rough + 0.2, metal, h
    p, (base, ink) = look["paint"], PAINT[LOOK]["bridge"]
    coat = Coat(ch, p[base], 0.0)
    e = np.minimum(ch.T, ch.H - ch.T)
    coat.band(e, 6, 11, p[base])
    v = ch.S - np.abs(ch.T - ch.H / 2) * -0.75
    for k in range(6):
        on = step(40 + k * 66, 41 + k * 66, v) * (1 - step(62 + k * 66, 63 + k * 66, v)) * (np.abs(ch.T - ch.H / 2) < 38)
        coat.lay(on, p[ink])
    rub = noise(ch.S, ch.T, 80, 171, 0.7, stretch=9, lo=3)
    left = coat.a * (1 - step(0.55, 0.85, rub * 0.7 + 0.28 * min(1.4, look["wear"] + 0.4)))
    return lerp(c, coat.c, np.clip(left, 0, 1)), rough * (1 - 0.2 * left), metal, h + 0.03 * left


PLAIN = {  # surface: colour per look, roughness, metal
    "alu_rim": ({"A": "#c4c7ca", "B": "#343a41", "C": "#9da1a4"}, 0.36, 0.75), "rubber": ({"A": "#1c1d1f"} , 0.8, 0.0), "key_rim": ({"A": "#efe6d3", "B": "#15171a", "C": "#141516"}, 0.5, 0.0),
    "plug": ({"A": "#1b1c1f"}, 0.42, 0.0),
}


def eraser(ch, look):
    one, two = [("#e88f8a", "#f4f1ea"), ("#f4f1ea", "#3f6fa0"), ("#7fb08a", "#f4f1ea")][int(ch.piece[-1]) % 3]
    c, rough, metal, h = plainly(ch, one, 0.75, 0.0, 0.04, 20, 180)
    if ch.W > 20:  # the paper sleeve over half of it
        c = lerp(c, np.ones_like(c) * col(two), step(ch.W * 0.45, ch.W * 0.45 + 0.4, ch.U))
        c = c * (1 - 0.35 * np.exp(-np.abs(ch.U - ch.W * 0.45) / 0.35))[..., None]
    smudge = step(0.55, 0.9, noise(ch.U, ch.V, 24, 181, 1.0)) * 0.3
    return np.clip(c * (1 - smudge[..., None]), 0, 1), rough, metal, h


MADE_OF = {"oak": oak, "laptop": laptop, "keyboard": keyboard, "ruler": ruler, "cable": braid, "hardboard": hardboard, "eraser": eraser}


def add_stickers(ch, look, state, r):
    """Stickers go where there is room and no wheels: sides, boards at the back, corners of the decks."""
    c, rough, metal, h, use = state
    density = look["stickers"]
    rolling = ch.kind == "unrolled" or (ch.part == "top") or ch.sloped
    area = ch.W * ch.H
    if ch.kind == "round" or min(ch.W, ch.H) < 18 or area < 1500:
        return c, rough, metal, h
    tries = int(round(density * (area / 9000 if not rolling else area / 26000) + (0.6 if not rolling else 0.2)))
    if ch.surface == "laptop":  # a lid that has been collecting them for years
        tries = 16 if look["wear"] < 1 else 22
    names = [n for n in stickers.STICKERS if n not in ("checker",)]
    taken = np.zeros_like(h)
    solid = ndimage.binary_erosion(ch.hit, iterations=2)
    r.shuffle(names)
    for nm in (names * 3)[:tries]:
        _, w, hh = stickers.STICKERS[nm]
        art = stickers.draw(nm, int(w * 12), int(hh * 12), look["prints"])
        for attempt in range(14):
            k = r.uniform(0.85, 1.15) * min(1.0, 0.92 * min(ch.W, ch.H) / hh)
            u, v = r.uniform(0.04, 0.96) * ch.W, r.uniform(0.1, 0.9) * ch.H
            if ch.kind == "unrolled":  # on a deck, out of the way of the wheels
                lip, end = lip_of(ch), end_of_top(ch)
                if look["wear"] < 1 and 40 < end - lip < 200:
                    u = r.uniform(lip + 16, end - 12)
                    u = u if ch.rs > 0 else ch.W - u
                    v = r.choice([r.uniform(14, 40), ch.H - r.uniform(14, 40)])
            got = ch.stamp(art, u, v, w * k, float(r.normal(0, 13)) if not rolling else float(r.uniform(-40, 40)))
            on = got[:, :, 3] > 0.5
            if on.sum() < 50 or (on & ~solid).sum() > 0.01 * on.sum() or on.sum() < 0.9 * w * hh * k * k * ch.k ** 2 * 0.5:
                continue
            if (taken * on).sum() > (0.35 if density > 1.5 else 0.02) * on.sum():
                continue
            if (on & getattr(ch, "written", np.zeros(on.shape, np.bool_))).sum() > 0.04 * on.sum():  # not over the lettering
                continue
            break
        else:
            continue
        taken = np.maximum(taken, on)
        # corners lift and go first, then long scrapes
        scrape = step(0.80, 0.92, noise(ch.U + u, ch.V + v, 70, 88, 0.8, stretch=7, lo=3) * (0.62 + 0.22 * look["wear"]) + 0.12 * use)
        rim = ndimage.distance_transform_edt(got[:, :, 3] > 0.5) / ch.k
        torn = step(0.45, 0.6, np.exp(-rim / 1.1) * noise(ch.U, ch.V + u, 26, 89, 1.0, lo=2) * (0.35 + 0.45 * look["wear"]))
        a = got[:, :, 3] * (1 - np.clip(scrape * 0.9 + torn, 0, 1))
        fade = 0.94 + 0.08 * noise(ch.U, ch.V, 60, 90, 1.2)
        c = lerp(c, got[:, :, :3] * fade[..., None], a)
        c = c * (1 - 0.22 * (got[:, :, 3] * torn)[..., None])  # the glue that stays behind holds dirt
        rough = rough * (1 - a) + a * (0.30 + 0.12 * look["wear"])
        metal = metal * (1 - a)
        h = h * (1 - 0.6 * a) + 0.07 * a
    return c, rough, metal, h


def ramps(key, look, traffic):
    W, H = plan["atlas"]
    colour, orm, nrm = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32)
    orm[:] = (0.6, 0, 0.6)
    nrm[:] = (0.5, 0.5, 1)
    done = np.zeros((H, W), np.bool_)
    r = np.random.default_rng({"A": 21, "B": 22, "C": 23}.get(key, 5))
    for cid, raw in plan["charts"].items():
        ch = Chart(int(cid), raw)
        if ch.surface in ("steel", "coping", "edge_steel", "rail_a", "rail_b"):
            c, rough, metal, h, rub, scr, use = steel(ch, look, traffic, ch.surface)
        elif ch.surface in ("concrete", "kerb"):
            c, rough, metal, h, rub, scr, use = concrete(ch, look, traffic)
        elif ch.surface in MADE_OF or ch.surface in PLAIN:
            if ch.surface in MADE_OF:
                c, rough, metal, h = MADE_OF[ch.surface](ch, look)
            else:
                shade, ro, me = PLAIN[ch.surface]
                c, rough, metal, h = plainly(ch, shade.get(key, shade["A"]), ro, me)
            on = step(0.5, 0.9, ch.up) * (ch.part == "top")
            rub, scr, use = (traffic.at(v, ch.X, ch.Z) * on * k for v, k in ((traffic.rub, 0.45), (traffic.scr, 0.6), (traffic.use, 1.0)))
            if ch.surface == "laptop":
                c, rough, metal, h = add_stickers(ch, look, (c, rough, metal, h, use), r)
        else:
            c, rough, metal, h, rub, scr, use = painted_wood(ch, key, look, traffic)
            c, rough, metal, h = add_stickers(ch, look, (c, rough, metal, h, use), r)
        # rubber on top of everything, then scratches through it, then dust in the corners
        c = lerp(c, np.ones_like(c) * 0.085, np.clip(rub * 0.80, 0, 0.88))
        rough = rough * (1 - rub * 0.5) + 0.62 * rub * 0.5
        c = np.clip(c + 0.14 * scr[..., None], 0, 1)
        h = h - 0.03 * scr
        corner = np.exp(-np.minimum(ch.inn, ch.foot) / 4.5) * (0.35 + 0.65 * noise(ch.U, ch.V, 50, 87, 1.2))
        film = corner * 0.8 + 0.25 * ch.up * noise(ch.U, ch.V, 120, 86, 1.4) * (1 - use)
        dust = np.clip(film * look["dust"], 0, 0.6) * (0.4 + 0.6 * ch.up)
        c = lerp(c, np.ones_like(c) * np.array([0.70, 0.67, 0.62], np.float32), dust * 0.6)
        rough = np.clip(rough + 0.22 * dust, 0.06, 1)
        n = normal_from(h, ch.k, 2.2)
        colour[ch.box], done[ch.box] = np.clip(c, 0, 1), True
        orm[ch.box] = np.stack([rough, np.clip(metal, 0, 1), rough], 2)  # the game reads the first two: roughness, metal
        nrm[ch.box] = n * 0.5 + 0.5
    # let every chart run on into the gap round it, so small mips do not pull in black
    near = ndimage.distance_transform_edt(~done, return_distances=False, return_indices=True)
    colour, orm, nrm = (a[near[0], near[1]] for a in (colour, orm, nrm))
    save(f"park_{key}_ramps.webp", colour, 80)
    save(f"park_{key}_ramps_orm.webp", orm, 72, size=(W // 2, H // 2))
    save(f"park_{key}_ramps_n.webp", nrm, 90, size=(W // 2, H // 2))
    Image.fromarray((colour * 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BOX).save(os.path.join(WORK, f"park_{key}_ramps.png"))


# ---------------------------------------------------------------- the three tops
def linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def floor(key, look, info):
    """One repeating tile for each top, and the mean colour of it for the light bake."""
    info["tops"] = {}
    for k, (name, t) in enumerate(look["tops"].items()):
        n, size, seed, kind = t["px"], t["tile"] * 1000, 301 + 10 * k + ord(key[0]), t["kind"]
        if kind == "plank":
            c, nr = plank_tile(n, size, t["light"], t["dark"], t["pore"], seed, staves=t["staves"], contrast=t["contrast"])
        elif kind == "terrazzo":
            c, nr = terrazzo_tile(n, size, t["base"], t["chips"], seed)
        elif kind == "strips":
            c, nr = strip_tile(n, size, t["tones"], t["rows"], seed, gloss=t["gloss"])
        elif kind == "slate":
            c, nr = slate_tile(n, size, t["tone"], seed)
        elif kind == "concrete":
            c, nr = concrete_tile(n, size, t["tone"], seed)
        elif kind == "osb":
            c, nr = osb_tile(n, size, t["tone"], seed, t["coat"])
        else:
            c, nr = board_tile(n, size, t["tone"], seed)
        save(f"park_{key}_{name}.webp", c, 82)
        save_relief(f"park_{key}_{name}_nr.webp", nr, None if name == "desk" else (n // 2, n // 2))
        info["tops"][name] = {"tile": t["tile"], "dust": t["dust"], "mean": [round(float(v), 4) for v in linear(c).mean((0, 1))], "along": "x" if name != "table" else "z"}
    info["mat"] = None
    if look["mat"]:
        m, mnr = mat_tile(1024, 100, look["mat"]["colour"], look["mat"]["line"], 331)
        save(f"park_{key}_mat.webp", m, 84)
        save_relief(f"park_{key}_mat_nr.webp", mnr, (512, 512))
        info["mat"] = {"tile": 0.1, "dust": look["mat"]["dust"], "mean": [round(float(v), 4) for v in linear(m).mean((0, 1))]}
    kind = "rain" if key == "B" else "smudge"
    save(f"park_{key}_glass.webp", glass_tile(512, 300, kind), 80, alpha=True)
    info["glass"] = {"tile": 0.30, "kind": kind}


class Ground:
    """The height map laid over the picture of wear: which top is where, how high things stand on it, how far away they are."""

    def __init__(self, w, h):
        W, H = plan["wear"], plan["height"]
        self.w, self.h, self.mm = w, h, 1000 * (3.436 / w)
        hm = np.fromfile(os.path.join(ASSETS, "park_height.bin"), np.uint16).reshape(H["nz"], H["nx"]).astype(np.float32)
        hm[hm == 65535] = -1e5
        u = (np.arange(w) + 0.5) * 3.436 / w - 1.15
        self.x = np.where(u > W["gap"], u + W["shift"], u)
        self.z = (np.arange(h) + 0.5) * 1.380 / h - 0.84
        ix = np.clip(np.round((self.x - H["x0"]) / H["cell"]).astype(int), 0, H["nx"] - 1)
        iz = np.clip(np.round((self.z - H["z0"]) / H["cell"]).astype(int), 0, H["nz"] - 1)
        self.hm = hm[np.ix_(iz, ix)] * H["unit"]
        self.which = np.where(self.x[None] > 1.19, 2, np.where(self.z[:, None] < -0.46, 1, 0))
        self.base = np.array([0.07, 0.17, 0.0], np.float32)[self.which]
        self.away = np.zeros((h, w), np.float32)
        for k, b in enumerate((0.07, 0.17, 0.0)):
            stands = (self.hm > b + 0.0012) & ((self.x[None] > 1.19) == (k == 2))
            d = cv2.distanceTransform((~stands).astype(np.uint8), cv2.DIST_L2, 5) * self.mm
            self.away = np.where(self.which == k, d, self.away)
        self.free = np.abs(self.hm - self.base) < 0.0004


def wear(key, look, traffic, info):
    """What has happened to the tops, from above. red: how much is left of the colour, green: what lies on it (dust, scratches)."""
    W = plan["wear"]
    w, h = W["w"], W["h"]
    g = Ground(w, h)
    rub, scr = (cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) for a in (traffic.rub, traffic.scr))
    use = cv2.resize(traffic.use.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    z, x = np.mgrid[0:h, 0:w].astype(np.float32) * g.mm
    cloud, fluff = noise(x, z, 620, 401, 1.5), noise(x, z, 130, 402, 0.9)
    dust = look["dust"] * (np.exp(-g.away / 9) * (0.25 + 0.75 * fluff) * 0.75 + 0.30 * step(0.55, 0.95, cloud) * (1 - use))
    stain = step(0.62, 0.9, noise(x, z, 900, 403, 1.8)) * 0.10 * look["wear"]
    keep = (1 - 0.82 * np.clip(rub, 0, 1)) * (1 - stain) * (1 - 0.10 * use * look["wear"])
    r = np.random.default_rng(8)
    if look["mat"]:  # the mats end: a thin shadow round them, and old knife cuts across them
        gx = g.x[None] * 1000
        gz = g.z[:, None] * 1000
        d = np.maximum(np.maximum(-1128 - gx, gx - 1128), np.maximum(-418 - gz, gz - 516))
        seam = np.abs(gx - 0.9) * (d < 0) + 99 * (d >= 0)
        keep = keep * (1 - 0.55 * np.exp(-np.clip(d, 0, 99) / 1.6) * (d > 0) * (g.which == 0)) * (1 - 0.5 * np.exp(-seam / 0.5) * (g.which == 0))
        for _ in range(90):
            a = r.choice([0, math.pi / 2, 0.8, r.uniform(0, 3)]) + r.normal(0, 0.02)
            L, px, pz = r.uniform(40, 420), r.uniform(0, 2300), r.uniform(440, 1360)
            k = 1 / g.mm
            end = min(2276.0, px + L * math.cos(a))
            cv2.line(scr, (int(px * k), int(pz * k)), (int(end * k), int((pz + L * math.sin(a)) * k)), float(r.uniform(0.12, 0.42)), 1, cv2.LINE_AA)
    if key == "C":  # ghosts of things that were sprayed here: the outline that stays when the thing is lifted
        mist = noise(x, z, 40, 404, 0.2, lo=40, hi=512)
        for _ in range(26):
            cx, cz, a = r.uniform(40, 3400), r.uniform(20, 1360), r.uniform(0, 3.14)
            lw, lh = r.uniform(16, 90), r.uniform(12, 50)
            dx, dz = (x - cx) * math.cos(a) + (z - cz) * math.sin(a), -(x - cx) * math.sin(a) + (z - cz) * math.cos(a)
            d = np.maximum(np.abs(dx) - lw, np.abs(dz) - lh)
            soft = np.where(d > 0, np.exp(-np.clip(d, 0, 200) / 9) * (0.5 + 0.9 * mist), 0)
            keep *= 1 - np.clip(soft, 0, 0.8) * r.uniform(0.4, 0.9)
    add = np.clip(0.55 * dust + 0.30 * scr, 0, 1)
    save(f"park_{key}_wear.webp", np.stack([keep, add, keep], 2), 66)


# ---------------------------------------------------------------- what lies flat on the tops: tape, stickers, pen marks, painted lines
BASE = {"desk": 0.07, "sill": 0.17, "table": 0.0}
WORDS = {  # text, x, z, length in mm, turn (90 reads for somebody riding to the left, -90 to the right), paint, pen
    "A": [("START", 0.735, 0.200, 60, 90, "cream", 3.6), ("NICE!", -0.222, 0.200, 46, 90, "mustard", 3.6), ("SEND IT", 0.885, -0.730, 78, -90, "coral", 3.2), ("KEEP LEFT", -0.700, -0.760, 96, -90, "teal", 2.6),
          ("YES", 1.690, -0.710, 46, -90, "teal", 4.6), ("SLOW", 1.640, 0.205, 50, 90, "coral", 3.6)],
    "B": [("START", 0.735, 0.200, 60, 90, "cream", 3.2), ("SEND IT", 0.885, -0.730, 78, -90, "mustard", 2.8), ("YES", 1.690, -0.710, 46, -90, "cream", 4.2)],
    "C": [("START", 0.735, 0.200, 64, 87, "ink", 4.2), ("NO KOOKS", -0.222, 0.200, 92, 86, "coral", 3.4), ("WAX IT", -0.050, 0.385, 56, -4, "ink", 3.4), ("SEND IT", 0.880, -0.730, 88, -93, "coral", 4.0), ("KEEP LEFT", -0.700, -0.745, 110, -88, "ink", 3.2),
          ("YES", 1.695, -0.710, 60, -86, "coral", 5.0), ("BONKO", 1.900, 0.180, 150, 94, "ink", 3.2), ("94", -0.760, 0.420, 60, 8, "teal", 6.0)],
}
FLAT = {"A": {"desk": 11, "sill": 8, "table": 9}, "B": {"desk": 8, "sill": 5, "table": 7}, "C": {"desk": 20, "sill": 12, "table": 16}}


def decals(key, look, info):
    W, H = 2048, 1024
    long = {}  # how many metres of line a picture shows, where that is not 0.6
    arts, quads, lines = [], [], []  # pictures; (picture, x, z, w, d, turn, y); (picture, points, width, y)
    r = np.random.default_rng(ord(key[0]))
    p = look["paint"]
    g = Ground(1146, 460)  # 3 mm a pixel

    def keep(art):
        arts.append(art.astype(np.float32))
        return len(arts) - 1

    def top_at(x, z):
        return "table" if x > 1.19 else "sill" if z < -0.46 else "desk"

    def put(k, x, z, w, d, turn=0.0, y=None):
        quads.append((k, x, z, w, d, turn, BASE[top_at(x, z)] + (0.00035 if look["mat"] and top_at(x, z) == "desk" else 0.0) if y is None else y))

    def strip(length_mm, colour, seed, px=760, high=26, ragged=True, alpha=0.97, worn=0.0):
        """A length of tape or a painted line: uneven ends, a little see-through."""
        v, u = np.mgrid[0:high, 0:px].astype(np.float32)
        a = np.ones((high, px), np.float32)
        if ragged:
            for side in (0, 1):
                rag = 4 + 7 * noise(v * 4, v * 0 + 3 + side * 30, 60, 500 + seed + side, 0.4)
                a *= step(rag - 1, rag + 1, u if side == 0 else px - 1 - u)
        a *= step(0.5, 2.0, v) * step(0.5, 2.0, high - 1 - v)
        if worn:
            a *= 1 - worn * step(0.45, 0.85, noise(u * length_mm / px, v * 0.6, 120, 520 + seed, 0.9, stretch=2.5, lo=3))
        tone = 0.90 + 0.14 * noise(u * length_mm / px, v * 0.5, 90, 510 + seed, 1.0, stretch=0.3)
        return np.dstack([np.ones((high, px, 3), np.float32) * col(colour) * tone[..., None], a * alpha])

    # --- painted lines and inlays, laid first
    rect = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]  # noqa: E731
    arc = lambda x, z, rad, a0, a1, n=40: [(x + rad * math.cos(math.radians(a)), z + rad * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]  # noqa: E731
    if key == "A":  # the table is the floor of a sports hall
        white, red, blue = (keep(strip(600, p[c], 20 + i, worn=0.55)) for i, c in enumerate(("cream", "coral", "teal")))
        lines += [(white, rect(1.275, 2.315, -0.800, 0.495), 0.009, 0.0), (red, arc(1.86, -0.24, 0.205, 0, 360, 72), 0.011, 0.0), (white, [(1.275, 0.245), (2.315, 0.245)], 0.009, 0.0),
                  (blue, arc(1.795, 0.495, 0.235, 180, 360, 48), 0.011, 0.0), (blue, [(1.58, -0.800), (1.58, -0.245), (2.315, -0.245)], 0.006, 0.0)]
        thin = keep(strip(300, look["mat"]["line"], 25, ragged=False, alpha=0.8, worn=0.3))
        long[thin] = 0.3
        for x0 in (-1.128, 0.0012):  # what is printed on a cutting mat besides its squares
            m = 0.07 + 0.00035
            lines += [(thin, rect(x0 + 0.014, x0 + 1.1146, -0.404, 0.502), 0.0011, m)]
            for a in (30, 45, 60):
                lines.append((thin, [(x0 + 0.0282, 0.488), (x0 + 0.0282 + 0.5 * math.cos(math.radians(a)), 0.488 - 0.5 * math.sin(math.radians(a)))], 0.0009, m))
            for q in (0.10, 0.20, 0.30):
                lines.append((thin, arc(x0 + 0.0282, 0.488, q, -90, 0, 30), 0.0009, m))
    elif key == "B":  # brass let into the wood
        brass = keep(strip(600, "#c9a24a", 20, ragged=False, worn=0.15))
        lines += [(brass, rect(1.268, 2.322, -0.806, 0.502), 0.0035, 0.0), (brass, rect(1.276, 2.314, -0.798, 0.494), 0.0012, 0.0), (brass, arc(1.86, -0.24, 0.205, 0, 360, 72), 0.0035, 0.0),
                  (brass, rect(-1.115, 1.115, -0.425, 0.505), 0.0035, 0.07), (brass, rect(-1.107, 1.107, -0.417, 0.497), 0.0012, 0.07)]
    else:
        chalk, spray = keep(strip(600, p["cream"], 20, worn=0.95)), keep(strip(600, p["coral"], 21, worn=0.9))
        lines += [(chalk, rect(1.285, 2.305, -0.790, 0.485), 0.012, 0.0), (spray, arc(1.86, -0.24, 0.215, 10, 340, 60), 0.014, 0.0), (chalk, [(1.285, 0.245), (2.305, 0.245)], 0.012, 0.0), (chalk, [(-1.10, 0.335), (1.10, 0.335)], 0.009, 0.07)]

    # --- tape: ramps are taped down at the foot, the sheet to the table, a frame where a run starts
    short, other = keep(strip(60, look["tape"], 5, px=300)), keep(strip(60, p["coral"] if key != "B" else p["mustard"], 6, px=300))
    for kind, a in plan["pieces"]:
        if kind == "quarter":
            t = math.radians(a["turn"])
            c, s = math.cos(t), math.sin(t)
            for w in (-a["width"] / 2 - 0.004, a["width"] / 2 + 0.004):
                for u in (0.03, 0.12):
                    put(short if u < 0.1 else other, a["at"][0] + u * c + w * s, a["at"][1] - u * s + w * c, 0.034, 0.011, a["turn"] + r.normal(0, 5))
    put(short, 1.568, 0.412, 0.060, 0.012, 90 + r.normal(0, 2))
    put(short, 1.5685, 0.487, 0.060, 0.012, 90 + r.normal(0, 2))
    s0 = plan["spawn"]
    for sx in (-1, 1):
        for sz in (-1, 1):
            put(other, s0["x"] + sx * 0.058, s0["z"] + sz * 0.036, 0.020, 0.0055, 0)
            put(other, s0["x"] + sx * 0.0655, s0["z"] + sz * 0.0288, 0.020, 0.0055, 90)

    # --- the numbers along the cutting mats, and who made them
    if key == "A":
        for n in range(1, 12):
            a = stickers.Art(96, 60)
            a.text(str(n * 10), 50, 14, 32, look["mat"]["line"], 5.5, gap=0.3)
            k = keep(a.done())
            for x0 in (-1.128, 0.0012):
                put(k, x0 + n * 0.1, 0.508, 0.0115, 0.0072, 0)
        for x0, text in ((-1.128, "SLOWCUT A0 - HEALS BY ITSELF. MOSTLY."), (0.0012, "SLOWCUT A0 - NOT FOR SKATING")):
            a = stickers.Art(1000, 40)
            a.text(text, 50, 1.0, 2.0, look["mat"]["line"], 0.36, gap=0.34, fit=96)
            put(keep(a.done()), x0 + 0.78, -0.411, 0.30, 0.012, 0)

    # --- written by hand with a paint pen
    taken = [(s0["x"], s0["z"], 0.085)]
    for k, (text, x, z, wide, turn, shade, pen) in enumerate(WORDS[key]):
        ratio = 0.30 if len(text) < 6 else 0.20
        px = int(wide * 5)
        art = cv2.resize(lettering(text, p[shade], ratio, pen, wob=1.3, seed=k + 3), (px, int(px * ratio)), interpolation=cv2.INTER_AREA)
        v, u = np.mgrid[0:art.shape[0], 0:px].astype(np.float32) / 5
        art[:, :, 3] *= 1 - 0.75 * step(0.70, 0.95, noise(u, v, 30, 530 + k, 0.8, lo=3))
        put(keep(art), x, z, wide / 1000, wide * ratio / 1000, turn)
        taken.append((x, z, wide / 2000 + 0.004))

    # --- stickers and paint drips wherever there is room
    names = [n for n in stickers.STICKERS if n != "checker"]
    r.shuffle(names)
    n_at = 0
    cut = {}
    for top, count in FLAT[key].items():
        x0, x1, z0, z1, _y = plan["surfaces"][top]
        for _ in range(count):
            nm = names[n_at % len(names)]
            n_at += 1
            _, w, d = stickers.STICKERS[nm]
            k = float(r.uniform(0.9, 1.3))
            rad = math.hypot(w, d) / 2000 * k
            for _try in range(400):
                x, z = r.uniform(x0 + rad + 0.01, x1 - rad - 0.01), r.uniform(z0 + rad + 0.01, z1 - rad - 0.01)
                iu, iz = int(np.argmin(np.abs(g.x - x))), int(np.argmin(np.abs(g.z - z)))
                if g.away[iz, iu] < rad * 1000 + 6 or any(math.hypot(x - a, z - b) < rad + c + 0.02 for a, b, c in taken):
                    continue
                break
            else:
                continue
            taken.append((x, z, rad))
            if nm not in cut:
                pw, ph = int(w * 6.5), int(d * 6.5)
                art = stickers.draw(nm, pw, ph, look["prints"])
                v, u = np.mgrid[0:ph, 0:pw].astype(np.float32) / 6.5
                scrape = step(0.84, 0.94, noise(u + n_at * 37, v + n_at * 11, 60, 520, 0.8, stretch=6, lo=3) * (0.66 + 0.2 * look["wear"]))
                art[:, :, 3] *= 1 - 0.9 * scrape
                cut[nm] = keep(art)
            put(cut[nm], x, z, w * k / 1000, d * k / 1000, r.normal(0, 22) + (90 if r.random() < 0.4 else 0))
    for _ in range({"A": 5, "B": 3, "C": 9}[key]):  # drips
        n = 130
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1
        a = np.zeros((n, n), np.float32)
        for k in range(16):
            rad = 0.34 if k == 0 else 0.03 + 0.10 * r.random() ** 2
            cx, cy = (0, 0) if k == 0 else r.normal(0, 0.42, 2)
            a = np.maximum(a, 1 - step(rad - 0.015, rad + 0.015, np.hypot(xx - cx, (yy - cy) * r.uniform(0.8, 1.2))))
        c = p[["coral", "mustard", "teal", "sky", "ink"][int(r.integers(0, 5))]]
        k = keep(np.dstack([np.ones((n, n, 3), np.float32) * col(c), a * 0.96]))
        for _ in range(2):
            top = ["desk", "sill", "table"][int(r.integers(0, 3))]
            x0, x1, z0, z1, _y = plan["surfaces"][top]
            x, z = r.uniform(x0 + 0.03, x1 - 0.03), r.uniform(z0 + 0.03, z1 - 0.03)
            iu, iz = int(np.argmin(np.abs(g.x - x))), int(np.argmin(np.abs(g.z - z)))
            if g.away[iz, iu] > 14:
                put(k, x, z, 0.022, 0.022, r.uniform(0, 360))

    # --- everything into one picture
    sizes = [(a.shape[1], a.shape[0]) for a in arts]
    spots = atlas.pack(sizes, W, H, 8, turn=False)
    assert spots, "flat things do not fit"
    sheet = np.zeros((H, W, 4), np.float32)
    uv = []
    for a, (w, h), (x, y, _t) in zip(arts, sizes, spots):
        sheet[y:y + h, x:x + w] = a
        uv.append([round(v, 5) for v in (x / W, y / H, w / W, h / H)])
    a = sheet[:, :, 3] > 0.02  # colour runs on under the clear parts so the edges do not go dark
    near = ndimage.distance_transform_edt(~a, return_distances=False, return_indices=True)
    sheet[:, :, :3] = sheet[near[0], near[1], :3]
    save(f"park_{key}_decals.webp", sheet, 82, alpha=True)
    info["lines"] = [{"uv": uv[k], "run": long.get(k, 0.6), "w": w, "y": round(y, 5), "pts": [[round(float(x), 4), round(float(z), 4)] for x, z in pts]} for k, pts, w, y in lines]
    info["decals"] = [{"uv": uv[k], "x": round(float(x), 4), "z": round(float(z), 4), "w": round(w, 4), "d": round(d, 4), "turn": round(float(t), 1), "y": round(y, 5)} for k, x, z, w, d, t, y in quads]
    print("  flat things", len(quads), "lines", len(lines), "fill", atlas.used_height(sizes, spots, 8), "of", H)


# ---------------------------------------------------------------- scenery
def scenery(key, look):
    n = plan["scenery"]
    colour = np.zeros((n, n, 3), np.float32) + 0.5
    orm = np.zeros((n, n, 3), np.float32)
    orm[:] = (0.6, 0, 0.6)
    table = {**SWATCHES, **look["swatches"], "wall": (look["wall"], 0.9, 0)}
    rough = {"cover": 0.32, "deck": 0.30, "poster": 0.62, "can": 0.30, "sheet": 0.4, "photo": 0.35, "cam": 0.45, "leaf": 0.34, "cactus": 0.6, "radio": 0.5}
    for nm, cell in plan["cells"].items():
        x, y, w, h = cell["rect"]
        if cell["print"]:
            c = stickers.draw(nm, w, h, look["prints"])[:, :, :3]
            o = (rough.get(nm.split("_")[0], 0.5), 0, 0.5)
        else:
            got = table.get(nm)
            assert got, f"no colour for {nm}"
            c, o = col(got[0]), (got[1], got[2], got[1])
        g = 3  # run over the edge for small mips
        big = np.s_[max(0, y - g):y + h + g, max(0, x - g):x + w + g]
        colour[big] = np.pad(c, ((min(g, y), g), (min(g, x), g), (0, 0)), "edge")[:colour[big].shape[0], :colour[big].shape[1]] if cell["print"] else c
        orm[big] = o
    save(f"park_{key}_set.webp", colour, 80)
    save(f"park_{key}_set_orm.webp", orm, 80, size=(n // 4, n // 4))
    Image.fromarray((colour * 255).astype(np.uint8)).save(os.path.join(WORK, f"park_{key}_set.png"))


def traffic_for(key, look):
    """Drawing every run takes a minute, so it is kept until the pieces or the number of marks change."""
    name = os.path.join(WORK, f"park_traffic_{key}.npz")
    tag = hashlib.md5((json.dumps([plan["pieces"], plan["wear"], look["marks"]]) + inspect.getsource(Traffic)).encode()).hexdigest()
    t = Traffic.__new__(Traffic)
    if os.path.exists(name):
        got = np.load(name)
        if str(got["tag"]) == tag:
            t.gap, t.shift, t.x0, t.z0, t.px = plan["wear"]["gap"], plan["wear"]["shift"], -1.15, -0.84, 3.0
            t.rub, t.scr, t.use = (got[k].astype(np.float32) / 255 for k in ("rub", "scr", "use"))
            return t
    t = Traffic(plan, look["marks"])
    np.savez_compressed(name, tag=tag, **{k: np.round(np.clip(getattr(t, k), 0, 1) * 255).astype(np.uint8) for k in ("rub", "scr", "use")})
    return t


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--only=")), ["ramps", "floor", "wear", "decals", "set", "detail"])
    for key in args or list(LOOKS):
        LOOK, look, t0 = key, LOOKS[key], time.time()
        print("LOOK", key)
        path = os.path.join(ASSETS, f"park_{key}.json")
        info = json.load(open(path)) if os.path.exists(path) else {}
        traffic = traffic_for(key, look) if {"ramps", "wear"} & set(only) else None
        if "floor" in only:
            floor(key, look, info)
        if "wear" in only:
            wear(key, look, traffic, info)
        if "decals" in only:
            decals(key, look, info)
        if "set" in only:
            scenery(key, look)
        if "ramps" in only:
            ramps(key, look, traffic)
        if "detail" in only and key == (args or list(LOOKS))[0]:
            save("park_detail.webp", detail_tile(512, 26), 80)
        json.dump(info, open(path, "w"), separators=(",", ":"))
        print(f"PAINTED {key} {time.time() - t0:.0f} s")
