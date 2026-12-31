"""Deep sea: a big angler hangs before its screen in the cabin of a wreck, her own lure is the desk lamp. Body from angler_build.py.
Water without volume: sea() takes light away with the distance behind the glass, the glow round the lure is a soft disc."""
import numpy as np

from wall import mats, parts, screen
from wall.bl import CACHE, Bag, N, bpy, coll, lamp, lathe, material, mesh, quad, rbox, rot, rz, scatter, quats, sheet, spline, unit, vnoise

X, Z = 2.121, 1.193
D = 3.6
DESK = -.47
FRONT = -2.6


def sea(m, far=(.40, .62, .72), glow=(.0022, .0068, .0088)):
    """the water between the glass and this surface: dims and tints. Call after the material is finished"""
    n = N(m)
    out = [x for x in n.nt.nodes if x.type == "OUTPUT_MATERIAL"][0]
    s = out.inputs[0].links[0].from_socket
    y = n.math("MAXIMUM", n.math("ADD", n.sep(n.node("ShaderNodeNewGeometry").outputs["Position"])[1], -FRONT), 0)
    f = n.math("SUBTRACT", 1, n.math("EXPONENT", n.math("MULTIPLY", y, -.26)))
    e = n.node("ShaderNodeEmission", {0: glow, 1: 1.0})
    mx = n.node("ShaderNodeMixShader", {0: f, 1: s, 2: e.outputs[0]})
    n.nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def skin():
    m, n = material("ANGLER_SKIN")
    a = n.attr("a", "Vector")
    ins, hol, wart = n.sep(a)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    b, d = n.noise(co, 5, 5, .65), n.noise(co, 60, 5, .7)
    c = n.mix((.082, .052, .040), (.034, .025, .024), b)
    c = n.mix(c, (.120, .078, .060), n.math("MULTIPLY", n.ramp(d, .50, .80), .55))
    c = n.mix(c, (.150, .100, .078), n.math("MULTIPLY", wart, .55))
    c = n.mix(c, (.012, .008, .007), n.math("MULTIPLY", hol, .7))
    c = n.mix(c, (.130, .032, .028), ins)
    v = n.voro(co, 130, "DISTANCE_TO_EDGE")
    h = n.math("ADD", n.math("MULTIPLY", d, .8), n.math("MULTIPLY", n.ramp(v, 0, .25), .5))
    r = n.ramp(d, .25, .75, .27, .50)
    p = n.principled(Base_Color=c, Roughness=r, Coat_Weight=.55, Coat_Roughness=.16, Subsurface_Weight=.06, Subsurface_Radius=(.02, .006, .004), Normal=n.bump(h, .0014, .7))
    n.out(p)
    return sea(m)


