"""A heap of beetles in the shape of a typist, in an old wooden study under a green lamp. Heap from beetles_build.py, one beetle from beetle.py"""
import numpy as np

from wall import beetle, mats, parts, screen
from wall.bl import CACHE, Bag, N, bpy, coll, lamp, lathe, material, mesh, quad, rbox, rot, rz, scatter, sheet, spline, unit, vnoise

X, Z = 2.121, 1.193
D = 3.5
DESK = -.445


def panels(b, wall, o, u, w0, z0, z1, cols, seed, thick=.02):
    """wooden panels with frames on a wall: o = corner, u = direction along, the wall's inside is n = u x z turned"""
    r = np.random.default_rng(seed)
    u = np.asarray(u, float)
    n = np.array([u[1], -u[0], 0])
    R = np.stack([u, -n, (0, 0, 1)], 1)
    pw = w0 / cols
    P = lambda a, d, z: np.asarray(o, float) + u * a + n * d + np.array([0, 0, z])
    for i in range(cols + 1):
        b.box(P(min(max(i * pw, .045), w0 - .045), thick * .6, (z0 + z1) / 2), (.09, thick * 1.2, z1 - z0), .004, R, grain=2)
    for i in range(cols):
        for zz in (z0 + .06, z1 - .06):
            b.box(P((i + .5) * pw, thick * .55, zz), (pw - .09, thick * 1.1, .12), .004, R)
        b.box(P((i + .5) * pw, thick * .28, (z0 + z1) / 2), (pw - .15, thick * .9, z1 - z0 - .30), .012, R, grain=2, seg=3)
        for a in (-1, 1):
            b.box(P((i + .5) * pw + a * (pw / 2 - .053), thick * .5, (z0 + z1) / 2), (.018, thick * 1.0, z1 - z0 - .22), .007, R, grain=2)
        for zz in (z0 + .128, z1 - .128):
            b.box(P((i + .5) * pw, thick * .5, zz), (pw - .10, thick * 1.0, .018), .007, R)


