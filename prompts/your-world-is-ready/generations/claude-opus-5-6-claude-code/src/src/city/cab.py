"""What a stranger sees when he zooms in on a car: paint, tail lamps, door handles, seats, wheel and the driver (order of the lead, 12-29).
people/cars.py ends with:   from city import cab; cab.install(globals())
Paint: the lacquer itself is smooth, on it lie single drops and a few runs, only in the clear coat.
Tail lamps: hole in the body, dark housing, mirrors with bulbs, over it a fluted lens of red glass with a clear strip.
Handles: a shallow dish in the door, a bar over it.   Driver: city/cabdriver.py, sewn sitting, hands on the rim."""
import importlib
import math
import os
import sys

import bpy
import numpy as np

from city import suvform
from people import person, stuff
from people.props import box, lathe, tube
from people.stuff import N

HERE = "/root/worlds/cache/city/A"
C = {}                                                                   # names of people/cars.py
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
CAR = {   # corner the tail lamp goes round (x, y), shift in z, doors: middle pillar, rear edge, belt;  where the driver sits against the taxi
    "taxi": dict(cx=.55, cy=-1.95, dz=.0, ym=-.24, yr=-1.16, at=(0, 0, 0)),
    "sedan": dict(cx=.56, cy=-2.07, dz=-.10, ym=-.36, yr=-1.22, at=(0, -.13, -.06)),
    "suv": dict(cx=.60, cy=-2.11, dz=.17, ym=-.28, yr=-1.30, at=(0, -.03, .15)),
    "van": dict(at=(-.13, 1.40, .52)),
}
LAMP = np.array([(.010, 1.066), (.10, 1.000), (.225, .905), (.33, .872), (.475, .862), (.495, .90), (.475, 1.010), (.40, 1.050), (.27, 1.074), (.10, 1.080)])      # round the corner, height
BULB = ((.155, 1.030, .030), (.300, .995, .042), (.420, .975, .042))
FRONT = (0, 1, 33)                                                       # places in cars.FLEET with the finer net: hero cab, the black car behind it, the SUV at the right edge from 4.4 s on
SPLIT = .925                                                             # below it the glass is clear


def install(cars):
    C.update(cars=cars, details0=cars["details"], car0=cars["car"], mat0=cars["get_mat"])
    cars.update(body_mat=body_mat, get_mat=get_mat, details=details, car=car, driver=driver)
    cars["DIR"] = os.environ.get("CARDIR", "/root/worlds/cache/city/cars2")                                                  # finer nets, see cabform.py; the front of the SUV, see suvform.py
    from city import drive                                               # in a film they drive
    importlib.reload(drive).install(cars)


def sdf(P, X):
    d, s, n = np.full(len(X), 1e9), np.ones(len(X)), len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        e, w = b - a, X - a
        q = w - np.clip(w @ e / (e @ e), 0, 1)[:, None] * e
        d = np.minimum(d, (q * q).sum(1))
        c1, c2, c3 = X[:, 1] >= a[1], X[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]
        s[(c1 & c2 & c3) | (~c1 & ~c2 & ~c3)] *= -1
    return s * np.sqrt(d)


def lampat(kind, V):
    """(distance to the edge of the lamp, way round the corner, height in the frame of the taxi)"""
    k = CAR[kind]
    x, y, z = np.abs(V[:, 0]) - k["cx"], V[:, 1] - k["cy"], V[:, 2] - k["dz"]
    s = .36 * np.arctan2(-y, np.maximum(x, -.2))
    d = np.full(len(V), .05)
    m = (y < .15) & (np.abs(z - .97) < .25) & (x > -.20)
    if m.any():
        d[m] = np.minimum(sdf(LAMP, np.stack([s[m], z[m]], 1)) - .018, .05)
    return np.stack([d, s, z], 1)


def doors(kind, D):
    k, b = CAR[kind], float(D["belt"])
    return [(k["ym"] + .165, b - .100), (k["yr"] - .08 + .205, b - .100)]


def dishat(kind, D, V):
    """(distance to the dish under the handle, distance to the field of the painted handle, 0)"""
    a, b = np.full(len(V), .05), np.full(len(V), .05)
    m = np.abs(V[:, 0]) > float(D["W"]) * .40
    for y, z in doors(kind, D):
        u, v = V[:, 1] - y, V[:, 2] - z
        r = np.hypot(u / .064, v / .033)
        a = np.where(m, np.minimum(a, (r - 1) * .036), a)
        q = np.maximum(np.abs(u) - .102, np.abs(v) - .030)
        b = np.where(m, np.minimum(b, q), b)
    return np.stack([a, b, a * 0], 1)


# ---------------------------------------------------------------- materials
def cells(g, X, scale, r0, r1, part, seed, power=2.5):
    """drops as caps: height in metres"""
    v = g.n("TexVoronoi", None, Vector=g.n("VectorMath", dict(operation="ADD"), i0=X, i1=(seed, seed * .7, 0)).outputs[0], Scale=scale, Randomness=1.0)
    c = g.n("SeparateColor", None, Color=v.outputs["Color"])
    r = g.math("ADD", r0, g.math("MULTIPLY", g.math("POWER", c.outputs[0], power), r1 - r0))
    q = g.math("DIVIDE", v.outputs[0], r)
    h = g.math("SQRT", g.math("MAXIMUM", g.math("SUBTRACT", 1.0, g.math("MULTIPLY", q, q)), 0.0))
    return g.math("MULTIPLY", g.math("MULTIPLY", h, g.math("LESS_THAN", c.outputs[1], part)), g.math("MULTIPLY", r, 1 / scale))


