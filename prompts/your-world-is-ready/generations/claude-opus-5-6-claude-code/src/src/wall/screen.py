"""The app on the laptops of the wall, for all rooms (`wall`, `wallb`, `wallc`).

    from wall import screen
    ob = screen.add(coll, corners, seed, t)                       # a shining quad with the post on it, linked into your collection
        corners   four points in room measures: lower left, lower right, upper right, upper left, as the MAKER sees the screen (aspect about 1.6 : 1)
        seed      any whole number: other alphabet, other clip, other colours
        t         second of the film: the last word is being typed until 20.0, all click at 20.25, dark from 21.75 on
        more:     strength=2.0   parent=LID   tint=(1, .9, .8)   scene="sea"   (names in SCENES)   lift=.001 (metres in front of the four corners)
    screen.image(seed, t)        only the picture as a bpy image (linear, 640 x 400) for a material of your own (ice, slate, silk)
    screen.picture(seed, t)      the same as numpy array [400, 640, 3], row 0 at the bottom
    screen.hang(ob, LID)         makes ob a child of LID without moving it (works in collections that are not linked)
    screen.lid(t, seed)          0 = open .. 1 = shut at this second
    screen.dolls(...)            see wall/dolls.py

Clip mean brightness is about .25, so with strength 2 a face 40 cm away gets a soft, well visible light. The quad is a sampled light: do not add a lamp in front of it."""
import math

import numpy as np

W, H = 640, 400
SCENES = ("mountains", "sea", "forest", "dunes", "deep", "snow", "town", "room", "clouds", "planet", "cave", "field")
CLICK, SHUT = 20.25, 21.75

# layout of common/post.py, metres of a clip of .25 m, origin in the middle of the screen
SCREEN, CLIP, RADIUS = (.345, .2155), .25, .0062
CAP_Y, EM, GRAY_Y, GRAY_EM = .0771, .0118, (-.0791, -.0863), .0046
BUTTON = (.1065, -.0872, .037, .0128)
LOGO = (-.1211, .0992, .0078)
INK, DIM, PLATE, BLUE = np.array((.80, .82, .86)), np.array((.15, .155, .165)), np.array((.0062, .0066, .0076)), np.array((.018, .165, .86))
CAPTION = "look at the world I just simulated"


# ---------------------------------------------------------------- numbers
def _h(i, j, s):
    v = np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return v - np.floor(v)


def _n(x, y, s=0):
    i, j = np.floor(x), np.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (_h(i, j, s) * (1 - u) + _h(i + 1, j, s) * u) * (1 - v) + (_h(i, j + 1, s) * (1 - u) + _h(i + 1, j + 1, s) * u) * v


def _f(x, y, s=0, o=5):
    r, a, t = 0, 1, 0
    for k in range(o):
        r, t = r + a * _n(x * 2 ** k, y * 2 ** k, s + k), t + a
        a *= .5
    return r / t


