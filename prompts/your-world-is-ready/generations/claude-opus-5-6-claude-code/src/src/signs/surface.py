"""The surfaces of the signs: LED wall, light box, running ribbon, bulbs, paint. Called by lib.material."""
import json
import os

import bpy

from signs import lib
from signs.nodes import S as Sock, mat
from signs.spec import CACHE, S

FLAT = bool(os.environ.get("SIGNS_FLAT"))
PX = .000502                                         # metres that one point of the 2560 wide picture covers, per metre of distance (28 mm lens)
EARTH = "/root/worlds/cache/pixel/"


def seed_of(name):
    return sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 97 + .5


def _uv(g, a, w, h):
    """uv inside a layer: its middle, width and turn in metres of the sign"""
    import math
    im = a["_im"]
    lw = a["w"] * w
    lh = lw * im.size[1] / max(1, im.size[0])
    c, s = math.cos(math.radians(a["rot"])), math.sin(math.radians(a["rot"]))
    x0, y0 = a["x"] * w, a["y"] * h
    rows = []
    for (p, q, o) in ((c / lw, s / lw, .5 - (c * x0 + s * y0) / lw), (-s / lh, c / lh, .5 - (-s * x0 + c * y0) / lh)):
        rows.append((p * w, q * h, o))
    v = g.vec(g._quv.x, g._quv.y, 1.0)
    out = []
    for r in rows:
        n = g.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        g.put(n.inputs[0], v)
        n.inputs[1].default_value = r
        out.append(Sock(g, n.outputs["Value"]))
    return g.vec(out[0], out[1], 0.0)


def picture(g, name, t, w, h):
    s = lib.take(t)
    if name == "earth":
        return earth(g, t, w, h)
    f = lib.LAYERS.get(name)
    layers = None
    if f:
        layers = [q for q in f(s) if q["a"] > .001]
        if any(lib.path(q["img"]) is None for q in layers):                      # not all of it is there yet
            layers = None
    if not layers:
        p = lib.path(name) or (lib.STAND % name)
        if not os.path.exists(p):
            return g.rgb(tuple(min(1, x) for x in lib.LIST[name]["mean"]))
        return g.image(p, g._quv, ext="EXTEND")
    col = None
    for q in layers:
        p = lib.path(q["img"])
        q["_im"] = bpy.data.images.load(p, check_existing=True)
        c, al = g.image(p, _uv(g, q, w, h), ext="REPEAT" if q["wrap"] else "CLIP", alpha=True)
        if q["gain"] != 1:
            c = c * g.vec(q["gain"], q["gain"], q["gain"])
        if col is None:
            col = c if q["a"] >= .999 else c * g.vec(q["a"], q["a"], q["a"])
        elif q["add"]:
            k = al * q["a"]
            col = col + c * g.vec(k, k, k)
        else:
            col = g.mix(col, c, al * q["a"])
    return col


def earth(g, t, w, h):
    """the Earth of the helper `pixel` (linear light), the words come up between 37.4 and 38.0"""
    p = next((EARTH + f for f in ("earth_7200x4050.exr", "earth_1800x1012.exr") if os.path.exists(EARTH + f)), None)
    if p:
        c = g.image(p, g._quv, ext="EXTEND")
        g._scale = 1.0 / S["earth"][4] * EARTH_GAIN
        c = c * g.vec(g._scale, g._scale, g._scale)
    else:
        q = lib.path("earth_own") or (lib.STAND % "earth")
        c = g.image(q, g._quv, ext="EXTEND")
        if "stand_" in q:                                                       # the stand-in has its words painted in: hide them
            return c
    a = lib.smooth((t - 37.4) / .6) if t > 20 else 1.0
    w = lib.path("earth_words")
    if w:                                                                       # also at strength 0, so that every second has the same nodes
        k = g.image(w, g._quv, ext="EXTEND")
        c = c * (1.0 - k.x * a) + g.rgb((.80, .83, .87)) * (k.x * a)
    return c


EARTH_GAIN = 2.5                                                              # the strength pixel uses (scene.GAIN): so nothing jumps between that place and the square