def build(t, q="draft", seed=0):
    c = coll(f"beetles_{seed}")
    r = np.random.default_rng(200 + seed)
    old = mats.wood("OAK", (.030, .013, .006), (.115, .050, .021), .40, 1.0, .22, coat=.12)
    # ---- shell
    paper = wallpaper()
    fl = Bag(1)
    n = 26
    for i in range(n):                                              # floor boards, running away from us
        w = 2 * X / n
        y = 0.0
        while y < D:
            L = min(r.uniform(.9, 2.2), D - y)
            fl.box((-X + w * (i + .5), y + L / 2, -Z - .012 + r.uniform(-.0008, .0008)), (w - .0022, L - .002, .024), .0015, None, None, 1, 1)
            y += L
    fl.done("BOARDS", mats.wood("BOARDS", (.028, .013, .007), (.12, .058, .027), .42, .7, .35), c)
    parts.shell(c, D, paper, None, mats.plaster("STUDY_CEIL", (.20, .17, .13), (.07, .045, .025), .7), paper, seed=4)
    b = Bag(2)
    panels(b, None, (-X, .05, 0), (0, 1, 0), D - .05, -Z + .10, -.02, 5, 1)
    panels(b, None, (X, D, 0), (0, -1, 0), D - .05, -Z + .10, -.02, 5, 2)
    panels(b, None, (-X, D, 0), (1, 0, 0), 2 * X, -Z + .10, -.02, 6, 3)
    for o, s in (((-X + .02, D / 2, 0), (.045, D - .1, 0)), ((X - .02, D / 2, 0), (.045, D - .1, 0)), ((0, D - .02, 0), (2 * X, .045, 0))):
        b.box((o[0], o[1], -.005), (s[0], s[1], .035), .008, None, None, 2, 1 if s[0] < .1 else 0)
        b.box((o[0], o[1], -Z + .055), (s[0] * (.8 if s[0] < .1 else 1), s[1] * (.8 if s[1] < .1 else 1), .11), .008, None, None, 2, 1 if s[0] < .1 else 0)
        b.box((o[0], o[1], Z - .05), (s[0] * (1.6 if s[0] < .1 else 1), s[1] * (1.6 if s[1] < .1 else 1), .10), .02, None, None, 3, 1 if s[0] < .1 else 0)
    b.done("PANELS", old, c)
    # ---- bookcase on the back wall
    bookcase(c, old, seed)
    window(c, old, seed)
    # ---- desk
    b = Bag(5)
    dx, dy, dw, dd = 1.13, 1.26, 1.46, .92
    b.box((dx, dy, DESK - .021), (dw, dd, .042), .012, seg=3)
    b.box((dx, dy, DESK - .055), (dw - .05, dd - .05, .03), .010)
    for sx in (-1, 1):
        px = dx + sx * (dw / 2 - .20)
        if sx < 0:
            px = dx - dw / 2 + .06
            for y in (dy - dd / 2 + .06, dy + dd / 2 - .06):       # turned legs on the typist's side
                V, F = lathe(spline(np.array([(.026, -Z), (.030, -Z + .03), (.020, -Z + .06), (.034, -Z + .16), (.024, -Z + .30), (.036, -.72), (.026, -.66), (.036, -.62), (.036, -.50)]), 40), 24)
                b.add((V, F), (px, y, 0), g=np.roll(V, -2, 1))
        else:
            b.box((px, dy, DESK - .39), (.36, dd - .10, .66), .006, None, None, 2, 2)
            for k in range(3):
                b.box((px, dy - dd / 2 + .046, DESK - .15 - .21 * k), (.32, .02, .185), .006)
    b.box((dx, dy - dd / 2 + .06, DESK - .105), (dw - .5, .022, .085), .005)
    b.done("DESK", mats.wood("MAHOGANY", (.030, .010, .005), (.150, .050, .020), .26, 1.0, .18, coat=.35), c)
    br = Bag(6)
    for k in range(3):
        z = DESK - .15 - .21 * k
        a = np.linspace(np.pi, 2 * np.pi, 12)
        br.tube(np.stack([dx + dw / 2 - .20 + .045 * np.cos(a), np.full(12, dy - dd / 2 + .018), z + .022 * np.sin(a)], 1), .0035, 6, up=(0, 1, 0))
    brass = mats.metal("BRASS", (.62, .42, .17), .26, (.10, .06, .022), .55)
    lt = Bag(7)
    lt.box((dx, dy, DESK - .0002), (dw - .14, dd - .14, .003), .001)
    lt.done("LEATHERTOP", mats.paint("LEATHERTOP", (.030, .062, .038), .38, .5, .25, 0, .0006), c)
    # ---- laptop: two halves of an old book bound in leather, corners of brass
    L = parts.Laptop(c, (.865, 1.24, DESK + .002), -56, .56, 15, 23 + seed, t, .032)
    laptop_book(c, L, brass, seed)
    # ---- lamp of brass with green glass: the main light
    lampat = np.array([.60, .93, DESK])
    banker(c, br, lampat, seed)
    br.done("BRASSWARE", brass, c)
    # ---- the chair and the heap
    chair(c, seed)
    d = np.load(f"{CACHE}/beetles_core.npz")
    mesh("CORE", d["V"], d["F"], mats.paint("CORE", (.006, .005, .004), .6), None, True, c)
    d = np.load(f"{CACHE}/beetles.npz")
    k = d["k"] * 3 + (np.arange(len(d["k"])) * 7 % 3)
    scatter("HEAP", d["P"], d["q"], d["s"], k, beetle.kinds(3), c, {"tone": d["tone"]})
    desk_things(c, brass, seed)
    # small lamp on the bookcase: the round back stands out against lit books
    b = Bag(40)
    b.tube(np.array([(-1.25, D - .50, .90), (-.45, D - .50, .90)]), .022, 14)
    for x in (-1.1, -.6):
        b.tube(np.array([(x, D - .50, .90), (x, D - .44, .96), (x, D - .34, .965)]), .006, 8)
    b.done("PICTURELAMP", brass, c)
    lamp(c, "BOOKLIGHT", (-.85, D - .50, .872), 17, (1.0, .60, .30), (.75, .03), "AREA", (-.85, D - .20, .0), 150)
    lamp(c, "MOON", (-2.02, 2.15, .92), 130, (.60, .78, 1.0), (.30, .45), "AREA", (-.25, 1.22, -.10), 80)      # moon through a window on the left that we do not see
    lamp(c, "WINDOWLIGHT", (1.17, D - .10, .46), 34, (.50, .70, 1.0), (.84, .90), "AREA", (-.15, 1.22, .15), 120)        # night sky through the panes: edge along head and shoulder
    return c


