"""Making pictures in plain numpy and Pillow. Everything is linear light, white = 1; save() writes sRGB with a grain of one step against banding.

    a = Art("chips", bg="#f2b010")
    a.text("NOW EVEN", "Anton-Regular.ttf", cap=.1, x=.06, y=.3, col="#fff4dc", align="l")
    a.part("chip", .6, .5, .7)          # a picture drawn by Blender (cache/signs/parts/chip.npy, linear, with alpha)
    a.save()
x y in parts of the picture, y from the TOP, sizes in parts of the picture's HEIGHT.
"""
import fcntl
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from signs.fx import blur, fbm, ss                                             # noqa: F401
from signs.spec import CACHE, FONTS, PARTS, S, size_px

os.makedirs(PARTS, exist_ok=True)


def lin(c):
    """'#rrggbb' or (0..255 sRGB) -> linear"""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    c = np.asarray(c, np.float32) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def lum(a):
    return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722


def font(name, px, wght=None):
    f = ImageFont.truetype(FONTS + name, px)
    if wght is not None:
        ax = f.get_variation_axes()
        f.set_variation_by_axes([wght if b"eight" in x["name"] or "eight" in str(x["name"]) else x["default"] if "default" in x else x["maximum"] for x in ax])
    return f


_cap = {}


def capratio(name):
    if name not in _cap:
        _cap[name] = -ImageFont.truetype(FONTS + name, 1000).getbbox("H", anchor="ls")[1] / 1000
    return _cap[name]


