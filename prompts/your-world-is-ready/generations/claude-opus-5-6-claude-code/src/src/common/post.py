"""The app on every laptop: the same post in every world, as real flat geometry in the plane of the screen.

    from common import post
    post.put(sc, "kitchen", t, parent=LID)      # LID may be None. Everything becomes a child of an empty called "SCREEN"
    post.frame("kitchen")                       # origin C, right u, up v, towards the viewer n (vectors in metres), clip width
    post.pointer("moth", t)                     # place of a maker's pointer on its screen (u, v in metres from C), None when it is outside
    post.in_picture("moth", t)                  # the same in the film picture while the inner world still fills it: (0..1 from left, 0..1 from below)

Layers, measured from the plane of the screen towards the viewer: plate 0, clip/text/button .1 mm, text on the button .2 mm, pointer .3 mm.
Your glass (or silk, or pearl) belongs at .6 mm or more. All of it only shines (emission), nothing reflects: reflections are the job of the glass.
The clip has strength 1: it is an inner frame of the film in linear light.
Typing, click, "Posted" and the pointer follow the clock of the film. After the lid is shut the screen is dark.

In a film (film/run.py sets move.FILM) the same call builds every state once and then only moves things: nothing for the places to do. The lid itself goes through move.obj; the screen hangs on it.
"""
import math
import os

import numpy as np

from common import film, move

ROOT = "/root/worlds"
CAPTION = "look at the world I just simulated"
READY = len("look at the world I just ")
KEYS = np.array([.12, .24, .37, .47, .60, .78, .89, 1.03, 1.18])        # when the letters of the last word fall, seconds after the edge comes in
GRAY = {"kitchen": ("prompt: times square, just rained, make it busy", "simulated in 11 s"),
        "moth": ("prompt: small kitchen, night, rain, add a cat", "simulated in 11 s"),
        "reef": ("prompt: paper room, moth, wrap every lamp", "simulated in 11 s")}
INNER = {"kitchen": "city", "moth": "kitchen", "reef": "moth"}

# layout for a clip of .25 m, everything else scales with the clip
CLIP = .25
EM = .0165                    # letter size of the caption (the two other alphabets are wider: EMS)
EMS = {"kitchen": .0165, "moth": .0118, "reef": .0118}
CAP_Y = .0703 + .0068         # its base line
GRAY_EM = .0075                                                 # was .0050: nobody could read the joke
GRAY_Y = (-.0703 - .0107, -.0703 - .0212)
BUTTON = (.1065, -.0872, .037, .0128)     # middle, width, height
LOGO = (-.1211, .0992, .0078)
RADIUS = .0062
SCREEN = (.345, .2155)

INK = (.92, .93, .95)
DIM = (.42, .43, .45)
PLATE = (.0062, .0066, .0076)
BLUE = (.018, .165, .86)


def scale(world):
    return film.LAPTOP[world]["clip"] / CLIP


def frame(world):
    w = film.LAPTOP[world]
    n = film._dir(w.get("turn", 0), w["tilt"])
    u = np.cross([0, 0, 1], n)
    u /= np.linalg.norm(u)
    return np.array(w["C"], float), u, np.cross(n, u), n, w["clip"]


def point(world, u, v, up=0.0):
    C, U, V, N, _ = frame(world)
    return C + U * u + V * v + N * up


# ------------------------------------------------------------------ pointers. Places in metres of a .25 m clip, scaled per world
def _path(keys, t):
    """eased travel from one resting place to the next: (t, u, v)"""
    if t < keys[0][0] or t > keys[-1][0]:
        return None
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            x = (t - a[0]) / max(b[0] - a[0], 1e-6)
            s = x * x * x * (x * (6 * x - 15) + 10)
            bow = 4 * x * (1 - x) * (b[3] if len(b) > 3 else 0)
            du, dv = b[1] - a[1], b[2] - a[2]
            return np.array([a[1] + du * s - dv * bow, a[2] + dv * s + du * bow])


