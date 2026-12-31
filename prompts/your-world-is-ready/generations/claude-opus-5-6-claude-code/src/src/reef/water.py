"""Sea water as light sees it: per colour extinction and glow along the view line, broad shafts, the open blue, the sun through waves.
No volume: every material ends in finish(), which dims its colours with the distance and adds the light of the water in front of it.
    water.setup(sc, t)     first: camera place, world, sun
    water.finish(n, bsdf)  last thing in every material"""
import math

import bpy
import numpy as np

from reef import place as pl
from reef.bl import CACHE, N

EXT = (.125, .054, .047)                         # per metre: red goes first
SIDE, UP, DEEP = (.0110, .074, .122), (.070, .275, .345), (.0035, .026, .050)      # the water itself, level, upwards and downwards
SHAFT = .50                                      # how much the shafts move the glow
FAR = 30.0
TILE, GAIN = 9.0, 12.0
SUN_E = 4.9                                      # irradiance of the sun at the reef, for a face square to it
SKY = 1.0
_state = {}


def _image(name):
    im = bpy.data.images.load(name, check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    return im


_have = {}


def nearest(kind, t):
    """the computed picture nearest to this second. In the film there is one for every sixtieth (net_film.py: film/net_#####.png, half as many points), stills have their own"""
    import glob
    import os
    import re
    from common import move
    d = f"{CACHE}/film" if move.FILM[0] else CACHE
    if (kind, d) not in _have:
        _have[kind, d] = sorted(int(re.findall(r"(\d+)\.png$", p)[0]) for p in glob.glob(f"{d}/{kind}_*.png"))
    fr = _have[kind, d]
    if not fr:
        d, fr = CACHE, sorted(int(re.findall(r"(\d+)\.png$", p)[0]) for p in glob.glob(f"{CACHE}/{kind}_*.png"))
    return f"{d}/{kind}_{min(fr, key=lambda q: abs(q - t * 60)):05d}.png"


def _running(kind):
    """the image of this kind that follows the clock"""
    from common import move
    from reef.skin import picture
    im = _image(nearest(kind, move.NOW[0]))
    move.call(lambda t: picture(im, nearest(kind, t)))
    return im


def begins(P, t):
    """the place where the water begins on the way from the camera to the point P (see _eye)"""
    from common import film
    e = np.array(film.cam(pl.SEEN_FROM, t)[0], float)
    y0 = float(film.cam("reef", 18.75)[0][1])
    return e if pl.SEEN_FROM != "reef" or e[1] >= y0 else e + (P - e)*(y0 - e[1])/max(P[1] - e[1], .2)


def _eye(n, d=None):
    """the place of the film's camera as a socket. It drives, so the water in front of everything must know where it is.
    With the direction d of the view line: the place where the water begins on it. Until 18.75 s that is the camera. After that the camera flies away from the wall of boxes
    through air, and the water begins in the upright plane where the camera was at 18.75 s (else the reef would sink into blue fog behind its glass)"""
    from common import film
    e = n.comb(*[n.at(lambda t, k=k: float(film.cam(pl.SEEN_FROM, t)[0][k])) for k in range(3)])
    if d is None or pl.SEEN_FROM != "reef":
        return e
    y0 = float(film.cam("reef", 18.75)[0][1])
    a = n.at(lambda t: max(0.0, y0 - float(film.cam("reef", t)[0][1])))
    return n.vec("ADD", e, n.vec("SCALE", d, scale=n.math("DIVIDE", a, n.math("MAXIMUM", n.sep(d)[1], .2))))


def glow_colour(n, d):
    """colour of endless water in direction d (unit, from the camera)"""
    s = n.sep(d)
    up = n.mix(SIDE, UP, n.math("POWER", n.math("MAXIMUM", s[2], 0), .85))
    dn = n.mix(up, DEEP, n.ramp(n.math("MULTIPLY", s[2], -1), .0, .55))
    side = n.vec("DOT_PRODUCT", d, (-.55, .83, 0), out=1)                    # brighter towards the sun
    return n.mix(dn, (1.32, 1.25, 1.20), n.ramp(side, .1, 1.0), "MULTIPLY") if False else n.vec("SCALE", dn, scale=n.ramp(side, -.6, 1.0, .72, 1.28))


def shafts(n, d, dist):
    """mean brightness of the slanting light along the view line, 1 = as everywhere"""
    s = pl.SUN
    im = _state.get("shaft") or _state.setdefault("shaft", _running("shaft"))
    eye = _eye(n, d)
    tot, wsum = None, 0
    for k, w in ((.05, .10), (.13, .14), (.22, .15), (.32, .14), (.43, .13), (.55, .11), (.68, .09), (.82, .08), (.96, .06)):
        L = n.math("MULTIPLY", n.math("MINIMUM", dist, 11.0), k)
        p = n.vec("ADD", eye, n.vec("SCALE", d, scale=L))
        q = n.sep(p)
        x = n.math("MULTIPLY_ADD", q[2], -s[0] / s[2], q[0]); y = n.math("MULTIPLY_ADD", q[2], -s[1] / s[2], q[1])
        t = n.node("ShaderNodeTexImage", {"Vector": n.comb(n.math("DIVIDE", x, TILE * .62), n.math("DIVIDE", y, TILE * .62), 0)}, image=im, interpolation="Linear", extension="REPEAT")
        v = n.math("MULTIPLY", n.math("MULTIPLY_ADD", t.outputs[0], 1.7, .3), w)
        tot = v if tot is None else n.math("ADD", tot, v)
        wsum += w
    return n.math("MULTIPLY_ADD", n.math("SUBTRACT", n.math("DIVIDE", tot, wsum), 1.0), SHAFT, 1.0)


def group():
    g = bpy.data.node_groups.get("WATER")
    if g:
        return g
    g = bpy.data.node_groups.new("WATER", "ShaderNodeTree")
    g.interface.new_socket("Through", in_out="OUTPUT", socket_type="NodeSocketColor")
    g.interface.new_socket("Glow", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = N(g)
    P = n.node("ShaderNodeNewGeometry").outputs["Position"]
    d = n.vec("NORMALIZE", n.vec("SUBTRACT", P, _eye(n)))
    dist = n.vec("LENGTH", n.vec("SUBTRACT", P, _eye(n, d)), out=1)
    cam = n.node("ShaderNodeLightPath").outputs["Is Camera Ray"]
    T = n.comb(*[n.math("EXPONENT", n.math("MULTIPLY", dist, -c)) for c in EXT])
    glow = n.vec("SCALE", n.vec("MULTIPLY", glow_colour(n, d), n.vec("SUBTRACT", (1, 1, 1), T)), scale=shafts(n, d, dist))
    o = n.node("NodeGroupOutput")
    n.put(o.inputs[0], n.mix((1, 1, 1), T, cam))
    n.put(o.inputs[1], n.vec("SCALE", glow, scale=cam))
    return g


def finish(n, bsdf, out=True):
    """dims the colours of every surface node with the distance, adds the glow of the water. Returns the shader (and puts it out)"""
    x = n.nt.nodes.new("ShaderNodeGroup")
    x.node_tree = group()
    T, G = x.outputs[0], x.outputs[1]
    for node in ([bsdf] if not isinstance(bsdf, (list, tuple)) else bsdf):
        for name in ("Base Color", "Specular Tint", "Coat Tint", "Emission Color", "Color", "Sheen Tint"):
            s = node.inputs.get(name)
            if s is None or (name == "Emission Color" and node.inputs["Emission Strength"].default_value == 0 and not node.inputs["Emission Strength"].is_linked):
                continue
            v = s.links[0].from_socket if s.is_linked else tuple(s.default_value)
            n.put(s, n.mix(v, T, 1.0, "MULTIPLY"))
    last = bsdf[-1] if isinstance(bsdf, (list, tuple)) else bsdf
    e = n.node("ShaderNodeEmission", {"Color": G, "Strength": 1.0})
    a = n.node("ShaderNodeAddShader")
    n.nt.links.new(last.outputs[0], a.inputs[0]); n.nt.links.new(e.outputs[0], a.inputs[1])
    if n.owner is not None and hasattr(n.owner, "cycles"):
        n.owner.cycles.emission_sampling = "NONE"
    if out:
        n.out(a)
    return a


def setup(sc, t):
    from common import film
    pos, at, lens = film.cam("reef", t)
    _state.clear()
    _state.update(t=t, cam=tuple(float(q) for q in pos))
    # the open water behind everything, and the light it gives
    w = bpy.data.worlds.new("WATER")
    sc.world = w
    n = N(w).clear()
    d = n.vec("NORMALIZE", n.node("ShaderNodeTexCoord").outputs["Generated"])
    seen = n.vec("SCALE", glow_colour(n, d), scale=shafts(n, d, FAR))
    z = n.sep(d)[2]
    # light from all sides: the round window of the sky above (Snell), its reflection outside, blue below
    win = n.ramp(z, .60, .74)
    light = n.mix(n.mix((.014, .045, .058), (.050, .150, .175), n.ramp(z, -.7, .5)), (.52, .76, .84), win)
    light = n.vec("SCALE", light, scale=SKY)
    lp = n.node("ShaderNodeLightPath")
    bg = n.node("ShaderNodeBackground", {"Color": n.mix(light, seen, lp.outputs["Is Camera Ray"]), "Strength": 1.0})
    n.out(bg, "ShaderNodeOutputWorld")
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    # the sun, far away, with the net of light in it
    D = 260.0
    L = bpy.data.lights.new("SUN_NET", "SPOT")
    ob = bpy.data.objects.new("SUN_NET", L)
    sc.collection.objects.link(ob)
    from common.look import aim
    s = np.array(pl.SUN)
    aim(ob, tuple(np.array([0, 1.5, -.5]) + s * D), (0, 1.5, -.5))
    L.spot_size = 2 * math.atan(17 / D)
    L.spot_blend = .05
    L.shadow_soft_size = D * math.tan(math.radians(.20))
    L.energy = SUN_E * 4 * math.pi**2 * D * D / math.pi          # checked with a white card, see NOTES
    L.color = (1.0, .955, .84)
    L.cycles.max_bounces = 6
    n = N(L).clear()
    # where the ray of this sample meets the plane of the desk: point on the lamp plus direction (the direction alone would blur the net by the size of the lamp)
    tc = n.node("ShaderNodeTexCoord")
    q, l0 = n.sep(tc.outputs["Normal"]), n.sep(tc.outputs["Object"])
    k = n.math("DIVIDE", D, q[2])
    uv = n.comb(n.math("DIVIDE", n.math("SUBTRACT", l0[0], n.math("MULTIPLY", q[0], k)), TILE), n.math("DIVIDE", n.math("SUBTRACT", l0[1], n.math("MULTIPLY", q[1], k)), TILE), 0)
    im = n.node("ShaderNodeTexImage", {"Vector": uv}, image=_running("net"), interpolation="Cubic", extension="REPEAT")
    v = n.math("MULTIPLY", im.outputs[0], GAIN)
    v = n.math("MULTIPLY_ADD", n.math("MINIMUM", v, 7.0), .86, .14)
    n.out(n.node("ShaderNodeEmission", {"Color": (1, 1, 1), "Strength": v}), "ShaderNodeOutputLight")
    return ob
