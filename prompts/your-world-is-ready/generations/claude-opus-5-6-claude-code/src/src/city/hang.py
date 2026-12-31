"""Hangs the signs up: housing, frame, brackets, cables. What is on them comes from src/signs/lib.py (helper `signs`); as long as that is
missing, from the stand-ins of standin.py. NAMES maps our places to names in lib.LIST."""
import importlib
import json
import os

import numpy as np

from city import base, layout, mats
from city.base import CACHE, front, rng
from city.geo import Mesh, T, catenary, frame
from city.nodes import mat

LIB = None
NAMES = {}
STRICT = [False]                       # scene.load: True for still and move; then a missing sign or pigeon stops the job, no stand-in is hung


def lib():
    global LIB
    if LIB is None:
        try:
            LIB = importlib.import_module("signs.lib")
            own_strip(LIB)
            whole(LIB)
        except Exception as e:                                               # not there yet or just being written
            if STRICT[0]:
                print("STOP: src/signs/lib.py does not load, no stand-ins in a film or final still", flush=True)
                raise
            print("signs: stand-ins,", type(e).__name__, str(e)[:80], flush=True)
            LIB = False
    return LIB


def whole(L):
    """a layer that is just not to be seen stays in (a thousandth), otherwise the sign would be built differently from second to second and could not move"""
    def keep(f):
        def g(s):
            q = f(s)
            for k in q:
                k["a"] = max(k["a"], .00101)
            return q
        return g
    for n, f in list(getattr(L, "LAYERS", {}).items()):
        L.LAYERS[n] = keep(f)


def own_strip(L):
    """the news under the big sign: our own text and speed (strip.py), so that the first joke stands complete in the first picture"""
    p = f"{CACHE}/strip_news"
    if not os.path.exists(p + ".json") or "news" not in L.RIBBON:
        return
    L.RIBBON["news"] = {**L.RIBBON["news"], **json.load(open(p + ".json"))}
    old = L.path
    L.path = lambda img: p + ".png" if img == "strip_news" else old(img)


def key(name):
    n = name.split(".")[0]
    return NAMES.get(n, n)


def size(name, w, h):
    L = lib()
    n = key(name)
    if n in STAND_SIZE and not (L and n in L.LIST):
        return STAND_SIZE[n]
    if L and n in L.LIST:
        return L.LIST[n]["w"], L.LIST[n]["h"]
    return w, h


_m = {}
BOOST = 8                              # a camera exposes for the signs; what they do to street and people is stronger than what we see of them


# times as strong in mirror images. Colours strong, white ones once: so the wet ground gets red, blue and amber streaks and not a grey veil
MIRROR = dict(chips=7, top=9, news=8, hotel=8, soda=8, phone=6, airline=6, travel=5, musical=6, flame=5, bank=5, parking=4, pizza=4, sneakers=1, coat=1, ink=1, optic=1, marquee=1,
              marqueeside=1, play=2, playside=2,
              loop=3, smallworld=3, goldfish=6, snail=4, unravel=2, dusk=5, odd=5, sequel=5, longstory=6, maststay=2, keys=2, halffull=3, quiet=1, lamps=5, naps=4, goingout=5,
              umbrellas=2, pool=5, diner=8, jazz=8, hats=5, open=8)

SATURATE = 1.7


AIR = (48.0, 300.0)                    # metres of clear air, then the length after which a sign has lost 63 % (walls: nodes.HAZE_LEN; wet air takes more of a bright thing than of a gray one)
AIR_COL = (.150, .120, .108)           # what the lit wet air itself adds


def _air(nt, src):
    """the camera sees a far sign through wet evening air: paler, darks lifted. The light it throws stays as it is"""
    def calc(op, a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            nt.links.new(v, n.inputs[i]) if hasattr(v, "node") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    d = calc("MAXIMUM", calc("SUBTRACT", nt.nodes.new("ShaderNodeCameraData").outputs["View Distance"], AIR[0]), 0.0)
    f = calc("SUBTRACT", 1.0, calc("EXPONENT", calc("DIVIDE", d, -AIR[1]), 0.0))
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*AIR_COL, 1)
    x = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(calc("MINIMUM", f, .6), x.inputs[0])
    nt.links.new(src, x.inputs[1])
    nt.links.new(e.outputs[0], x.inputs[2])
    return x.outputs[0]