def wallpaper():
    m, n = material("WALLPAPER")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.sep(co)
    a = n.math("ADD", x, y)
    s = n.math("SINE", n.math("MULTIPLY", a, 74))
    leaf = n.voro(n.comb(n.math("MULTIPLY", a, 11.8), 0, n.math("MULTIPLY", z, 8)), 1.0, "F1", .15)
    c = n.mix((.055, .066, .040), (.090, .092, .052), n.ramp(s, -.2, .2))
    c = n.mix(c, (.16, .120, .055), n.math("MULTIPLY", n.ramp(leaf, .30, .24), .7))
    b = n.noise(co, 2.2, 6, .7)
    c = n.mix(c, (.045, .030, .016), n.ramp(b, .52, .75, 0, .8))
    n.out(n.principled(Base_Color=c, Roughness=.75, Normal=n.bump(n.noise(co, 12, 5, .6), .006, .5)))
    return m


def bookcase(c, old, seed):
    b, bk = Bag(11), Bag(12)
    x0, x1, y, dp = -1.92, .20, D - .32, .30
    zs = [-Z + .10, -.76, -.40, -.05, .28, .60, .90]
    for x in np.linspace(x0, x1, 4):
        b.box((x, y + dp / 2, -.10), (.032, dp, 2 * Z - .24), .004, None, None, 2, 2)
    for z in zs:
        b.box(((x0 + x1) / 2, y + dp / 2, z - .013), (x1 - x0, dp, .026), .004)
    b.box(((x0 + x1) / 2, y + dp / 2 - .02, .955), (x1 - x0 + .10, dp + .06, .06), .015, seg=3)
    b.box(((x0 + x1) / 2, y + dp - .01, -.1), (x1 - x0, .012, 2 * Z - .25), .002)
    b.done("BOOKCASE", old, c)
    xs = np.linspace(x0, x1, 4)
    for i in range(3):
        for j, z in enumerate(zs[:-1]):
            parts.shelf_of_books(bk, xs[i] + .02, xs[i + 1] - .02, y + .045, z + .001, (.17, .285 if j else .30), .19, 50 + i * 7 + j + 40 * seed, .12, .35)
    bk.done("BOOKS", mats.books("BOOKS"), c)


def window(c, old, seed):
    """tall window on the back wall: night, a little blue"""
    b = Bag(15)
    x0, x1, z0, z1 = .72, 1.62, -.05, .92
    for x, w in ((x0, .06), ((x0 + x1) / 2, .028), (x1, .06)):
        b.box((x, D - .025, (z0 + z1) / 2), (w, .05, z1 - z0 + .06), .006, None, None, 2, 2)
    for z, w in ((z0, .06), (.27, .022), (.60, .022), (z1, .06)):
        b.box(((x0 + x1) / 2, D - .025, z), (x1 - x0, .045, w), .005)
    b.done("WINDOW", old, c)
    m, n = material("NIGHT")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    z = n.sep(co)[2]
    s = n.mix((.105, .150, .200), (.040, .070, .125), n.ramp(z, -.05, .95))          # last light over the trees
    tree = n.ramp(n.noise(co, 5, 8, .75), .50, .54)
    s = n.mix(s, (.004, .006, .008), n.math("MULTIPLY", tree, n.ramp(z, .55, .02)))
    e = n.node("ShaderNodeEmission", {0: s, 1: 1.0})
    g = n.node("ShaderNodeBsdfGlossy", {0: (.06, .06, .06), 1: .06})
    n.out(n.node("ShaderNodeAddShader", {0: e.outputs[0], 1: g.outputs[0]}))
    m.cycles.emission_sampling = "NONE"
    mesh("PANES", *quad((x0, D - .012, z0), (x1, D - .012, z0), (x1, D - .012, z1), (x0, D - .012, z1)), m, None, False, c)
    cu = Bag(16)
    for sd, xa in ((-1, x0 - .10), (1, x1 + .10)):                    # heavy curtains
        V, F = sheet((xa - .15, D - .10, -Z + .03), (.30, 0, 0), (0, 0, 2.12), 70, 30,
                     lambda s, u: np.stack([-sd * .05 * np.sin(np.pi * u) * (s if sd < 0 else 1 - s) * 0, .032 * np.sin(s * 34 + 1.2 * np.sin(u * 3)) * (1 - .35 * u) + .012 * np.sin(s * 71 + 2 * u), 0 * s], -1))
        cu.add((V, F), g=V)
    cu.done("CURTAIN", mats.paint("VELVET", (.12, .022, .016), .85, .15, .1, .2, .001), c)
    rod = Bag(17)
    rod.tube(np.array([(x0 - .28, D - .10, .985), (x1 + .28, D - .10, .985)]), .012, 12)
    rod.done("ROD", mats.metal("ROD", (.40, .27, .11), .35, (.08, .05, .02), .7), c)