def runs(g, ob, scale, half, part, high, seed):
    """water that runs down the side: a bead at the lower end and a thin bent trail above it that gets lost.  half = half width of the bead in cells"""
    X = g.n("VectorMath", dict(operation="ADD"), i0=ob, i1=g.n("VectorMath", dict(operation="SCALE"), i0=g.n("TexNoise", None, Vector=ob, Scale=9, Detail=2).outputs[1], Scale=.022).outputs[0]).outputs[0]
    X = g.n("VectorMath", dict(operation="MULTIPLY_ADD"), i0=X, i1=(0, *scale), i2=(0, seed, seed * 1.7)).outputs[0]
    v = g.n("TexVoronoi", dict(voronoi_dimensions="3D"), Vector=X, Scale=1.0, Randomness=.85)
    c = g.n("SeparateColor", None, Color=v.outputs["Color"])
    d = g.n("SeparateXYZ", None, Vector=g.n("VectorMath", dict(operation="SUBTRACT"), i0=X, i1=v.outputs["Position"]).outputs[0]).outputs
    ln = g.math("ADD", .16, g.math("MULTIPLY", c.outputs[0], .30))                                      # half length, every one its own
    t = g.math("DIVIDE", d[2], ln)                                                                    # -1 lower end .. 1 where the trail begins
    b = g.math("DIVIDE", g.math("ADD", t, .86), .13)
    w = g.math("MULTIPLY", half, g.math("ADD", g.ramp(t, 1.0, -.6, .10, .42), g.math("MULTIPLY", g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", b, b), -1.0)), .62)))
    q = g.math("DIVIDE", d[1], w)
    h = g.math("SQRT", g.math("MAXIMUM", g.math("SUBTRACT", 1.0, g.math("MULTIPLY", q, q)), 0.0))
    on = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(t, -1.0, -.93), g.ramp(t, 1.0, .5)), g.math("LESS_THAN", c.outputs[1], part))
    return g.math("MULTIPLY", g.math("MULTIPLY", h, on), g.math("MULTIPLY", g.math("DIVIDE", w, half), high))


def drops(g, ob, nx, nz):
    """height of the water: beads of all sizes, runs on the upright sides, flat pools with a sharp edge on roof and hood"""
    side, flat = g.ramp(nx, .50, .75), g.ramp(nz, .55, .85)
    h = g.math("MAXIMUM", cells(g, ob, 80, .11, .27, .75, 0.0), cells(g, ob, 32, .08, .19, .60, 3.1))
    h = g.math("MAXIMUM", h, cells(g, ob, 15, .055, .125, .62, 7.7))
    h = g.math("MAXIMUM", h, g.math("MULTIPLY", cells(g, ob, 8.5, .045, .090, .70, 1.9), g.math("ADD", .25, g.math("MULTIPLY", flat, .75))))
    h = g.math("MAXIMUM", h, g.math("MULTIPLY", side, g.math("MAXIMUM", runs(g, ob, (26, 3.4), .085, .46, .0014, 0.0), runs(g, ob, (15, 1.9), .062, .40, .0019, 4.4))))
    pool = g.math("MULTIPLY", g.ramp(g.noise(ob, 11, 2, .5), .50, .64), g.math("MULTIPLY", flat, .0010))
    return g.math("MAXIMUM", h, pool)


def wear(g, kind, ob, sep, nx, nz):
    """a cab after a long wet day.  -> dents and panels that do not quite line up (metres), orange peel (metres), chips (0..1), film of dirt (0..1), rain marks in it (0..1)"""
    y, z = sep.outputs[1], sep.outputs[2]
    k = CAR[kind]
    d0, d1, d2 = {"taxi": 1.06, "suv": 1.10, "sedan": .94}[kind], k["ym"], k["yr"] - .08
    side = g.ramp(nx, .45, .7)
    up = g.math("SUBTRACT", z, .72 + k["dz"])
    # every panel hangs a third of a degree differently
    tilt = lambda a, b: g.math("ADD", g.math("MULTIPLY", up, a), g.math("MULTIPLY", y, b))
    at = lambda e: g.math("GREATER_THAN", y, e)
    pan = g.math("ADD", g.math("MULTIPLY", at(d0), tilt(.009, .004)), g.math("MULTIPLY", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, at(d0)), at(d1)), tilt(-.006, -.003)))
    pan = g.math("ADD", pan, g.math("MULTIPLY", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, at(d1)), at(d2)), tilt(.007, .0045)))
    dent = g.math("MULTIPLY", pan, side)
    x = sep.outputs[0]
    for p, r, dp, lng in (((.9, -.86, .80), .085, .0042, 1.0), ((.9, 1.52, .84), .060, .0028, 1.6), ((.9, -1.86, .70), .11, .0050, 1.0), ((.32, 1.62, .97), .055, .0020, 1.0), ((-.9, .35, .74), .09, .0040, 1.2), ((-.28, -.95, 1.62), .10, .0026, 1.4)):
        q = g.n("VectorMath", dict(operation="LENGTH"), i0=g.n("VectorMath", dict(operation="MULTIPLY"), i0=g.n("VectorMath", dict(operation="SUBTRACT"), i0=ob, i1=(p[0], p[1], p[2] + k["dz"])).outputs[0], i1=(.35 / r, 1 / (r * lng), 1 / r)).outputs[0]).outputs["Value"]
        dent = g.math("SUBTRACT", dent, g.math("MULTIPLY", g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", q, q), -1.0)), dp))
    peel = g.math("ADD", g.math("MULTIPLY", g.noise(ob, 95, 2), .000055), g.math("MULTIPLY", g.noise(ob, 17, 2), .00042))                      # orange peel; sheet metal is never quite even
    # stone chips: nose, front edge of the hood, sills, behind the front wheels
    v = g.n("TexVoronoi", None, Vector=ob, Scale=26, Randomness=1.0)
    c = g.n("SeparateColor", None, Color=v.outputs["Color"])
    wy = 1.37 if kind == "taxi" else 1.43
    nose = g.math("MAXIMUM", g.ramp(y, 1.45, 2.2, .012, .30), g.math("MULTIPLY", g.ramp(z, .55, .32), g.math("MULTIPLY", g.ramp(y, wy - .75, wy - .4), .35)))
    chip = g.math("MULTIPLY", g.math("LESS_THAN", c.outputs[1], nose), g.ramp(g.math("SUBTRACT", v.outputs[0], g.math("MULTIPLY", c.outputs[0], .075)), .055, .035))
    # dirt: thrown up behind each wheel, thick along the sill, a thin gray film everywhere, washed out in lines by the rain
    n1, n2 = g.noise(ob, 2.6, 5), g.noise(ob, 38, 4, .65)
    dirt = g.math("MULTIPLY", g.ramp(g.math("ADD", z, g.math("MULTIPLY", g.math("SUBTRACT", n1, .5), .42)), .70, .26), .85)
    for w in (wy, -wy):
        a = g.math("SUBTRACT", w, y)
        fan = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(a, .28, .40), g.ramp(a, 1.05, .45)), g.ramp(g.math("ADD", z, g.math("MULTIPLY", a, .28)), 1.02, .50))
        dirt = g.math("MAXIMUM", dirt, g.math("MULTIPLY", fan, g.math("ADD", .45, g.math("MULTIPLY", g.ramp(n2, .42, .60), .55))))
    s = cells(g, ob, 60, .10, .34, .55, 9.3, 3.0)                                                                    # splashes of mud
    dirt = g.math("MAXIMUM", dirt, g.math("MULTIPLY", g.math("GREATER_THAN", s, .0008), g.ramp(g.math("ADD", z, g.math("MULTIPLY", n1, .3)), .92, .48)))
    X = g.n("VectorMath", dict(operation="MULTIPLY"), i0=ob, i1=(20, 20, .9)).outputs[0]
    lines = g.ramp(g.n("TexNoise", None, Vector=X, Scale=1.0, Detail=5, Roughness=.6).outputs[0], .36, .62)
    film = g.math("MULTIPLY", g.math("ADD", .14, g.math("MULTIPLY", g.ramp(z, 1.08 + k["dz"], .50), .50)), g.ramp(n1, .25, .7, .55, 1.0))
    dirt = g.math("MULTIPLY", g.math("MAXIMUM", dirt, film), g.math("ADD", .42, g.math("MULTIPLY", lines, .58)), clamp=True)
    dirt = g.math("MAXIMUM", dirt, g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(lines, .72, .98), side), g.ramp(z, .60, .96, .0, .38)))                  # dark lines that start under the windows
    return dent, peel, chip, dirt, lines


