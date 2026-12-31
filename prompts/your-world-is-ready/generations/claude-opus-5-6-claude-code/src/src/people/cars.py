"""Cars on their lanes: the hero cab with driver, wet paint, lamps and spray, and the others. add(sc, t, q)"""
import math
import os

import bpy
import numpy as np

from common import film, plan
from people import person, stuff
from people.body import nets
from people.props import box, lathe, tube
from people.stuff import N

DIR = "/root/worlds/cache/people/cars"
YEL = (.60, .30, .010)
# kind, lane, place at t = 0 along the lane, speed, colour, brakes on, turned lamps, seed
FLEET = [
    ("taxi", "B1", plan.MARKS["cab_hero"]["x_at_0"], plan.MARKS["cab_hero"]["speed"], YEL, 0),
    ("suv", "B1", -13.5, 8.2, (.012, .013, .016), 0),
    ("taxi", "R1", -14.0, .0, YEL, 1), ("sedan", "R1", -7.4, .0, (.05, .055, .06), 1), ("taxi", "R2", -11.0, .4, YEL, 1), ("suv", "R2", -4.0, .6, (.35, .35, .34), 1), ("van", "R3", -9.5, .0, (.52, .52, .50), 1),
    ("taxi", "R1", 2.5, 1.2, YEL, 1), ("sedan", "R2", 6.5, 1.5, (.012, .02, .045), 0), ("suv", "R3", 4.0, 1.2, (.02, .02, .022), 1), ("taxi", "R2", 18, 3.0, YEL, 0), ("bus", "R3", 24.0, 2.0, (.55, .56, .57), 1), ("taxi", "R1", 31, 3.5, YEL, 0),
    ("sedan", "R2", 44, 5, (.2, .2, .2), 0), ("van", "R1", 58, 5, (.5, .5, .48), 1), ("taxi", "R3", 66, 6, YEL, 0), ("suv", "R2", 80, 6, (.02, .02, .02), 0), ("taxi", "R1", 95, 6, YEL, 1), ("sedan", "R3", 112, 7, (.1, .01, .01), 0),
    ("taxi", "L1", 6.0, 1.0, YEL, 0), ("sedan", "L2", 9.0, 1.4, (.015, .016, .018), 0), ("suv", "L3", 13.0, 1.6, (.05, .05, .055), 0), ("taxi", "L2", 20.0, 2.5, YEL, 0), ("van", "L1", 27.0, 2.5, (.5, .5, .48), 0), ("taxi", "L3", 34, 3.5, YEL, 0),
    ("suv", "L1", 46, 5, (.02, .02, .022), 0), ("taxi", "L2", 55, 5, YEL, 0), ("sedan", "L3", 70, 6, (.3, .3, .29), 0), ("taxi", "L1", 84, 6, YEL, 0), ("sedan", "L2", 100, 7, (.03, .03, .035), 0), ("suv", "L3", 120, 7, (.02, .02, .02), 0),
    ("taxi", "A1", -14.5, .0, YEL, 1), ("sedan", "A2", 14.5, .0, (.03, .035, .05), 0),
    # near avenue, behind the first picture, comes into view later
    ("suv", "R1", -26.0, .0, (.015, .015, .017), 1), ("taxi", "R2", -24.0, .3, YEL, 1), ("sedan", "R1", -44, 2.0, (.4, .4, .39), 0), ("taxi", "R3", -40, 1.5, YEL, 1), ("suv", "R2", -52, 3.0, (.03, .03, .03), 0),
]
_c = {}
_m = {}