def fin_mat():
    m, n = material("ANGLER_FIN")
    ph, u, _ = n.sep(n.attr("a", "Vector"))
    ray = n.ramp(ph, .35, .05)
    c = n.mix((.050, .030, .026), (.030, .019, .016), ray)
    p = n.principled(Base_Color=c, Roughness=.35, Coat_Weight=.4)
    t = n.node("ShaderNodeBsdfTranslucent", {0: (.20, .105, .08)})
    a = n.node("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.math("SUBTRACT", 1, ray), .55), 1: p.outputs[0], 2: t.outputs[0]})
    tr = n.node("ShaderNodeBsdfTransparent", {0: (.8, .75, .72)})
    n.out(n.node("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.math("SUBTRACT", 1, ray), n.ramp(u, .3, 1, .12, .5)), 1: a.outputs[0], 2: tr.outputs[0]}))
    return sea(m)


def fish(c, seed, colour):
    d = np.load(f"{CACHE}/angler.npz")
    sk, fm = skin(), fin_mat()
    mesh("ANGLER", d["V"], d["F"], sk, {"a": d["A"]}, True, c)
    mesh("ANGLER_FINS", d["fV"], d["fF"], fm, {"a": d["fA"]}, True, c)
    m, n = material("TEETH")
    u = n.attr("u")
    n.out(n.principled(Base_Color=n.mix((.30, .22, .14), (.62, .62, .56), n.ramp(u, 0, .5)), Roughness=.10, Transmission_Weight=.45, IOR=1.45, Subsurface_Weight=.5, Subsurface_Radius=(.01, .009, .007), Coat_Weight=1.0, Coat_Roughness=.04))
    mesh("TEETH", d["tV"], d["tF"], sea(m), {"u": d["tU"]}, True, c)
    mesh("ROD", d["rV"], d["rF"], sk, {"a": np.zeros((len(d["rV"]), 3))}, True, c)
    # the lure: skin that glows from within
    m, n = material("LURE")
    lw = n.node("ShaderNodeLayerWeight", {0: .35}).outputs[1]
    n.out(n.node("ShaderNodeEmission", {0: n.mix(tuple(np.array(colour) * 1.0), (.95, 1.0, .92), n.ramp(lw, .5, .0)), 1: n.ramp(lw, .0, 1.0, 16, 3.5)}))
    m.cycles.emission_sampling = "NONE"
    o = mesh("LURE", d["eV"], d["eF"], m, None, True, c)
    o.visible_shadow = False
    m, n = material("LURE_THREADS")
    n.out(n.node("ShaderNodeEmission", {0: colour, 1: 1.1}))
    m.cycles.emission_sampling = "NONE"
    mesh("LURE_THREADS", d["lV"], d["lF"], m, None, True, c).visible_shadow = False
    # eyes
    m, n = material("ANGLER_EYE")
    n.out(n.principled(Base_Color=(.012, .018, .026), Roughness=.05, Coat_Weight=1.0))
    g = np.linspace(-np.pi / 2, np.pi / 2, 14)
    V, F = lathe(np.c_[np.cos(g), np.sin(g)], 20)
    for e in d["eyes"]:
        mesh("EYE", V * .0245 + e, F, sea(m) if e is d["eyes"][0] else m, None, True, c)
    # the male
    m, n = material("MALE")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    n.out(n.principled(Base_Color=n.mix((.085, .048, .032), (.035, .020, .015), n.noise(co, 60, 4, .6)), Roughness=.32, Coat_Weight=.5, Subsurface_Weight=.2, Subsurface_Radius=(.01, .004, .002)))
    mesh("MALE", d["mV"], d["mF"], sea(m), None, True, c)
    mesh("MALE_FINS", d["mfV"], d["mfF"], fm, {"a": d["mfA"]}, True, c)
    em = mats.paint("MALE_EYE", (.01, .012, .015), .06, .6, 0, 0)
    for e in d["meye"]:
        mesh("EYE", V * .0062 + e, F, em, None, True, c)
    return d["lure"]


def halo(c, at, r, col, k, name, flat=1.0):
    """glow of the water round a light: soft disc that looks at the camera"""
    m, n = material(name)
    p = n.attr("p", "Vector")
    q = n.vec("LENGTH", p, out="Value")
    f = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1, q, clamp=True), 2.0), n.math("DIVIDE", .05, n.math("ADD", n.math("POWER", q, 1.25), .035)))
    f = n.math("MULTIPLY", f, n.node("ShaderNodeLightPath").outputs[0])
    e, t = n.node("ShaderNodeEmission", {0: col, 1: n.math("MULTIPLY", f, k)}), n.node("ShaderNodeBsdfTransparent")
    n.out(n.node("ShaderNodeAddShader", {0: e.outputs[0], 1: t.outputs[0]}))
    m.cycles.emission_sampling = "NONE"
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    V = np.vstack([[0, 0, 0], np.stack([np.cos(a), 0 * a, np.sin(a)], 1)])
    F = np.array([(0, i + 1, (i + 1) % 48 + 1) for i in range(48)])
    o = mesh(name, V * r * (1, 1, flat) + np.asarray(at, float), F, m, {"p": V}, True, c)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def rust_mat(name="SHIPSTEEL", wet=False):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    a, b, d = n.noise(co, 2.2, 7, .7), n.noise(co, 12, 7, .72), n.noise(co, 70, 4, .7)
    tone = n.attr("tone")
    c = n.curve(n.math("ADD", n.math("MULTIPLY", a, .55), n.math("MULTIPLY", b, .5)), [(.30, (.020, .016, .014)), (.46, (.085, .034, .014)), (.56, (.150, .062, .022)), (.66, (.060, .050, .040)), (.80, (.17, .16, .13))])
    c = n.mix(c, (.12, .15, .135), n.math("MULTIPLY", n.ramp(n.noise(co, 1.3, 5, .6), .54, .66), n.ramp(b, .42, .52)))      # rest of old paint
    dn = n.ramp(n.sep(n.node("ShaderNodeNewGeometry").outputs["Normal"])[2], .3, .9)
    c = n.mix(c, (.12, .11, .09), n.math("MULTIPLY", dn, .85))
    c = n.mix(c, n.mix((.6, .6, .6), (1.3, 1.3, 1.3), tone), 1, "MULTIPLY")
    h = n.math("ADD", b, n.math("MULTIPLY", d, .35))
    n.out(n.principled(Base_Color=c, Roughness=.75, Specular_IOR_Level=.3, Normal=n.bump(h, .012, .8)))
    return sea(m)