def wiped(g, kind, sep, ny):
    """the wind screen: 1 where the wipers go, fine arcs they leave, 1 on this pane"""
    x, y, z = sep.outputs
    y0, z0, sl = {"taxi": (1.13, 1.07, (-.851, .525)), "suv": (1.16, 1.21, (-.80, .60)), "sedan": (1.02, .97, (-.84, .54))}[kind]
    v = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", y, y0), sl[0]), g.math("MULTIPLY", g.math("SUBTRACT", z, z0), sl[1]))
    out = arc = None
    for px, ln in ((-.44, .62), (.10, .56)):
        u = g.math("SUBTRACT", x, px)
        r = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", u, u), g.math("MULTIPLY", v, v)))
        m = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(r, .09, .10), g.ramp(r, ln, ln - .006)), g.math("GREATER_THAN", v, g.math("MULTIPLY", u, -.55)))
        c = g.math("MULTIPLY", m, g.ramp(g.n("TexNoise", dict(noise_dimensions="1D"), W=g.math("MULTIPLY", r, 70), Detail=3).outputs[0], .58, .72))
        out, arc = (m, c) if out is None else (g.math("MAXIMUM", out, m), g.math("MAXIMUM", arc, c))
    return out, arc, g.math("MULTIPLY", g.ramp(ny, .22, .30), g.math("GREATER_THAN", y, .3))