_bu, _bv = BUTTON[0] - .004, BUTTON[1] - .002
PATHS = {
    # the arrow: comes from the upper right into the sky, rests there while she types, goes to Post
    "kitchen": [(1.05, .150, .088), (2.35, .064, .043, .10), (2.75, .058, .040, 0), (5.35, .058, .040), (6.30, _bu, _bv, -.12), (8.6, _bu, _bv)],
    # the light: over the kitchen wall to the cat, dances there, later to the button
    "moth": [(8.62, -.142, .058), (9.22, .004, .034, .10), (9.48, .034, .022, .3), (9.66, .046, .030, .3), (9.90, .040, .018, .3), (10.45, .040, .018), (11.02, _bu, _bv, .12), (13.0, _bu, _bv)],
    # the shrimp: swims over the open wings, later in front of the button
    "reef": [(13.40, -.150, .020), (14.20, -.010, .040, .10), (14.75, .040, .018, -.2), (15.45, _bu, _bv + .004, .15), (15.78, _bu, _bv)],
}


def pointer(world, t):
    p = _path(PATHS[world], t)
    if p is None:
        return None
    if world == "reef":
        p = p + np.array([0, .0012 * math.sin(t * 7.0)])
    return p * scale(world)


def in_picture(world, t):
    """where the pointer of this maker is in the picture of the film while the inner world still fills the frame"""
    p = pointer(world, t)
    if p is None or t > film.EDGE[world]:
        return None
    w = film.LAPTOP[world]["clip"] / film.OVER
    x, y = p[0] / w + .5, p[1] / (w * 9 / 16) + .5
    return (x, y) if -.05 < x < 1.05 and -.05 < y < 1.05 else None


# ------------------------------------------------------------------ alphabets of the moth and of the cuttlefish: one sign per letter
def _code(c):
    k = "etaoinshrdlucmfwypvbgkqjxz0123456789".find(c.lower())
    return None if k < 0 else k + 1


def moth_sign(c):
    """a feeler: a bent stem with side hairs. Which hairs are there makes the letter. Strokes: list of (points, half width)"""
    k = _code(c)
    if k is None:
        return {",": [([(.0, -.02), (-.05, -.16)], .035)], ":": [([(0, .12), (0, .13)], .05), ([(0, .42), (0, .43)], .05)]}.get(c, [])
    b = [(k >> i) & 1 for i in range(6)]
    s = [([(.02 + .05 * math.sin(3 * y), y) for y in np.linspace(-.04, .70, 9)], .036)]
    side = [(-1, .56), (1, .44), (-1, .30), (1, .16), (1, .60)]
    for on, (d, y) in zip(b, side):
        if on:
            s.append(([(.02 + .05 * math.sin(3 * y) + d * .23 * q, y + .13 * q - .05 * q * q) for q in np.linspace(0, 1, 6)], .030))
    if b[5]:
        s.append(([(-.10, -.10), (-.09, -.10)], .055))
    return s


def reef_sign(c):
    """an arm: a wave that curls at one or both ends, with suckers. Rings are thin strokes"""
    k = _code(c)
    if k is None:
        return {",": [([(.0, .0), (.04, -.14)], .035)], ":": [([(0, .14), (0, .15)], .05), ([(0, .44), (0, .45)], .05)]}.get(c, [])
    b = [(k >> i) & 1 for i in range(6)]
    xs = np.linspace(-.24, .24, 13)
    s = [([(x, .30 + .10 * math.sin(6.5 * x)) for x in xs], .036)]
    if b[0]:
        s.append(([(-.24 - .09 * math.sin(a), .20 + .09 * math.cos(a) + .02) for a in np.linspace(0, 4.2, 12)], .030))
    if b[1]:
        s.append(([(.24 + .09 * math.sin(a), .46 - .09 * math.cos(a) + .0) for a in np.linspace(0, 4.2, 12)], .030))
    ring = lambda x, y, r: ([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 15)], .024)
    if b[2]:
        s.append(ring(-.08, .60, .075))
    if b[3]:
        s.append(ring(.08, .03, .075))
    if b[4]:
        s.append(([(.12, .66), (.13, .66)], .045))
    if b[5]:
        s.append(([(-.13, -.02), (-.12, -.02)], .045))
    return s


ADVANCE = {"moth": .60, "reef": .72}


# ------------------------------------------------------------------ Blender part
def _emit(name, col, sampling="NONE"):
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, e = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*col, 1)
    nt.links.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = sampling
    return m