def growth(c, seed):
    """rust icicles, tube worms, sponges, brittle stars"""
    r = np.random.default_rng(80 + seed)
    b = Bag(81)
    for i in range(70):
        x, y = r.uniform(-X + .05, X - .05), r.uniform(.3, D - .1)
        L = min(r.lognormal(-1.75, .55), .62)
        if abs(x + .3) < .9 and y < 1.9:
            L *= .45
        u = np.linspace(0, 1, 14)
        P = np.stack([x + .02 * np.cumsum(r.normal(0, .3, 14)), y + .02 * np.cumsum(r.normal(0, .3, 14)), Z - .02 - u * L], 1)
        P[:, 0] = np.clip(P[:, 0], -X + .03, X - .03)
        b.tube(P, (.026 * (1 - u) ** .8 + .004) * (1 + .35 * np.sin(u * 40 + i)) * r.uniform(.6, 1.3), 9)
    b.done("RUSTICLES", bpy.data.materials["SHIPSTEEL"], c)
    w, crown = Bag(82), Bag(83)
    m = sea(mats.paint("WORMTUBE", (.36, .32, .26), .7, .3, .2, .3, .001))
    for gx, gy, gz, n_ in ((-1.75, 2.6, -Z, 16), (1.80, 2.75, -Z, 13), (1.95, 1.0, -Z, 8), (.35, 3.2, -Z, 9)):
        for i in range(n_):
            q = np.array([gx + r.normal(0, .10), gy + r.normal(0, .10), gz])
            q[0] = np.clip(q[0], -X + .04, X - .04)
            L = r.uniform(.15, .52)
            u = np.linspace(0, 1, 12)[:, None]
            P = q + np.array([r.normal(0, .12), r.normal(0, .12), 1]) * L * u + np.cumsum(r.normal(0, .006, (12, 3)), 0)
            P[:, 0] = np.clip(P[:, 0], -X + .03, X - .03)
            k = r.uniform(.8, 1.35)
            w.tube(P, np.linspace(.010, .016, 12) * k * (1 + .10 * np.sin(np.arange(12) * 2.1)), 10)
            if r.random() < .82:                                    # crown of feathers, open or half drawn in
                open_, m_ = r.uniform(.35, 1.0), 26
                up = unit(P[-1] - P[-3])
                e1 = unit(np.cross(up, (.3, 1, .2)))
                e2 = np.cross(up, e1)
                for f in range(m_):
                    a = f / m_ * 6.283 + r.normal(0, .08)
                    o = np.cos(a) * e1 + np.sin(a) * e2
                    s = np.linspace(0, 1, 7)[:, None]
                    ln = .075 * k * r.uniform(.8, 1.1)
                    R_ = P[-1] + o * .011 * k + up * ln * (s - .42 * open_ * s ** 2.4) + o * ln * open_ * (.75 * s ** 1.5) + np.cumsum(r.normal(0, .0009, (7, 3)), 0)
                    crown.tube(R_, np.array([.0024, .0034, .0040, .0040, .0034, .0024, .0008]) * k, 5)
    w.done("WORMTUBES", m, c)
    m, n = material("CROWNS")
    col = n.mix((.42, .055, .035), (.62, .30, .20), n.attr("tone"))
    n.out(n.node("ShaderNodeMixShader", {0: .45, 1: n.principled(Base_Color=col, Roughness=.35).outputs[0], 2: n.node("ShaderNodeBsdfTranslucent", {0: col}).outputs[0]}))
    crown.done("CROWNS", sea(m), c)