def tex(g, name, uv, data=True):
    n = g.t.nodes.new("ShaderNodeTexImage")
    im = bpy.data.images.load(f"{DIR}/{name}.png", check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    n.image = im
    n.extension = "EXTEND"
    g.t.links.new(uv, n.inputs[0])
    return n.outputs[0]


def body_mat(kind, col, brake, lamps=1.0, num=""):
    key = (kind, tuple(col), brake, lamps, num)
    if key in _m:
        return _m[key]
    g = N(f"CAR_{kind}")
    uv = g.n("UVMap", dict(uv_map="UV")).outputs[0]
    a = g.n("SeparateColor", None, Color=tex(g, kind + num + "_a", uv))
    b = g.n("SeparateColor", None, Color=tex(g, kind + "_b", uv))
    own = tex(g, kind + num + "_col", uv, False)
    part, glass, line = a.outputs[0], a.outputs[1], a.outputs[2]
    lamp, red, metal = b.outputs[0], b.outputs[1], b.outputs[2]
    ob = g.n("TexCoord").outputs["Object"]
    sep = g.n("SeparateXYZ", None, Vector=ob)
    big, mid = g.noise(ob, 2.2, 5), g.noise(ob, 14, 4)
    dirt = g.math("MULTIPLY", g.ramp(g.math("ADD", sep.outputs[2], g.math("MULTIPLY", g.math("SUBTRACT", big, .5), .5)), .78, .22), g.ramp(mid, .25, .7), clamp=True)
    dirt = g.math("MAXIMUM", dirt, g.math("MULTIPLY", g.ramp(sep.outputs[2], .42, .24), .75))
    base = g.mixc(part, (*col, 1), own)
    base = g.mixc(line, base, (.004, .004, .004, 1))
    base = g.mixc(metal, base, (.55, .55, .55, 1))
    base = g.mixc(g.math("MULTIPLY", dirt, .72), base, (.045, .040, .034, 1))
    # water: a film with drops on it, runs on the upright sides
    dv = g.n("TexVoronoi", None, Vector=ob, Scale=62, Randomness=1.0)
    d1 = g.math("MULTIPLY", g.ramp(dv.outputs[0], .40, .08), g.ramp(g.noise(ob, 21, 2), .42, .60))
    d2 = g.math("MULTIPLY", g.ramp(g.n("TexVoronoi", None, Vector=ob, Scale=150).outputs[0], .34, .08), g.ramp(g.noise(ob, 33, 2), .40, .62))
    drops = g.math("MAXIMUM", d1, g.math("MULTIPLY", d2, .5))
    bump = g.n("Bump", None, Strength=1, Distance=.0022, Height=drops)
    rough = g.math("ADD", g.math("ADD", .16, g.math("MULTIPLY", part, .22)), g.math("ADD", g.math("MULTIPLY", dirt, .45), g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .10)), clamp=True)
    p = g.n("BsdfPrincipled", None, Base_Color=base, Roughness=rough, Metallic=metal, Normal=bump.outputs[0], Coat_Roughness=.035)
    g.t.links.new(g.math("MULTIPLY", g.math("SUBTRACT", 1.0, part), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", dirt, .9))), p.inputs["Coat Weight"])
    # inside faces are the dark lining
    inn = g.n("BsdfDiffuse", None, Color=(.018, .018, .020, 1))
    bf = g.n("NewGeometry").outputs["Backfacing"]
    solid = g.n("MixShader", None, Fac=bf, i1=p.outputs[0], i2=inn.outputs[0]).outputs[0]
    tr = g.n("BsdfTransparent", None, Color=(.80, .84, .82, 1) if kind != "bus" else (.7, .75, .73, 1))
    # on the windows only single larger drops in patches: many small ones turn the mirror picture into black speckle
    dg = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(dv.outputs[0], .36, .10), g.ramp(g.noise(ob, 5.5, 2), .50, .66)), g.ramp(g.noise(ob, 21, 2), .46, .60))
    bg = g.n("Bump", None, Strength=1, Distance=.0011, Height=dg)
    gl = g.n("BsdfGlossy", None, Color=(.93, .96, 1, 1), Roughness=.03, Normal=bg.outputs[0])
    fr = g.n("Fresnel", None, IOR=1.5)
    f = g.math("ADD", g.math("MULTIPLY", fr.outputs[0], 1.25), g.math("MULTIPLY", dg, .04), clamp=True)
    gs = g.n("MixShader", None, Fac=f, i1=tr.outputs[0], i2=gl.outputs[0]).outputs[0]
    sh = g.n("MixShader", None, Fac=glass, i1=solid, i2=gs).outputs[0]
    # lamps: glass over a mirror, the bright core gives light
    facet = g.n("TexVoronoi", None, Vector=ob, Scale=36).outputs[1]
    core = g.ramp(lamp, .75, .97)
    e = g.n("Emission", None, Color=(1, .93, .80, 1), Strength=g.math("MULTIPLY", core, 26.0 * lamps))
    lp = g.n("BsdfPrincipled", None, Base_Color=(.6, .6, .6, 1), Metallic=.8, Roughness=.18)
    ls = g.n("AddShader", None, i0=lp.outputs[0], i1=e.outputs[0]).outputs[0]
    sh = g.n("MixShader", None, Fac=g.ramp(lamp, .03, .2), i1=sh, i2=ls).outputs[0]
    rp = g.n("BsdfPrincipled", None, Base_Color=(.32, .008, .006, 1), Roughness=.10, Coat_Weight=.5)
    pat = g.math("ADD", .35, g.math("MULTIPLY", g.ramp(g.n("SeparateColor", None, Color=facet).outputs[0], .2, .9), 1.0))
    re = g.n("Emission", None, Color=(1, .016, .006, 1), Strength=g.math("MULTIPLY", pat, 1.15 if brake else .5))
    rs = g.n("AddShader", None, i0=rp.outputs[0], i1=re.outputs[0]).outputs[0]
    sh = g.n("MixShader", None, Fac=red, i1=sh, i2=rs).outputs[0]
    m = g.done(sh)
    m.cycles.emission_sampling = "NONE"
    _m[key] = m
    return m