def laptop_book(c, L, brass, seed):
    lea = mats.paint("BINDING", (.105, .028, .014), .40, .5, .2, .06, .0009)
    pg = mats.paint("PAGES", (.42, .32, .18), .8, .2, .1, .1, .0004)
    b, p, k, l, cap, kl = Bag(20), Bag(21), Bag(22), Bag(23), Bag(24), Bag(26)
    W, Dp = L.W, L.D
    b.box(L.P((0, 0, .004)), (W + .014, Dp + .012, .007), .003, L.R)
    p.box(L.P((0, .0, .0165)), (W - .004, Dp - .008, .019), .002, L.R)
    b.box(L.P((0, 0, .0285)), (W + .002, Dp + .002, .006), .002, L.R)
    H = L.h + 2 * L.border
    RL = L.lidR()
    l.box(L.L((0, H / 2, .001)), (W + .014, H + .008, .007), .003, RL)
    for y, s in ((L.border * .5, (W, L.border, .012)), (H - L.border * .5, (W, L.border, .012))):
        l.box(L.L((0, y, .009)), s, .003, RL)
    for x in (-1, 1):
        l.box(L.L((x * (W / 2 - L.border / 2), H / 2, .009)), (L.border, H - 2 * L.border, .012), .003, RL)
    for sx in (-1, 1):                                              # corners and hinge pins
        kl.box(L.L((sx * (W / 2 - .022), H - .020, .0045)), (.066, .058, .0225), .003, RL)
        k.tube(np.array([L.P((sx * W * .32 - .05, Dp / 2 - .010, L.base + .008)), L.P((sx * W * .32 + .05, Dp / 2 - .010, L.base + .008))]), .0075, 10)
        b_ = L.P((sx * (W / 2 - .020), -Dp / 2 + .022, .017))
        k.box(b_, (.062, .066, .036), .003, L.R)
    b.done("LAPTOP_BASE", lea, c)
    p.done("LAPTOP_PAGES", pg, c)
    L.on_lid(l.done("LAPTOP_LID", lea, c))
    k.done("LAPTOP_BRASS", brass, c)
    L.on_lid(kl.done("LID_BRASS", brass, c))                         # what sits on the lid has to go down with it
    L.screen(.0165, "forest" if seed == 0 else None, 2.6)
    ring = Bag(25)
    for (x, y, w, d) in L.keys(4, 11):
        q = L.P((x, y, .0315))
        s = min(w, d) * .5
        cap.lathe([(0, 0), (s * .92, 0), (s * .92, .0065), (s * .75, .0078), (0, .0068)], q, L.R, k=14)
        ring.lathe([(s * .90, 0), (s, .001), (s, .0075), (s * .90, .0085)], q, L.R, k=14)
    cap.done("KEYCAPS", mats.paint("KEYCAP", (.42, .35, .23), .25, .5, .15, 0, .0002), c)
    ring.done("KEYRINGS", brass, c)
    L.shut()