def build(t, q="draft", seed=0):
    c = coll(f"angler_{seed}")
    r = np.random.default_rng(300 + seed)
    steel = rust_mat()
    # ---- cabin of riveted plates
    b, rv = Bag(1), Bag(2)

    def wall(o, u, w0, nx, nz, z0=-Z, z1=Z):
        u = np.asarray(u, float)
        nrm = np.array([u[1], -u[0], 0])
        R = np.stack([u, -nrm, (0, 0, 1)], 1)
        P = lambda a, d, z: np.asarray(o, float) + u * a + nrm * d + np.array([0, 0, z])
        pw, ph = w0 / nx, (z1 - z0) / nz
        for i in range(nx):
            for j in range(nz):
                V, F = sheet((-pw / 2 - .02, 0, -ph / 2), (pw + .04, 0, 0), (0, 0, ph + .02), 16, 14,
                             lambda s, v: np.stack([0 * s, -.004 * ((i + j) % 2) - .010 * np.sin(np.pi * s) * np.sin(np.pi * v) * r.uniform(-.8, 1) - .004 * vnoise(np.stack([s * 4 + i * 7, v * 4 + j * 9, s * 0], -1), 1, 3, 2), 0 * s], -1))
                b.add((V, F), P((i + .5) * pw, .002, z0 + (j + .5) * ph), R)
                g = np.linspace(0, np.pi / 2, 5)
                cap = lathe(np.c_[.011 * np.cos(g), .008 * np.sin(g)], 9)
                Rr = R @ rot((1, 0, 0), 90)
                for k in np.arange(.05, pw, .085):
                    rv.add(cap, P(i * pw + k, .008, z0 + j * ph + .022), Rr)
                for k in np.arange(.06, ph, .085):
                    rv.add(cap, P(i * pw + .012, .008, z0 + j * ph + k), Rr)
        for i in range(1, nx):                                      # frames of the ship
            if i % 2:
                b.box(P(i * pw + .05, .05, (z0 + z1) / 2), (.014, .10, z1 - z0), .003, R)
                b.box(P(i * pw + .05, .10, (z0 + z1) / 2), (.07, .012, z1 - z0), .003, R)
    wall((-X, .05, 0), (0, 1, 0), D - .05, 3, 2)
    wall((X, D, 0), (0, -1, 0), D - .05, 3, 2)
    # back wall with a torn hole: plates only where the hole is not
    hole = np.array([-1.02, .36])
    s_, v_ = np.meshgrid(np.linspace(-X, X, 520), np.linspace(-Z, Z, 300), indexing="ij")
    P = np.stack([s_, D + .006 * vnoise(np.stack([s_ * 2, v_ * 2, 0 * s_], -1), 1, 5, 2), v_], -1)
    e = np.hypot((s_ - hole[0]) / 1.25, v_ - hole[1])
    ang = np.arctan2(v_ - hole[1], s_ - hole[0])
    edge = .40 + .09 * np.sin(3 * ang + 1) + .06 * np.sin(7 * ang) + .05 * vnoise(np.stack([np.cos(ang) * 3, np.sin(ang) * 3, 0 * ang], -1), 2, 7, 3)
    P[..., 1] -= .16 * np.exp(-np.maximum(e - edge, 0) / .07) * (.5 + .5 * np.sin(5 * ang + 2))     # edges bent inwards
    I, K = np.meshgrid(np.arange(519), np.arange(299), indexing="ij")
    F = np.stack([I * 300 + K, (I + 1) * 300 + K, (I + 1) * 300 + K + 1, I * 300 + K + 1], -1).reshape(-1, 4)
    F = F[(e > edge).reshape(-1)[F].all(1)]
    rim = np.zeros(e.size, int)                                     # corners that lost a plate lie on the rim: pull them onto its line, or the hole has stairs
    np.add.at(rim, F.reshape(-1), 1)
    rim = ((rim > 0) & (rim < 4)).reshape(e.shape) & (e < edge + .05)
    P[..., 0] = np.where(rim, hole[0] + (s_ - hole[0]) * edge / e, P[..., 0])
    P[..., 2] = np.where(rim, hole[1] + (v_ - hole[1]) * edge / e, P[..., 2])
    b.add((P.reshape(-1, 3), F))
    for x in (-1.85, -.12, .62, 1.36):
        b.box((x, D - .05, 0), (.014, .10, 2 * Z), .003)
        b.box((x, D - .10, 0), (.07, .012, 2 * Z), .003)
        g = np.linspace(0, np.pi / 2, 5)
        cap = lathe(np.c_[.011 * np.cos(g), .008 * np.sin(g)], 9)
        for z in np.arange(-Z + .05, Z, .085):
            rv.add(cap, (x + .075, D - .010, z), rot((1, 0, 0), 90))
    # ceiling, beams, pipes
    b.add(sheet((-X, 0, Z - .002), (0, D, 0), (2 * X, 0, 0), 30, 30, lambda s, v: np.stack([0 * s, 0 * s, -.012 * np.abs(vnoise(np.stack([s * 5, v * 6, 0 * s], -1), 1, 6, 3))], -1)))
    for y in (.75, 1.75, 2.75):
        b.box((0, y, Z - .06), (2 * X, .014, .12), .003)
        b.box((0, y, Z - .12), (2 * X, .08, .012), .003)
    for (y, z, rad) in ((D - .24, .86, .045), (D - .22, .72, .024), (D - .20, .66, .016)):
        b.tube(np.array([(x, y, z + .008 * np.sin(x * 2)) for x in np.linspace(-X, X, 30)]), rad, 14)
        for x in np.arange(-1.7, 2, .85):
            b.tube(np.array([(x, y, z), (x + .05, y, z)]), rad * 1.45, 14)
    b.done("CABIN", steel, c)
    rv.done("RIVETS", steel, c)
    # ---- mud
    m, n = material("SILT")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    a = n.noise(co, 9, 6, .65)
    n.out(n.principled(Base_Color=n.mix((.10, .092, .075), (.20, .185, .15), a), Roughness=.9, Specular_IOR_Level=.2, Normal=n.bump(n.math("ADD", a, n.math("MULTIPLY", n.noise(co, 80, 4, .7), .4)), .012, .7)))
    mud = lambda x, y: -Z + .06 + .05 * vnoise(np.stack([x * 1.3, y * 1.3, 0 * x], -1), 1, 8, 4) + .13 * np.exp(-((x - 1.9) / .5) ** 2) * (y / D) + .16 * np.exp(-((x + 1.9) / .6) ** 2) * (y / D)
    xx, yy = np.meshgrid(np.linspace(-X, X, 160), np.linspace(0, D, 130), indexing="ij")
    zz = np.maximum(mud(xx, yy), -Z + .004)
    k = np.clip(yy / .34, 0, 1)
    zz = -Z + .002 + (zz + Z) * (.02 + .98 * k * k * (3 - 2 * k))       # runs out flat towards the glass, no cut edge
    I, K = np.meshgrid(np.arange(159), np.arange(129), indexing="ij")
    mesh("MUD", np.stack([xx, yy, zz], -1).reshape(-1, 3), np.stack([I * 130 + K, (I + 1) * 130 + K, (I + 1) * 130 + K + 1, I * 130 + K + 1], -1).reshape(-1, 4), sea(m), None, True, c)
    # ---- table of the cabin
    b = Bag(5)
    dx, dy = 1.02, 1.30
    b.box((dx, dy, DESK - .012), (1.42, .92, .024), .006)
    for x in (-.71, .71):
        b.box((dx + x, dy, DESK - .03), (.02, .92, .06), .004)
    for y in (-.46, .46):
        b.box((dx, dy + y, DESK - .03), (1.42, .02, .06), .004)
    b.tube(np.array([(dx + .1, dy, DESK), (dx + .1, dy, -Z + .02)]), .055, 20)
    b.tube(np.array([(dx + .1, dy, DESK - .05), (dx + .1, dy, DESK - .02)]), .12, 20)
    b.done("TABLE", steel, c)
    # ---- laptop: two pieces of ship's plate with a porthole frame
    L = parts.Laptop(c, (.80, 1.30, DESK + .003), -54, .58, 15, 34 + seed, t, .030)
    laptop_plate(c, L)
    colour = {0: (.62, 1.0, .82), 1: (.55, .85, 1.0), 2: (.90, 1.0, .66), 3: (.60, 1.0, .92)}[seed % 4]
    lure = fish(c, seed, colour)
    lamp(c, "LUREFLAME", lure, 40, colour, .030)
    halo(c, lure + np.array([0, -.10, 0]), .95, colour, .36, "HALO")
    halo(c, (-.42, 2.35, .06), 1.68, (.16, .50, .52), .42, "HAZE", .67)          # water behind her that the lure lights up: she stands dark against it
    lamp(c, "RIM", (-1.25, D - .55, 1.0), 85, (.38, .70, .95), .8, "AREA", (-.60, 1.3, .15))
    lamp(c, "SCATTER", (-1.05, .10, -.05), 9, (.42, .85, .80), 1.0, "AREA", (-.62, 1.35, .02), 130).visible_glossy = False       # light of the lure that the water sends back: the flank does not drown
    lamp(c, "HATCH", (1.30, 1.55, 1.02), 9, (.40, .74, .92), .22, "AREA", (1.18, 1.52, DESK), 70)         # hatch over the table
    # ---- outside: black water, far away the lamps of others
    mesh("ABYSS", *quad((-X, D + 1.5, -Z), (X, D + 1.5, -Z), (X, D + 1.5, Z), (-X, D + 1.5, Z)), mats.glow("ABYSS", (.0012, .0032, .0050)), None, False, c)
    for i, (x, z, k) in enumerate(((-1.62, .72, .5), (-1.05, .36, .8), (-1.38, .14, .35), (-.86, .62, .3))):
        halo(c, (x * 1.02, D + .3 + .2 * i, z), .16 * (.6 + k), (.55, .9, .85), 1.7 * k, f"FARLURE{i}")
    growth(c, seed)
    snow(c, r)
    things(c, steel, seed)
    return c