def view(g):
    """1 when seen from the front, 0 from the side"""
    n = g.n("ShaderNodeNewGeometry")
    d = g.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.links.new(n.outputs["Incoming"], d.inputs[0])
    g.links.new(n.outputs["Normal"], d.inputs[1])
    return Sock(g, d.outputs["Value"]).abs()


def g3(g, x):
    return g.vec(x, x, x)


def led(g, name, col, w, h, gain, t=0.0):
    p, sd = lib.PITCH.get(name, .012), seed_of(name)
    X, Y = g.uv.x * w, g.uv.y * h
    d = g.dist
    px = d * PX
    # cabinets and the small modules in them: each a little different in brightness and colour
    cw, ch = w / round(w / .96), h / round(h / .96)
    nx, ny = X / cw, Y / ch
    cab = g.vec(nx.floor(), ny.floor(), sd)
    r = g.n("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    g.put(r.inputs["Vector"], cab)
    rc = Sock(g, r.outputs["Color"])
    mod = g.white(g.vec((nx * 4).floor(), (ny * 3).floor(), sd + 7.0))
    k = (rc.x - .5) * .055 + (mod - .5) * .025 + 1.0
    slow = g.noise(g.vec(X, Y, sd), .16, 1, .5)
    k = k * (slow.map(.3, .7, .94, 1.05))
    tint = g.vec((rc.y - .5) * .028 + 1.0, 1.0, (rc.z - .5) * .035 + 1.0)
    # seams: 3 mm wide; far away one picture point wide and as much weaker

    def seam(u, size, wide, depth):
        f = u.frac()
        e = f.min(1.0 - f) * size
        sw = (px * .9).max(wide)
        return 1.0 - (e < sw * .5) * (wide / sw) * depth
    sm = seam(nx, cw, .004, .85) * seam(ny, ch, .004, .85) * seam(nx * 4, cw / 4, .0012, .5) * seam(ny * 3, ch / 3, .0012, .5)
    k = k * sm
    face = (rc.x * .5 + .75) * sm                                               # the dark face of the wall, every cabinet its own
    if name == "earth":                                                         # the place before (pixel) shows an even wall: at 37.27 s it is even here too, the cabinets and seams come up until 37.9 s
        b = lib.smooth((t - 37.27) / .63) if t > 20 else 1.0
        k, face = (k - 1.0) * b + 1.0, (face - 1.0) * b + 1.0
        tint = (tint - g.vec(1.0, 1.0, 1.0)) * g.vec(b, b, b) + g.vec(1.0, 1.0, 1.0)
    # single lamps, only close by
    near = (p / px).ss(2.2, 5.0)
    fx, fy = (X / p).frac() - .5, (Y / p).frac() - .5
    dot = ((fx * fx + fy * fy) * -26.0).exp() * 8.6
    k = k * g.mix(1.0, dot.min(5.0), near)
    # a few dead lamps, one stuck line
    dead = g.white(g.vec((X / p).floor(), (Y / p).floor(), sd + 3.0)) > .0006
    k = k * dead
    c = col * tint * g3(g, k)
    bad = DEAD.get(name)
    if bad:                                                                     # a module that has gone dark, and one that shows only green and blue
        (i, j), (i2, j2) = bad
        q = ((nx * 2).floor() - i).abs() + ((ny * 2).floor() - j).abs()
        c = c * g3(g, (q > .5) * .985 + .015)
        q2 = ((nx * 2).floor() - i2).abs() + ((ny * 2).floor() - j2).abs() < .5
        c = c * g.vec(1.0 - q2 * .75, 1.0 - q2 * .12, 1.0)
    # from the side: darker, a little bluer; black is the dark face of the wall, not nothing
    f = view(g)
    side = f.map(.0, .8, .34, 1.0, smooth=True)
    c = c * g.vec(f.map(0, .8, .80, 1.0), f.map(0, .8, .93, 1.0), 1.0)
    c = c * g3(g, side * gain)
    c = c + g.vec(.0036, .0040, .0050) * g3(g, face)
    return c, .035


DEAD = {}                                                                     # name -> two modules (column, row); at film size it reads as a fault of the drawing, so nobody has one


def ribbon(g, name, t, w, h, gain):
    R = lib.RIBBON[name]
    p = R["pitch"]
    strip = lib.path("strip_" + name)
    if not strip:
        q = lib.STAND % name
        return (g.image(q, g.uv, ext="EXTEND") if os.path.exists(q) else g.rgb((.3, .15, .02))) * g3(g, gain), .03
    im = bpy.data.images.load(strip, check_existing=True)
    W, H = im.size
    s = lib.take(t) - 3.0                                                        # seconds from the first frame of the film
    off = round((R["at0"] + R["speed"] * s) / p)                                 # whole lamps, as the real ones do
    X, Y = g.uv.x * w / p, (g.uv.y - .5) * h / p + H / 2
    ix, iy = X.floor(), Y.floor()
    v = g.vec((ix + .5 + off) / W, (iy + .5) / H, 0.0)
    c = g.image(strip, v, interp="Closest", ext="REPEAT")
    inside = (iy > -.5) * (iy < H - .5)
    px = g.dist * PX
    fx, fy = X.frac() - .5, Y.frac() - .5
    dot = ((fx * fx + fy * fy) * -19.0).exp() * 6.05
    far = (p / px).ss(1.5, 2.6)
    sd = seed_of(name)
    r = g.white(g.vec(ix, iy, sd))
    pan = g.white(g.vec((ix / 32).floor(), (iy / 16).floor(), sd + 4.0))
    k = g.mix(1.0, dot, far) * (r * .34 + .80) * (pan * .16 + .90) * (r > .004) * inside
    f = view(g)
    k = k * f.map(0, .8, .35, 1.0, smooth=True) * gain * .62
    c = c * g3(g, k)
    # the lamps that are off: dark grey lenses on a black board
    off_ = g.mix(1.0, dot, far) * inside
    return c + g.vec(.0050, .0042, .0036) * g3(g, off_ * .6 + .5), .03


def make(name, t):
    w, h, kind, W, gain = S[name]
    m, g = mat("SIGN_" + name, True)
    g._quv = g.uv
    if FLAT and kind != "ribbon":
        c = picture(g, name, t, w, h) * g3(g, gain)
        g.out(g.emit(c, 1.0), haze=False)
        return m
    if kind == "ribbon":
        c, gloss = ribbon(g, name, t, w, h, gain)
        g.out(g.emit(c, 1.0), haze=True)
        return m
    if kind == "led" and lib.PITCH.get(name):                                    # near by every lamp has one colour
        p = lib.PITCH[name]
        near = (g.dist * PX) < p * .4
        u = g.vec(((g.uv.x * w / p).floor() + .5) * p / w, ((g.uv.y * h / p).floor() + .5) * p / h, 0.0)
        g._quv = g.mix(g.uv, u, near)
    col = picture(g, name, t, w, h)
    if kind == "led":
        c, gloss = led(g, name, col, w, h, gain, t)
        g.out(g.emit(c, 1.0), haze=True)
    elif kind in ("lightbox", "bulbs"):
        f = view(g)
        c = col * g3(g, f.map(0, .7, .55, 1.0, smooth=True) * gain) + g.vec(.004, .004, .005)
        n = g.bump(g.noise(g.vec(g.uv.x * w, g.uv.y * h, 0.0), 1.3, 2), .004)      # the plastic sheet is never flat: broken mirror images
        sh = g.principled(color=(.02, .02, .02) if kind == "bulbs" else (.05, .05, .05), rough=.16, normal=n, emit=c, power=1.0)
        g.out(sh, haze=True)
    else:                                                                       # paint on a wall: only what falls on it, plus its own old lamps (baked in <name>_lamps)
        lamps = lib.path(name + "_lamps")
        sh = g.principled(color=col, rough=.85, spec=.2)
        if lamps:
            sh = g.adds(sh, g.emit(col * g.image(lamps, g.uv, ext="EXTEND"), 6.0))
        else:
            sh = g.adds(sh, g.emit(col, .12))
        g.out(sh, haze=True)
        m["boosted"] = 1                                                        # hang.boost would multiply the paint itself
    return m