def simple(name, col, rough=.5, metal=0.0, emit=None, noise=0.0):
    if name in _m:
        return _m[name]
    g = N("CARP_" + name)
    p = g.n("BsdfPrincipled", None, Base_Color=(*col, 1), Roughness=rough, Metallic=metal)
    if noise:
        ob = g.n("TexCoord").outputs["Object"]
        n = g.noise(ob, 18, 5)
        g.t.links.new(g.mixc(g.ramp(n, .4, .75), (*col, 1), (.06, .054, .046, 1)), p.inputs["Base Color"])
    if emit:
        p.inputs["Emission Color"].default_value = (*emit[:3], 1)
        p.inputs["Emission Strength"].default_value = emit[3]
    m = g.done(p.outputs[0])
    m.cycles.emission_sampling = "NONE"
    _m[name] = m
    return m


def wheel(r, w, side):
    """tyre with grooves, rim with ten spokes; axis along x, outside towards +x*side"""
    out = []
    pr = [(r * .62, -w / 2 * .82), (r * .80, -w / 2), (r * .955, -w / 2 * .92), (r, -w / 2 * .72)]
    for i in range(4):
        y = (-.5 + i / 4 * 1) * w * .66 + w * .02
        pr += [(r, y), (r, y + w * .125), (r - .008, y + w * .130), (r - .008, y + w * .160)]
    pr += [(r, w / 2 * .72), (r * .955, w / 2 * .92), (r * .80, w / 2), (r * .62, w / 2 * .82)]
    V, Q = lathe(pr, 44)
    turn = lambda V: np.stack([V[:, 2] * side, V[:, 0], V[:, 1]], 1)
    out.append((turn(V), Q, "tyre"))
    V, Q = lathe([(r * .64, w * .40), (r * .655, w * .44), (r * .62, w * .43), (r * .58, w * .25), (r * .56, -w * .3)], 40)
    out.append((turn(V), Q, "rim"))
    V, Q = lathe([(.0, w * .02), (r * .57, w * .02)], 32)
    out.append((turn(V), Q, "dark"))
    for i in range(10):
        a = i / 10 * 2 * math.pi + (.13 if i % 2 else -.13)
        c, s = math.cos(a), math.sin(a)
        P = [(r * q * c, r * q * s, z * w) for q, z in ((.10, .30), (.30, .33), (.50, .37), (.62, .41))]
        V, Q = tube(P, [.020, .016, .013, .014], 6)
        out.append((turn(V), Q, "rim"))
    V, Q = lathe([(r * .17, w * .28), (r * .16, w * .37), (r * .10, w * .39), (0, w * .39)], 20)
    out.append((turn(V), Q, "rim"))
    return out