def boost(m, light, mirror=3):
    """the same shader, several times as strong for light that falls on things (not for the camera, not for mirror images)"""
    if m.get("boosted"):
        return m
    nt = m.node_tree
    o = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    if not o.inputs["Surface"].is_linked:
        return m
    src = o.inputs["Surface"].links[0].from_socket
    a = src
    for k in range(BOOST - 1):
        n = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(a, n.inputs[0])
        nt.links.new(src, n.inputs[1])
        a = n.outputs[0]
    lp = nt.nodes.new("ShaderNodeLightPath")
    for e in [n for n in nt.nodes if n.type == "EMISSION" and n.inputs["Color"].is_linked]:      # deeper colours in mirror images only: strong light on a wet street turns pale otherwise
        hs, sat = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(lp.outputs["Is Glossy Ray"], sat.inputs["Value"])
        sat.inputs["To Min"].default_value, sat.inputs["To Max"].default_value = 1.0, SATURATE
        nt.links.new(sat.outputs["Result"], hs.inputs["Saturation"])
        nt.links.new(e.inputs["Color"].links[0].from_socket, hs.inputs["Color"])
        nt.links.new(hs.outputs[0], e.inputs["Color"])
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[1])
    two = src
    for k in range(mirror - 1):
        n = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(two, n.inputs[0])
        nt.links.new(src, n.inputs[1])
        two = n.outputs[0]
    y = nt.nodes.new("ShaderNodeMixShader")                                   # camera: once, mirror image: `mirror` times
    nt.links.new(lp.outputs["Is Camera Ray"], y.inputs[0])
    nt.links.new(two, y.inputs[1])
    nt.links.new(_air(nt, src), y.inputs[2])
    x = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mx.outputs[0], x.inputs[0])
    nt.links.new(a, x.inputs[1])
    nt.links.new(y.outputs[0], x.inputs[2])
    nt.links.new(x.outputs[0], o.inputs["Surface"])
    m["boosted"] = 1
    return m


def _numbers(m):
    """every number a material holds, by node and socket"""
    out = {}
    for n in m.node_tree.nodes:
        for side, socks in (("inputs", n.inputs), ("outputs", n.outputs if n.type in ("VALUE", "RGB") else ())):
            for i, x in enumerate(socks):
                v = getattr(x, "default_value", None)
                if v is not None and not isinstance(v, str):
                    out[n.name, side, i] = tuple(round(float(c), 7) for c in v) if hasattr(v, "__len__") else float(v)
        if n.type == "TEX_IMAGE":
            out[n.name, "image", 0] = n.image.name if n.image else ""
    return out


MOVING = []                            # signs that move, in a film: (library, name, material, the numbers it was built with)
_table, _asked, _set = {}, [], {}      # picture -> [{socket: number}, ...]; pictures asked for so far; what each sign has now that differs from its build


def follow(L, name, t, m):
    """in a film the sign gets, for every picture, exactly the numbers that `signs` would build for that second"""
    from common import move
    if not move.FILM[0] or not L.LIST[name].get("moves"):
        return
    if not MOVING:
        move.CALL.append(play)                                             # not called now: it was just built for this second
    MOVING.append((L, name, m, _numbers(m)))