def body_mat(kind, col, brake, lamps=1.0, num=""):
    _m, tex = C["cars"]["_m"], C["cars"]["tex"]
    key = (kind, tuple(col), brake, lamps, num)
    if key in _m:
        return _m[key]
    new = "ym" in CAR.get(kind, {})
    g = N(f"CAR_{kind}")
    uv = g.n("UVMap", dict(uv_map="UV")).outputs[0]
    a = g.n("SeparateColor", None, Color=tex(g, kind + num + "_a", uv))
    b = g.n("SeparateColor", None, Color=tex(g, kind + "_b", uv))
    own = tex(g, kind + num + "_col", uv, False)
    part, glass, line = a.outputs[0], a.outputs[1], a.outputs[2]
    lamp, red, metal = b.outputs[0], b.outputs[1], b.outputs[2]
    hole = None
    if new:
        L = g.n("SeparateXYZ", None, Vector=g.attr("lamp").outputs["Vector"]).outputs[0]
        di = g.n("SeparateXYZ", None, Vector=g.attr("dish").outputs["Vector"])
        part = g.math("MULTIPLY", part, g.math("GREATER_THAN", di.outputs[1], 0.0))                  # the painted handles go
        pa = g.n("SeparateXYZ", None, Vector=g.attr("pane").outputs["Vector"])                       # edges of the windows from numbers and not from the picture
        on = g.math("GREATER_THAN", pa.outputs[1], .5)
        pick = lambda old, new_: g.math("ADD", g.math("MULTIPLY", old, g.math("SUBTRACT", 1.0, on)), g.math("MULTIPLY", new_, on))
        part, glass = pick(part, g.math("LESS_THAN", pa.outputs[0], .032)), pick(glass, g.math("LESS_THAN", pa.outputs[0], 0.0))
        own = g.mixc(on, own, (.012, .012, .013, 1))
        hole = g.math("MAXIMUM", g.math("LESS_THAN", L, -.0025), g.math("LESS_THAN", di.outputs[0], 0.0))
        line = g.math("MULTIPLY", line, g.math("GREATER_THAN", L, .004))
    ob = g.n("TexCoord").outputs["Object"]
    sep = g.n("SeparateXYZ", None, Vector=ob)
    no = g.n("SeparateXYZ", None, Vector=g.n("TexCoord").outputs["Normal"])
    nx, nz = g.math("ABSOLUTE", no.outputs[0]), no.outputs[2]
    base = g.mixc(part, (*col, 1), own)
    if new:
        dent, peel, chip, dirt, lines = wear(g, kind, ob, sep, nx, nz)
        big = g.noise(ob, 1.7, 4)
        base = g.n("VectorMath", dict(operation="SCALE"), i0=base, Scale=g.math("ADD", .90, g.math("MULTIPLY", big, .20))).outputs[0]                              # sun and washing: no large area has one colour
        rub = g.math("MULTIPLY", g.math("MULTIPLY", on, g.math("GREATER_THAN", pa.outputs[0], 0.0)), g.math("LESS_THAN", pa.outputs[0], .032))
        base = g.mixc(rub, base, g.mixc(g.noise(ob, 30, 4), (.013, .013, .014, 1), (.034, .033, .031, 1)))                                                 # dull, dusty rubber
        base = g.mixc(g.math("MULTIPLY", chip, g.math("SUBTRACT", 1.0, part)), base, (.055, .050, .046, 1))
    else:
        dent = peel = chip = rub = 0.0
        big, mid = g.noise(ob, 2.2, 5), g.noise(ob, 14, 4)
        dirt = g.math("MULTIPLY", g.ramp(g.math("ADD", sep.outputs[2], g.math("MULTIPLY", g.math("SUBTRACT", big, .5), .5)), .74, .20), g.ramp(mid, .25, .7), clamp=True)
        dirt = g.math("MAXIMUM", dirt, g.math("MULTIPLY", g.ramp(sep.outputs[2], .42, .24), .75))
    base = g.mixc(line, base, (.004, .004, .004, 1))
    base = g.mixc(metal, base, (.55, .55, .55, 1))
    base = g.mixc(g.math("MULTIPLY", dirt, .80), base, (.062, .054, .045, 1))
    h = drops(g, ob, nx, nz)
    bump = g.n("Bump", None, Strength=1, Distance=1.0, Height=g.math("ADD", g.math("MULTIPLY", h, .95), g.math("ADD", dent, peel)))
    under = g.n("Bump", None, Strength=1, Distance=1.0, Height=g.math("SUBTRACT", g.math("ADD", dent, g.math("MULTIPLY", peel, .6)), g.math("MULTIPLY", chip, .0002)))
    rough = g.math("ADD", g.math("ADD", g.math("ADD", .30, g.math("MULTIPLY", part, .12)), g.math("MULTIPLY", dirt, .35)), g.math("MULTIPLY", rub, .25), clamp=True)
    p = g.n("BsdfPrincipled", None, Base_Color=base, Roughness=rough, Metallic=metal, Coat_Roughness=g.math("ADD", .022, g.math("MULTIPLY", dirt, .16)), Normal=under.outputs[0])
    g.t.links.new(bump.outputs[0], p.inputs["Coat Normal"])
    wet = g.math("MULTIPLY", g.ramp(h, .00002, .0002), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", rub, .7)))
    coat = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.math("MAXIMUM", part, chip)), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", dirt, .85)))
    g.t.links.new(g.math("MAXIMUM", coat, wet), p.inputs["Coat Weight"])
    inn = g.n("BsdfDiffuse", None, Color=(.018, .018, .020, 1))
    bf = g.n("NewGeometry").outputs["Backfacing"]
    solid = g.n("MixShader", None, Fac=bf, i1=p.outputs[0], i2=inn.outputs[0]).outputs[0]
    # windows: clear, single drops
    tr = g.n("BsdfTransparent", None, Color=(.80, .84, .82, 1) if kind != "bus" else (.7, .75, .73, 1))
    gw = g.math("MULTIPLY", h, g.ramp(g.noise(ob, 5.5, 2), .34, .54))
    haze = 0.0
    if new:                                                                # rain on the panes; the wipers keep the wind screen clear, outside their arcs it stays gray
        wi, arc, scr = wiped(g, kind, sep, no.outputs[1])
        away = g.math("MULTIPLY", wi, scr)
        gw = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", h, scr), g.math("MULTIPLY", gw, g.math("SUBTRACT", 1.0, scr))), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", away, .93)))
        haze = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, scr), g.math("MULTIPLY", dirt, .16)), g.math("MULTIPLY", scr, g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, wi), .075), g.math("MULTIPLY", arc, .040))))
    bg = g.n("Bump", None, Strength=1, Distance=1.0, Height=g.math("MULTIPLY", gw, .7))
    gl = g.n("BsdfGlossy", None, Color=(.93, .96, 1, 1), Roughness=.03, Normal=bg.outputs[0])
    fr = g.n("Fresnel", None, IOR=1.5)
    f = g.math("ADD", g.math("MULTIPLY", fr.outputs[0], 1.25), g.math("MULTIPLY", g.ramp(gw, .00002, .0002), .13), clamp=True)
    gs = g.n("MixShader", None, Fac=f, i1=tr.outputs[0], i2=gl.outputs[0]).outputs[0]
    if new:
        gs = g.n("MixShader", None, Fac=haze, i1=gs, i2=g.n("BsdfDiffuse", None, Color=(.42, .41, .39, 1)).outputs[0]).outputs[0]
    sh = g.n("MixShader", None, Fac=glass, i1=solid, i2=gs).outputs[0]
    # head lamps: glass over a mirror, the bright core gives light
    core = g.ramp(lamp, .75, .97)
    e = g.n("Emission", None, Color=(1, .93, .80, 1), Strength=g.math("MULTIPLY", core, 26.0 * lamps))
    lp = g.n("BsdfPrincipled", None, Base_Color=(.6, .6, .6, 1), Metallic=.8, Roughness=.18)
    ls = g.n("AddShader", None, i0=lp.outputs[0], i1=e.outputs[0]).outputs[0]
    sh = g.n("MixShader", None, Fac=g.ramp(lamp, .11, .22) if new else g.ramp(lamp, .03, .2), i1=sh, i2=ls).outputs[0]
    if new:
        sh = g.n("MixShader", None, Fac=hole, i1=sh, i2=g.n("BsdfTransparent").outputs[0]).outputs[0]
    else:                                                                   # van and bus, far off: flutes across a painted lamp
        rp = g.n("BsdfPrincipled", None, Base_Color=(.20, .006, .005, 1), Roughness=.10, Coat_Weight=.5)
        fl = g.math("ADD", .55, g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", sep.outputs[2], 2 * math.pi / .03)), .35))
        re = g.n("Emission", None, Color=(1, .016, .006, 1), Strength=g.math("MULTIPLY", fl, 1.15 if brake else .4))
        sh = g.n("MixShader", None, Fac=red, i1=sh, i2=g.n("AddShader", None, i0=rp.outputs[0], i1=re.outputs[0]).outputs[0]).outputs[0]
    m = g.done(sh)
    m.cycles.emission_sampling = "NONE"
    _m[key] = m
    return m


def paint(col):
    """lacquer without pictures, for the handles"""
    _m = C["cars"]["_m"]
    k = "cabpaint%.3f%.3f%.3f" % tuple(col)
    if k not in _m:
        g = N("CARP_" + k)
        p = g.n("BsdfPrincipled", None, Base_Color=(*col, 1), Roughness=.30, Coat_Weight=1.0, Coat_Roughness=.03)
        _m[k] = g.done(g.n("MixShader", None, Fac=g.n("NewGeometry").outputs["Backfacing"], i1=p.outputs[0], i2=g.n("BsdfDiffuse", None, Color=(.010, .010, .011, 1)).outputs[0]).outputs[0])      # from inside: door lining
    return _m[k]


def lens_mat(brake):
    _m = C["cars"]["_m"]
    k = ("lens", bool(brake))
    if k in _m:
        return _m[k]
    g = N("CAR_lens")
    q = g.n("SeparateXYZ", None, Vector=g.attr("lamp").outputs["Vector"])
    d, s, z = q.outputs
    clear = g.math("MULTIPLY", g.ramp(z, SPLIT + .001, SPLIT - .001), g.ramp(s, .150, .152))
    w = g.math("SINE", g.math("MULTIPLY", s, math.pi / .021))                                         # flutes 21 mm wide
    rib = g.math("ABSOLUTE", w)
    small = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", z, math.pi / .010)))
    h = g.math("ADD", g.math("MULTIPLY", rib, .0042), g.math("MULTIPLY", g.math("MULTIPLY", small, clear), .0016))
    bu = g.n("Bump", None, Strength=1, Distance=1.0, Height=h)
    col = g.mixc(clear, (.86, .012, .008, 1), (.90, .90, .88, 1))
    re = g.n("BsdfRefraction", None, Color=col, Roughness=.04, IOR=1.22, Normal=bu.outputs[0])
    gl = g.n("BsdfGlossy", None, Color=(1, 1, 1, 1), Roughness=.03)                                      # outside the glass is smooth
    fr = g.n("Fresnel", None, IOR=1.5)
    near = None
    for bs, bz, br in BULB:                                                # glow in the glass round every bulb
        e = g.math("ADD", g.math("POWER", g.math("DIVIDE", g.math("SUBTRACT", s, bs), br * 1.15), 2.0), g.math("POWER", g.math("DIVIDE", g.math("SUBTRACT", z, bz), br * 1.05), 2.0))
        e = g.math("EXPONENT", g.math("MULTIPLY", e, -1.0))
        near = e if near is None else g.math("ADD", near, e)
    st = g.math("MULTIPLY", g.math("ADD", .05, g.math("MULTIPLY", near, g.math("ADD", .30, g.math("MULTIPLY", rib, .85)))), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", clear, .97)))
    em = g.n("Emission", None, Color=(1, .020, .008, 1), Strength=g.math("MULTIPLY", st, 2.3 if brake else .85))
    re = g.n("MixShader", None, Fac=g.math("MULTIPLY", clear, .72), i1=re.outputs[0], i2=g.n("BsdfPrincipled", None, Base_Color=(.62, .60, .58, 1), Metallic=.55, Roughness=.22, Normal=bu.outputs[0]).outputs[0])
    a = g.n("AddShader", None, i0=re.outputs[0], i1=em.outputs[0]).outputs[0]
    a = g.n("MixShader", None, Fac=fr.outputs[0], i1=a, i2=gl.outputs[0]).outputs[0]
    rim = g.n("BsdfPrincipled", None, Base_Color=(.008, .008, .009, 1), Roughness=.35)
    bar = g.math("MULTIPLY", g.math("LESS_THAN", g.math("ABSOLUTE", g.math("SUBTRACT", z, SPLIT)), .0028), g.math("GREATER_THAN", s, .148))
    a = g.n("MixShader", None, Fac=g.math("MAXIMUM", g.math("GREATER_THAN", d, -.0055), bar), i1=a, i2=rim.outputs[0]).outputs[0]
    a = g.n("MixShader", None, Fac=g.math("GREATER_THAN", d, .0015), i1=a, i2=g.n("BsdfTransparent").outputs[0]).outputs[0]
    m = g.done(a)
    m.cycles.emission_sampling = "NONE"
    _m[k] = m
    return m


def plain(name):
    _m = C["cars"]["_m"]
    if name not in _m:
        g = N("CARP_" + name)
        k = {"house": dict(Base_Color=(.030, .028, .028, 1), Roughness=.32, Metallic=.0, Coat_Weight=.4), "bowl": dict(Base_Color=(.70, .70, .70, 1), Roughness=.16, Metallic=1.0),
             "bulb0": dict(Base_Color=(.8, .8, .8, 1), Emission_Color=(1, .62, .34, 1), Emission_Strength=16.0), "bulb1": dict(Base_Color=(.8, .8, .8, 1), Emission_Color=(1, .62, .34, 1), Emission_Strength=48.0),
             "knob": dict(Base_Color=(.5, .5, .5, 1), Roughness=.25, Metallic=1.0), "gap": dict(Base_Color=(.004, .004, .004, 1), Roughness=.6), "cloth": dict(Base_Color=(.052, .050, .050, 1), Roughness=.62),
             "rimleather": dict(Base_Color=(.012, .012, .013, 1), Roughness=.42)}[name]
        m = g.done(g.n("BsdfPrincipled", None, **k).outputs[0])
        m.cycles.emission_sampling = "NONE"
        _m[name] = m
    return _m[name]


# ---------------------------------------------------------------- forms
def finer(V, Q, Nn, m=3):
    """every face of the net into m x m, corners welded"""
    a = np.linspace(0, 1, m + 1)
    u, v = [x.ravel() for x in np.meshgrid(a, a, indexing="ij")]
    w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
    P, B = np.einsum("kc,fcd->fkd", w, V[Q]).reshape(-1, 3), np.einsum("kc,fcd->fkd", w, Nn[Q]).reshape(-1, 3)
    i, j = [x.ravel() for x in np.meshgrid(np.arange(m), np.arange(m), indexing="ij")]
    q = np.stack([i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1], 1)
    F = (q[None] + (np.arange(len(Q)) * (m + 1) ** 2)[:, None, None]).reshape(-1, 4)
    _, first, inv = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 2]) & (F[:, 1] != F[:, 3])]
    B = B[first]
    return P[first], F, B / np.linalg.norm(B, axis=1)[:, None]