def collect(P):
    """[(V, Q, material name), ...] -> joined"""
    V, Q, M, at = [], [], [], 0
    names = sorted({p[2] for p in P})
    for v, q, m in P:
        V.append(v); Q.append(np.asarray(q) + at); M.append(np.full(len(q), names.index(m))); at += len(v)
    return np.concatenate(V), np.concatenate(Q), np.concatenate(M), names


MATS = dict(tyre=((.012, .012, .013), .55, 0), rim=((.42, .42, .43), .28, .9), dark=((.006, .006, .007), .7, 0), seat=((.060, .055, .052), .48, 0), black=((.012, .012, .013), .32, 0), chrome=((.6, .6, .6), .12, 1),
            mirror=((.75, .78, .8), .03, 1), dash=((.035, .034, .036), .55, 0), cream=((.55, .50, .38), .4, 0))


def letters(txt, size):
    """flat writing as a net in the xy plane, centred"""
    c = bpy.data.curves.new("T", "FONT")
    c.body, c.size, c.align_x, c.align_y = txt, size, "CENTER", "CENTER"
    c.font = bpy.data.fonts.load("/root/worlds/src/common/fonts/ArchivoBlack-Regular.ttf", check_existing=True)
    o = bpy.data.objects.new("T", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.to_mesh()
    V = np.array([v.co[:] for v in me.vertices])
    me.calc_loop_triangles()
    Q = np.array([list(t.vertices) + [t.vertices[2]] for t in me.loop_triangles])
    o.to_mesh_clear()
    bpy.data.objects.remove(o)
    return V, Q


def get_mat(n):
    if n == "roofsign":
        if n in _m:
            return _m[n]
        g = N("CARP_roofsign")                                         # two bulbs behind milky plastic: brighter there, darker to the rims
        ob = g.n("SeparateXYZ", None, Vector=g.n("TexCoord").outputs["Object"]).outputs[1]
        k = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.math("ABSOLUTE", g.math("ADD", ob, .30)), .16)), .24, .0, .95, 2.1)
        p = g.n("BsdfPrincipled", None, Base_Color=(.62, .55, .40, 1), Roughness=.22, Emission_Color=(1, .74, .36, 1), Emission_Strength=k)
        m = g.done(p.outputs[0]); m.cycles.emission_sampling = "NONE"
        _m[n] = m
        return m
    if n == "gauge":
        return simple(n, (.01, .01, .01), .3, 0, (.35, .75, 1.0, 1.6))
    if n == "meter":
        return simple(n, (.01, .01, .01), .3, 0, (1.0, .16, .04, 3.0))
    if n == "signtext":
        return simple(n, (.01, .01, .01), .4)
    if n == "yellow":
        return simple(n, YEL, .2)
    if n == "roofad":
        return simple(n, (.1, .3, .3), .3, 0, (.10, .42, .46, 1.0))
    if n == "busin":
        return simple(n, (.6, .6, .55), .6, 0, (1.0, .88, .66, .55))
    c, r, m = MATS[n]
    return simple(n, c, r, m, noise=n in ("tyre", "rim"))