def play(t):
    """a throw-away material per sign and second is built, read and thrown away.  In a film 10 pictures ahead at once, otherwise only the one asked for"""
    import bpy
    k = round(t * 60)
    if k not in _table:
        a = _asked[-2:] + [k]
        step = a[-1] - a[-2] if len(a) == 3 and a[2] - a[1] == a[1] - a[0] else 0
        old = []
        for q in range(k, k + 10 * step, step) if 0 < step < 20 else [k]:
            row = []
            for L, name, m, now in MOVING:
                x = L.material(name, q / 60)
                new = _numbers(x)
                row.append({b: v for b, v in new.items() if v != now.get(b)} if new.keys() == now.keys() else None)
                old.append(x)
            _table[q] = row
        bpy.data.batch_remove(old)
    _asked.append(k)
    for (L, name, m, now), row in zip(MOVING, _table[k]):
        if row is None:                                                    # other nodes than before: it keeps what it has
            print("sign", name, "is built differently at", round(t, 2), "s and stands still", flush=True)
            continue
        N = m.node_tree.nodes
        for b in set(row) | set(_set.get(name, ())):
            n, side, i = b
            v = row.get(b, now[b])
            if side == "image":
                N[n].image = bpy.data.images.get(v)
            else:
                x = getattr(N[n], side)[i]
                x.default_value = v if not isinstance(x.default_value, int) else int(v)
        _set[name] = row


def material(name, t, col=(.5, .5, .5), light=False):
    L = lib()
    n = name = key(name)
    if (name, "lib") in _m:
        return _m[name, "lib"]
    if L and n in L.LIST:
        try:
            m = _m[name, "lib"] = L.material(n, t)
            m.cycles.emission_sampling = "FRONT_BACK" if light else "NONE"
            follow(L, n, t, m)
            return boost(m, light, MIRROR.get(name, 3))
        except Exception as e:                                               # this one is not finished: its stand-in
            _m.pop((name, "lib"), None)
            if STRICT[0]:
                print("STOP: sign", n, "cannot be made, no stand-in in a film or final still", flush=True)
                raise
            print("sign", n, "stand-in,", type(e).__name__, str(e)[:90], flush=True)
    if name in _m:
        return _m[name]
    if STRICT[0]:
        raise RuntimeError(f"STOP: sign {n} is not in signs.lib, no stand-in in a film or final still")
    m, g = mat("STAND_" + name, light)
    p = f"{CACHE}/stand_{name}.png"
    c = g.image(p, g.uv, ext="EXTEND") if os.path.exists(p) else g.rgb([min(x, 1) for x in col])
    k = float(np.mean(col)) / max(1e-3, STAND_MEAN.get(name, .3))
    g.out(g.emit(c, min(3.0, k)), haze=False)
    _m[name] = boost(m, light, MIRROR.get(name, 3))
    return m


STAND_MEAN = dict(earth=.029, news=.091, news2=.099, chips=.447, travel=.527, top=.148, coat=.668, flame=.039, musical=.373, soda=.232, pizza=.265, phone=.333, watch=.015, bank=.068,
                  airline=.36, ink=.41, hotel=.028, painted=.069, deli=.182, marquee=.714, marqueeside=.689, play=.75, playside=.736, sneakers=.56, parking=.22, ticker=.072, poster=.6)


STAND_SIZE = {}
_p = os.path.join(os.path.dirname(__file__), "standin.py")
for _l in open(_p):                                                            # width and height of the stand-ins, read from their list
    _q = _l.strip()
    if _q.startswith('"') and '": (' in _q:
        _a = _q.split('": (')
        _b = _a[1].split(",")
        STAND_SIZE[_a[0].strip('"')] = (float(_b[0]), float(_b[1]))


def straight(side, s0, s1, out=0.0):
    x = 26.0 if side == "R" else -26.0
    return frame((x - (out if side == "R" else -out), base.plan.BEND_Y + (s1 if side == "R" else s0)), (1 if side == "R" else -1, 0))


def wall_frame(side, s0, s1, out=0.0):
    return (straight if s1 <= 0 else front)(side, s0, s1, out)