def frame_of(n):
    a = np.cross([0, 0, 1.0], n); a /= np.linalg.norm(a)
    return np.stack([a, np.cross(n, a), n], 1)


def lamps(kind, D, brake):
    """lens, housing, mirrors, bulbs of both sides -> mesh"""
    V, Q, Nn = np.asarray(D["V"], float), np.asarray(D["Q"], int), np.asarray(D["N"], float)
    L = lampat(kind, V)
    P, F, B = finer(V, Q[(L[Q][:, :, 0] < .012).any(1)], Nn)
    L = lampat(kind, P)
    F = F[(L[F][:, :, 0] < .006).any(1)]
    us, k = np.unique(F, return_inverse=True)
    P, B, L, F = P[us], B[us], L[us], k.reshape(-1, 4)
    d = L[:, 0]
    out = [(P + B * (.0020 + .0065 * ss(-d / .035))[:, None], F, "lens", L), (P - B * (.004 + .060 * ss((-d - .001) / .016))[:, None], F, "house", L)]
    for s, z, r in BULB:
        for q in (-1, 1):
            m = np.flatnonzero(P[:, 0] * q > 0)
            i = m[np.hypot(L[m, 1] - s, L[m, 2] - z).argmin()]
            n, at = B[i], P[i]
            R = frame_of(n)
            v, f = lathe([(.006, 0), (r * .45, .004), (r * .78, .014), (r, .030), (r * 1.04, .030)], 24)
            out.append((v @ R.T + at - n * .054, f, "bowl", None))
            v, f = lathe([(.0001, -.011), (.0075, -.008), (.010, 0), (.0075, .008), (.0001, .011)], 14)
            out.append((v @ R.T + at - n * .036, f, "bulb1" if brake else "bulb0", None))
    return join("LAMPS_" + kind, out, dict(lens=lens_mat(brake)))