def banker(c, br, at, seed):
    at = np.asarray(at, float)
    up = np.array([0, 0, .23])
    br.lathe([(0, 0), (.095, 0), (.098, .010), (.085, .020), (.035, .030), (.020, .045), (.014, .07), (.012, .20), (.016, .22), (.012, .24), (.012, .56), (.018, .575), (0, .58)], at, None, k=40)
    yaw = -8
    R = rz(yaw)
    P = lambda p: np.asarray(p, float) @ R.T + at + up
    for s in (-1, 1):
        a = np.linspace(0, np.pi / 2, 10)
        br.tube(np.array([P((s * .15 * np.sin(u), -.0, .335 + .055 * (1 - np.cos(u)))) for u in a]), .005, 8)
    # shade: half a cylinder of green glass, white inside
    a = np.linspace(-1.35, 1.35, 26)
    for off, name in ((0.0, "SHADE"), (-.0035, "SHADE_IN")):
        r0 = .098 + off
        u, v = np.meshgrid(np.linspace(-.165, .165, 14), a, indexing="ij")
        V = np.stack([u, r0 * np.sin(v) * .86, .315 + r0 * np.cos(v) * .74], -1).reshape(-1, 3) + (0, -.028, .0)
        V = V @ rot((1, 0, 0), 20).T + (0, .0, 0)
        V = V + (0, .108, .02)
        F = np.array([[i * 26 + j, (i + 1) * 26 + j, (i + 1) * 26 + j + 1, i * 26 + j + 1] for i in range(13) for j in range(25)])
        m = bpy.data.materials.get(name)
        if m is None:
            m, n = material(name)
            if off == 0:
                g = n.principled(Base_Color=(.010, .085, .030), Roughness=.10, Coat_Weight=1.0)
                low = n.ramp(n.sep(n.node("ShaderNodeNewGeometry").outputs["Normal"])[2], .95, .1)                          # the lamp shines through the lower part, the crown stays dark
                streak = n.noise(n.vec("MULTIPLY", n.node("ShaderNodeTexCoord").outputs["Object"], (30, 6, 6)), 1, 4, .7)
                e = n.node("ShaderNodeEmission", {0: n.mix((.008, .12, .035), (.05, .42, .11), low), 1: n.math("MULTIPLY", n.ramp(low, 0, 1, .10, .42), n.ramp(streak, .2, .8, .75, 1.2))})
                n.out(n.node("ShaderNodeAddShader", {0: g.outputs[0], 1: e.outputs[0]}))
            else:
                n.out(n.node("ShaderNodeEmission", {0: (1.0, .74, .42), 1: 5.0}))
            m.cycles.emission_sampling = "NONE"
        mesh(name, V @ R.T + at + up, F if off == 0 else F[:, ::-1], m, None, True, c)
    col = {0: (1.0, .66, .33), 1: (1.0, .58, .26), 2: (1.0, .74, .45), 3: (1.0, .62, .30)}[seed % 4]
    p = P((0, -.02, .335))
    lamp(c, "BULB", p, 125, col, (.26, .05), "AREA", P((-.12, .06, -.1)), 175)
    lamp(c, "SHADEGLOW", P((-.17, .05, .325)), 7, col, .10, "AREA", (.0, 1.25, .36), 170)                               # the white inside of the shade, as the head sees it
    lamp(c, "HEARTH", (-.95, .16, -.72), 15, (1.0, .50, .22), (.7, .35), "AREA", (-.05, 1.2, -.15), 150)            # embers on our side, outside of the picture


def chair(c, seed):
    b = Bag(30)
    R = rz(4)
    o = np.array([-.40, 1.22, 0])
    P = lambda p: np.asarray(p, float) @ R.T + o
    b.box(P((0, 0, -.725)), (.50, .50, .045), .016, R, seg=3)
    for x, y in ((-.21, -.21), (-.21, .21), (.21, -.21), (.21, .21)):
        V, F = lathe(spline(np.array([(.017, -Z), (.022, -Z + .06), (.018, -Z + .12), (.026, -.95), (.020, -.85), (.026, -.76), (.024, -.74)]), 30), 16)
        b.add((V, F), P((x, y, 0)), g=np.roll(V, -2, 1))
    for y in (-.215, .215):
        b.tube(np.array([P((-.225, y, -.75)), P((-.24, y, -.45)), P((-.30, y, .02))]), .019, 12)
    for z, dx in ((-.02, -.292), (-.28, -.262)):
        V, F = sheet((-.0, -.215, 0), (0, .43, 0), (0, 0, .085), 16, 5, lambda s, u: np.stack([-.035 * (1 - (2 * s - 1) ** 2), 0 * s, 0 * s], -1))
        n = len(V)
        b.add((np.vstack([V, V + (-.018, 0, 0)]), np.vstack([F, F[:, ::-1] + n])), P((dx, 0, z - .04)), R, g=np.vstack([V, V])[:, [1, 0, 2]])
    for z in (-1.02,):
        for y in (-.21, .21):
            b.tube(np.array([P((-.21, y, z)), P((.21, y, z))]), .011, 9)
    b.done("CHAIR", mats.wood("CHAIRWOOD", (.022, .010, .005), (.10, .042, .018), .34, 1.0, .15, coat=.25), c)