def _mesh(name, verts, faces, mat, world, up, root, uv=None):
    """verts in the plane of the screen (u, v)"""
    import bpy
    C, U, V, N, _ = frame(world)
    P = C + np.outer(np.array(verts)[:, 0], U) + np.outer(np.array(verts)[:, 1], V) + N * up
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in P], [], faces)
    if uv is not None:
        L = me.uv_layers.new(name="UVMap")
        for l in me.loops:
            L.data[l.index].uv = uv[l.vertex_index]
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()
    return ob


def rounded(cx, cy, w, h, r, n=14):
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)):
            pts.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return pts


def _strokes(strokes, x0, y0, em):
    """flat capsules along polylines"""
    V, F = [], []
    for pts, hw in strokes:
        P = np.array(pts, float) * em + (x0, y0)
        hw = hw * em
        if len(P) < 2:
            continue
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
        N = np.stack([-T[:, 1], T[:, 0]], 1)
        i0 = len(V)
        V += [tuple(p) for p in P + N * hw] + [tuple(p) for p in P - N * hw]
        n = len(P)
        F += [(i0 + i, i0 + i + 1, i0 + n + i + 1, i0 + n + i) for i in range(n - 1)]
        for p in (P[0], P[-1]):
            j = len(V)
            V += [(p[0] + hw * math.cos(a), p[1] + hw * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
            F.append(tuple(range(j, j + 12)))
    return V, F


def _font(name):
    import bpy
    p = f"{os.path.dirname(os.path.abspath(__file__))}/fonts/{name}.ttf"
    return bpy.data.fonts.load(p, check_existing=True)


def _text(world, s, x, y, em, mat, root, up, font="Inter-Medium", name="TEXT", align="LEFT", space=1.0):
    """human letters. Returns the end of the line (u)"""
    import bpy
    from mathutils import Matrix
    if not s:
        return x
    c = bpy.data.curves.new(name, "FONT")
    c.body, c.size, c.font, c.align_x = s, em, _font(font), align
    c.space_character = space
    c.dimensions, c.fill_mode, c.resolution_u = "2D", "BOTH", 6
    c.materials.append(mat)
    ob = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(ob)
    C, U, V, N, _ = frame(world)
    o = C + U * x + V * y + N * up
    ob.matrix_world = Matrix(((U[0], V[0], N[0], o[0]), (U[1], V[1], N[1], o[1]), (U[2], V[2], N[2], o[2]), (0, 0, 0, 1)))
    mw = ob.matrix_world.copy()
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()
    ob.matrix_world = mw
    bpy.context.view_layer.update()
    return x + ob.dimensions.x


def _signs(world, s, x, y, em, mat, root, up, name="TEXT", align="LEFT"):
    f, adv = (moth_sign, ADVANCE["moth"]) if world == "moth" else (reef_sign, ADVANCE["reef"])
    if align == "CENTER":
        x -= em * adv * len(s) / 2
    V, F = [], []
    for i, c in enumerate(s):
        v, fa = _strokes(f(c), x + em * adv * (i + .5), y, em)
        F += [tuple(k + len(V) for k in q) for q in fa]
        V += v
    if V:
        _mesh(name, V, F, mat, world, up, root)
    return x + em * adv * len(s)


def write(world, s, x, y, em, mat, root, up, font="Inter-Medium", **k):
    if world == "kitchen":
        return _text(world, s, x, y, em, mat, root, up, font, **k)
    return _signs(world, s, x, y, em * (.98 if world == "moth" else .82), mat, root, up, **k)


def clip_picture(world, t):
    """newest inner picture: single frames of the film if they are there, else the still, else a stand-in"""
    inner = INNER[world]
    d = os.environ.get("WORLDS_CLIPS", f"{ROOT}/cache/clips")          # the grey pace film brings its own clips
    f = f"{d}/{inner}/f{film.frame(t % film.END):05d}.exr"
    for p in (f, f"{d}/{inner}.exr", f"{d}/{inner}_standin.exr"):
        if os.path.exists(p):
            return p


def _clip_material(world, t):
    import bpy
    m = bpy.data.materials.new("POST_CLIP")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, e, tex = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeTexImage")
    p = clip_picture(world, t)
    if p:
        tex.image = bpy.data.images.load(p, check_existing=False)
        tex.interpolation, tex.extension = "Cubic", "EXTEND"
        nt.links.new(tex.outputs[0], e.inputs[0])
    else:
        e.inputs[0].default_value = (.12, .13, .17, 1)
    nt.links.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "FRONT"
    return m


def typed(world, t):
    return READY + int(np.sum(KEYS <= t - film.EDGE[world]))


def _logo(world, k, ink, root):
    """three squares, one in the other"""
    lx, ly, ls = (q * k for q in LOGO)
    for q in (1.0, .62, .26):
        a, b = rounded(lx, ly, ls * q, ls * q, ls * q * .16, 6), rounded(lx, ly, ls * q - ls * .15, ls * q - ls * .15, max(ls * q * .16 - ls * .06, ls * .01), 6)
        m = len(a)
        if q > .3:
            _mesh("POST_LOGO", a + b, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], ink, world, .0001, root)
        else:
            _mesh("POST_LOGO", a, [tuple(range(m))], ink, world, .0001, root)


def _button(world, k, ink, root, part):
    """part 0: Post, 1: pressed, 2: Posted"""
    bx, by, bw, bh = (q * k for q in BUTTON)
    col = (BLUE, (.010, .095, .52), (.045, .047, .052))[part]
    z = .965 if part == 1 else 1
    _mesh("POST_BUTTON", rounded(bx, by, bw * z, bh * z, bh * z * .5), [tuple(range(56))], _emit(f"POST_BUTTON_{int(part == 1)}{int(part == 2)}", col), world, .0001, root)
    write(world, "Posted" if part == 2 else "Post", bx, by - .0032 * k * z, .0088 * k * z, ink, root, .0002, "Inter-SemiBold", name="POST_WORD", align="CENTER")


def put(sc, world, t, parent=None, with_pointer=True, clip=True):
    """lays the app into the plane of the screen of this world as it is at second t"""
    import bpy
    if move.FILM[0]:
        return put_film(sc, world, t, parent, with_pointer, clip)
    k = scale(world)
    root = bpy.data.objects.new("SCREEN", None)
    sc.collection.objects.link(root)
    if t >= film.LID[world] + .02:                                 # shut: dark
        if parent:
            root.parent = parent
        return root
    ink, dim = _emit("POST_INK", INK), _emit("POST_DIM", DIM)
    w, h = SCREEN[0] * k, SCREEN[1] * k
    _mesh("POST_PLATE", [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], [(0, 1, 2, 3)], _emit("POST_PLATE", PLATE), world, 0, root)
    if clip:
        W, H = CLIP * k, CLIP * k * 9 / 16
        pts = rounded(0, 0, W, H, RADIUS * k)
        _mesh("POST_CLIP", pts, [tuple(range(len(pts)))], _clip_material(world, t), world, .0001, root, [(p[0] / W + .5, p[1] / H + .5) for p in pts])
    # caption and text cursor
    n = typed(world, t)
    E = EMS[world]
    x = write(world, CAPTION[:n], -CLIP / 2 * k, CAP_Y * k, E * k, ink, root, .0001, "Inter-SemiBold", name="POST_CAPTION")
    s = t - film.EDGE[world]
    if t < film.CLICK[world] and (s < KEYS[-1] + .35 or (s - KEYS[-1]) % 1.06 < .53):
        cx, cw = x + E * .14 * k, E * .075 * k
        _mesh("POST_CURSOR", [(cx, (CAP_Y - E * .22) * k), (cx + cw, (CAP_Y - E * .22) * k), (cx + cw, (CAP_Y + E * .82) * k), (cx, (CAP_Y + E * .82) * k)], [(0, 1, 2, 3)],
              _emit("POST_BLUE_LINE", (.05, .30, 1.0)), world, .0001, root)
    for line, y in zip(GRAY[world], GRAY_Y):
        write(world, line, -CLIP / 2 * k, y * k, GRAY_EM * k, dim, root, .0001, "Inter-Regular", name="POST_GRAY")
    _logo(world, k, ink, root)
    c = t - film.CLICK[world]
    _button(world, k, ink, root, 1 if 0 <= c < .13 else 2 if c >= .13 else 0)
    if with_pointer:
        put_pointer(sc, world, t, root)
    if parent:
        bpy.context.view_layer.update()
        root.parent = parent
        root.matrix_parent_inverse = parent.matrix_world.inverted()
    return root


AWAY = (0.0, 0.0, -100.0)                                          # where the states wait that are not to be seen


# Behind the shut lid nobody sees the screen, but its clip is one of the lamps among which Cycles shares its rays, sorted by the space they fill: put away 100 m between two pictures,
# it took 7 % of the light of the whole kitchen in one step (8.267 -> 8.300 s). Measured (320x180, same second): shrunk to a grain 30 m away it gives the same light as behind the lid,
# from there the light sinks evenly with the distance, and at 220 m it is what it is with the whole clip at 100 m. So the grain drifts away until this second, then all is as it was before.
# POST_DRIFT=0: the old way, in one step.
DRIFT = {"kitchen": 9.0} if os.environ.get("POST_DRIFT", "1") != "0" else {}
GRAIN = .002
GONE = ([0, .106, .21, .308, .409, .543, .652, .754, .848, .96, 1], [30, 40, 50, 60, 70, 85, 100, 120, 150, 200, 220])       # share of the light that is gone, metres


def drift(world, t):
    """(size, metres away) of the clip of a screen that is shut"""
    a, b = film.LID[world] + .02, DRIFT[world]
    if t < a:
        return 1.0, 0.0
    if t >= b:
        return 1.0, -AWAY[2]
    x = (t - a) / (b - a)
    return GRAIN, float(np.interp(x * x * (3 - 2 * x), *GONE))


def put_film(sc, world, t0, parent=None, with_pointer=True, clip=True):
    """all states of the screen at once; from picture to picture they only change places. Same shapes and colours as put()"""
    import bpy
    k = scale(world)
    root = bpy.data.objects.new("SCREEN", None)
    sc.collection.objects.link(root)
    groups = []                                                    # (objects with their places, shown(t))

    def state(shown, make):
        before = set(bpy.data.objects)
        r = make()
        groups.append(([(o, tuple(o.location)) for o in bpy.data.objects if o not in before], shown))
        return r

    on = lambda t: t < film.LID[world] + .02
    ink, dim = _emit("POST_INK", INK), _emit("POST_DIM", DIM)
    w, h = SCREEN[0] * k, SCREEN[1] * k
    state(on, lambda: _mesh("POST_PLATE", [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], [(0, 1, 2, 3)], _emit("POST_PLATE", PLATE), world, 0, root))
    if clip:
        W, H = CLIP * k, CLIP * k * 9 / 16
        pts = rounded(0, 0, W, H, RADIUS * k)
        m = _clip_material(world, t0)
        shape = lambda: _mesh("POST_CLIP", pts, [tuple(range(len(pts)))], m, world, .0001, root, [(p[0] / W + .5, p[1] / H + .5) for p in pts])
        if world in DRIFT:
            before = set(bpy.data.objects)
            shape()
            panel = next(o for o in bpy.data.objects if o not in before)
            home, mid = np.array(panel.location), np.mean([tuple(v.co) for v in panel.data.vertices], 0)

            def away(t):
                size, far = drift(world, t)
                panel.scale = (size, size, size)
                _at(panel, home + mid * (1 - size) + np.array((0.0, 0.0, -far)))

            move.call(away)
        else:
            state(on, shape)
        tex = next((n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)

        def run(t):
            p = clip_picture(world, t)
            if tex and p and bpy.path.abspath(tex.image.filepath) != p:
                tex.image.filepath = p
                tex.image.reload()

        move.call(run)
    E = EMS[world]
    ends = {}
    for n in range(READY, len(CAPTION) + 1):
        def one(n=n):
            ends[n] = write(world, CAPTION[:n], -CLIP / 2 * k, CAP_Y * k, E * k, ink, root, .0001, "Inter-SemiBold", name=f"POST_CAPTION_{n}")
        state(lambda t, n=n: on(t) and typed(world, t) == n, one)
    U = frame(world)[1]
    cw = E * .075 * k
    cur = _mesh("POST_CURSOR", [(0, (CAP_Y - E * .22) * k), (cw, (CAP_Y - E * .22) * k), (cw, (CAP_Y + E * .82) * k), (0, (CAP_Y + E * .82) * k)], [(0, 1, 2, 3)],
                _emit("POST_BLUE_LINE", (.05, .30, 1.0)), world, .0001, root)

    def cursor(t):
        s = t - film.EDGE[world]
        lit = on(t) and t < film.CLICK[world] and (s < KEYS[-1] + .35 or (s - KEYS[-1]) % 1.06 < .53)
        _at(cur, U * (ends[typed(world, t)] + E * .14 * k) if lit else AWAY)

    for line, y in zip(GRAY[world], GRAY_Y):
        state(on, lambda: write(world, line, -CLIP / 2 * k, y * k, GRAY_EM * k, dim, root, .0001, "Inter-Regular", name="POST_GRAY"))
    state(on, lambda: _logo(world, k, ink, root))
    since = lambda t: t - film.CLICK[world]
    for part, shown in ((0, lambda t: on(t) and since(t) < 0), (1, lambda t: on(t) and 0 <= since(t) < .13), (2, lambda t: on(t) and since(t) >= .13)):
        state(shown, lambda: _button(world, k, ink, root, part))

    def places(t):
        for obs, shown in groups:
            d = (0, 0, 0) if shown(t) else AWAY
            for o, base in obs:
                _at(o, [b + x for b, x in zip(base, d)])

    move.call(places)
    move.call(cursor)
    if with_pointer:
        _pointer_film(sc, world, t0, root, on)
    if parent:
        bpy.context.view_layer.update()
        root.parent = parent
        root.matrix_parent_inverse = parent.matrix_world.inverted()
    return root


def _at(o, p):
    """moves only what is not there already"""
    if max(abs(a - b) for a, b in zip(o.location, p)) > 1e-6:
        o.location = p


def _pointer_film(sc, world, t0, root, on):
    """the pointer rides on the screen; its place is a movement of its own, with blur"""
    _, U, V, N, _ = frame(world)
    if world == "reef":
        try:
            from reef import shrimp
            if hasattr(shrimp, "put_film"):                        # shrimp.put_film(sc, root, on): moves itself through move.pts
                shrimp.put_film(sc, root, on)
            else:
                print("post: the shrimp has no film version yet (shrimp.put_film), it is left out", flush=True)
        except ImportError:
            pass
        return
    before = set(bpy_objects())
    put_pointer(sc, world, None, root, at=np.zeros(2))

    def way(t):
        p = pointer(world, t)
        return U * p[0] + V * p[1] if p is not None and on(t) else AWAY

    for o in bpy_objects():
        if o not in before:
            move.local(o, way)


def bpy_objects():
    import bpy
    return list(bpy.data.objects)


ARROW = [(0, 0), (0, -.0), (0, -.76), (.172, -.60), (.292, -.885), (.408, -.836), (.288, -.560), (.530, -.545)]


def put_pointer(sc, world, t, root, at=None):
    p = pointer(world, t) if at is None else at
    if p is None:
        return
    k = scale(world)
    if world == "kitchen":                                         # white arrow with a dark rim, 8 mm high, its tip at p
        a = np.array(ARROW[1:]) * .0088 * k
        mid = a.mean(0)
        rim = []
        n = len(a)
        for i in range(n):                                         # rim: every edge pushed outwards by .42 mm
            e0, e1 = a[i] - a[i - 1], a[(i + 1) % n] - a[i]
            n0, n1 = np.array([-e0[1], e0[0]]) / np.linalg.norm(e0), np.array([-e1[1], e1[0]]) / np.linalg.norm(e1)
            b = n0 + n1
            b /= max(np.dot(b, b) / 2, .35)
            rim.append(a[i] - b * .00042 * k)
        _mesh("POINTER_RIM", [tuple(q + p) for q in rim], [tuple(range(n))], _emit("POINTER_DARK", (.004, .004, .005)), world, .0003, root)
        _mesh("POINTER", [tuple(q + p) for q in a], [tuple(range(n))], _emit("POINTER_WHITE", (1.0, 1.0, 1.0)), world, .0004, root)
    elif world == "moth":                                          # a point of light: small bright core, soft glow round it
        _light(world, p, GLOW * k, .0003, root)
    else:
        try:
            from reef import shrimp                                # the helper of the reef makes a real one: shrimp.put(sc, place, right, up, normal, length, t)
            C, U, V, N, _ = frame(world)
            q = pointer(world, t + .02)
            d = (q - p) if q is not None and np.linalg.norm(q - p) > 1e-6 else np.array([1.0, 0])
            shrimp.put(sc, C + U * p[0] + V * p[1] + N * .0006, U * d[0] + V * d[1], N, .017 * k, t, root)
        except ImportError:
            _soft_disc(world, p, .004 * k, (1.6, 1.25, 1.1), .0003, root)


GLOW, GLOW_COL = .0080, (1.0, .84, .60)                             # the moth's pointer: where its light ends (metres at a clip of .25 m), colour


def glow(q, halo=.55):
    """light of the point at the distance q (1 = GLOW). It is added to what lies under it. film/join.py draws the same"""
    q2 = np.minimum(np.asarray(q, float) ** 2, 1.0)
    return (9.0 * np.exp(-q2 / .0225) + halo * np.exp(-q2 / .1764)) * (1 - q2) ** 2


CAST, REACH = 7.0, 7.0                                              # the light that the point throws on the room around it: strength, and how far (1 = GLOW)


def cast(q, under):
    """light of the point on what lies around it at the distance q: the picture `under` (linear, h x w x 3) gets brighter there and keeps its texture (fur, wood).
    Dark things gain more than bright ones. Only for the picture of the world inside (film/join.py, tools/dot.py), never for the page on the moth's screen."""
    q = np.asarray(q, float)
    e = CAST * np.clip(1 - (q / REACH) ** 2, 0, 1) ** 2 / (1 + (q / 1.3) ** 2)
    lum = under @ np.array([.2126, .7152, .0722], under.dtype)
    return under * (e / (1 + 40 * lum))[..., None] * np.array(GLOW_COL, np.float32)


def _light(world, p, r, up, root):
    import bpy
    m = bpy.data.materials.get("POINTER_LIGHT")
    if m is None:
        m = bpy.data.materials.new("POINTER_LIGHT")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        L = nt.links.new

        def math_(op, a, b=None):
            n = nt.nodes.new("ShaderNodeMath")
            n.operation = op
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L(v, n.inputs[i])
            return n.outputs[0]

        uv, vm = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "DOT_PRODUCT"
        L(uv.outputs[0], vm.inputs[0])
        L(uv.outputs[0], vm.inputs[1])
        q2 = math_("MINIMUM", vm.outputs["Value"], 1.0)
        a = math_("MULTIPLY", math_("EXPONENT", math_("DIVIDE", q2, -.0225)), 9.0)
        b = math_("MULTIPLY", math_("EXPONENT", math_("DIVIDE", q2, -.1764)), .55)
        s = math_("MULTIPLY", math_("ADD", a, b), math_("POWER", math_("SUBTRACT", 1.0, q2), 2.0))
        e, tr, add, out = (nt.nodes.new(x) for x in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
        e.inputs[0].default_value = (*GLOW_COL, 1)
        L(s, e.inputs[1])
        L(e.outputs[0], add.inputs[0])
        L(tr.outputs[0], add.inputs[1])
        L(add.outputs[0], out.inputs[0])
        m.cycles.emission_sampling = "NONE"
    a = np.linspace(0, 2 * math.pi, 49)[:-1]
    V = [(0, 0)] + [(math.cos(x), math.sin(x)) for x in a]
    _mesh("POINTER", [(p[0] + x * r, p[1] + y * r) for x, y in V], [(0, i + 1, (i + 1) % 48 + 1) for i in range(48)], m, world, up, root, [(x, y) for x, y in V])


def _soft_disc(world, p, r, col, up, root):
    import bpy
    m = bpy.data.materials.new("POINTER_SOFT")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, mix, e, tr = (nt.nodes.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeEmission", "ShaderNodeBsdfTransparent"))
    uv, vm, mr = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapRange")
    vm.operation = "LENGTH"
    mr.interpolation_type = "SMOOTHERSTEP"
    for i, v in zip((1, 2, 3, 4), (.18, 1.0, 1.0, 0.0)):
        mr.inputs[i].default_value = v
    e.inputs[0].default_value = (*[c / max(col) for c in col], 1)
    e.inputs[1].default_value = max(col)
    nt.links.new(uv.outputs[0], vm.inputs[0])
    nt.links.new(vm.outputs["Value"], mr.inputs[0])
    nt.links.new(mr.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    a = np.linspace(0, 2 * math.pi, 41)[:-1]
    V = [(0, 0)] + [(math.cos(x), math.sin(x)) for x in a]
    F = [(0, i + 1, (i + 1) % 40 + 1) for i in range(40)]
    _mesh("POINTER", [(p[0] + x * r, p[1] + y * r) for x, y in V], F, m, world, up, root, [(x, y) for x, y in V])