def join(name, parts, own=None):
    own = own or {}
    names = list(dict.fromkeys(p[2] for p in parts))
    V = np.concatenate([p[0] for p in parts])
    at = np.cumsum([0] + [len(p[0]) for p in parts])
    Q = np.concatenate([np.asarray(p[1], int) + a for p, a in zip(parts, at)])
    mi = np.concatenate([np.full(len(p[1]), names.index(p[2])) for p in parts])
    A = np.concatenate([p[3] if len(p) > 3 and p[3] is not None else np.ones((len(p[0]), 3)) for p in parts])
    return stuff.mesh(name, V, Q, [own.get(n) or plain(n) for n in names], mi, dict(lamp=("FLOAT_VECTOR", A)))


def grid(n, m, closed=False):
    i, j = [x.ravel() for x in np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing="ij")]
    return np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], 1)


def handles(kind, D, col):
    V = np.asarray(D["V"], float)
    out = []
    for q in (-1, 1):
        for y0, z0 in doors(kind, D):
            m = (V[:, 0] * q > float(D["W"]) * .35) & (np.abs(V[:, 1] - y0) < .16) & (np.abs(V[:, 2] - z0) < .075)
            f = lambda y, z: np.stack([0 * y + 1, y, z, y * y, y * z, z * z], -1)
            k = np.linalg.lstsq(f(V[m, 1] - y0, V[m, 2] - z0), np.abs(V[m, 0]), rcond=None)[0]
            sx = lambda y, z: f(y, z) @ k
            turn = (lambda F: F[:, ::-1]) if q > 0 else (lambda F: F)
            put = lambda y, z, o: np.stack([q * (sx(y, z) + o), y0 + y, z0 + z], -1)
            r, a = np.meshgrid(np.r_[np.linspace(.02, 1, 12), 1.05, 1.22], np.arange(40) / 40 * 2 * np.pi, indexing="ij")      # dish
            de = np.where(r < 1, .030 * (1 - np.minimum(r, 1) ** 2.6), .0) + .0006
            out.append((put(.064 * r * np.cos(a), .033 * r * np.sin(a), -de).reshape(-1, 3), turn(grid(14, 40, True)), "paint", None))
            n = 34                                                          # bar
            u = np.linspace(-1, 1, n)
            u = np.sign(u) * np.abs(u) ** .8
            e = np.sqrt(np.clip(1 - np.abs(u) ** 9, 0, 1))
            hh, th = (.0145 - .0015 * u) * np.maximum(e, .05), .0085 * np.maximum(e, .05)
            o = .0040 + .0125 * ss((1 - np.abs(u)) / .30)
            t = np.arange(20) / 20 * 2 * np.pi
            c, s = np.cos(t), np.sin(t)
            c, s = np.sign(c) * np.abs(c) ** .7, np.sign(s) * np.abs(s) ** .7
            Y = np.broadcast_to((u * .100)[:, None], (n, 20)); Z = hh[:, None] * s[None]; O = o[:, None] + th[:, None] * c[None]
            X = np.stack([q * (sx(Y, 0 * Y) + O), y0 + Y, z0 + Z + .004 * Y / .1], -1)
            out.append((X.reshape(-1, 3), turn(grid(n, 20, True)), "paint", None))
            w = .057                                                       # joint between the bar and its cap, lock
            for yy in (w - .001, w + .001):
                pass
            i = np.abs(u * .1 - w).argmin()
            ring = X[i] + (X[i] - X[i].mean(0)) * .035
            v, F = tube(ring, .0013, 5, closed=True)
            out.append((v, F, "gap", None))
            if y0 > -.5:
                v, F = lathe([(.0001, .0), (.0062, .0), (.0072, -.001), (.0072, -.006)], 16)
                R = frame_of(np.array([q, 0, 0.0]))
                out.append((v @ R.T + np.array([q * (sx(np.array(.076), np.array(0.0)) + o[-6] + .0100), y0 + .076, z0 + .003]), F, "knob", None))
    return join("HANDLES_" + kind, out, dict(paint=paint(col)))