def desk_things(c, brass, seed):
    r = np.random.default_rng(70 + seed)
    own = dict(cloth=(.020, .055, .022), skin=(.012, .012, .010), ground=(.10, .055, .015), eyes=(.30, .20, .06))
    parts.dolls(c, (1.42, 1.02, DESK), -30, 6, .15, (.97, -.05, 0), own, seed + 1)
    b = Bag(71)
    b.lathe([(0, 0), (.032, 0), (.036, .008), (.034, .04), (.018, .052), (.017, .066), (.022, .070)], (1.12, 1.60, DESK), k=28)            # ink
    b.done("INK", mats.paint("INKGLASS", (.012, .016, .030), .08, .6, 0, 0), c)
    bk = Bag(72)
    z = DESK
    for i, (w, d, h, a) in enumerate(((.25, .18, .040, 12), (.23, .17, .030, 24), (.20, .14, .034, 5))):
        bk.box((1.62, 1.42, z + h / 2), (w, d, h), .004, rz(a))
        z += h
    bk.done("DESKBOOKS", mats.books("DESKBOOKS"), c)
    parts.papers(c, mats.paint("OLDPAPER", (.46, .36, .21), .8, .2, .1, .1, .0008, trans=.1), [(.66 + .02 * i, .93 - .01 * i, DESK + .002 + .0015 * i, -40 + 9 * i) for i in range(4)] + [(1.12, .97, DESK + .002, 12), (1.15, .99, DESK + .004, 3)], seed)
    # rug
    m, n = material("RUG")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, _ = n.sep(co)
    v = n.voro(n.comb(n.math("MULTIPLY", x, 5), n.math("MULTIPLY", y, 5), 0), 1, "F1", 0, "Distance")
    e = n.math("MAXIMUM", n.math("DIVIDE", n.math("ABSOLUTE", n.math("SUBTRACT", x, -.1)), 1.42), n.math("DIVIDE", n.math("ABSOLUTE", n.math("SUBTRACT", y, 1.45)), .98))
    col = n.mix((.11, .020, .014), (.020, .024, .042), n.ramp(v, .30, .26))
    col = n.mix(col, (.20, .13, .06), n.ramp(v, .13, .10))
    col = n.mix(col, (.018, .020, .034), n.ramp(e, .80, .81))
    col = n.mix(col, (.17, .10, .05), n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", e, .86)), .02, .015))
    pile = n.noise(co, 420, 2, .7)
    col = n.mix(col, (.05, .035, .025), n.ramp(n.noise(co, 3, 6, .7), .45, .75, 0, .7))
    n.out(n.principled(Base_Color=n.mix(col, (0, 0, 0), n.ramp(pile, .7, .3, 0, .6)), Roughness=.95, Specular_IOR_Level=.1, Normal=n.bump(pile, .004, .8)))
    mesh("RUG", *sheet((-1.52, .47, -Z + .006), (2.84, 0, 0), (0, 1.96, 0), 90, 60, lambda s, u: np.stack([.01 * vnoise(np.stack([u * 6, s * 0, s * 0], -1), 1, 3), .008 * vnoise(np.stack([s * 8, s * 0, s * 0], -1), 1, 4), .004 * vnoise(np.stack([s * 9, u * 7, s * 0], -1), 1, 5, 2) + .004], -1)), m, None, True, c)