def snow(c, r):
    kinds = bpy.data.collections.get("FLAKES") or bpy.data.collections.new("FLAKES")
    if not len(kinds.objects):
        m, n = material("FLAKE")
        n.out(n.node("ShaderNodeAddShader", {0: n.node("ShaderNodeBsdfDiffuse", {0: (.55, .56, .52)}).outputs[0], 1: n.node("ShaderNodeBsdfTranslucent", {0: (.5, .52, .5)}).outputs[0]}))
        sea(m)
        q = np.random.default_rng(1)
        for i in range(5):
            g = np.linspace(-np.pi / 2, np.pi / 2, 5)
            V, F = lathe(np.c_[np.cos(g), np.sin(g)], 7)
            V = V * q.uniform(.35, 1, (1, 3)) + q.normal(0, .22, V.shape)
            mesh(f"FLAKE{i}", V, F, m, None, True, kinds)
    n = 1500
    P = np.stack([r.uniform(-X + .02, X - .02, n), r.uniform(.03, D, n) ** 1.0, r.uniform(-Z + .1, Z - .03, n)], 1)
    q = r.normal(0, 1, (n, 4))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    scatter("SNOW", P, q, np.clip(r.lognormal(np.log(.0021), .45, n), .001, .0065), r.integers(0, 5, n), kinds, c)