def words(t, name, cap, wght=None, track=0.0, over=4, slant=0.0):
    """mask of a line of text. cap: height of the capitals in points; track: extra space in parts of the type size. Returns (mask, x of the start, baseline row)"""
    px = cap / capratio(name)
    f = font(name, max(4, int(round(px * over))), wght)
    x, X = 0.0, []
    for i, c in enumerate(t):                                                # pairs, so that kerning stays right
        X.append(x)
        nxt = t[i + 1] if i + 1 < len(t) else ""
        x += (f.getlength(c + nxt) - f.getlength(nxt) if nxt else f.getlength(c)) + track * px * over
    x -= track * px * over
    asc, desc = int(px * over * 1.25), int(px * over * .55)
    m = int(px * over * .5)
    W, H = int(x + 2 * m), asc + desc
    W += (-W) % over
    H += (-H) % over
    im = Image.new("L", (W, H))
    d = ImageDraw.Draw(im)
    if track == 0:
        d.text((m, asc), t, font=f, fill=255, anchor="ls")
    else:
        for c, q in zip(t, X):
            one = Image.new("L", (W, H))
            ImageDraw.Draw(one).text((m + q, asc), c, font=f, fill=255, anchor="ls")
            im.paste(255, (0, 0), one)
    if slant:
        im = im.transform((W, H), Image.AFFINE, (1, slant, -slant * asc, 0, 1, 0), Image.BICUBIC)
    a = np.asarray(im, np.float32) / 255
    a = a.reshape(H // over, over, W // over, over).mean((1, 3))
    ink = np.nonzero(a.max(0) > .02)[0]
    return a, m / over, asc / over, x / over, (ink[0], ink[-1] + 1) if len(ink) else (0, 1)


def shift(m, W, H, x, y):
    """mask m put into an empty W x H picture with its upper left corner at (x, y), parts of a point allowed"""
    return np.asarray(Image.fromarray(m).transform((W, H), Image.AFFINE, (1, 0, -x, 0, 1, -y), Image.BICUBIC), np.float32)


class Art:
    def __init__(s, name, bg="#000000", px=None, seed=None, clear=False):
        """clear=True: starts empty and keeps its alpha: a layer for moves.py"""
        s.name = name
        s.W, s.H = px or size_px(name)
        s.a = np.zeros((s.H, s.W, 3), np.float32) + (0 if clear else lin(bg))
        s.al = np.zeros((s.H, s.W), np.float32) if clear else None
        s.r = np.random.default_rng(seed if seed is not None else sum(map(ord, name)))
        s.last = None
        s.boxes = []                                                         # (words, x0, x1, y0, y1, height of the capitals) of every line of text, for check()
        s.inner = (0.0, 1.0, 0.0, 1.0)                                       # inside of a printed frame: text has to stay in it

    @property
    def xy(s):
        """picture coordinates in units of the height, from the upper left corner"""
        y, x = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
        return (x + .5) / s.H, (y + .5) / s.H

    def grad(s, stops, angle=0.0):
        """background from colours: [(0, '#..'), (1, '#..')] from top to bottom, turned by angle"""
        x, y = s.xy
        q = np.radians(angle)
        v = (y - .5) * np.cos(q) + (x - .5 * s.W / s.H) * np.sin(q)
        v = (v - v.min()) / (v.max() - v.min())
        p = [a for a, _ in stops]
        c = np.stack([np.asarray(lin(b)) if isinstance(b, str) else np.asarray(b, float) for _, b in stops])
        s.a = np.stack([np.interp(v, p, c[:, i]) for i in range(3)], -1).astype(np.float32)
        return s

    def over(s, rgb, al):
        rgb = lin(rgb) if isinstance(rgb, str) else rgb
        al = al[..., None] if al.ndim == 2 else al
        s.a = s.a * (1 - al) + np.asarray(rgb, np.float32) * al
        if s.al is not None:
            s.al = s.al * (1 - al[..., 0]) + al[..., 0]
        return s

    def add(s, rgb, k):
        s.a = s.a + (lin(rgb) if isinstance(rgb, str) else np.asarray(rgb, np.float32)) * k[..., None]
        return s

    def mask(s, t, fnt, cap, x=.5, y=.5, align="c", wght=None, track=0.0, fit=None, slant=0.0, rot=0.0):
        """mask of a line; y is the BASELINE. fit: largest width in parts of the picture's width"""
        c = cap * s.H
        m, x0, base, adv, (i0, i1) = words(t, fnt, c, wght, track, slant=slant)
        if fit and (i1 - i0) > fit * s.W:
            c *= fit * s.W / (i1 - i0)
            m, x0, base, adv, (i0, i1) = words(t, fnt, c, wght, track, slant=slant)
        px = x * s.W - (i0 if align == "l" else i1 if align == "r" else (i0 + i1) / 2)
        o = shift(m, s.W, s.H, px, y * s.H - base)
        if rot:
            o = np.asarray(Image.fromarray(o).rotate(rot, Image.BICUBIC, center=(x * s.W, y * s.H)), np.float32)
        s.last = dict(x0=(px + i0) / s.W, x1=(px + i1) / s.W, cap=c / s.H)
        return np.clip(o, 0, 1)

    def text(s, t, fnt, cap, x=.5, y=.5, col="#ffffff", a=1.0, on=False, **kw):
        """on=True: lies on other text on purpose (a sticker over an old price)"""
        m = s.mask(t, fnt, cap, x, y, **kw)
        s.over(col, m * a)
        s.box(t, m, on)
        return s

    def box(s, t, m, on=False):
        r, c = np.nonzero(m.max(1) > .15)[0], np.nonzero(m.max(0) > .15)[0]
        if len(r) and not on:
            s.boxes.append((t, float(c[0] / s.W), float((c[-1] + 1) / s.W), float(r[0] / s.H), float((r[-1] + 1) / s.H), s.last["cap"] if s.last else .1))

    def part(s, name, x=.5, y=.5, w=1.0, rot=0.0, gain=1.0, dev=None, shadow=None, a=1.0, flip=False, edge=0.0):
        """picture from Blender, w = its width in parts of the picture's width"""
        q = load(name)
        if flip:
            q = q[:, ::-1]
        if edge:                                                             # the faint shadow round it ends softly before the edge of the picture
            u, v = (np.arange(n) + .5 for n in (q.shape[1], q.shape[0]))
            q = q * (ss(np.minimum(v, v[::-1]), 0, edge * q.shape[1])[:, None] * ss(np.minimum(u, u[::-1]), 0, edge * q.shape[1])[None])[..., None]
        if dev:
            q = np.concatenate([dev(q[..., :3] / np.maximum(q[..., 3:], 1e-4)) * q[..., 3:], q[..., 3:]], -1)
        q = lay(q, s.W, s.H, x * s.W, y * s.H, w * s.W, rot)
        al = np.clip(q[..., 3:], 0, 1) * a
        if shadow:
            dx, dy, r, k = shadow
            sh = blur(shift(al[..., 0], s.W, s.H, dx * s.H, dy * s.H), r * s.H)
            s.a = s.a * (1 - k * sh[..., None])
            if s.al is not None:
                s.al = s.al * (1 - k * sh) + k * sh
        s.a = s.a * (1 - al) + q[..., :3] * gain * a
        if s.al is not None:
            s.al = s.al * (1 - al[..., 0]) + al[..., 0]
        return s

    def save(s, name=None, alpha=None, mean=True, **kw):
        note("texts", name or s.name, dict(ratio=s.W / s.H, inner=s.inner, boxes=s.boxes))
        for l in faults(name or s.name):
            print("  TEXT FAULT", l, flush=True)
        a = s.a
        if s.al is not None:
            alpha, a = s.al, s.a / np.maximum(s.al, 1e-3)[..., None]
        save(name or s.name, a, alpha, s.name if mean and not name else None, **kw)
        return s


def faults(name):
    """lines of text that run into each other, over the edge or into the printed frame. Used by save(), sheet.py and sheetpy.py"""
    try:
        d = json.load(open(CACHE + "/texts.json"))[name]
    except (OSError, ValueError, KeyError):
        return []
    k, B, o = d["ratio"], d["boxes"], []
    x0, x1, y0, y1 = d["inner"]
    for i, (t, a0, a1, b0, b1, c) in enumerate(B):
        m = max(.12 * c, .006)                                               # air: an eighth of the capitals at least
        if a0 * k < x0 * k + m or a1 * k > x1 * k - m or b0 < y0 + m * .5 or b1 > y1 - m * .5:
            o.append(f"{name}: '{t}' touches the frame or the edge")
        for u, p0, p1, q0, q1, e in B[i + 1:]:
            if u == t:                                                       # the same words again = their shadow
                continue
            g = max(.10 * min(c, e), .004)
            side, updown = max(p0 - a1, a0 - p1) * k, max(q0 - b1, b0 - q1)
            if side < max(g, .22 * min(c, e)) and updown < g * .5:
                o.append(f"{name}: '{t}' and '{u}' touch (gap across {side:.3f}, down {updown:.3f} of the height)")
    return o


def lay(q, W, H, cx, cy, w, rot=0.0):
    """premultiplied picture q put into W x H, middle at (cx, cy), width w in points"""
    k = w / q.shape[1]
    while k < .5:                                                            # halve first, otherwise it sparkles
        h2, w2 = q.shape[0] // 2 * 2, q.shape[1] // 2 * 2
        q = q[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2, -1).mean((1, 3))
        k = w / q.shape[1]
    c, s_ = np.cos(np.radians(rot)) / k, np.sin(np.radians(rot)) / k
    hx, hy = q.shape[1] / 2, q.shape[0] / 2
    M = (c, -s_, hx - c * cx + s_ * cy, s_, c, hy - s_ * cx - c * cy)
    return np.stack([np.asarray(Image.fromarray(q[..., i].astype(np.float32)).transform((W, H), Image.AFFINE, M, Image.BICUBIC)) for i in range(q.shape[2])], -1)


def load(name):
    """linear picture with alpha (premultiplied) drawn by Blender"""
    q = np.load(f"{PARTS}/{name}.npy").astype(np.float32)
    q[..., :3] = np.minimum(q[..., :3], 7.0)                                 # white in any case; larger numbers ring when the picture is made smaller (dark lines round a flame)
    return q


def have(*names):
    return all(os.path.exists(f"{PARTS}/{n}.npy") for n in names)


def film(ev=0.0, contrast=1.0, sat=1.0, white=6.0):
    """development of a photograph: scene light -> print, white = 1 with a soft shoulder"""
    def f(x):
        x = np.maximum(x, 0) * 2.0 ** ev
        l = np.maximum(lum(x), 1e-6)[..., None]
        x = np.maximum(l + (x - l) * sat, 0)
        if contrast != 1:
            x = .18 * (x / .18) ** contrast
        return np.clip(x * (1 + x / white ** 2) / (1 + x) * (1 + 1 / 1.0) / (1 + 1 / white ** 2) / 1.0, 0, 1) if False else np.clip(shoulder(x, white), 0, 1)
    return f


def shoulder(x, white):
    """straight up to .6, then a soft bend that reaches 1 at `white`"""
    k = .6
    y = np.maximum(x - k, 0)
    r = 1 - k
    m = max(white - k, r + .01)
    s = r * (1 - np.exp(-y / r)) / (1 - np.exp(-m / r))
    return np.where(x < k, x, k + s)


_L = {}


def _tri(T, u):
    n = T.shape[0]
    u = np.clip(u, 0, 1) * (n - 1)
    i = np.minimum(u.astype(np.int32), n - 2)
    w = u - i
    o = np.zeros(u.shape, np.float32)
    for c in range(8):
        d = (c >> 2 & 1, c >> 1 & 1, c & 1)
        k = 1.0
        for j in range(3):
            k = k * (w[..., j] if d[j] else 1 - w[..., j])
        o += k[..., None].astype(np.float32) * T[i[..., 0] + d[0], i[..., 1] + d[1], i[..., 2] + d[2]]
    return o


def lut():
    if not _L:
        z = np.load(CACHE + "/lut.npz")
        _L.update(fwd=z["fwd"], inv=z["inv"])
    return _L


def seen(x):
    """scene light -> what the film shows (sRGB coded)"""
    return _tri(lut()["fwd"], (np.log2(np.maximum(x, 2.0 ** -10)) + 10) / 16)


def unseen(d, peak=.955):
    """what one wants to see in the film (sRGB coded, 0 to 1) -> scene light. peak: how bright white may get on the screen"""
    return np.concatenate([_tri(lut()["inv"], b * peak) for b in np.array_split(np.clip(d, 0, 1), 8)])


def save(name, a, alpha=None, mean=None, peak=.955, gain=None):
    """a = the picture as it should LOOK in the film (linear light of a screen, white = 1). It is stored turned back through the film's colours."""
    r = np.random.default_rng(1)
    if gain is None:
        gain = S[mean][4] if mean else S.get(name, (0, 0, 0, 0, S.get(name.split("_")[0], (0, 0, 0, 0, 3.0))[4]))[4]
    if gain and os.path.exists(CACHE + "/lut.npz") and not name.startswith("strip_"):
        a = unseen(srgb(a), peak) / gain
        if a.max() > 1.02:
            print(name, "brighter than the gain allows in", round(float((a.max(-1) > 1).mean()) * 100, 1), "% of the picture, needs", round(float(a.max()) * gain, 2))
    q = srgb(a) * 255 + (r.random(a.shape[:2] + (1,)) - .5)
    q = np.clip(np.rint(q), 0, 255).astype(np.uint8)
    if alpha is not None:
        q = np.concatenate([q, np.clip(np.rint(alpha * 255), 0, 255).astype(np.uint8)[..., None]], -1)
    p = f"{CACHE}/{name}.png"
    tmp = f"{CACHE}/.{name}.{os.getpid()}.png"
    Image.fromarray(q).save(tmp, compress_level=3)
    os.replace(tmp, p)
    if gain and not name.startswith("strip_") and alpha is None:                  # for looking: out/signs/a_<name>.jpg, as the film shows it
        im = Image.fromarray(q[..., :3])
        k = min(1, 1400 / im.width, 1500 / im.height)
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        v = seen(lin(np.asarray(im, np.float32)) * gain)
        Image.fromarray(np.uint8(np.clip(v, 0, 1) * 255 + .5)).save(f"/root/worlds/out/signs/a_{name}.jpg", quality=93)
    if mean:
        g = S[mean][4]
        m = [float(x) for x in np.clip(a, 0, 1).mean((0, 1)) * g]
        note("means", mean, m)
        print(f"{name}: {q.shape[1]}x{q.shape[0]}, mean {m[0]:.2f} {m[1]:.2f} {m[2]:.2f}", flush=True)
    else:
        print(f"{name}: {q.shape[1]}x{q.shape[0]}", flush=True)


def note(file, key, v):
    p = f"{CACHE}/{file}.json"
    with open(p + ".lock", "a") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try:
            d = json.load(open(p))
        except (OSError, ValueError):
            d = {}
        d[key] = v
        with open(p + ".new", "w") as f:
            json.dump(d, f, indent=0)
        os.replace(p + ".new", p)


# ---------------------------------------------------------------- what makes a picture look like it hangs outside
def tubes(a, w, h, seed=0, along="h", pitch=.28, strength=.16, warm=.10, flies=5, edge=.35, dead=None):
    """light box: fluorescent tubes behind milky plastic. w h in metres. Multiplies the picture."""
    H, W = a.shape[:2]
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x + .5) / W * w, (y + .5) / H * h
    u, L, v = (Y, h, X) if along == "h" else (X, w, Y)
    V = w if along == "h" else h
    n = max(2, int(round(L / pitch)))
    p = L / n
    o = np.zeros((H, W, 3), np.float32)
    seg = max(1, int(round(V / 1.5)))
    for i in range(n):
        for j in range(seg):
            c = p * (i + .5) + r.normal(0, .004)
            b = 1 + r.normal(0, .05)
            if dead and (i, j) in dead:
                b = .12
            t = r.normal(0, .05)
            col = np.array([1 + t, 1, 1 - t * 1.3], np.float32) * b
            # light of a tube on the plastic: narrow top, long feet
            d2 = (u - c) ** 2
            g = np.exp(-d2 / (2 * (p * .42) ** 2)) * .55 + .45 / (1 + d2 / (p * .8) ** 2)
            a0, a1 = V * j / seg + .03, V * (j + 1) / seg - .03
            m = ss(v, a0 - .08, a0 + .08) * (1 - ss(v, a1 - .08, a1 + .08))
            o += (g * (m * .9 + .1))[..., None] * col
    o /= o.mean((0, 1), keepdims=True)
    o = 1 + (o - 1) * strength / max(.02, float(o[..., 1].std())) * .5
    e = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    k = 1 - edge * np.exp(-e / .07)
    age = fbm(H, W, H * .9, 4, .5, seed + 1)
    yel = np.stack([1 - age * .02, 1 - warm * .35 * age, 1 - warm * (.5 + age)], -1)
    a = a * o * k[..., None] * yel
    dirt = fbm(H, W, max(20, H * .3), 5, .6, seed + 2)                           # dust and rain runs on the outside, more at the bottom
    run = fbm(H, W, 60, 4, .6, seed + 3, (12, .35))
    a = a * (1 - (.10 * ss(dirt, .45, .85) + .10 * ss(run, .5, .9) * (Y / h))[..., None])
    for i in range(flies):                                                    # insects that found their way in and not out
        fx, fy = r.uniform(.04, .96) * w, h - .02 - abs(r.normal(0, .02))
        s_ = r.uniform(.005, .011)
        q = r.uniform(0, 3.1)
        dx, dy = X - fx, Y - fy
        a1, b1 = dx * np.cos(q) + dy * np.sin(q), -dx * np.sin(q) + dy * np.cos(q)
        f = np.exp(-((a1 / s_) ** 2 + (b1 / s_ / .5) ** 2) ** 1.5)
        f = np.maximum(f, np.exp(-((dx / .03) ** 2 + (dy / .012) ** 2)) * .35)
        a = a * (1 - .8 * f[..., None])
    return a


def vignette(a, k=.25, p=2.2):
    H, W = a.shape[:2]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((x / W - .5) * 2, (y / H - .5) * 2) / 1.414
    return a * (1 - k * d[..., None] ** p)