def details(kind, d, num="6K37"):
    """seats and wheel of people/cars.py give way to new ones that fit the driver"""
    P = C["details0"](kind, d, num)
    if kind not in ("taxi", "sedan", "suv"):
        return P
    up = float(d["belt"]) - 1.0
    ox, oy, oz = CAR[kind]["at"]
    P = [q for i, q in enumerate(P) if i not in (0, 1, 2, 3, 4, 5, 10) and q[2] not in ("gauge", "meter")]
    if kind == "suv":                                                       # its tail pipe hung 9 cm under the body in the air: now it lies against the floor and ends under the bumper
        P = [(v + (0, 0, .094) if m == "chrome" and v[:, 1].max() < -1.9 else v, q, m) for v, q, m in P]
    A = lambda v, q, m: P.append((v, q, m))
    for x, y, z in ((-.37 + ox, oy, oz), (.37, -.20, up)):                   # both front seats: cushion, leaning back, sides, head rest on two rods
        a = math.radians(19)
        R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        T = np.array([x, -.105 + y, .43 + z])
        for lo, hi, r, h in (((-.235, -.105, -.06), (.235, .0, .60), .045, .022), ((-.255, -.07, .06), (-.165, .035, .52), .035, .018), ((.165, -.07, .06), (.255, .035, .52), .035, .018), ((-.125, -.075, .665), (.125, .015, .835), .045, .018)):
            v, q = box(lo, hi, r, h); A(v @ R.T + T, q, "seat")
        for s in (-.05, .05):
            v, q = tube([(s, -.03, .55), (s, -.03, .70)], .006, 6); A(v @ R.T + T, q, "chrome")
        v, q = box((x - .25, -.13 + y, .30 + z), (x + .25, .40 + y, .455 + z), .055, .03); A(v, q, "seat")
    c, u, w = np.array([-.37 + ox, .405 + oy, .915 + oz]), np.array([0, .333, .943]), np.array([0, -.943, .333])      # wheel, as in cabdriver.py
    X = np.array([1.0, 0, 0])
    a = np.linspace(0, 2 * np.pi, 61)[:-1]
    v, q = tube(c + .182 * (np.cos(a)[:, None] * X + np.sin(a)[:, None] * u), .0105, 10, closed=True); A(v, q, "black")
    v, q = box((-.075, -.055, -.032), (.075, .055, .012), .028, .010)
    A(np.stack([v @ np.array([1, 0, 0]), v[:, 1], v[:, 2]], 1) @ np.stack([X, u, w]) + c, q, "black")
    for b, wd in ((8, .017), (172, .017), (270, .020)):
        b = math.radians(b)
        e = np.cos(b) * X + np.sin(b) * u
        v, q = tube([c + e * .06 - w * .012, c + e * .12 - w * .008, c + e * .178], [wd, wd * .8, wd * .62], 8); A(v, q, "black")
    v, q = tube([c - w * .03, c - w * .30], [.045, .055], 14); A(v, q, "dash")
    quad = lambda x0, x1, y_, z0, z1: np.array([(x0, y_, z0 + up), (x1, y_, z0 + up), (x1, y_ + .012, z1 + up), (x0, y_ + .012, z1 + up)])
    A(quad(-.47, -.27, .578, 1.003, 1.040), np.array([[0, 1, 2, 3]]), "cabgauge")                      # deep under its hood
    v, q = box((-.12, .572, .868 + up), (.14, .600, .985 + up), .012, .012); A(v, q, "black")            # screen in the middle of the dashboard, in a frame
    A(quad(-.095, .115, .5705, .885, .968), np.array([[0, 1, 2, 3]]), "cabgauge")
    if kind == "taxi":                                                      # taximeter on the dashboard, turned to the curb side so that whoever gets in can read it
        b, e = math.radians(70), math.radians(14)
        R = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(e), math.sin(e)], [0, -math.sin(e), math.cos(e)]])
        T = np.array([.20, .69, 1.040 + up])
        v, q = box((-.108, .0, -.040), (.108, .050, .040), .009, .009); A(v @ R.T + T, q, "black")
        v, q = box((-.03, .01, -.075), (.03, .04, -.025), .008, .010); A(v @ R.T + T, q, "black")
        A(np.array([(-.100, -.0012, -.033), (.100, -.0012, -.033), (.100, -.0012, .033), (-.100, -.0012, .033)]) @ R.T + T, np.array([[0, 1, 2, 3]]), "cabface")
        V_, Q_ = C["cars"]["letters"]("12.40", .066)
        A(np.stack([V_[:, 0] * .92, np.full(len(V_), -.0026), V_[:, 1] * .92], 1) @ R.T + T, Q_, "cabdigit")
    return P