def details(kind, d, num="6K37"):
    """what is not body: inside, mirrors, wipers, sign on the roof"""
    W, H, L, b = float(d["W"]), float(d["H"]), float(d["L"]), float(d["belt"])
    hw = W / 2
    P = []
    A = lambda v, q, m: P.append((v, q, m))
    if kind in ("taxi", "sedan", "suv"):
        up = b - 1.0
        for x in (-.37, .37):                                             # front seats with head rests
            v, q = box((x - .25, -.40, .30 + up), (x + .25, .16, .58 + up), .06, .035); A(v, q, "seat")
            v, q = box((x - .24, -.52, .50 + up), (x + .24, -.34, 1.10 + up), .07, .035); A(v, q, "seat")
            v, q = box((x - .13, -.54, 1.13 + up), (x + .13, -.42, 1.33 + up), .05, .03); A(v, q, "seat")
        v, q = box((-.66, -1.42, .32 + up), (.66, -.92, .62 + up), .07, .04); A(v, q, "seat")
        v, q = box((-.66, -1.58, .52 + up), (.66, -1.38, 1.14 + up), .07, .04); A(v, q, "seat")
        v, q = box((-hw + .16, .60, .60 + up), (hw - .16, 1.05, .985 + up), .07, .04); A(v, q, "dash")
        v, q = box((-hw + .12, -1.9, .22), (hw - .12, 1.4, .30), .02, .06); A(v, q, "dark")
        a = np.linspace(0, 2 * np.pi, 25)[:-1]
        v, q = tube(np.stack([-.37 + .18 * np.cos(a), .50 + .06 * np.sin(a), .98 + up + .17 * np.sin(a)], 1), .013, 7, closed=True); A(v, q, "black")
        v, q = box((-.11, .62, 1.30 + up), (.11, .65, 1.37 + up), .012, .01); A(v, q, "black")
        v, q = box((-.52, .57, .985 + up), (-.22, .72, 1.075 + up), .035, .03); A(v, q, "dash")                              # hood over the gauges, gauges, screen, taximeter
        for a_, b_, z_, h_, m_ in ((-.50, -.24, 1.02, .040, "gauge"), (-.09, .11, .93, .085, "gauge"), (.13, .24, 1.01, .030, "meter")):
            if m_ == "meter" and kind != "taxi":
                continue
            A(np.array([(a_, .565 if m_ == "gauge" else .60, z_ - h_ / 2 + up), (b_, .565 if m_ == "gauge" else .60, z_ - h_ / 2 + up), (b_, .567 if m_ == "gauge" else .602, z_ + h_ / 2 + up), (a_, .567 if m_ == "gauge" else .602, z_ + h_ / 2 + up)]), np.array([[0, 1, 2, 3]]), m_)
        for s in (-1, 1):                                                 # mirrors
            y, z = {"taxi": (.80, 1.075), "sedan": (.68, 1.015), "suv": (.86, 1.22)}[kind]
            v, q = box((s * (hw + .10) - .10, y - .055, z - .065), (s * (hw + .10) + .10, y + .06, z + .070), .045, .013); A(v, q, "yellow" if kind == "taxi" else "black")
            v, q = tube([(s * (hw - .09), y + .02, z - .055), (s * (hw + .06), y + .01, z - .045)], .022, 8); A(v, q, "black")
            x0 = s * (hw + .10)
            A(np.array([(x0 - .085, y - .057, z - .050), (x0 + .085, y - .057, z - .050), (x0 + .085, y - .057, z + .055), (x0 - .085, y - .057, z + .055)]), np.array([[0, 1, 2, 3]]), "mirror")
        zc = b + .015
        for x, k in ((-.42, 1), (.12, 1)):                                 # wipers
            y0 = {"taxi": 1.13, "sedan": 1.02, "suv": 1.16}[kind]
            v, q = tube([(x, y0, zc + .055), (x + .30, y0 - .03, zc + .085), (x + .60, y0 - .015, zc + .075)], .008, 5); A(v, q, "black")
        v, q = tube([(-.45, -L / 2 + .30, .235), (-.45, -L / 2 + .06, .23)], .026, 10); A(v, q, "chrome")
        if kind == "taxi":
            v, q = box((-.15, -.66, H + .012), (.15, .06, H + .185), .040, .016, puff=.01)      # along the car, so that the number is read from the pavement
            A(v, q, "roofsign")
            for s in (-1, 1):
                V_, Q_ = letters(num, .150)
                A(np.stack([np.full(len(V_), s * .1635), -.30 + V_[:, 0] * s, H + .099 + V_[:, 1]], 1), Q_, "signtext")
                V_, Q_ = letters(num, .078)
                A(np.stack([V_[:, 0] * s, np.full(len(V_), -.30 - s * .3735), H + .099 + V_[:, 1]], 1), Q_, "signtext")
            v, q = box((-.17, -.69, H - .02), (.17, .09, H + .020), .012, .02); A(v, q, "black")
            for s in (-1, 1):                                              # board with advertising along the roof
                pass
            v, q = box((-.02, -1.35, H + .0), (.02, -.55, H + .03), .008, .03); A(v, q, "black")
            v, q = tube([(-.5, -1.45, H - .02), (-.5, -1.55, H + .30)], .003, 5); A(v, q, "black")
    elif kind == "van":
        for s in (-1, 1):
            v, q = box((s * (hw + .14) - .10, 1.95, 1.42), (s * (hw + .14) + .10, 2.06, 1.80), .04, .02); A(v, q, "black")
            v, q = tube([(s * (hw - .08), 2.0, 1.40), (s * (hw + .1), 2.0, 1.45)], .025, 7); A(v, q, "black")
            v, q = box((s * .5 - .25, 1.0, 1.0), (s * .5 + .25, 1.2, 1.9), .06, .05); A(v, q, "seat")
        v, q = box((-hw + .15, 1.75, .95), (hw - .15, 2.3, 1.28), .07, .05); A(v, q, "dash")
        v, q = box((-hw + .08, -2.9, .5), (hw - .08, .9, 2.45), .03, .12); A(v, q, "dark")
    elif kind == "bus":
        v, q = box((-hw + .10, -5.9, .9), (hw - .10, 5.5, 1.0), .02, .2); A(v, q, "dark")
        A(np.array([(-1.0, -5.8, 2.86), (1.0, -5.8, 2.86), (1.0, 5.2, 2.86), (-1.0, 5.2, 2.86)]), np.array([[0, 1, 2, 3]]), "busin")
        for i in range(12):
            for x in (-.85, .85):
                y = -5 + i * .85
                v, q = box((x - .42, y - .2, 1.0), (x + .42, y - .05, 1.75), .05, .06); A(v, q, "seat")
        for s in (-1, 1):
            v, q = box((s * (hw + .16) - .1, 5.95, 1.9), (s * (hw + .16) + .1, 6.05, 2.4), .04, .04); A(v, q, "black")
            v, q = tube([(s * (hw - .1), 5.95, 2.6), (s * (hw + .16), 6.05, 2.5), (s * (hw + .16), 6.0, 2.35)], .02, 6); A(v, q, "black")
    return P