def laptop_plate(c, L):
    plate = sea(mats.metal("PLATE", (.24, .22, .19), .42, (.10, .045, .018), .75, .1, rust=.75))
    brass = sea(mats.metal("SHIPBRASS", (.52, .38, .16), .28, (.05, .10, .075), .75, .05))
    b, k, l, rv, kl = Bag(20), Bag(21), Bag(22), Bag(23), Bag(26)
    W, Dp, H = L.W, L.D, L.h + 2 * L.border
    RL = L.lidR()
    b.box(L.P((0, 0, L.base / 2)), (W, Dp, L.base), .004, L.R)
    l.box(L.L((0, H / 2, 0)), (W, H, .012), .004, RL)
    for y in (L.border * .5, H - L.border * .5):
        kl.box(L.L((0, y, .011)), (W - .004, L.border * .86, .014), .005, RL)
    for x in (-1, 1):
        kl.box(L.L((x * (W / 2 - L.border / 2), H / 2, .011)), (L.border * .86, H - L.border, .014), .005, RL)
    g = np.linspace(0, np.pi / 2, 5)
    cap = lathe(np.c_[.0065 * np.cos(g), .005 * np.sin(g)], 10)
    Rt = RL
    for x in np.linspace(-W / 2 + .015, W / 2 - .015, 9):
        for y in (L.border * .5, H - L.border * .5):
            rv.add(cap, L.L((x, y, .0175)), Rt)
    for y in np.linspace(.08, H - .08, 5):
        for x in (-1, 1):
            rv.add(cap, L.L((x * (W / 2 - .015), y, .0175)), Rt)
    for x in (-1, 1):
        k.tube(np.array([L.P((x * W * .3 - .06, Dp / 2 - .010, L.base + .008)), L.P((x * W * .3 + .06, Dp / 2 - .010, L.base + .008))]), .010, 12)
    b.done("LAPTOP_BASE", plate, c)
    L.on_lid(l.done("LAPTOP_LID", plate, c))
    L.on_lid(rv.done("LAPTOP_RIVETS", brass, c))
    k.done("LAPTOP_FRAME", brass, c)
    L.on_lid(kl.done("LID_FRAME", brass, c))                         # what sits on the lid has to go down with it
    L.screen(.012, "mountains" if L.seed == 34 else None, 2.4, (.85, 1.0, 1.0))
    kb = Bag(24)
    for (x, y, w, d) in L.keys(4, 10):                               # keys: valve buttons of brass, some green
        s = min(w, d) * .5
        kb.lathe([(0, 0), (s, 0), (s, .007), (s * .82, .0095), (0, .0085)], L.P((x, y, L.base)), L.R, k=16)
    kb.done("KEYS", brass, c)
    L.shut()


