"""pixel: from the blue block in its black cup to the whole Earth on the sign (33.2 to 37.4 s).

    ./W -m 2 -t 3 src/common/shot.py pixel 33.95 1280x720 64
    ./W -m 3 -t 3 src/film/run.py pixel 33.1 34.9 960x540 32 fps=30 from=move1 jpg         the same place, moved from picture to picture

One scene for the whole stretch: load() builds everything there is once, and every number that changes is a function of the second (common/move.py).
Nothing depends on the second it was built at, so stills and film are the same pictures.

The world of this place is metres, origin = our point in the blue block = middle of one LED of the sign (sign coordinates HOME).
shift(t): from 35.6 to 37.3 s the middle of the picture moves from our LED to the middle of the sign. Until the film's camera does this itself
(film.PIXEL_SHIFT = True), load() moves the things by -shift(t) instead; the picture is the same.
"""
import math
import os

import bpy
import numpy as np

from common import film, move
from pixel import led
from pixel.nodes import G, X, material, picture

CAMERA = "pixel"
DIR = "/root/worlds/cache/pixel/"
P = .010
GAIN = 2.5                                       # light of the picture on the sign: white cloud about 2.2
NX, NY = 1800, 1012
HOME_IJ = (int((9 - .47) / P), 0)                # set below


def _home():
    """our LED: the one nearest to 73.62 W, 40.28 N. Column from the left, row from the top"""
    R, far, la0, lo0 = .62 * 10.125 / 2, 9.0, math.radians(40), math.radians(-62)
    la, lo = math.radians(40.28), math.radians(-73.62)
    z = math.sin(la) * math.sin(la0) + math.cos(la) * math.cos(la0) * math.cos(lo - lo0)
    x = math.cos(la) * math.sin(lo - lo0)
    y = math.sin(la) * math.cos(la0) - math.cos(la) * math.sin(la0) * math.cos(lo - lo0)
    k = R / math.tan(math.asin(1 / far)) / (far - z)
    sx, sy = x * k, y * k + .08 * 10.125
    return int(math.floor(sx / P + NX / 2)) + 3, int(math.floor(NY / 2 - sy / P))     # three to the right: blue sea with a small cloud on its left


HOME_IJ = _home()
HOME = ((HOME_IJ[0] + .5 - NX / 2) * P, (NY / 2 - HOME_IJ[1] - .5) * P)      # metres from the middle of the sign


def ramp(t, a, b):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * x * (x * (6 * x - 15) + 10)


def shift(t):
    """middle of the picture in this place's metres (0, 0 = our LED; at the end the middle of the sign)"""
    k = ramp(t, 35.6, 37.3)
    return -HOME[0] * k, -HOME[1] * k