WHEELS = []                                                             # of the car made last
NUMS = ("6K37", "3B52", "9H14", "7D86", "2M61", "8T25")


def car(sc, kind, col, x, y, z, head, spin, brake, near, seed=0):
    num = NUMS[seed % 6] if kind == "taxi" else "6K37"
    if not os.path.exists(f"{DIR}/{kind}_{num}_col.png"):
        num = "6K37"
    d = np.load(f"{DIR}/{kind}.npz") if kind not in _c else _c[kind]["d"]
    if kind not in _c:
        c = _c[kind] = {"d": {k: d[k] for k in d.files}}
        d = c["d"]
        V, Q, M, names = collect(details(kind, d))
        c["det"] = stuff.mesh(f"CARDET_{kind}", V, Q, [get_mat(n) for n in names], M, {})
        P = wheel(float(d["r"]), float(d["rw"]), 1)
        V, Q, M, names = collect(P)
        c["whl"] = stuff.mesh(f"WHEEL_{kind}", V, Q, [get_mat(n) for n in names], M, {})
        P = [(v * (-1, 1, 1), np.asarray(q)[:, ::-1], m) for v, q, m in P]
        V, Q, M, names = collect(P)
        c["whl-"] = stuff.mesh(f"WHEEL-_{kind}", V, Q, [get_mat(n) for n in names], M, {})
        c["body"] = {}
    c = _c[kind]
    if num not in c.setdefault("sign", {"6K37": c["det"]}):
        V, Q, M, names = collect(details(kind, d, num))
        c["sign"][num] = stuff.mesh(f"CARDET_{kind}_{num}", V, Q, [get_mat(n) for n in names], M, {})
    key = (tuple(col), brake, num)
    if key not in c["body"]:
        me = stuff.mesh(f"CAR_{kind}", d["V"], d["Q"], [body_mat(kind, col, brake, num="" if num == "6K37" else "_" + num)], np.zeros(len(d["Q"])), {}, d["uv"])
        me.normals_split_custom_set_from_vertices(d["N"].tolist()) if near else None
        c["body"][key] = me
    root = bpy.data.objects.new(f"car_{kind}", c["body"][key])
    root.location = (x, y, z)
    root.rotation_euler = (0, 0, head - math.pi / 2)
    sc.collection.objects.link(root)

    def child(me, loc, rot=(0, 0, 0)):
        o = bpy.data.objects.new(me.name, me)
        o.parent = root
        o.location, o.rotation_euler = loc, rot
        sc.collection.objects.link(o)
        return o
    child(c["sign"][num], (0, 0, 0))
    r, hw = float(d["r"]), float(d["W"]) / 2
    WHEELS.clear()
    for yy in d["wy"]:
        for s in (-1, 1):
            WHEELS.append(child(c["whl" if s > 0 else "whl-"], (s * (hw - float(d["rw"]) / 2 - .012), float(yy), r - .006), (-spin / r, 0, 0)))
    return root


