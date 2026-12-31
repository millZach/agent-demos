"""Hermit crab in an old valve radio, on a crate at the workbench of a beach shack. Light: cold storm day through window and planks; the dial glows."""
import numpy as np

from wallc.kit import *

D_ = 2.7
GRAY = dict(dark=(.055, .050, .044), light=(.215, .200, .175))


def shell_mat(name):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    c = n.attr("col", "Color")
    a = n.noise(co, 40, 4, .7)
    c = n.mix(c, n.mix(c, (0, 0, 0), .5), n.ramp(a, .52, .68))
    c = n.mix(c, (.30, .27, .21), n.ramp(n.noise(co, 24, 6, .74), .60, .70, 0, .38))        # salt and sand
    n.out(n.principled(Base_Color=c, Roughness=n.ramp(a, .3, .7, .22, .42), Subsurface_Weight=.15, Subsurface_Radius=(.012, .005, .003), Subsurface_Scale=1.0, Coat_Weight=.4, Coat_Roughness=.10, Normal=n.bump(a, .0015, .6)))
    return m


def build(t, q="draft", seed=0):
    c = coll("hermit")
    r = np.random.default_rng(400 + seed)
    d = data("hermit")
    mesh("CRAB", d["W"], d["G"], shell_mat("crab_shell"), {"col": d["col"]}, True, c)
    hair("BRISTLES", d["B"], np.array([1, .85, .6, .2]) * .0011, fur("crab_bristle", .3, .4), {"col": np.tile((.32, .20, .10), (len(d["B"]), 1)) * r.uniform(.5, 1.3, (len(d["B"]), 1))}, c)
    B = Bag(1)
    for k, a in enumerate(d["A"]):
        B.tube(a, np.linspace(.0085, .0016, 60) * (1 if k < 2 else .8), 7)
    B.done("FEELERS", mats.paint("crab_feeler", (.42, .10, .035), .35, .5, 0, .3, .0006), c)
    eye, n = material("crab_eye")
    n.out(n.principled(Base_Color=(.007, .006, .006), Roughness=.06, Coat_Weight=1))
    B = Bag(1)
    for p, w in zip(d["eyes"], d["eyedir"]):
        V, F = pebble(1, 14, (1, 1, 1.35), 0)
        x = unit(np.cross((0, 1, 0), w))
        B.add((V * .0245, F), p + w * .012, np.stack([x, np.cross(w, x), w], 1))
    B.done("EYES", eye, c)
    radio(c, d, r)
    shack(c, r, seed)
    # bench and crate
    old = weathered("shack_bench", (.060, .045, .031), (.235, .180, .122), (.22, .13, .065), .7, .72, .15)
    B = Bag(3)
    for i in range(4):
        B.box((-.66 + r.normal(0, .01), .78 + .25 * i, DESK - .03), (1.62 + r.normal(0, .02), .243, .058), .007, rz(r.normal(0, .3)))
    for x in (-1.32, -.02):
        for y in (.78, 1.52):
            B.box((x, y, -.82), (.095, .095, .75), .008, grain=2)
        B.box((x, 1.15, DESK - .11), (.07, .85, .10), .006, grain=1)
    B.box((-.67, 1.53, -.95), (1.35, .04, .12), .006)
    B.done("BENCH", old, c)
    B = Bag(4)
    x0, x1, y0, y1, top = .22, 1.62, .66, 1.78, -.62
    for k in range(4):
        z = -Z + .075 + .143 * k
        for y in (y0, y1):
            B.box(((x0 + x1) / 2, y, z), (x1 - x0, .022, .128), .004, rot((0, 1, 0), r.normal(0, .4)))
        for x in (x0, x1):
            B.box((x, (y0 + y1) / 2, z), (.022, y1 - y0, .128), .004, grain=1)
    for k in range(6):
        B.box((x0 + .115 + .234 * k, (y0 + y1) / 2, top - .012), (.225, y1 - y0 + .02, .024), .004, rz(r.normal(0, .4)), grain=1)
    for x in (x0 + .05, x1 - .05):
        B.box((x, y0 - .02, -.91), (.075, .024, .56), .004, grain=2)
    B.done("CRATE", weathered("shack_crate", (.070, .047, .027), (.27, .19, .11), (.26, .16, .08), .5, .8, .15), c)
    rope_coil(c, r)
    drift = weathered("shack_drift", (.14, .125, .105), (.42, .385, .33), (.30, .23, .15), .4, .8)
    L = laptop(c, (-.46, 1.10, DESK), 56, drift, drift, old, .60, 15, 43 + seed, t, "town" if seed == 0 else None, wob=.012, power=8, top=.004)
    glass_, n = material("sea_glass")
    tone = n.attr("tone")
    col = n.curve(tone, [(0, (.10, .30, .20)), (.3, (.22, .42, .36)), (.55, (.42, .50, .46)), (.78, (.10, .20, .30)), (.92, (.30, .15, .05))])
    n.nt.nodes[-1].color_ramp.interpolation = "CONSTANT"
    n.out(n.principled(Base_Color=col, Roughness=.42, Subsurface_Weight=.6, Subsurface_Radius=(.02, .02, .02), Subsurface_Scale=1.0))
    B = Bag(6)
    for x, y, w, h in L.keys(4, 10, (-.44, .20)):
        V, F = pebble(int(r.integers(0, 90)), 9, (w * .46, h * .42, .015), .14, 1.0)
        B.add((V, F), L.P((x, y, .034)), L.R)
    V, F = pebble(77, 12, (.085, .042, .009), .1)
    B.add((V, F), L.P((0, -L.D * .36 - .012, .032)), L.R)
    B.done("KEYS", glass_, c)
    B = Bag(7)
    for x in np.linspace(-.26, .26, 7):                              # tied with cord
        a = np.linspace(0, 2 * np.pi, 18)
        for o in (-.006, .006):
            P = np.stack([x + o + 0 * a, .030 * np.cos(a), .012 + .034 * np.sin(a)], 1)
            B.tube(P @ L.R.T + L.hinge - (0, 0, .012), .0042, 6)
    B.done("CORDS", mats.paint("shack_cord", (.30, .24, .15), .9, .2, .1, .4, .002), c)
    L.shut()
    dolls(c, (-1.26, .80, DESK), 8, 5, .17, (1, .06, 0), "hermit", seed)
    return c