def place(kind, a, w, h):
    """matrix whose local x z plane carries the sign (0..w, 0..h), looking to -y"""
    if kind in ("wall", "led"):
        side, s, z = a
        return wall_frame(side, s - w / 2, s + w / 2, .42) @ T(0, 0, z - h / 2)
    if kind == "face":
        x, y, z = a
        return frame((x - w / 2, y), (0, 1)) @ T(0, 0, z - h / 2)
    if kind == "wedge":
        side, s, z, ang = a
        p, d, m = base.axis2(side, s)
        c, q = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        o = p + d * s - m * .35 + ((d * q - m * c) * w if side == "R" else 0)
        return frame(o, d * c + m * q) @ T(0, 0, z - h / 2)
    side, s, c, z = a
    if kind == "blade":
        c = -c
    x = c - w / 2 if side == "R" else -c - w / 2
    p, d, m = base.axis(side)
    return frame(p + d * (s - .32), d) @ T(x, 0, z - h / 2)


def housing(sc, F, w, h, r, kind, side, light, name=""):
    M = Mesh()
    p = mats.get("paint", (.026, .026, .029), .4, .35)
    st = mats.get("steel")
    big = w * h > 20
    dp = .32 if kind in ("wall", "led") else .30
    if kind == "blade":
        dp = .42
    b = .09 if big else .05
    M.box(-b, w + b, .015, dp, -b, h + b, p, ch=.015)
    M.boxes([[-b, 0, -.05, .02, -b, h + b], [w, w + b, -.05, .02, -b, h + b], [0, w, -.05, .02, -b, 0], [0, w, -.05, .02, h, h + b]], p)
    if kind == "blade":                                                      # arms to the wall, stays, cable
        wall_x = w + 1e-3 if side == "R" else 0.0
        far = {"R": 1, "L": -1}[side]
        for z in np.linspace(h * .12, h * .88, max(2, int(h / 2.6))):
            M.tube([(wall_x, .2, z), (wall_x + far * 1.2, .2, z)], .045, st, 7)
            M.boxes([[min(wall_x + far * 1.0, wall_x + far * 1.2), max(wall_x + far * 1.0, wall_x + far * 1.2), .05, .35, z - .15, z + .15]], st)
        M.tube([(w / 2, .2, h + b), (wall_x + far * 1.1, .2, h + b + 1.2)], .012, st, 5)
        M.tube(catenary((w * .4, .3, h * .5), (wall_x + far * 1.0, .3, h * .9), .35), .014, p, 5)
    if kind == "wedge":                                                      # box that fills the corner to the wall, steel underneath
        M.boxes([[0, w, dp, dp + .5, -b, h + b]], p)
        for z in (-.25, h * .5, h + .25):
            for x in np.linspace(.3, w - .3, max(3, int(w / 2.2))):
                M.tube([(x, .4, z), (x, 1.6 + (w - x if side == "R" else x) * .5, z)], .05, st, 7)
        M.boxes([[-.1, w + .1, -.55, .3, -.60, -.55], [-.1, w + .1, -.57, -.53, -.28, -.25], [-.1, w + .1, -.57, -.53, .02, .05]], p)
        M.boxes([[x - .015, x + .015, -.57, -.53, -.6, .05] for x in np.linspace(0, w, max(3, int(w / 1.3)))], p)
    if kind == "roof":                                                       # truss behind and legs
        n = max(3, int(w / 2.2))
        for x in np.linspace(.2, w - .2, n):
            M.boxes([[x - .06, x + .06, .32, .44, -4.4, h]], p)
            M.tube([(x, .4, h * .8), (x, 2.6, -4.2)], .05, p, 6)
            M.tube([(x, .4, h * .2), (x, 2.2, -4.2)], .04, p, 6)
        for z in (-1.8, -.4, h * .5, h):
            M.boxes([[0, w, .36, .46, z - .05, z + .05]], p)
        for i in range(n - 1):
            a, c = np.linspace(.2, w - .2, n)[i:i + 2]
            M.tube([(a, .4, -.4), (c, .4, -1.8)], .03, p, 5)
            M.tube([(c, .4, -.4), (a, .4, -1.8)], .03, p, 5)
        M.boxes([[-.3, w + .3, -.8, .3, -.42, -.36]], p)                       # walkway
        M.boxes([[-.3, w + .3, -.82, -.78, z, z + .03] for z in (-.02, .3)], p)
    if kind in ("flank", "wall", "face") and big:                                     # catwalk under the big ones, feeding cables
        M.boxes([[-.1, w + .1, -.75, .3, -.62, -.57]], p)
        M.boxes([[-.1, w + .1, -.77, -.73, z, z + .03] for z in (-.25, .1)] + [[x - .015, x + .015, -.77, -.73, -.6, .12] for x in np.linspace(0, w, int(w / 1.3))], p)
        for x in np.linspace(.5, w - .5, 4):
            M.tube([(x, -.7, -.6), (x, .3, -1.3)], .03, p, 5)
        for k in range(3):
            a = r.uniform(.2, w - .2)
            M.tube(catenary((a, .25, -.1), (a + r.uniform(-1.5, 1.5), .35, -2.5), .1), .016, p, 5)
        if name in ("travel", "flame", "quiet"):                               # switch box, where nothing hangs underneath
            M.box(w * .1, w * .1 + .7, .0, .3, -1.7, -.8, st, ch=.02)
        for x in np.linspace(.8, w - .8, max(2, int(w / 3))):                  # lamps on arms above, off now
            M.tube([(x, .1, h + b), (x, -.9, h + .55)], .02, p, 5)
            M.box(x - .16, x + .16, -1.05, -.8, h + .46, h + .6, p, ch=.02)
    M.obj("housing", sc, F)