def get_mat(n):
    k = {"cabgauge": ((.012, .012, .013), (.80, .72, .58), .075), "cabface": ((.010, .008, .008), (1, .1, .03), .012), "cabdigit": ((.02, .006, .004), (1.0, .17, .045), 1.35)}.get(n)
    if k is None:
        return C["mat0"](n)
    _m = C["cars"]["_m"]
    if n not in _m:
        g = N("CARP_" + n)
        m = g.done(g.n("BsdfPrincipled", None, Base_Color=(*k[0], 1), Roughness=.25, Emission_Color=(*k[1], 1), Emission_Strength=k[2]).outputs[0])
        m.cycles.emission_sampling = "NONE"
        _m[n] = m
    return _m[n]


def car(sc, kind, col, x, y, z, head, spin, brake, near, seed=0):
    root = C["car0"](sc, kind, col, x, y, z, head, spin, brake, near, seed)
    if "ym" not in CAR.get(kind, {}):
        return root
    c = C["cars"]["_c"][kind]
    D = c["d"]
    M = c.setdefault("cab", {})
    f = f"{C['cars']['DIR']}/{kind}_fine.npz"
    if near and seed in FRONT and os.path.exists(f):                       # the two in the front lane: finer net
        if "fine" not in c:
            with np.load(f) as d:
                c["fine"] = {k: d[k] for k in ("V", "Q", "N", "uv", "pane")}
        E, k = c["fine"], ("fine", root.data.name)
        if k not in M:
            M[k] = stuff.mesh(root.data.name + "_fine", E["V"], E["Q"], [root.data.materials[0]], np.zeros(len(E["Q"])), {}, E["uv"])
            M[k].normals_split_custom_set_from_vertices(E["N"].tolist())
        root.data = M[k]
    else:
        E = D
    me = root.data
    if "lamp" not in me.attributes:
        V = np.asarray(E["V"], float)
        L = lampat(kind, V)
        if kind == "suv":                                                  # the hole for the head lamp
            L[:, 0] = np.minimum(L[:, 0], suvform.headat(V)[:, 0])
        for n, v in (("lamp", L), ("dish", dishat(kind, D, V)), ("pane", np.asarray(E["pane"], float) if "pane" in E else np.zeros((len(V), 3)))):
            me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype("f4").ravel())
    k = ("lamps", bool(brake))
    if k not in M:
        M[k] = lamps(kind, D, brake)
    h = ("handles", tuple(col))
    if h not in M:
        M[h] = handles(kind, D, col)
    if kind == "suv" and "nose" not in M:
        M["nose"] = suvform.nose(sys.modules[__name__])
    for m in (M[k], M[h]) + ((M["nose"],) if "nose" in M else ()):
        o = bpy.data.objects.new(m.name, m)
        o.parent = root
        sc.collection.objects.link(o)
    return root


# ---------------------------------------------------------------- driver
_a = {}


def load(i):
    if i not in _a:
        keep, person.DIR = person.DIR, HERE
        try:
            _a[i] = person.load(i)
        finally:
            person.DIR = keep
    return _a[i]


def driver(sc, root, kind="taxi", D=None, i=0):
    if i == 0:                                                              # the front cab has wallc's driver x04
        from crowd2 import cabput
        if cabput.put(sc, root, CAR[kind]["at"]):
            return
    try:
        A = load("d1" if i == 0 or i % 2 else "d2")
    except FileNotFoundError:
        return print("cab: driver not sewn yet (src/city/cabdriver.py)", flush=True)
    n = len(sc.collection.objects)
    before = set(sc.collection.objects)
    o = stuff.put(sc, A, 0, (0, 0, 0), 0, near=False, lod=0 if i == 0 else 1)
    for x in set(sc.collection.objects) - before:                          # body and hair
        x.parent = root
        x.location = CAR[kind]["at"]
        x.rotation_euler = (0, 0, 0)