def radio(c, d, r):
    R, at = d["R"], d["at"]
    P = lambda V: np.asarray(V, float) @ R.T + at
    wal, n = material("radio_wood")
    g = n.attr("g", "Vector")
    x, y, z = n.sep(g)
    q = n.vec("MULTIPLY", g, (3.0, 3.0, 26))
    w = n.noise(q, 1.0, 4, .6, .8)
    ring = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", w, 21)))
    a = n.mix((.045, .017, .008), (.165, .070, .030), n.ramp(n.math("ADD", n.math("MULTIPLY", ring, .5), n.math("MULTIPLY", w, .5)), .15, .95))
    dam = n.ramp(n.noise(g, 6, 7, .74), .57, .66)
    a = n.mix(a, (.30, .21, .13), n.math("MULTIPLY", dam, .75))                  # lacquer gone
    inside = n.ramp(n.vec("LENGTH", n.vec("SUBTRACT", n.node("ShaderNodeNewGeometry").outputs["Normal"], (0, 0, 0)), out=1), 2, 3)
    rough = n.math("ADD", .20, n.math("MULTIPLY", dam, .5))
    n.out(n.principled(Base_Color=a, Roughness=rough, Coat_Weight=n.math("MULTIPLY", n.math("SUBTRACT", 1.0, dam), .6), Coat_Roughness=.10, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", dam, -1), n.math("MULTIPLY", ring, .15)), .0016, .7)))
    mesh("RADIO", P(d["V"]), d["F"], wal, {"g": d["V"]}, True, c)
    # cloth of the loudspeaker, woven, lit a little from behind
    cl, n = material("radio_cloth")
    g = n.attr("g", "Vector")
    x, y, z = n.sep(g)
    wv = n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", x, 420))), n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", z, 420))))
    pat = n.ramp(n.math("SINE", n.math("ADD", n.math("MULTIPLY", x, 150), n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", z, 60)), 1.4))), -.2, .2)
    col = n.mix((.235, .165, .085), (.105, .060, .028), pat)
    col = n.mix(col, (.05, .03, .02), n.ramp(n.noise(g, 7, 5, .7), .52, .72, 0, .7))
    s = n.node("ShaderNodeMixShader", {0: .4, 1: n.node("ShaderNodeBsdfDiffuse", {0: col, "Normal": n.bump(wv, .0015, .8)}).outputs[0], 2: n.node("ShaderNodeBsdfTranslucent", {0: col}).outputs[0]})
    n.out(s)
    V, F = sheet((-.45, -.262, -.22), (.56, 0, 0), (0, 0, .52), 24, 20, lambda a, b: np.stack([0 * a, .006 * np.sin(a * 3.1) * np.sin(b * 3.1), 0 * a], -1))
    mesh("CLOTH", P(V), F, cl, {"g": V}, True, c)
    B = Bag(2)
    for x in (-.30, -.165, -.03):                                    # slats in front of it
        B.box((x, -.272, .035), (.020, .018, .47), .005, grain=2)
    for x, y, z, s in ((-.165, -.293, -.30, 0),):
        pass
    V, F = np.vstack(B.V), np.vstack(B.F)
    mesh("SLATS", P(V), F, wal, {"g": V}, True, c)
    # dial: glass with a scale, lit from inside
    di, n = material("radio_dial")
    g = n.attr("g", "Vector")
    x, y, z = n.sep(n.vec("SUBTRACT", g, (.29, 0, .13)))
    rad = n.math("SQRT", n.math("ADD", n.math("POWER", x, 2), n.math("POWER", n.math("ADD", z, .075), 2)))
    ang = n.math("ARCTAN2", x, n.math("ADD", z, .075))
    arc = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", rad, .125)), .0022, .0012), n.ramp(n.math("ABSOLUTE", ang), .95, .93))
    tick = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", ang, 22))), .16, .08), n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", rad, .135)), .010, .008))
    word = n.math("MULTIPLY", n.ramp(n.noise(n.vec("MULTIPLY", g, (190, 0, 260)), 1, 1, .5), .52, .56), n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", rad, .098)), .008, .006))
    ink = n.math("MAXIMUM", arc, n.math("MAXIMUM", tick, n.math("MULTIPLY", word, .8)))
    needle = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", ang, .32)), .013, .007)
    warm = n.mix((1.0, .50, .14), (1.0, .66, .27), n.ramp(rad, .16, .02))
    col = n.mix(warm, (.05, .02, .005), ink)
    col = n.mix(col, (.25, .01, .004), needle)
    fall = n.ramp(n.math("ADD", n.math("ABSOLUTE", x), n.math("MULTIPLY", n.math("ABSOLUTE", z), .7)), .22, .02, .25, 1)
    e = n.node("ShaderNodeEmission", {0: col, 1: n.math("MULTIPLY", fall, 1.5)})
    gl = n.node("ShaderNodeBsdfGlossy", {0: (1, 1, 1), 1: .06})
    n.out(n.node("ShaderNodeMixShader", {0: .06, 1: e.outputs[0], 2: gl.outputs[0]}))
    di.cycles.emission_sampling = "NONE"
    V, F = sheet((.13, -.278, .01), (.32, 0, 0), (0, 0, .24), 12, 10)
    mesh("DIAL", P(V), F, di, {"g": V}, True, c)
    B = Bag(3)
    for x, z, s in ((.20, -.10, .040), (.375, -.10, .040), (.29, -.235, .052), (-.165, -.285, .022)):
        prof = [(0, .046), (s * .55, .046), (s * .80, .042), (s * .86, .034), (s * .90, .012), (s * 1.06, .008), (s * 1.08, 0)]
        V, F = lathe(spline(prof, 30), 40, lambda a, zz: 1 + .035 * np.sign(np.sin(a * 20)) * (zz > .012) * (zz < .036))
        B.add((V @ rot((1, 0, 0), 90).T, F), P((x, -.292, z)), R)
    B.done("KNOBS", mats.paint("radio_knob", (.060, .032, .018), .28, .5, .1, .5, .0003), c)
    lamp(c, "radio_valves", P((.12, .02, .02)), 7, (1, .50, .17), .05)
    # valves, seen through the broken side
    B = Bag(4)
    for x, y in ((-.02, .06), (.14, .10), (.30, .05)):
        B.lathe(spline([(0, 0), (.030, 0), (.034, .02), (.034, .12), (.022, .15), (.008, .165), (0, .166)], 20), P((x, y, -.32)), R, k=20)
    B.done("VALVES", mats.glow("valve", (1, .36, .08), 3.0), c)


def rope_coil(c, r):
    """old rope under the box"""
    B = Bag(9)
    P = []
    for k in range(6):
        a = np.linspace(0, 2 * np.pi, 50, endpoint=False)
        rr = .245 - .012 * k + .010 * np.sin(a * 2 + k) + r.normal(0, .003)
        P.append(np.stack([1.27 + rr * np.cos(a + .3 * k), 1.20 + rr * 1.1 * np.sin(a + .3 * k), -.62 + .032 + .054 * (k + a / 6.283) + .004 * np.sin(5 * a)], 1))
    P = np.vstack(P + [np.array([(1.45, 1.35, -.30), (1.58, 1.1, -.38), (1.66, .82, -.58), (1.68, .62, -.85), (1.60, .50, -1.10), (1.35, .40, -1.165), (1.05, .42, -1.165)])])
    P = spline(P[::5], 900)
    T = unit(np.gradient(P, axis=0))
    A = unit(np.cross(T, (0, 0, 1.0)))
    U = np.cross(T, A)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for k in range(3):
        f = s / .085 * 2 * np.pi + k * 2 * np.pi / 3
        B.tube(P + .0135 * (np.cos(f)[:, None] * A + np.sin(f)[:, None] * U), .0155, 7)
    B.done("ROPE", mats.paint("shack_rope", (.27, .21, .13), .92, .15, .3, .5, .003), c)


def shack(c, r, seed):
    old_ = weathered("shack_shelf", (.055, .046, .036), (.23, .195, .15), (.21, .14, .08), .5, .8, .3)
    plank = weathered("shack_plank")
    x0, x1, z0, z1 = -1.62, -.72, -.10, .72                          # window
    B = Bag(5 + seed)
    x = -X
    while x < X:
        w = r.uniform(.13, .21)
        g = r.uniform(.002, .016) if r.random() < .7 else r.uniform(.016, .034)
        x2 = min(x + w, X)
        a = r.normal(0, .35)
        if x2 > x0 and x < x1:
            for e, f in ((-Z, z0), (z1, Z)):
                B.box(((x + x2) / 2, D_ + r.uniform(0, .012), (e + f) / 2), (x2 - x, .026, f - e), .003, grain=2)
        else:
            B.box(((x + x2) / 2, D_ + r.uniform(0, .012), 0), (x2 - x, .026, 2 * Z), .003, rot((0, 1, 0), a), grain=2)
        x = x2 + g
    y = .05
    while y < D_:                                                      # left and right wall
        w = r.uniform(.13, .21)
        y2 = min(y + w, D_)
        for s in (-1, 1):
            B.box((s * (X - .035 + r.uniform(0, .01)), (y + y2) / 2, 0), (.026, y2 - y, 2 * Z - .01), .003, rot((1, 0, 0), r.normal(0, .3)), grain=2)
        y = y2 + r.uniform(.001, .010)
    for z in (-.62, .86):                                             # rails and posts
        B.box((0, D_ - .045, z), (2 * X - .08, .06, .10), .006)
        for s in (-1, 1):
            B.box((s * (X - .075), D_ / 2, z), (.05, D_ - .1, .10), .006, grain=1)
    for x in (-X + .10, X - .10):
        B.box((x, D_ - .07, 0), (.11, .11, 2 * Z - .01), .008, grain=2)
    y = .04
    while y < D_:                                                      # roof
        w = r.uniform(.15, .22)
        B.box((0, y + w / 2, Z - .02), (2 * X - .01, w - .006, .026), .003)
        y += w
    for x in (-1.45, -.35, .8, 1.75):
        B.box((x, D_ / 2 + .02, Z - .095), (.075, D_ - .05, .12), .006, grain=1)
    for a, b, e, f, g in ((x0 - .03, x0 + .03, z0 - .04, z1 + .04, 2), (x1 - .03, x1 + .03, z0 - .04, z1 + .04, 2), (x0, x1, z0 - .05, z0 + .01, 0), (x0, x1, z1 - .01, z1 + .05, 0), ((x0 + x1) / 2 - .016, (x0 + x1) / 2 + .016, z0, z1, 2), (x0, x1, .30, .33, 0)):
        B.box(((a + b) / 2, D_ - .02, (e + f) / 2), (b - a, .05, f - e), .004, grain=g)
    B.done("PLANKS", plank, c)
    # outside: storm over the sea
    out, n = material("storm")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.sep(co)
    cl = n.noise(n.vec("MULTIPLY", co, (1, 1, 2.4)), 1.5, 7, .62, .6)
    sky = n.mix((.10, .125, .15), (.66, .76, .82), n.ramp(cl, .36, .68))
    sea = n.mix((.035, .055, .060), (.36, .44, .45), n.ramp(n.noise(n.vec("MULTIPLY", co, (3, 1, 22)), 1, 5, .7), .52, .72))
    n.out(n.node("ShaderNodeEmission", {0: n.mix(sea, sky, n.ramp(z, .005, .012)), 1: 1.9}))
    out.cycles.emission_sampling = "NONE"
    V, F = quad((-X, D_ + .5, -Z), (X, D_ + .5, -Z), (X, D_ + .5, Z), (-X, D_ + .5, Z))
    mesh("STORM", V, F, out, None, False, c)
    cold = (.78, .90, 1.0)
    mid = np.array([(x0 + x1) / 2, D_ - .10, (z0 + z1) / 2])
    lamp(c, "storm_window", mid, 70, cold, (x1 - x0, z1 - z0), "AREA", mid + (.60, -1, -.22))
    lamp(c, "storm_roof", (-.55, .42, Z - .05), 150, cold, (1.3, .75), "AREA", (.15, 1.05, -.6), spread=130)
    way = unit((-.42, -1, -.42))
    lamp(c, "storm_gaps", (.55, D_ + .30, .25), 330, cold, (2.9, 1.7), "AREA", np.array([.55, D_ + .30, .25]) + way, spread=14)
    # sand on the floor
    sand = soil("shack_sand", (.33, .27, .19), (.16, .125, .085), (.46, .40, .30), .95, .0, .003)
    V, F = sheet((-X, .005, -Z), (2 * X, 0, 0), (0, D_, 0), 150, 100)
    V[:, 2] += .018 + .030 * vnoise(V * (1, 1, 0), 1.3, 3, 3) + .010 * np.sin(V[:, 1] * 38 + 5 * vnoise(V * (1, 1, 0), 1.2, 5, 2)) * (.5 + .5 * vnoise(V * (1, 1, 0), .8, 8, 1))
    V[:, 2] = np.maximum(V[:, 2], -Z + .001)
    mesh("SAND", V, F, sand, None, True, c)
    # things on the walls: glass floats in a net, an oar, a coil, tools
    fl, n = material("float_glass")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    n.out(n.principled(Base_Color=(.05, .19, .15), Roughness=.08, Transmission_Weight=.55, IOR=1.3, Coat_Weight=.5, Normal=n.bump(n.noise(co, 14, 3, .5), .004, .6)))
    B, G = Bag(11), Bag(12)
    for x, y, z, s in ((.10, D_ - .22, .52, .125), (.34, D_ - .19, .34, .105), (.03, D_ - .17, .27, .090), (.27, D_ - .20, .60, .085)):
        V, F = pebble(3, 22, (1, 1, 1), .02)
        G.add((V * s, F), (x, y, z))
        for k in range(7):
            a = np.linspace(0, 2 * np.pi, 30)
            ax = unit(r.normal(0, 1, 3))
            u = unit(np.cross(ax, (.3, .5, .8)))
            v = np.cross(ax, u)
            h = r.uniform(-.55, .55)
            q = np.sqrt(1 - h * h)
            B.tube(np.array([x, y, z]) + s * 1.03 * (h * ax + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)), .0045, 5)
        B.tube(spline([(x, y, z + s), (x * .7 + .06, D_ - .12, .75), (.14, D_ - .09, .88)], 14), .0055, 6)
    G.done("FLOATS", fl, c)
    B.done("NET", mats.paint("shack_net", (.20, .17, .11), .9, .2, .1, .4, .002), c)
    B = Bag(13)
    B.tube(spline([(1.55, D_ - .16, -1.12), (1.62, D_ - .14, -.2), (1.68, D_ - .10, .62)], 30), .024, 12)
    V, F = slab(.17, .62, .030, 9, .01, 4)
    B.add((V @ rot((1, 0, 0), 90).T, F), (1.70, D_ - .09, .80), rot((0, 1, 0), 5))
    B.done("OAR", mats.wood("shack_oar", (.07, .045, .025), (.26, .18, .10), .6, dust=.1, wear=.8), c)
    B = Bag(14)
    for x, h in ((-.52, .34), (-.38, .26), (-.26, .30)):              # tools on the rail
        B.box((x, D_ - .09, .86 - .06 - h / 2), (.022, .012, h), .003, rot((0, 1, 0), r.normal(0, 3)))
        B.box((x, D_ - .09, .86 - .06 - h), (.075, .016, .05), .006, rot((0, 1, 0), r.normal(0, 3)))
    B.done("TOOLS", mats.metal("shack_iron", (.30, .27, .24), .5, (.10, .045, .02), .8, rust=.9), c)
    # left wall: an old net with corks, a shelf with tins and shells, a lantern, a fish box
    net = mats.paint("shack_oldnet", (.115, .125, .10), .9, .2, .1, .5, .002)
    B, K = Bag(21), Bag(22)
    xw = -X + .075
    P, s_, t_ = drape((xw, .30, .84), (xw, 1.95, .80), .62, .22, 45, 17)
    P[..., 0] += .025 + .035 * np.sin(s_ * 23 + 2 * t_) * t_ + .02 * vnoise(np.stack([s_ * 6, t_ * 4, 0 * s_], -1), 1, 3, 2)
    P[..., 1] += .05 * np.sin(s_ * 9) * t_
    for i in range(44):                                              # meshes run slanting
        for g in (1, -1):
            j = np.arange(17)
            k = np.clip(i + g * j // 1, 0, 44)
            if (i + g * 16 < -14) or (i + g * 16 > 58):
                continue
            B.tube(P[k, j], .0028, 4)
    for k in (0, 16):
        B.tube(P[:, k], .0065, 6)
    for i in range(1, 44, 4):
        V, F = pebble(int(i), 9, (.7, 1.25, .7), .08)
        K.add((V * .030, F), P[i, 0] + (.012, 0, .004))
    B.done("OLD_NET", net, c)
    K.done("CORKS", mats.paint("shack_cork", (.33, .20, .105), .85, .2, .3, .6, .003), c)
    B = Bag(23)
    B.box((-X + .17, 1.62, -.20), (.24, 1.25, .030), .005, grain=1)
    for y in (1.12, 2.12):
        B.box((-X + .15, y, -.275), (.19, .030, .12), .004)
    for z in (-1.04, -.93, -.82):                                    # fish box against the wall
        B.box((-X + .22, 1.72, z), (.020, .72, .095), .004, rot((0, 1, 0), 9), grain=1)
    B.box((-X + .18, 1.37, -.93), (.18, .022, .34), .004)
    B.box((-X + .18, 2.07, -.93), (.18, .022, .34), .004)
    B.done("SHELF", old_, c)
    T, G2 = Bag(24), Bag(25)
    y = 1.08
    while y < 2.18:
        s = r.uniform(.036, .062)
        h = s * r.uniform(1.6, 2.9)
        y += s
        prof = [(0, 0), (s, 0), (s * 1.02, .004), (s, .008)] + [(s * (1 + .010 * (q % 2)), h * (.25 + .05 * q)) for q in range(11)] + [(s, h - .008), (s * 1.03, h - .003), (s * 1.02, h), (s * .97, h), (s * .95, h - .006), (0, h - .007)]
        T.lathe(prof, (-X + .17 + r.normal(0, .02), y, -.184), rz(r.uniform(0, 360)), k=30)
        y += s + r.uniform(.012, .09)
    T.done("TINS", mats.metal("shack_tin", (.42, .40, .36), .42, (.13, .065, .030), .6, rust=.95), c)
    B = Bag(26)                                                      # storm lantern on a nail
    p = np.array([-X + .19, 2.22, .20])
    B.lathe(spline([(0, 0), (.070, 0), (.074, .012), (.070, .05), (.045, .062), (.040, .075)], 24), p, k=28)
    B.lathe(spline([(.034, .215), (.050, .222), (.054, .240), (.030, .262), (.024, .29), (.030, .296), (.0, .302)], 24), p, k=28)
    for a in (60, 240):
        o = rz(a) @ (.066, 0, 0)
        B.tube(spline([p + o + (0, 0, .04), p + o * 1.25 + (0, 0, .13), p + o * .8 + (0, 0, .23)], 14), .0050, 7)
    B.tube(spline([p + (0, -.05, .25), p + (0, -.03, .36), p + (0, .03, .36), p + (0, .05, .25)], 18), .0035, 6)
    B.done("LANTERN", mats.metal("shack_lantern", (.12, .15, .13), .45, (.12, .055, .026), .6, rust=.8), c)
    B = Bag(27)
    B.lathe(spline([(.040, .070), (.056, .11), (.058, .15), (.046, .19), (.036, .216)], 20), p, k=28)
    B.done("CHIMNEY_GLASS", mats.glass("shack_glass", (.95, .97, .94), .05, .5), c).visible_shadow = False
    st = protos("shack_shells", [pebble(i, 9, (1, r.uniform(.6, 1), .5), .3) for i in range(6)], stone("shack_shell", (.50, .45, .37), (.22, .16, .11), .5, obj=False, scale=10))
    n_ = 420
    P = np.stack([r.uniform(-X, X, n_), r.uniform(.03, D_ - .1, n_), np.full(n_, -Z + .03)], 1)
    scatter("SHELLS", P, rand_rot(r, n_, 60), .006 + .030 * r.random(n_) ** 4, r.integers(0, 6, n_), st, c)