def one(sc, name, F, w, h, t, kind="wall", side="R", light=False, col=(.5, .5, .5), box=True):
    r = rng("hang", name)
    F = F @ T(w / 2, 0, h / 2, ry=float(r.normal(0, .003))) @ T(-w / 2, 0, -h / 2)     # nothing hangs quite straight
    if box:
        housing(sc, F, w, h, r, kind, side, light, name)
    M = Mesh()
    M.quad((0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h), material(name, t, col, light))
    return M.obj("SIGN_" + name, sc, F)


def words(sc, t, w, h):
    """"Your world is ready." under the Earth, only as long as `signs` has no picture of the words (cache/signs/earth_words.png)"""
    import bpy
    L = lib()
    a = 1.0 if t < 20 else min(1.0, max(0.0, (t - 37.4) / .6))
    if not L or L.path("earth_words") or not os.path.exists("/root/worlds/cache/pixel/earth_1800x1012.exr") or a <= 0:
        return
    print("words under the Earth: our own", flush=True)
    c = bpy.data.curves.new("words", "FONT")
    c.body = "Your world is ready."
    c.font = bpy.data.fonts.load("/root/worlds/src/common/fonts/Inter.ttf", check_existing=True)
    c.align_x, c.size = "CENTER", h * .082
    m, g = mat("WORDS")
    g.out(g.emit(g.rgb((.80, .83, .87)), 3.0 * a * a * (3 - 2 * a)), haze=False)
    c.materials.append(m)
    o = bpy.data.objects.new("words", c)
    o.matrix_world = T(0, -.012, 14.5 + h * (.5 - .875), rx=np.pi / 2)
    sc.collection.objects.link(o)


def all_signs(sc, t):
    for n, (kind, a, w, h, col, light) in layout.SIGNS.items():
        if kind == "marquee":
            continue
        w1, h1 = size(n, w, h)                                                  # our width, the shape of the picture
        k = min(w / w1, h / h1) if abs(w1 / h1 / (w / h) - 1) > .02 else w / w1
        w, h = w1 * k, h1 * k
        one(sc, n, place(kind, a, w, h), w, h, t, kind, a[0], light or w * h > 10, col)


def reset():
    global LIB
    LIB = None
    MOVING.clear(); _table.clear(); _asked.clear(); _set.clear()
    _m.clear()