def things(c, steel, seed):
    r = np.random.default_rng(90 + seed)
    own = dict(cloth=(.022, .016, .016), skin=(.035, .024, .020), ground=(.045, .030, .026), eyes=(.55, .9, .7))
    at = np.array([1.24, 1.62, DESK + .035])
    parts.dolls(c, at, -25, 5, .15, (1.0, -.10, 0), own, seed + 2)
    for ob in list(c.objects):
        if ob.name.startswith("DOLL") and ob.data.materials and not ob.data.materials[0].get("sea"):
            sea(ob.data.materials[0])
            ob.data.materials[0]["sea"] = 1
    th = Bag(91)
    x = 0
    for i in range(5):
        h = .15 * (.42 + .58 * (i / 4) ** 1.1)
        x += h * .36
        th.tube(np.array([at + np.array([x, -.10 * x, 0]), at + np.array([x + r.normal(0, .004), -.10 * x, -.036])]), .0012, 5)
        x += h * .36
    th.done("THREADS", sea(mats.paint("THREAD", (.4, .36, .28), .8)), c)
    # a bunk in the back, a lantern on a hook, a boot, bottles in the mud
    b, g, bt = Bag(92), Bag(93), Bag(94)
    y0 = D - .50
    for x in (.70, 2.02):
        for y in (y0 - .28, y0 + .30):
            b.tube(np.array([(x, y, -Z), (x, y, .30)]), .018, 10)
    for z in (-.62, .10):
        for y in (y0 - .28, y0 + .30):
            b.tube(np.array([(.70, y, z), (2.02, y, z)]), .016, 10)
        for x in np.linspace(.8, 1.95, 9):
            b.tube(np.array([(x, y0 - .28, z), (x, y0, z - .03 * r.random()), (x, y0 + .30, z)]), .004, 6)
    b.done("BUNK", steel, c)
    prof = [(0, 0), (.036, 0), (.040, .008), (.040, .15), (.034, .185), (.015, .21), (.014, .25), (.017, .252), (.017, .262), (.012, .264)]
    for (x, y, a, s) in ((-.1, .55, 75, 1), (.25, .42, 95, .9), (-1.25, .7, 62, 1.1), (1.62, 1.52, 0, .8)):
        z = -Z + .075 if a else DESK
        g.lathe(prof, (x, y, z), rz(r.uniform(0, 360)) @ rot((0, 1, 0), a), s, 24)
    g.done("BOTTLES", sea(mats.paint("BOTTLE", (.030, .055, .035), .16, .6, .5, .3)), c)
    # brittle stars and an anemone on the table's edge
    m = sea(mats.paint("STAR", (.30, .13, .075), .6, .3, .15, .2, .001))
    for (x, y, z, s) in ((-.62, .62, -Z + .085, 1.0), (1.55, 1.08, DESK + .008, .62), (-1.5, 1.5, -Z + .11, 1.1)):
        for k in range(5):
            a = k / 5 * 6.283 + r.uniform(-.2, .2)
            P = [np.array([x, y, z])]
            for i in range(14):
                a += r.normal(0, .20)
                P.append(P[-1] + np.array([np.cos(a), np.sin(a), 0]) * .017 * s)
            bt.tube(np.array(P), np.linspace(.010, .002, 15) * s, 7)
        bt.lathe([(0, .012), (.012, .010), (.022, .003), (.022, -.006)], (x, y, z), None, s, 15)
    bt.done("STARS", m, c)