def spot(sc, root, loc, power, col=(1, .92, .78), size=.05, ang=62, tilt=-3.5):
    l = bpy.data.lights.new("headlamp", "SPOT")
    l.energy, l.color, l.shadow_soft_size, l.spot_size, l.spot_blend = power, col, size, math.radians(ang), .9
    o = bpy.data.objects.new("headlamp", l)
    o.parent = root
    o.location = loc
    o.rotation_euler = (math.radians(90 + tilt), 0, 0)
    sc.collection.objects.link(o)


def cloud(sc, name, P, r, m):
    """many drops as real little balls"""
    pc = bpy.data.pointclouds.new(name)
    pc.resize(len(P))
    pc.attributes["position"].data.foreach_set("vector", np.asarray(P, "f4").ravel()) if "position" in pc.attributes else pc.attributes.new("position", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(P, "f4").ravel())
    a = pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(r, "f4"))
    pc.materials.append(m)
    o = bpy.data.objects.new(name, pc)
    sc.collection.objects.link(o)
    return o


def spray(sc, d, x, y, z, head, v, seed, dense=1.0):
    """water thrown up behind the wheels: fine drops, thrown back and to the sides, falling. The place is a function of speed only, so it moves along with the car"""
    rng = np.random.default_rng(seed)
    c, s = math.cos(head), math.sin(head)
    P, R = [], []
    for yy, k in zip(d["wy"], (.55, 1.0)):
        for sd in (-1, 1):
            n = int(16000 * k * dense)
            age = rng.random(n) ** 1.5 * .40
            up = rng.normal(1.25, .6, n).clip(0) * (v / 8.5)
            side = rng.normal(.45, .55, n) * sd
            back = v * (1 - np.exp(-age * 5.0)) * rng.uniform(.55, 1.0, n)              # stays behind the car
            zz = .05 + up * age - 4.9 * age ** 2 * .75 + rng.random(n) * .10
            q = np.stack([sd * (float(d["W"]) / 2 - .10) + side * age + rng.normal(0, .06, n), yy - .22 - back * .75 - rng.random(n) * .1, zz], 1)
            ok = zz > .006
            P.append(q[ok]); R.append((.0008 + .0022 * rng.random(n) ** 4)[ok])
    P, R = np.concatenate(P), np.concatenate(R)
    W = np.stack([x + P[:, 1] * c + P[:, 0] * s, y + P[:, 1] * s - P[:, 0] * c, z + P[:, 2]], 1)
    if "DROP" not in _m:
        g = N("DROP")
        _m["DROP"] = g.done(g.n("BsdfPrincipled", None, Base_Color=(.75, .77, .8, 1), Roughness=.08, IOR=1.33, Specular_IOR_Level=.8).outputs[0])
    cloud(sc, "spray", W, R, _m["DROP"])