def _s(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _mix(a, b, f):
    f = np.asarray(f)[..., None]
    return np.asarray(a) * (1 - f) + np.asarray(b) * f


# ---------------------------------------------------------------- worlds in the clips. x -1..1, y -.5625..  .5625 (up)
def _mountains(x, y, s, r):
    warm = r.random()
    c = _mix((.62, .38 + .1 * warm, .24), (.12, .20, .34), _s(-.2, .55, y))
    c = c + _mix((0, 0, 0), (1.4, .8, .35), np.exp(-(((x - .3) / .35) ** 2 + ((y + .02) / .12) ** 2)))
    for k in range(5):
        d = k / 4
        h = .16 - .15 * k + (.34 - .05 * k) * (_f(x * (1.2 + .5 * k) + 9 * k, np.full_like(x, 1.7 * k), s, 6) - .5)
        c = _mix(c, np.array((.34, .24, .22)) * (1 - d) ** 1.3 + (.008, .012, .014), _s(0, .008, h - y))
    return c


def _sea(x, y, s, r):
    c = _mix((.85, .62, .36), (.14, .26, .38), _s(0, .5, y))
    cl = _s(.5, .75, _f(x * 1.5 + 3, y * 7, s))
    c = _mix(c, (.55, .30, .22), .7 * cl)
    sun = np.exp(-((x + .25) ** 2 + (y - .09) ** 2) / .0022)
    c = c + sun[..., None] * (6, 4.2, 2.2)
    w = _f(x * 5 / (.05 - np.minimum(y, 0)) * .1, 1.2 / (.05 - np.minimum(y, 0)), s, 3)
    sea = _mix((.02, .06, .08), (.10, .17, .19), w) + (np.exp(-((x + .25) / (.05 + .4 * -np.minimum(y, 0))) ** 2) * _s(.5, .7, w))[..., None] * (2.2, 1.5, .7)
    return _mix(c, sea, y < 0)


def _forest(x, y, s, r):
    c = _mix((.30, .40, .16), (.75, .80, .42), _s(-.3, .5, y) * np.exp(-((x - .1) / .5) ** 2))
    for k in range(4):
        n = 5 + 3 * k
        u = (x + .3 * k + .02 * np.sin(y * 5 + k)) * (7 - k)
        i = np.floor(u)
        w = .10 + .12 * _h(i, 3 * k, s)
        t = np.abs(u - i - .3 - .4 * _h(i, k, s)) < w
        c = _mix(c, np.array((.10, .13, .06)) * (1 - .24 * k), t * .92)
    g = -.32 + .10 * _f(x * 4, x * 0, s)
    c = _mix(c, _mix((.02, .04, .01), (.14, .20, .05), _f(x * 14, y * 20, s)), _s(0, .02, g - y))
    leaf = _s(.52, .60, _f(x * 7, y * 9, s + 9)) * _s(.05, .4, y)
    return _mix(c, (.05, .09, .02), leaf)


def _dunes(x, y, s, r):
    c = _mix((.70, .52, .34), (.16, .30, .46), _s(0, .55, y))
    for k in range(4):
        h = .06 - .16 * k + .16 * np.sin(x * (2.2 + k) + 2 * k + r.random()) * (.5 + .5 * _f(x + k, x * 0, s))
        sl = np.cos(x * (2.2 + k) + 2 * k + .6)
        c = _mix(c, _mix((.16, .07, .03), (.85, .46, .20), _s(-.25, .35, sl + .25 * _f(x * 30, y * 60, s) - .1)), _s(0, .006, h - y))
    return c


def _deep(x, y, s, r):
    c = _mix((.004, .02, .035), (.10, .42, .50), _s(-.5, .6, y + .15 * _f(x * 2, y, s)))
    ray = _f((x - .1) / (1.3 - y) * 9, x * 0, s, 3)
    c = c + (_s(.5, .9, ray) * _s(-.4, .56, y))[..., None] * (.12, .34, .36)
    for k in range(90):
        a, b = r.normal(.15, .34), r.normal(.02, .13)
        c = _mix(c, (.02, .05, .06), (np.abs(x - a) / .035 + np.abs(y - b) / .009) < 1)
    return _mix(c, (.01, .025, .03), _s(0, .02, -.38 + .3 * (_f(x * 3, x * 0, s) - .4) - y))


def _snow(x, y, s, r):
    c = _mix((.20, .26, .36), (.03, .05, .11), _s(-.1, .5, y))
    c = c + (((x - .45) ** 2 + (y - .33) ** 2) < .0035)[..., None] * np.array((1.9, 1.9, 1.7))
    c = c + ((_h(np.floor(x * 160), np.floor(y * 160), s) > .996) & (y > 0))[..., None] * .5
    h = -.05 + .14 * (_f(x * 1.6, x * 0, s) - .5)
    c = _mix(c, _mix((.10, .15, .26), (.45, .55, .70), _f(x * 3, y * 9, s)), _s(0, .01, h - y))
    for k in range(9):
        a, b, q = r.uniform(-1, 1), r.uniform(-.25, -.02), r.uniform(.08, .26)
        v = (y - b) / q
        c = _mix(c, (.015, .025, .03), (v > 0) & (v < 1) & (np.abs(x - a) < .3 * q * (1 - v) * (.7 + .3 * np.sin(v * 30))))
    c = c + np.exp(-((x + .3) ** 2 + (y + .12) ** 2) / .0006)[..., None] * (3, 1.7, .6)
    return c


def _town(x, y, s, r):
    c = _mix((.30, .17, .15), (.03, .05, .11), _s(-.2, .5, y))
    for k in range(3):
        u = x * (6 + 2 * k) + 5 * k
        i = np.floor(u)
        h = -.02 - .16 * k + .42 * _h(i, k, s) * (1 - .15 * k)
        m = y < h
        a, b = np.floor(x * (70 - 8 * k)), np.floor(y * (60 - 8 * k))
        lit = (_h(a, b, s + k) > .62) & (np.abs(x * (70 - 8 * k) - a - .5) < .3) & (np.abs(y * (60 - 8 * k) - b - .5) < .28)
        w = np.array((1.3, .8, .35)) * (.4 + .9 * _h(a, b, s + 5))[..., None]
        c = np.where(m[..., None], np.where(lit[..., None], w, np.array((.022, .024, .032)) / (1 + .4 * k)), c)
    return c


def _room(x, y, s, r):
    c = _mix((.20, .10, .045), (.055, .028, .016), _s(-.1, .56, y))
    c = c + np.exp(-((x + .45) ** 2 + (y - .06) ** 2) / .10)[..., None] * (.85, .45, .16)
    win = (np.abs(x - .42) < .24) & (np.abs(y - .12) < .22)
    bar = (np.abs(x - .42) < .012) | (np.abs(y - .12) < .012)
    c = _mix(c, _mix((.10, .16, .28), (.24, .34, .46), _f(x * 4, y * 4, s)), win & ~bar)
    c = _mix(c, (.035, .018, .010), (y < -.22) & (np.abs(x) < .8))
    c = _mix(c, (.30, .16, .07), np.abs(y + .215) < .012)
    lamp = (np.abs(x + .45) < .13 - .25 * (y - .02)) & (np.abs(y - .06) < .065)
    c = _mix(c, (3.0, 1.9, .85), lamp)
    return _mix(c, (.02, .012, .01), (np.abs(x + .45) < .012) & (y < 0) & (y > -.21))


def _clouds(x, y, s, r):
    c = _mix((.55, .60, .66), (.08, .22, .46), _s(.05, .55, y))
    d = 1 / (.62 - np.minimum(y, .25))
    f = _f(x * d * 2.2, d * 3.2, s, 6)
    c = _mix(c, _mix((.24, .26, .34), (1.15, .98, .82), _s(.35, .75, f + .1 * x)), _s(.34, .46, f) * _s(.27, .12, y))
    return c


def _planet(x, y, s, r):
    c = np.zeros(x.shape + (3,)) + .002
    c = c + (_h(np.floor(x * 200), np.floor(y * 200), s) > .997)[..., None] * .7
    q = np.sqrt((x - .12) ** 2 + (y + .02) ** 2) / .42
    z = np.sqrt(np.clip(1 - q * q, 0, 1))
    li = np.clip(((x - .12) * -.75 + (y + .02) * .5) / .42 * .9 + z * .45, 0, 1)
    b = _f(x * 2, y * 13 + .8 * _f(x * 4, y * 6, s), s, 5)
    col = _mix((.70, .38, .20), (.95, .80, .58), b)
    return np.where((q < 1)[..., None], col * li[..., None] * 1.5, c)


def _cave(x, y, s, r):
    f = _f(x * 3, y * 3, s, 6)
    q = np.sqrt((x + .1) ** 2 * .8 + (y - .02) ** 2 * 1.5) + .24 * (f - .5)
    c = _mix((.42, .62, .66), (.95, 1.0, .92), _s(.2, 0, q))
    c = _mix(c, _mix((.012, .014, .018), (.12, .13, .13), f * _s(.75, .3, q)), _s(.26, .29, q))
    return _mix(c, _mix((.02, .05, .06), (.35, .5, .5), _s(.5, .7, _f(x * 3, y * 30, s))), (y < -.26) & (q > .27))


def _field(x, y, s, r):
    c = _mix((.80, .66, .40), (.22, .36, .50), _s(0, .5, y))
    c = _mix(c, (.75, .60, .50), .6 * _s(.5, .7, _f(x * 2, y * 6, s)))
    d = 1 / (.05 - np.minimum(y, 0))
    c = _mix(c, _mix((.22, .17, .04), (.62, .46, .12), _f(x * d * .8, d * 2, s, 4)), y < 0)
    t = ((x - .35) / .20) ** 2 + ((y - .12) / .15) ** 2 + .5 * _f(x * 12, y * 12, s) < 1.1
    c = _mix(c, (.03, .045, .012), t | ((np.abs(x - .35) < .018) & (np.abs(y + .03) < .1)))
    return c


_W = dict(mountains=_mountains, sea=_sea, forest=_forest, dunes=_dunes, deep=_deep, snow=_snow, town=_town, room=_room, clouds=_clouds, planet=_planet, cave=_cave, field=_field)


# ---------------------------------------------------------------- alphabets: every world has its own, one sign per letter, words keep their length
def _signs(seed):
    r = np.random.default_rng(1000 + seed)
    kind = seed % 5
    g = {}
    for c in "abcdefghijklmnopqrstuvwxyz":
        s = []
        if kind == 0:                                              # runes
            x = r.uniform(.15, .35)
            s.append(((x, 0), (x, .75)))
            for _ in range(int(r.integers(1, 4))):
                y = r.uniform(.15, .75)
                s.append(((x, y), (x + r.choice((.32, .30, -.15)), y + r.choice((.22, -.22, 0)))))
        elif kind == 1:                                            # rows of dots and dashes
            for y in (.08, .36, .64):
                a = int(r.integers(0, 4))
                s += {0: [((.1, y), (.48, y))], 1: [((.14, y), (.15, y))], 2: [((.12, y), (.13, y)), ((.42, y), (.43, y))], 3: [((.40, y), (.41, y))]}[a]
        elif kind == 2:                                            # arcs
            for _ in range(2):
                a0, a1 = r.uniform(0, 6), r.uniform(2, 5)
                cx, cy, q = r.uniform(.22, .36), r.uniform(.2, .5), r.uniform(.14, .24)
                p = [(cx + q * math.cos(a0 + a1 * k / 6), cy + q * math.sin(a0 + a1 * k / 6)) for k in range(7)]
                s += list(zip(p, p[1:]))
        elif kind == 3:                                            # wedges
            for _ in range(int(r.integers(2, 5))):
                x, y = r.choice((.12, .28, .44)), r.choice((.1, .35, .6))
                s.append(((x, y), (x + .12, y + .12)) if r.random() < .5 else ((x, y - .05), (x, y + .20)))
        else:                                                      # a stem and claws
            s.append(((.08, .38), (.52, .38)))
            for x in (.14, .30, .46):
                a = int(r.integers(0, 3))
                if a:
                    s.append(((x, .38), (x + .05, .38 + (.32 if a == 1 else -.32))))
        g[c] = s
    return g


def typed(t, seed=0):
    r = np.random.default_rng(7 + seed)
    k = np.sort(r.uniform(19.05, 20.02, 9))
    return len(CAPTION) - 9 + int((k <= t).sum())


def _write(img, X, Y, text, x, y, em, g, col, hw):
    from numpy import clip
    for ch in text:
        for a, b in g.get(ch.lower(), []):
            ax, ay, bx, by = x + a[0] * em, y + a[1] * em, x + b[0] * em, y + b[1] * em
            m = hw * 3
            i0, i1 = np.searchsorted(X[0], (min(ax, bx) - m, max(ax, bx) + m))
            j0, j1 = np.searchsorted(Y[:, 0], (min(ay, by) - m, max(ay, by) + m))
            if i1 <= i0 or j1 <= j0:
                continue
            xx, yy = X[j0:j1, i0:i1], Y[j0:j1, i0:i1]
            dx, dy = bx - ax, by - ay
            u = clip(((xx - ax) * dx + (yy - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
            d = np.hypot(xx - ax - u * dx, yy - ay - u * dy)
            f = clip((hw - d) / PXL + .5, 0, 1)[..., None]
            img[j0:j1, i0:i1] = img[j0:j1, i0:i1] * (1 - f) + col * f
        x += em * .625
    return x


PXL = SCREEN[0] / W


def _rbox(X, Y, cx, cy, w, h, r):
    qx, qy = np.abs(X - cx) - w / 2 + r, np.abs(Y - cy) - h / 2 + r
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return np.clip(.5 - d / PXL, 0, 1)[..., None]


_cache = {}


def picture(seed=0, t=19.9, scene=None, mute=False):
    """mute: nothing typed yet, only the text cursor"""
    k = (seed, scene, mute, typed(t, seed), t >= CLICK, CLICK <= t < CLICK + .13)
    if k in _cache:
        return _cache[k]
    X, Y = np.meshgrid((np.arange(W) + .5) / W * SCREEN[0] - SCREEN[0] / 2, (np.arange(H) + .5) / H * SCREEN[1] - SCREEN[1] / 2)
    img = np.zeros((H, W, 3)) + PLATE
    r = np.random.default_rng(seed * 77 + 5)
    name = scene or SCENES[(seed * 7 + 3) % len(SCENES)]
    c = np.clip(_W[name](X / CLIP * 2, Y / CLIP * 2, seed % 97, r), 0, 8)
    c = c * (.25 / max(c.mean(), 1e-3)) ** .55
    m = _rbox(X, Y, 0, 0, CLIP, CLIP * 9 / 16, RADIUS)
    img = img * (1 - m) + c * m
    g = _signs(seed)
    x = _write(img, X, Y, CAPTION[:0 if mute else typed(t, seed)], -CLIP / 2, CAP_Y, EM, g, INK, EM * .085)
    if t < CLICK:
        b = _rbox(X, Y, x + .001, CAP_Y + .0035, .0012, .0125, .0004)
        img = img * (1 - b) + np.array((.05, .30, 1.0)) * b
    for q, line in zip(GRAY_Y, ("prompt a world for me to look at", "simulated in no time")):
        _write(img, X, Y, line, -CLIP / 2, q, GRAY_EM, g, DIM, GRAY_EM * .09)
    lx, ly, ls = LOGO
    for q in (1.0, .62, .26):
        b = _rbox(X, Y, lx, ly, ls * q, ls * q, ls * q * .16)
        if q > .3:
            b = b * (1 - _rbox(X, Y, lx, ly, ls * q - ls * .16, ls * q - ls * .16, ls * .04))
        img = img * (1 - b) + INK * b
    press = CLICK <= t < CLICK + .13
    col = np.array((.010, .095, .52)) if press else np.array((.045, .047, .052)) if t >= CLICK else BLUE
    b = _rbox(X, Y, *BUTTON, BUTTON[3] * .5)
    img = img * (1 - b) + col * b
    _write(img, X, Y, "post", BUTTON[0] - .0095, BUTTON[1] - .003, .0078, g, INK, .0007)
    _cache[k] = img.astype(np.float32)
    return _cache[k]


# ---------------------------------------------------------------- Blender
def image(seed=0, t=19.9, scene=None, mute=False):
    import bpy
    p = picture(seed, t, scene, mute)
    name = f"APP_{seed}_{scene}{int(mute)}_{typed(t, seed)}_{int(t >= CLICK)}{int(CLICK <= t < CLICK + .13)}"
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.new(name, W, H, alpha=False, float_buffer=True, is_data=True)
        im.pixels.foreach_set(np.concatenate([p, np.ones((H, W, 1), np.float32)], -1).ravel())
        im.update()
        im.pack()
    return im


def lid(t, seed=0):
    """0 open .. 1 shut. Everybody shuts at 21.75, some a few hundredths later"""
    lag = .10 * float(np.random.default_rng(31 + seed).random())
    x = min(max((t - (SHUT - .30 + lag)) / .30, 0), 1)
    return x * x * (1.6 - .6 * x)


def _basis(ob):
    m = ob.matrix_basis.copy()
    while ob.parent:
        m = ob.parent.matrix_basis @ ob.matrix_parent_inverse @ m
        ob = ob.parent
    return m


def hang(ob, parent):
    ob.parent = parent
    ob.matrix_parent_inverse = _basis(parent).inverted()
    return ob


def add(coll, corners, seed=0, t=19.9, strength=2.0, parent=None, tint=(1, 1, 1), scene=None, lift=.001, name="SCREEN", interpolation="Cubic", mute=False):
    import bpy
    P = np.array([tuple(p) for p in corners], float)
    n = np.cross(P[1] - P[0], P[3] - P[0])
    P = P + n / np.linalg.norm(n) * lift
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in P], [], [(0, 1, 2, 3)])
    L = me.uv_layers.new(name="UVMap")
    for l, uv in zip(L.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l.uv = uv
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, e = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    e.inputs[1].default_value = strength if lid(t, seed) < 1 else 0
    tex, mul = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeVectorMath")
    tex.image, tex.interpolation, tex.extension = image(seed, t, scene, mute), interpolation, "EXTEND"
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = tint
    nt.links.new(tex.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "FRONT"
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if parent is not None:
        hang(ob, parent)
    return ob


if __name__ == "__main__":                                         # ./W -p src/wall/screen.py : a sheet of all clips
    from PIL import Image
    a = [picture(i, 19.7 if i % 3 else 20.4) for i in range(12)]
    S = np.concatenate([np.concatenate([a[r * 4 + c][::-1] for c in range(4)], 1) for r in range(3)], 0)
    S = np.clip(S * 1.3, 0, None)
    S = np.clip(S / (1 + .35 * S), 0, 1) ** (1 / 2.2)
    Image.fromarray((S * 255).astype(np.uint8)).save("/root/worlds/out/wall/screens.jpg", quality=92)
    print("means", [round(float(x.mean()), 3) for x in a])