def curve(xs, ys):
    """a smooth line through a few points that never swings past them (monotone cubic), level outside"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.zeros(len(xs))
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def f(t):
        t = min(max(float(t), xs[0]), xs[-1])
        i = int(min(np.searchsorted(xs, t, "right") - 1, len(xs) - 2))
        u = (t - xs[i]) / h[i]
        return float((1 + 2 * u) * (1 - u) ** 2 * ys[i] + u * (1 - u) ** 2 * h[i] * m[i] + u * u * (3 - 2 * u) * ys[i + 1] + u * u * (u - 1) * h[i] * m[i + 1])
    return f


_lens = curve((33.75, 33.95, 34.25, 34.75, 35.1, 35.5), (0, .067, .36, .73, .90, 1))


def expose(t):
    """how bright the blocks shine, 1 = as bright as the sign really is. Close up a camera would close its lens."""
    return .03 ** (1 - _lens(t))


def pure(t):
    """close up the colours are purer than on the finished picture (1 = as they are): sea is then seen as blue lamps, cloud as all three"""
    return 1 + 1.5 * (1 - ramp(t, 34.9, 35.9))


def daylight(t):
    """the square around: full on the cup, lower where the lamps light their cups themselves. `cosmos` is fitted to what is here at 33.2 s"""
    return 1.7 - .6 * ramp(t, 34.2, 34.75)


_clear = curve((33.15, 33.1667, 33.1833, 33.2, 33.2333, 33.2667, 33.3, 33.3333, 33.3667, 33.4, 33.4333, 33.4667, 33.5, 33.5333), (1, .987, .951, .896, .680, .450, .305, .238, .172, .113, .060, .022, .004, 0))


def swallow(t):
    """how much light the crystal swallows, 1 = the deep blue of `cosmos`. Until 33.2 s it is their number (they hand over there). Then it goes so that the crystal, as one sees it, turns from deep blue to milky evenly
    over .3 s, softly at both ends. With their own straight way down (gone at 33.4) it happened within three pictures, because light dies away with e to the minus density (lead and cosmos, 12-30)"""
    from cosmos import block
    return float(block.look_at(t)["absorb"]) if t <= 33.2 or os.environ.get("PIXEL_MILK", "1") == "0" else float(_clear(t))


def inside(t):
    """how much of the universe in the blue crystal is still there: all of it where `cosmos` hands over, nothing when the block is small"""
    return 1 - ramp(t, 33.35, 33.85)


def beside(t):
    """how much of the housing (visors, ribs, screws, its rain) is there for the light: `cosmos` has none of it at 33.2 s; it is not in the picture before 33.95"""
    return ramp(t, 33.35, 33.93)


DARK, LIKE = (.00424, .00475, .00604), (.9506, .9564, .9564)      # how the square shows this sign at 37.27 s: its black is never quite black (wet air, light on the lamps' visors), its Earth a little darker. Measured with dark.py


def as_square(t):
    """from our picture (0) to the one the square shows (1), before the square takes over at 37.23 s"""
    return ramp(t, 36.0, 37.2)


def covered(t):
    """how much the picture plane covers the real LEDs"""
    return ramp(t, 35.25, 35.62)


STEPS = (45, 90, 180, 360, 560)


def reach(t):
    """so far from our LED (mm, sideways) things are set up; in few steps, always well outside the picture. Nothing under the closed picture"""
    if covered(t) >= 1:
        return 0.0
    want = film.view("pixel", t) * 1000 * .56 + 30
    return float(next((r for r in STEPS if r >= want), STEPS[-1]))


def far(pts):
    """how far out in the picture a point is: the picture is less high than wide"""
    return np.maximum(abs(pts[:, 0]), abs(pts[:, 1]) * 1.7)


def V(g, f):
    """a number in a network that follows the second"""
    n = g.new("ShaderNodeValue")
    move.num(n.outputs[0], "default_value", lambda t: float(f(t)))
    return X(g, n.outputs[0])


def shown(ob, f):
    """leaves a thing out of the pictures in which nobody can see it: 400 000 grains of dust cost a second in every picture, seen or not.  f(t) = is it there?  A pure
    function of the second, and it is always invisible already when it goes (faded away, or under the closed picture)"""
    move.num(ob, "hide_render", lambda t: not f(t))


def veil(m, f):
    """lets everything made of material m fade away: f(t) = how much of it is there"""
    t = m.node_tree
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked)
    s = out.inputs["Surface"].links[0].from_socket
    mix, clear, k = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeValue")
    move.num(k.outputs[0], "default_value", f)
    for a, b in ((k.outputs[0], mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (s, mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        t.links.new(a, b)


def own_gold(o):
    """the wire of our blue block. When the crystal turns milky it is so bright that the foot of the wire, a mirror, showed nothing but white and blue and looked like glass (a fresh viewer, 12-30, 33.53 s; it is solid:
    painted black it is black, and dull gold looked even more like glass). So what it mirrors of the crystal below stays under its own gold, as in `cosmos`' own picture (block.gold_near). 0 at 33.2 s, where they hand over.
    Way back: PIXEL_WIRE=0"""
    if os.environ.get("PIXEL_WIRE", "1") == "0":
        return
    from cosmos.block import TOP
    m = o.data.materials[0].copy()
    o.data.materials[0] = m
    g = G.__new__(G)                                                          # G() would empty the material
    g.t, g.n = m.node_tree, m.node_tree.nodes
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = b.inputs["Base Color"].links[0].from_socket
    N = X(g, b.inputs["Normal"].links[0].from_socket)
    _, _, down = g.sep(g.vec("REFLECT", g.scale(g.geo("Incoming"), -1.0), N))
    _, _, z = g.sep(X(g, g.new("ShaderNodeTexCoord").outputs["Object"]))
    k = V(g, lambda t: ramp(t, 33.2, 33.36)) * g.step(WIRE_LOOK[0], WIRE_LOOK[1], down) * g.step(TOP + .36, TOP + .20, z)
    m.node_tree.links.remove(b.inputs["Base Color"].links[0])
    g.put(b.inputs["Base Color"], g.mixc(k, X(g, c), WIRE_LOOK[2]))


WIRE_LOOK = (.6, .0, (.75, .25, .006))                                          # from which direction of the mirrored look on, until where it is full, colour then


# ---------------------------------------------------------------- what the things see around them: the square at blue hour
def surroundings(sc, gain):
    path = DIR + "around2.exr"
    if not os.path.exists(path):
        W, H = 1536, 768
        u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
        a, e = -(u - .5) * 2 * np.pi, (v - .5) * np.pi
        d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)      # x right, y up, z out of the sign
        el = np.degrees(np.arcsin(d[..., 1]))
        az = np.degrees(np.arctan2(d[..., 0], d[..., 2]))                                # 0 = straight out, + = right
        im = np.zeros((H, W, 3))
        k = np.clip((el - 2) / 60, 0, 1)[..., None]
        sky = np.array([.115, .125, .15]) * (1 - k) ** 3 + np.array([.030, .055, .115]) * (1 - (1 - k) ** 3)
        im[:] = sky
        rng = np.random.default_rng(4)
        for i in range(60):                                                              # houses along both sides
            s = 1 if i % 2 else -1
            c = s * (9 + 78 * rng.random() ** .8)
            w, top = rng.uniform(4, 12), 6 + abs(c) * rng.uniform(.35, .75)
            m = (abs(az - c) < w / 2) & (el < top)
            im[m] = np.array([.006, .0065, .008]) * rng.uniform(.6, 1.6)
            g = (np.floor(az * 1.3) * 12.9898 + np.floor(el * 1.6) * 78.233 + i) % 7.13
            im[m & (g < .55) & (np.mod(az * 1.3, 1) > .35) & (np.mod(el * 1.6, 1) > .4)] = np.array([.75, .50, .26]) * rng.uniform(.3, 1.2)
        for c, e0, w, h, col in ((38, 9, 26, 17, (9, 7.6, 5.8)), (62, 22, 10, 16, (3.2, 1.0, .5)), (21, 24, 6, 11, (1.0, 1.6, 3.4)), (-30, 12, 13, 9, (3.6, 2.2, 1.0)), (-52, 20, 12, 18, (.8, 1.5, 2.6)),
                                 (-17, 7, 5, 6, (3.6, 3.2, 2.7)), (12, 5, 5, 4, (3.2, 2.5, 1.4)), (-70, 8, 16, 8, (2.6, .7, .5)), (77, 6, 12, 9, (2.4, 2.2, 1.8)), (-40, 34, 5, 9, (2.2, 2.1, 1.9)), (4, 13, 3, 6, (2.8, .5, .3))):
            m = (abs(az - c) < w / 2) & (abs(el - e0) < h / 2)
            f = .55 + .45 * np.sin(az * 2.1 + c) * np.sin(el * 1.7 + e0)
            im[m] = np.array(col) * f[m][:, None]
        low = el < 0                                                                     # wet street: dark, with the signs drawn long
        st = np.zeros_like(im)
        for c, w, col in ((38, 22, (1.5, 1.25, .95)), (-30, 12, (.6, .36, .17)), (-17, 5, (.5, .45, .38)), (12, 5, (.5, .4, .2)), (62, 9, (.45, .14, .07)), (-52, 10, (.12, .22, .4))):
            st += np.array(col) * (np.exp(-((az - c) / (w * .55)) ** 2) * np.exp(-np.clip(-el, 0, 90) / 26))[..., None]
        im[low] = (st + .012)[low]
        im[d[..., 2] < 0] = .002
        im = np.concatenate([im, np.ones((H, W, 1))], -1)
        b = bpy.data.images.new("AROUND", W, H, float_buffer=True)
        b.pixels.foreach_set(im.astype(np.float32).ravel())
        b.filepath_raw, b.file_format = path, "OPEN_EXR"
        b.save()
    w = bpy.data.worlds.new("AROUND")
    sc.world = w
    w.use_nodes = True
    t = w.node_tree
    n = t.nodes.new("ShaderNodeTexEnvironment")
    n.image = bpy.data.images.load(path, check_existing=True)
    bg = t.nodes["Background"]
    move.num(bg.inputs["Strength"], "default_value", gain)
    t.links.new(n.outputs[0], bg.inputs[0])
    w.cycles.sampling_method = "AUTOMATIC"


# ---------------------------------------------------------------- the picture on the sign, more or less dissolved into dots
SHEET = .0062                                    # height of the picture plane over the LEDs (metres): just above the visors


def lay(t, what):
    """the plane lies above the LEDs, the camera looks at it slantwise: which point of the LED plane is seen at a point s of the sheet?  s * a + (bx, by)"""
    H = film.view("pixel", t) / 2 / film.HALF
    a = math.radians(film.tilt(t))
    c = np.array([shift(t)[0], shift(t)[1] - math.sin(a) * H])
    k = max((math.cos(a) * H - SHEET) / (math.cos(a) * H), .05)
    return 1 / k if what == "a" else float(c[what] * (1 - 1 / k) + HOME[what])


def glow(t):
    """before the sheet covers anything it adds the haze of light round the lamps"""
    return .035 * ramp(t, 34.2, 34.7) + .22 * ramp(t, 34.8, 35.35)


def picture_plane(sc, up):
    """the picture on the sign, first as a sheet of round dots over the LEDs, then as itself"""
    me = bpy.data.meshes.new("PICTURE")
    me.from_pydata([(-20, -14, SHEET), (20, -14, SHEET), (20, 14, SHEET), (-20, 14, SHEET)], [], [(0, 1, 2, 3)])
    m, g = material("PICTURE")
    x, y, _ = g.sep(X(g, g.new("ShaderNodeTexCoord").outputs["Object"]))
    a = V(g, lambda t: lay(t, "a"))
    x, y = x * a + V(g, lambda t: lay(t, 0)), y * a + V(g, lambda t: lay(t, 1))       # metres from the middle of the sign

    def tile(name, x0, x1, y0, y1, interp="Cubic"):
        im = picture(DIR + name, data=False)
        c = g.comb((x - x0) / (x1 - x0), (y - y0) / (y1 - y0), 0)
        return g.image(im, c, interp, "CLIP")[0]
    lo = tile("dots.exr", -9, 9, -5.06, 5.06)
    gy = .08 * 10.125
    hi = tile("globe.exr", -3.3, 3.3, gy - 3.3, gy + 3.3, "Linear")
    n0 = [float(v) for v in np.load(DIR + "near_box.npy")]
    k = g.step(0, .12, x - n0[0]) * g.step(0, .12, n0[1] - x) * g.step(0, .10, y - n0[2]) * g.step(0, .10, n0[3] - y)
    hi = g.mixc(k * V(g, lambda t: 1 - ramp(t, 36.15, 36.55)), hi, tile("near.exr", *n0, "Linear"))      # from 36.55 s on exactly the picture that hangs in the square
    col = g.mixc(V(g, lambda t: ramp(t, 35.55, 36.1)), lo, hi)
    r, gr, b = g.rgb(col)
    m_, pu = ((r + gr + b) / 3).max(1e-5), V(g, pure)
    col = g.comb(*(m_ * (c.max(0.0) / m_) ** pu * V(g, lambda t, e=e: 1 - (1 - e) * as_square(t)) for c, e in zip((r, gr, b), LIKE)))
    calm = lambda t: 1 - ramp(t, 35.9, 36.35)
    wave = lambda n: V(g, lambda t: 2 * calm(t) * math.exp(-2 * math.pi ** 2 * (.15 + .31 * ramp(t, 35.2, 36.0)) ** 2 * n * n))
    waves = [wave(n) for n in (1, 2, 3)]
    power = None
    for c in (x / P, (y + 5.06) / P):                                          # a sum of round spots as cosine waves: no edges, so nothing to flicker
        f = (c - .5) * (2 * math.pi)
        w = (f.cos() * waves[0] + (f * 2).cos() * waves[1] + (f * 3).cos() * waves[2] + 1).max(0.0)
        power = w if power is None else power * w
    r, _ = g.white(g.comb((x / P).floor(), ((y + 5.06) / P).floor(), 0))
    power = power * ((r - .5) * V(g, lambda t: .16 * calm(t) * (1 - ramp(t, 35.7, 36.2))) + 1)
    s = g.add(g.emission(col, power * GAIN), g.emission((*DARK, 1), V(g, as_square)))
    g.out(g.blend(V(g, covered), g.add(g.clear(), g.emission(col, power * V(g, lambda t: GAIN * glow(t)))), s))
    me.materials.append(m)
    ob = bpy.data.objects.new("PICTURE", me)
    sc.collection.objects.link(ob)
    ob.parent = up
    ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = ob.visible_shadow = False
    return ob


# ---------------------------------------------------------------- LEDs
def surfaces(ior):
    return dict(cup=led.black_plastic("CUPBLACK", rough=.46, scale=.38, f=2.3), wall=led.white_wall(), silver=led.silver(), glue=led.glue(), wire=led.gold_wire(), resin=led.clear_stuff("RESIN", ior, (.985, .99, .985), .0016, spots=True),
                water=led.clear_stuff("WATER", min(1.33, ior)), board=led.black_plastic("BOARD", rough=.60, base=.016), visor=led.black_plastic("VISOR", rough=.40, base=.014),
                bubble=led.clear_stuff("BUBBLE", 1 / max(ior, 1.02)), screw=led.silver("SCREW", .30))


BEND = (1.0, .1, 1.0)                                        # blue, green, red: how the ends of the wires turn on their plates


def blocks_simple(M):
    """three shining blocks with pads and wires as parts for the LED that is used everywhere"""
    parts = []
    for i, (cx, cy) in enumerate(((0, 0), led.GREEN, led.RED)):
        x0, x1, y0, y1 = -.294, .406, -.266, .168
        if i == 2:
            x0, x1, y0, y1 = -.20, .33, -.24, .20
        parts.append((*led.box(cx + x0, cx + x1, cy + y0, cy + y1, led.FLOOR + .006, .035, .008), i))
        V, F = led.bead(cx + .186, cy + .066, .036, .052, .010, seed=i, K=20, J=4)
        parts.append((V, F, 3))
        V, F = led.bead(cx - .19, cy - .17, .036, .040, .006, seed=i + 5, K=16, J=4)
        parts.append((V, F, 3))
        parts.append((*led.tube(np.array([(.19, .065, .04), (.195, .07, .11), (.235, .10, .21), (.32, .15, .245), (.44, .21, .225), (.57, .28, .125), (.665, .326, -.045), (.6905, .3383, -.146)]) + (cx, cy, 0), .0118, 8), 3))
        V, F = led.bond(BEND[i], i)[0]
        parts.append((V + (cx, cy, 0), F, 3))
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        parts.append((*fillet(cx + (x0 + x1) / 2, cy + (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, i), 4))
    return parts


def fillet(cx, cy, hx, hy, seed):
    """glue pressed out round a block"""
    from pixel.led import loft, ring, rsquare
    rng = np.random.default_rng(seed + 40)
    p = rsquare(hx + .004, .035, 16, 0, 0, hy + .004)
    n = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.stack([n[:, 1], -n[:, 0]], 1) / np.linalg.norm(n, axis=1)[:, None]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    a = 2 * np.pi * s / (s[-1] + .03)
    w = 1 + sum(rng.normal() * .34 / k * np.cos(k * a + rng.uniform(0, 7)) for k in range(1, 7))
    w = np.clip(w, .45, 1.9)
    z = led.FLOOR + .003
    R = [ring(p - n * .012, z + .050 * w)]
    for u in np.linspace(.0, 1, 9):
        R.append(ring(p + n * (.052 * w * u)[:, None], z + .050 * w * np.sqrt(np.clip(1 - u ** 1.5, 0, 1)) ** 1.2 - .004 * u))
    V, F = loft([r + (cx, cy, 0) for r in R][::-1])
    return V, F


def drops_on_led(seed):
    """fine rain on the resin and on the rim"""
    rng = np.random.default_rng(seed)
    parts, put = [], []

    def h(x, y):
        q = max(abs(x), abs(y)) / 1.43
        return led.TOPR - (led.TOPR - led.RIM + .055) * (1 - math.sqrt(max(0, 1 - .93 * min(q, 1) ** 2.4))) / (1 - math.sqrt(.07)) if q < .97 else led.RIM
    todo = []
    for _ in range(22):
        r = .014 + .06 * rng.random() ** 3.2
        todo.append((rng.uniform(-1.62, 1.62), rng.uniform(-1.62, 1.62), r, r * rng.uniform(.38, .6)))
    for x, y, r, hh in todo:
        if any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 * 1.2 for a, b, c in put) or abs(max(abs(x), abs(y)) - 1.45) < r + .02:
            continue
        put.append((x, y, r))
        e = .01
        tx, ty = (h(x + e, y) - h(x - e, y)) / (2 * e), (h(x, y + e) - h(x, y - e)) / (2 * e)
        parts.append((*led.bead(x, y, h(x, y), r, hh, seed=int(rng.integers(1e6)), K=22, J=8, tilt=(tx, ty)), 0))
    return parts


def recolour(objs, col, power=1.0):
    """the crystal of `cosmos` in another colour and brightness (a number, or a function of the second); its bumps follow its size. `cosmos` uses this too"""
    f = power if callable(power) else None
    seen = set()
    for o in objs:
        for s in o.material_slots:
            m = s.material
            if m is None or m.name in seen or not m.use_nodes:
                continue
            seen.add(m.name)
            for n in m.node_tree.nodes:
                if n.type == "BUMP":
                    n.inputs["Distance"].default_value *= .0007
                if n.type in ("EMISSION", "BSDF_PRINCIPLED"):
                    c = n.inputs["Color" if n.type == "EMISSION" else "Emission Color"]
                    if col is not None:
                        b = c.default_value
                        if not c.is_linked:
                            e = max(b[0], b[1], b[2])
                            if n.type == "EMISSION" or e > 0:
                                c.default_value = (*[e * v for v in col], 1)
                    st = n.inputs["Strength" if n.type == "EMISSION" else "Emission Strength"]
                    if st.is_linked:
                        l = st.links[0].from_socket
                        t = m.node_tree
                        k = t.nodes.new("ShaderNodeMath")
                        k.operation = "MULTIPLY"
                        if f:
                            move.num(k.inputs[1], "default_value", f)
                        else:
                            k.inputs[1].default_value = power
                        t.links.new(l, k.inputs[0])
                        t.links.new(k.outputs[0], st)
                    elif f:
                        if st.default_value:
                            move.num(st, "default_value", lambda t, e=float(st.default_value): e * f(t))
                    else:
                        st.default_value *= power


def points_with(sc, up, name, pts, ob_inst, turn=None, size=None, colours=None, till=reach, out=None):
    """one thing repeated at many points, with colours {name: (n, 3)} of its own.  till(t): only what is nearer than this is set up"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in pts], [], [])
    for k, c in (colours or {}).items():
        a = me.attributes.new(k, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.column_stack([c, np.ones(len(c))]).astype(np.float32).ravel())
    a = me.attributes.new("turn", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", (np.zeros((len(pts), 3)) if turn is None else turn).astype(np.float32).ravel())
    for k, v in (("size", np.ones(len(pts)) if size is None else size), ("far", far(pts) if out is None else out)):
        a = me.attributes.new(k, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(v, np.float32))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.parent = up
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links

    def named(kind, what):
        n = N.new("GeometryNodeInputNamedAttribute")
        n.data_type, n.inputs["Name"].default_value = kind, what
        return n.outputs["Attribute"]
    i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    inst = N.new("GeometryNodeInstanceOnPoints")
    info = N.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = ob_inst
    info.inputs["As Instance"].default_value = True
    info.transform_space = "ORIGINAL"
    e = N.new("FunctionNodeEulerToRotation")
    near = N.new("ShaderNodeMath")
    near.operation = "LESS_THAN"
    move.num(near.inputs[1], "default_value", till)
    L.new(named("FLOAT", "far"), near.inputs[0])
    L.new(near.outputs[0], inst.inputs["Selection"])
    L.new(named("FLOAT_VECTOR", "turn"), e.inputs[0])
    L.new(e.outputs[0], inst.inputs["Rotation"])
    L.new(named("FLOAT", "size"), inst.inputs["Scale"])
    L.new(i.outputs[0], inst.inputs["Points"])
    L.new(info.outputs["Geometry"], inst.inputs["Instance"])
    L.new(inst.outputs[0], o.inputs[0])
    md = ob.modifiers.new("G", "NODES")
    md.node_group = ng
    return ob


def store(sc, ob):
    """keeps a thing out of the picture so that it can be repeated"""
    c = bpy.data.collections.get("STORE")
    if c is None:
        c = bpy.data.collections.new("STORE")
    for k in list(ob.users_collection):
        k.objects.unlink(ob)
    c.objects.link(ob)
    ob.parent = None
    return ob


def spots(rgb, k):
    """the colour of lamps at second t is made purer or paler round its own mean"""
    m = max(float(np.mean(rgb)), 1e-5)
    return m * (np.asarray(rgb, float) / m) ** k


def lamp(i):
    """strength of one block of every LED: the colour of the picture there, how pure and how bright at this second, and what is odd about this lamp"""
    def f(g):
        c = lambda name: g.rgb(X(g, g.new("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name=name).outputs["Color"]))
        r = c("picture")
        m = ((r[0] + r[1] + r[2]) / 3).max(1e-5)
        return m * (r[i] / m) ** V(g, pure) * c("own")[i] * V(g, lambda t: GAIN * 330 * expose(t))
    return f


NEAR = (6, 4)                                    # columns and rows round our LED that the still of 34.75 s shows: there the housing and its rain lie as they lay in that still
OUT = (54, 33)                                   # as far as the camera ever sees real LEDs (35.62 s)


def leds(sc, up, t, q):
    """cups, blocks, resin, board, visors"""
    M = surfaces(1.001)
    ior = lambda t: max(1.0 + .5 * ramp(t, 33.2, 33.65), 1.001)
    for n, f in (("resin", ior), ("water", lambda t: min(1.33, ior(t))), ("bubble", lambda t: 1 / max(ior(t), 1.02))):
        move.num(next(k for k in M[n].node_tree.nodes if k.type == "BSDF_GLASS").inputs["IOR"], "default_value", f)
    pic = np.load(DIR + "led.npy")
    I, J = np.meshgrid(np.arange(-OUT[0], OUT[0] + 1), np.arange(-OUT[1], OUT[1] + 1))
    I, J = I.ravel(), J.ravel()
    big = np.random.default_rng(77).normal(size=(301, 301, 4))
    var = big[J + 150, I + 150]
    rgb = pic[(HOME_IJ[1] - J).clip(0, NY - 1), (HOME_IJ[0] + I).clip(0, NX - 1)]
    own = (1 + .05 * var[:, :1]) * (1 + .035 * var[:, 1:])
    own[var[:, 0] > 2.3] *= 1.25
    own[var[:, 1] > 2.4] *= (1.5, .95, .9)
    own[((I == 3) & (J == -1)) | ((var[:, 2] > 3.0) & (abs(I) + abs(J) > 6))] = 0             # dead lamps
    ours_ = pic[HOME_IJ[1], HOME_IJ[0]]
    print("our LED", HOME_IJ, ours_.round(3), flush=True)
    # the LED that stands everywhere but at our place
    sm = [led.shine("SHINEB", (.01, .06, 1), lamp(2), at=(0, 0)), led.shine("SHINEG", (.02, 1, .08), lamp(1), at=led.GREEN), led.shine("SHINER", (1, .02, .008), lamp(0), at=led.RED)]
    V_, F, idx = led.join(blocks_simple(M))
    use = (I != 0) | (J != 0)
    pts = np.column_stack([I * led.PITCH, J * led.PITCH, np.zeros(len(I))]) + np.column_stack([var[:, 0] * .05, var[:, 3] * .05, var[:, 1] * .02])
    turn = np.column_stack([var[:, 1] * .006, var[:, 2] * .006, var[:, 3] * .012])
    parts = [one_mesh(sc, "CUP", led.cup(sc, None, True, 1, M)), led.resin(sc, None, M["resin"], True), led.mesh("BLOCKS", V_, F, sm + [M["wire"], M["glue"]], idx, sc=sc)]
    for o in parts:
        points_with(sc, up, "ALL_" + o.name, pts[use], store(sc, o), turn[use], colours=dict(picture=rgb[use], own=own[use]) if o.name == "BLOCKS" else None)
    for k in range(3):                                                        # rain on them, three kinds. Farther out it is smaller than half a picture point from the first moment
        dv, df, _ = led.join(drops_on_led(50 + k))
        s = use & (np.arange(len(I)) % 3 == k) & (far(pts) < 200)
        points_with(sc, up, f"ALL_RAIN{k}", pts[s], store(sc, led.mesh(f"RAIN{k}", dv, df, M["water"], sc=sc, smooth=1.2)), turn[s])
    ours(sc, up, t, M, ours_, q)
    X0, Y0 = OUT[0] * led.PITCH, OUT[1] * led.PITCH
    led.mesh("BOARD", [(-X0, -Y0, led.BASE), (X0, -Y0, led.BASE), (X0, Y0, led.BASE), (-X0, Y0, led.BASE)], [(0, 1, 2, 3)], M["board"], sc=sc, up=up, smooth=None)
    around(sc, up, M)


def one_mesh(sc, name, obs):
    """several objects of the same origin as one"""
    mats, P_, F, idx, sharp, n = [], [], [], [], [], 0
    for o in obs:
        me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        P_.append(v.reshape(-1, 3))
        for f in me.polygons:
            F.append(tuple(i + n for i in f.vertices))
            idx.append(len(mats) + f.material_index)
        mats += list(me.materials)
        n += len(me.vertices)
    ob = led.mesh(name, np.concatenate(P_), F, mats, idx, sc=sc, smooth=.6)
    for o in obs:
        bpy.data.objects.remove(o)
    ob.name = name
    return ob


# our LED is built finer than the others and lit by its own numbers. As soon as its neighbours come into the picture it has to be one of them: factors for blue, green, red,
# measured in the moving pictures (nb.py: its cup against the four around it; the picture on the sign wants it 1.1 times as bright as those)
_L = [curve((34.0, 34.38, 34.75, 35.15), [math.log(v) for v in row]) for row in ((1, .69, .80, .93), (1, .79, .80, .76), (1, .72, .65, .46))]


def level(t, i):
    return math.exp(_L[i](t))


def ours(sc, up, t, M, colour, q):
    """our own LED, with the crystal of `cosmos` as blue block"""
    led.cup(sc, up, True, 1, M)
    led.resin(sc, up, M["resin"], True)
    from cosmos import block

    def c(i):                                                                 # how strong red, green, blue are at this place
        def f(t):
            v = spots(colour, pure(t))
            return float(v[i] / max(v))
        return f
    k = lambda t: (expose(t) / .03) ** .8
    seen = lambda t: min(k(t), 5.0)                                          # the crystals themselves do not burn out
    SHINE = lambda t: 1.0 + .9 * ramp(t, 33.2, 33.8)                         # 1 where `cosmos` hands over
    plain = None
    for i, ((x, y), col, power) in reversed(list(enumerate((((0, 0), None, lambda t: level(t, 0)), (led.GREEN, (.012, .62, .045), lambda t: (.55 + .8 * c(1)(t)) * level(t, 1)), (led.RED, (.95, .018, .006), lambda t: (.50 + .9 * c(0)(t)) * level(t, 2)))))):
        old = set(bpy.data.objects)
        b = block.add(sc, .7, 33.2, "far" if i else q)                           # built as for the hand-over; what changes in it later is set below
        b.parent, b.location = up, (x, y, 0)
        new = [o for o in bpy.data.objects if o not in old]
        stem = lambda o: o.name.split(".")[0]
        if i:
            plain = {stem(o) for o in new}
        else:
            own_gold(next(o for o in new if stem(o) == "WIRE"))                                                                # the universe in it fades before the block is too small to show it
            inner = [o for o in new if stem(o) not in plain]
            for m in {s.material for o in inner for s in o.material_slots if s.material}:
                veil(m, inside)
            for o in inner:
                shown(o, lambda t: inside(t) > 0)
            mats = {m.name.split(".")[0]: m for o in new for s in o.material_slots for m in [s.material] if m}
            for n in mats["GLOW"].node_tree.nodes:                             # the crystal stops swallowing light, as `cosmos` has it
                if n.type == "VOLUME_ABSORPTION" and n.inputs["Density"].is_linked:
                    move.num(n.inputs["Density"].links[0].from_node.inputs[1], "default_value", lambda t: swallow(t) * 9.0)
            web = [o for o in new if stem(o) == "WEBGLOW"]
            recolour(web, None, lambda t: level(t, 0) * SHINE(t) * seen(t) * (1.3 - .3 * inside(t)))
            new = [o for o in new if o not in web]
        recolour(new, col, lambda t, p=power: SHINE(t) * p(t) * seen(t))
        # a light in the block, so that it falls on the walls of the cup
        V_, F = led.box(x - .298, x + .410, y - .270, y + .172, -.19, .039, .004)
        m, g = material("CORE", True)                                          # just outside the crystal, which would hold its light back
        lamp_ = {None: ((.016, .11, 1.0), 13.0)}.get(col, (col, 2.6))
        g.out(g.emission(lamp_[0], V(g, lambda t, p=power, e=lamp_[1]: e * SHINE(t) * p(t) * k(t))))
        o = led.mesh("CORE", V_, F, m, sc=sc, up=up)
        o.visible_camera = o.visible_shadow = o.visible_transmission = o.visible_glossy = False
        # the hot middle of the layer where the light is made
        hot = {None: (.035, .17, 1.0)}.get(col, tuple(min(1.0, .22 + 1.2 * v) for v in (col or (0, 0, 0))))
        m, g = material("HOT")
        px, py, _ = g.sep(X(g, g.new("ShaderNodeTexCoord").outputs["Object"]))
        dx, dy = (px - (x + .05)) / .24, (py - (y - .05)) / .15
        n = g.noise(X(g, g.new("ShaderNodeTexCoord").outputs["Object"]), 7, 5, .6)
        f = ((dx * dx + dy * dy) * -1.0).exp() * (n * .8 + .6)
        g.out(g.add(g.clear(), g.emission(hot, f * V(g, lambda t, p=power: 6.0 * p(t) * seen(t) * ramp(t, 33.2, 33.75)))))
        o = led.mesh("HOT", [(x - .28, y - .255, .012), (x + .395, y - .255, .012), (x + .395, y + .16, .012), (x - .28, y + .16, .012)], [(0, 1, 2, 3)], m, sc=sc, up=up, smooth=None)
        o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
        gv, gf = fillet(x + .056, y - .049, .35, .217, int(x * 100) + 7)
        led.mesh("GLUE", gv, gf, M["glue"], sc=sc, up=up)
        for (V_, F), w, n in zip(led.bond(BEND[i], i), ("wire", "silver"), ("BOND", "DENT")):
            led.mesh(n, V_ + (x, y, 0), F, M[w], sc=sc, up=up, smooth=1.2)
    # rain, bubbles, dust
    dv, df, _ = led.join(drops_on_led(50))
    led.mesh("RAIN", dv, df, M["water"], sc=sc, up=up, smooth=1.2)
    rng = np.random.default_rng(8)
    parts = []
    for _ in range(26):
        r = .008 + .030 * rng.random() ** 2.5
        a = rng.uniform(0, 2 * np.pi)
        d = 1.0 + .22 * rng.random() if rng.random() < .75 else rng.uniform(.3, 1.0)
        x, y = np.clip(1.5 * d * np.cos(a), -1.22, 1.22), np.clip(1.5 * d * np.sin(a), -1.22, 1.22)
        th = np.linspace(0, np.pi, 9)[1:-1]
        ph = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        z = rng.uniform(-.12, .20)
        R = [np.column_stack([x + r * np.sin(u) * np.cos(ph), y + r * np.sin(u) * np.sin(ph), np.full(14, z - r * np.cos(u))]) for u in th]
        parts.append((*led.loft(R, True, True), 0))
    v, F, _ = led.join(parts)
    led.mesh("BUBBLES", v, F, M["bubble"], sc=sc, up=up, smooth=1.5)
    m, g = material("DUST")
    g.out(g.bsdf(Base_Color=(.36, .33, .29), Roughness=.9))
    parts = []
    for grain in range(70):
        r = .004 + .017 * rng.random() ** 3
        x, y = rng.uniform(-1.6, 1.6, 2)
        qh = max(abs(x), abs(y)) / 1.43
        z = led.TOPR - .17 * (1 - math.sqrt(max(0, 1 - .93 * min(qh, 1) ** 2.4))) / .735 if qh < .97 else led.RIM + .002
        v, F = led.bead(x, y, z, r, r * rng.uniform(.5, 1.3), seed=int(rng.integers(1e6)), K=7, J=3, stretch=rng.uniform(1, 2.2), turn=rng.uniform(0, 3))
        if grain not in (28, 29, 32, 43, 57):                                  # these five would hang right before the lens at 33.1 to 33.25 s, where `cosmos` has none
            parts.append((v, F, 0))
    s = np.linspace(0, 1, 120)                                                 # a fibre of cloth, loosely curled, far from the blocks
    w = .4 + 2.2 * s ** 1.6 + 1.9 * np.sin(5.3 * s + 2.2) + .7 * np.sin(12.7 * s + .4)
    fx, fy = np.cumsum(np.cos(w)) * .0052, np.cumsum(np.sin(w)) * .0052
    parts.append((*led.tube(np.column_stack([fx - fx.mean() - 1.03, fy - fy.mean() + .76, led.TOPR - .036 + .010 * np.sin(w * .5 + 1) + .02 * s]), .0027, 6), 0))
    v, F, _ = led.join(parts)
    led.mesh("DUST", v, F, m, sc=sc, up=up)


def around(sc, up, M):
    """visors over the rows, low ribs, screws, rain on all of it.  Two lots: the middle as in the still of 34.75 s, then everything farther out"""
    lots = [housing(np.random.default_rng(9), NEAR[0], NEAR[1], 83.6, 130), housing(np.random.default_rng(10), *OUT, 890.0, 9999)]
    w0, rows0 = 83.6 * .62, NEAR[1] + 1

    def both(k):
        """(points, turn, size) of thing k: the second lot only where the first has nothing"""
        (p, a, s), (q, b, r) = lots[0][k], lots[1][k]
        x, y, e = q[:, 0], q[:, 1], led.PITCH
        rows = (y > -rows0 * e) & (y < (rows0 + 1) * e)                        # what stands over the rows is half a step higher
        if k.startswith("VISOR"):
            new = ~(rows & (abs(x + 125) < 2.5 * 160))                         # 125 = seam of the module; five long ones lie side by side in the still
        elif k in ("RIB", "SCREW"):
            new = ~((x > -(NEAR[0] + 1) * e) & (x < (NEAR[0] + 2) * e) & (abs(y) < (rows0 + .5) * e))
        else:                                                                 # rain: what is smaller than half a point when it comes into the picture is left out
            new = ~((abs(x) < w0) & (abs(y) < (rows0 + .5) * e if k == "ONBOARD" else rows)) & (r > far(q) / 2560)
        return np.concatenate([p, q[new]]), np.concatenate([a, b[new]]), np.concatenate([s, r[new]])
    till = lambda t: reach(t) if beside(t) > 0 else 0.0
    water = M["water2"] = led.clear_stuff("WATER2", 1.33)
    hole, g = material("HOLE")
    g.out(g.bsdf(Base_Color=(.003, .003, .003), Roughness=.8))
    for m in (M["visor"], M["screw"], water, hole):
        veil(m, beside)
    things = {f"VISOR{k}": led.mesh(f"VISOR{k}", *led.visor(160.0, k, 96), M["visor"], sc=sc, smooth=.7) for k in range(3)}
    things["RIB"] = led.mesh("RIB", *led.box(-.45, .45, -4.3, 4.3, led.BASE - .1, -.35, .12), M["visor"], sc=sc)
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)                          # a screw with a cross
    c = lambda r, z: np.column_stack([r * np.cos(a), r * np.sin(a), np.full(48, z)])
    parts = [(*led.loft([c(2.3, led.BASE - .05), c(2.3, -.62), c(2.2, -.5), c(1.75, -.5), c(1.62, -.8)], False, True), 0), (*led.loft([c(1.5, -.85), c(1.48, -.62), c(1.35, -.50), c(.8, -.38), c(.3, -.35)], False, True), 1)]
    for w in (0, 1):
        V_, F = led.box(-.85, .85, -.15, .15, -.45, -.335, .02)
        if w:
            V_ = V_[:, [1, 0, 2]] * (-1, 1, 1)
        parts.append((V_, F, 2))
    V_, F, idx = led.join(parts)
    things["SCREW"] = led.mesh("SCREW", V_, F, [M["visor"], M["screw"], hole], idx, sc=sc)
    for k in range(5):
        things[f"BEAD{k}"] = led.mesh(f"BEAD{k}", *led.bead(0, 0, 0, 1, .52, seed=k, K=26, J=9), water, sc=sc, smooth=1.2)
    things["HANG"] = led.mesh("HANG", *led.bead(0, 0, 0, 1, 1.05, seed=9, K=26, J=11), water, sc=sc, smooth=1.2)
    for k in lots[0]:
        p, turn, size = both(k)
        long = k.startswith("VISOR")                                           # origin at its left end, 160 long
        o = things["BEAD0" if k == "ONBOARD" else k]
        if o.name not in bpy.data.collections.get("STORE").objects:
            store(sc, o)
        points_with(sc, up, "SOME_" + k, p, o, turn, size, till=till, out=far(np.column_stack([np.clip(0, p[:, 0], p[:, 0] + 160), p[:, 1]])) if long else None)


def housing(rng, nx, ny, v, most):
    """places of everything for a view v millimetres wide: {thing: (points, turn, size)}"""
    got = {}

    def put(k, p, turn=None, size=None):
        got[k] = p, np.zeros((len(p), 3)) if turn is None else turn, np.ones(len(p)) if size is None else size
    y0 = np.arange(-ny - 1, ny + 2)
    L = 160.0
    x0 = -5.0 - 160 * 1 + 40                                                  # seam of a module 4 LEDs to the right of ours
    xs = [x0 + L * i for i in range(-int(nx * 10 / L) - 2, int(nx * 10 / L) + 3)]
    P_ = np.array([(x, y * led.PITCH + led.PITCH / 2, 0) for y in y0 for x in xs])
    kind = rng.integers(0, 3, len(P_))
    jit = rng.normal(size=(len(P_), 3)) * (.05, .06, .05)
    for k in range(3):
        s = kind == k
        put(f"VISOR{k}", (P_ + jit)[s], np.column_stack([rng.normal(size=s.sum()) * .008, np.zeros(s.sum()), rng.normal(size=s.sum()) * .0004]))
    I, J = np.meshgrid(np.arange(-nx - 1, nx + 2), y0)                         # low upright ribs between the columns, at some places a screw instead
    I, J = I.ravel(), J.ravel()
    q = np.column_stack([I * led.PITCH + led.PITCH / 2, J * led.PITCH, np.zeros(len(I))])
    scr = (I % 8 == 1) & (J % 4 == 0)
    put("RIB", q[~scr])
    put("SCREW", q[scr], np.column_stack([np.zeros((scr.sum(), 2)), rng.uniform(0, 1.6, scr.sum())]))
    w = min(v * .62, most)                                                    # rain: beads on the upper side and the tip of the visors, on the board
    N = int(26 * (2 * w / 10) * len(y0))
    r = .05 + .42 * rng.random(N) ** 4.5
    row = rng.choice(y0, N) * led.PITCH + led.PITCH / 2
    z = rng.uniform(-.6, 5.3, N)
    prof_z, prof_y = [led.BASE, -.2, 1.5, 4.6, 5.35], [.80, .62, .42, .22, .14]
    y = row - .10 * np.maximum(z, 0) ** 1.3 / 5
    up_side = rng.random(N) < .72
    yy = np.where(up_side, y + .60, y - np.interp(z, prof_z, prof_y))
    turn = np.where(up_side[:, None], (-np.pi / 2, 0, 0), (np.pi / 2, 0, 0))
    pt = np.column_stack([rng.uniform(-w, w, N), yy, z])
    k = rng.integers(0, 5, N)
    for i in range(5):
        s = k == i
        put(f"BEAD{i}", pt[s], turn[s], r[s])
    H = int(2 * w / 10 * len(y0) * .9)                                         # hanging from the tip
    rr = rng.uniform(.18, .55, H)
    pt = np.column_stack([rng.uniform(-w, w, H), rng.choice(y0, H) * led.PITCH + led.PITCH / 2 - .72, rng.uniform(4.7, 5.35, H)])
    put("HANG", pt, np.tile((np.pi / 2, 0, 0), (H, 1)), rr)
    B = int(9 * (2 * w / 10) * len(y0))                                        # on the board
    rr = .05 + .5 * rng.random(B) ** 4
    pt = np.column_stack([rng.uniform(-w, w, B), rng.choice(y0, B) * led.PITCH + rng.uniform(-4, 4, B), np.full(B, led.BASE)])
    ok = (abs((pt[:, 0] + 5) % 10 - 5) > 1.9 + rr) & (abs((pt[:, 0]) % 10 - 5) > .6 + rr)
    put("ONBOARD", pt[ok], None, rr[ok])
    return got


def load(sc, t, q="draft"):
    from mathutils import Matrix
    q = "still" if q == "move" else q                                          # the whole place stands in 4 s, a simpler one for the movement is not needed
    if not (move.FILM[0] and move.NOW[0] == float(t)):                         # a still: shot.py does not start `move` itself
        move.begin(t)
    up = bpy.data.objects.new("PIXEL", None)
    sc.collection.objects.link(up)
    still = getattr(film, "PIXEL_SHIFT", False)
    move.obj(up, lambda t: Matrix.Translation((0, 0, 0) if still else (-shift(t)[0], -shift(t)[1], 0)))
    mm = bpy.data.objects.new("MM", None)
    mm.scale = (.001,) * 3
    mm.parent = up
    sc.collection.objects.link(mm)
    leds(sc, mm, t, q)
    surroundings(sc, daylight)
    faded = {ob for ob, name, _ in move.NUM if name == "hide_render"}
    for o in list(sc.objects):
        if o.type != "EMPTY" and o not in faded:
            shown(o, lambda t: covered(t) < 1)
    shown(picture_plane(sc, up), lambda t: covered(t) > 0 or glow(t) > 0)
    H = lambda t: film.view("pixel", t) / 2 / film.HALF
    # macro lens: a thin layer is sharp. Width of its opening / distance; it closes softly while the picture becomes flat
    wide = lambda t: (.085 - .05 * ramp(t, 33.9, 35.2)) * (1 - ramp(t, 35.1, 35.6)) + 1e-5
    got = {"fstop": lambda t: film.LENS * .001 / (H(t) * wide(t)), "focus": lambda t: H(t) - .0001}
    return got if move.FILM[0] else {k: f(t) for k, f in got.items()}