def where(c, t):
    kind, lane, s0, v = c[:4]
    sgn = plan.LANES[lane]["dir"][0] + plan.LANES[lane]["dir"][1]
    s = s0 + sgn * v * t
    return (*plan.lane(lane, s), s)


def add(sc, t, q="draft"):
    if not hasattr(sc, "_x"):
        for k in list(_c):
            try:
                _c[k]["det"].name
            except ReferenceError:
                _c.clear(); _m.clear()
                break
    cam = film.cam("city", t % film.END)[0]
    n = 0
    for i, c in enumerate(FLEET):
        x, y, h, s = where(c, t)
        if y < cam[1] - 3 or abs(x) > 60 or abs(x) > (y - cam[1]) * film.HALF * 1.3 + 8:
            continue
        d = math.hypot(x - cam[0], y - cam[1])
        root = car(sc, c[0], c[4], x, y, 0.0, h, c[3] * t, c[5], d < 40, i)
        n += 1
        D = _c[c[0]]["d"]
        if c[3] > .3:                                                      # motion blur
            e = 1 / 60
            a_, b_ = where(c, t - e), where(c, t + e)
            stuff.keys(root, ((a_[0], a_[1], 0), (0, 0, a_[2] - math.pi / 2)), ((b_[0], b_[1], 0), (0, 0, b_[2] - math.pi / 2)))
            for o in WHEELS:
                w = c[3] / float(D["r"])
                stuff.keys(o, (None, (-w * (t - e), 0, 0)), (None, (-w * (t + e), 0, 0)))
        if c[3] > 5 and d < 40:
            spray(sc, D, x, y, 0, h, c[3], i)
        zf = {"taxi": .735, "sedan": .68, "suv": .93, "van": .94, "bus": .74}[c[0]]
        if i == 0 or (d < 55 and abs(h % (2 * math.pi) - math.pi / 2) > .5):
            for sx in (-1, 1):
                spot(sc, root, (sx * .68, float(D["L"]) / 2 + .03, zf), 260 if i == 0 else 120)
        if i == 0:
            cabin(sc, root, D)
        if d < 48 and c[0] != "bus":
            driver(sc, root, c[0], D, i)
    print(f"cars: {n}", flush=True)


def cabin(sc, root, D):
    """the light over the front seats is on: driver, wheel and seats can be seen from outside"""
    for loc, e, size in (((-.05, .22, float(D["H"]) - .13), 24.0, .10), ((0, -.95, float(D["H"]) - .15), 7.0, .10)):
        l = bpy.data.lights.new("cabin", "POINT")
        l.energy, l.color, l.shadow_soft_size = e, (1.0, .80, .56), size
        o = bpy.data.objects.new("cabin", l)
        o.parent = root
        o.location = loc
        o.visible_glossy = False
        sc.collection.objects.link(o)


SEAT = dict(taxi=(-.37, -.22), sedan=(-.37, -.22), suv=(-.37, -.22), van=(-.5, 1.22))


def driver(sc, root, kind="taxi", D=None, i=0):
    try:
        A = person.load("d01") if "d01" not in _c else _c["d01"]["A"]
    except FileNotFoundError:
        return
    from people.scene import dye
    x, y = SEAT[kind]
    up = float(D["belt"]) - float(np.load(f"{DIR}/taxi.npz")["belt"]) if D is not None else 0.0
    o = stuff.put(sc, A, 0, (0, 0, 0), 0, near=False, skip=("denim", "cotton", "shoe"), tint=dye(900 + i) if i else None, lod=0 if i == 0 else 1)
    o.parent = root
    o.location = (x, y, -.32 + (up if kind != "van" else .42))


# since 12-29, order of the lead: paint, lamps, handles, seats, wheel and drivers come from src/city/cab.py
import importlib

from city import cab
importlib.reload(cab).install(globals())
