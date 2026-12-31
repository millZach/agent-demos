"""The one who has not posted anything: an old hare in a plain room of boards and straw, one warm lamp. It sits upright and looks. Its light never goes out."""
import numpy as np

from wall import mats, parts, screen
from wall.bl import CACHE, Bag, N, bpy, coll, hair, lamp, lathe, material, mesh, quad, rbox, rot, rz, scatter, sheet, spline, unit, quats, vnoise

X, Z = 2.121, 1.193
D = 3.0
DESK = -.455


def beast(c, q):
    d = np.load(f"{CACHE}/hare.npz")
    m, n = material("HARE_SKIN")
    n.out(n.principled(Base_Color=n.attr("col", "Color"), Roughness=.7))
    mesh("HARE", d["V"], d["F"], m, {"col": np.c_[d["C"], np.ones(len(d["C"]))]}, True, c)
    m, n = material("HARE_EAR")
    u, a, s = n.sep(n.attr("u", "Vector"))
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    vein = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(n.vec("MULTIPLY", co, (22, 22, 9)), 1, 4, .6), .5)), .03, .0)
    col = n.mix((.32, .17, .12), (.22, .06, .04), n.math("MULTIPLY", vein, .7))
    col = n.mix(col, (.02, .015, .012), n.ramp(u, .82, .90))
    p, t = n.principled(Base_Color=col, Roughness=.6), n.node("ShaderNodeBsdfTranslucent", {0: n.mix((.75, .24, .12), (.03, .02, .015), n.ramp(u, .82, .90))})
    n.out(n.node("ShaderNodeMixShader", {0: .45, 1: p.outputs[0], 2: t.outputs[0]}))
    mesh("HARE_EARS", d["EV"], d["EF"], m, {"u": d["EU"]}, True, c)
    m, n = material("HARE_FUR")
    h = n.node("ShaderNodeHairInfo").outputs["Intercept"]
    cc = n.attr("col", "Vector")
    cc = n.mix(n.mix(cc, (.10, .085, .07), .65), cc, n.ramp(h, .15, .55))
    p, t = n.principled(Base_Color=cc, Roughness=.52, Specular_IOR_Level=.35), n.node("ShaderNodeBsdfTranslucent", {0: cc})
    n.out(n.node("ShaderNodeMixShader", {0: .32, 1: p.outputs[0], 2: t.outputs[0]}))
    k = 1 if q == "still" else 3
    hair("FUR", d["hP"][::k], d["hR"][::k][:, None] * np.array([1, 1, .85, .6, .15]) * (1 if k == 1 else 1.6), m, {"col": d["hC"][::k]}, c)
    m, n = material("WHISKER")
    n.out(n.principled(Base_Color=(.65, .62, .56), Roughness=.35))
    hair("WHISKERS", d["W"], np.linspace(.0006, .0001, 9)[None].repeat(len(d["W"]), 0), m, None, c)
    m, n = material("HARE_EYE")
    x, y, z = n.sep(n.attr("p", "Vector"))
    r = n.math("SQRT", n.math("ADD", n.math("POWER", x, 2), n.math("POWER", y, 2)))
    col = n.curve(r, [(0, (.003, .003, .003)), (.44, (.003, .003, .003)), (.50, (.10, .040, .010)), (.72, (.24, .11, .030)), (.80, (.05, .025, .012)), (1, (.02, .012, .01))])
    n.out(n.principled(Base_Color=col, Roughness=.05, Coat_Weight=1.0, Coat_Roughness=.01))
    g = np.linspace(-np.pi / 2, np.pi / 2, 20)
    V, F = lathe(np.c_[np.cos(g), np.sin(g)], 28)
    for e, q_ in zip(d["eyes"], (-1, 1)):
        z = unit(np.array([.30, q_, .05]))
        x = unit(np.cross((0, 0, 1), z))
        mesh("EYE", V * .0185 @ np.stack([x, np.cross(z, x), z], 1).T + e, F, m, {"p": V}, True, c)


def straws(c, seed):
    kinds = bpy.data.collections.get("STRAWS") or bpy.data.collections.new("STRAWS")
    r = np.random.default_rng(5)
    if not len(kinds.objects):
        m, n = material("STRAW")
        t = n.node("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
        co = n.node("ShaderNodeTexCoord").outputs["Object"]
        col = n.curve(t, [(0, (.13, .080, .028)), (.35, (.33, .225, .085)), (.7, (.46, .34, .15)), (1, (.30, .27, .12))])
        col = n.mix(col, (.08, .05, .025), n.ramp(n.noise(co, 30, 4, .7), .6, .8, 0, .7))
        p, tr = n.principled(Base_Color=col, Roughness=.38), n.node("ShaderNodeBsdfTranslucent", {0: col})
        n.out(n.node("ShaderNodeMixShader", {0: .25, 1: p.outputs[0], 2: tr.outputs[0]}))
        for i in range(8):
            u = np.linspace(-.5, .5, 9)
            P = np.stack([u, .10 * (u ** 2 - .1) * r.uniform(-1, 1) + .0 * u, .10 * (u ** 2 - .1) * r.uniform(-1, 1)], 1)
            if i % 3 == 0:
                P[5:, 1] += (u[5:] - u[4]) * r.uniform(-.6, .6)
            b = Bag(i)
            b.tube(P, .0105 * r.uniform(.7, 1.2), 6)
            b.done(f"STRAW{i}", m, kinds)
    r = np.random.default_rng(600 + seed)
    P, Q, S = [], [], []

    def add(p, ax, L):
        z = unit(np.cross(ax, r.normal(0, 1, ax.shape)))
        ax = unit(ax)
        P.append(p); S.append(L)
        Q.append(quats(np.stack([ax, np.cross(z, ax), z], 2)))
    n = 9000                                                         # floor, thicker in the corners and round the bale
    p = np.stack([r.uniform(-X + .06, X - .06, n), r.uniform(.05, D - .05, n), np.zeros(n)], 1)
    dens = np.clip(.30 + .9 * np.exp(-((p[:, 0] + .5) / .9) ** 2) + .9 * np.exp(-((p[:, 0] + 2.0) / .5) ** 2) + .5 * vnoise(p, 1.6, 3, 3), .06, 1)
    p = p[r.random(n) < dens]
    heap = .55 * np.exp(-(((p[:, 0] + 1.95) / .55) ** 2 + ((p[:, 1] - 2.6) / .75) ** 2)) + .16 * np.exp(-(((p[:, 0] - 1.95) / .35) ** 2 + ((p[:, 1] - 2.7) / .5) ** 2))
    p[:, 2] = -Z + .004 + r.uniform(0, .016, len(p)) + heap
    a = r.uniform(0, 6.283, len(p))
    add(p, np.stack([np.cos(a), np.sin(a), r.normal(0, .10, len(p)) - heap * .3], 1), r.uniform(.05, .26, len(p)))
    n = 6000                                                         # the heap in the corner
    p = np.stack([-1.95 + r.normal(0, .40, n), 2.55 + r.normal(0, .45, n), np.zeros(n)], 1)
    p = p[(np.abs(p[:, 0]) < X - .05) & (p[:, 1] < D - .05) & (p[:, 1] > .1)]
    top = .62 * np.exp(-(((p[:, 0] + 1.95) / .55) ** 2 + ((p[:, 1] - 2.6) / .75) ** 2))
    p[:, 2] = -Z + top * r.uniform(.85, 1.06, len(p)) + .01
    add(p, r.normal(0, 1, p.shape) * [1, 1, .4], r.uniform(.12, .34, len(p)))
    # the bale: straws lie flat in its faces
    c0, h = np.array([-.52, 1.28, -1.0]), np.array([.40, .32, .192])
    for ax in range(3):
        for sg in (-1, 1):
            n = 1500
            p = r.uniform(-1, 1, (n, 3)) * h
            p[:, ax] = sg * h[ax] + r.uniform(-.012, .008, n)
            d = r.normal(0, .35, (n, 3))
            d[:, 0 if ax != 0 else 1] += 1
            d[:, ax] *= .3
            L = r.uniform(.06, .20, n)
            q = d / np.linalg.norm(d, axis=1, keepdims=True)
            p = np.clip(p, -h + np.abs(q) * L[:, None] * .42, h - np.abs(q) * L[:, None] * .42) * (np.arange(3) != ax) + p * (np.arange(3) == ax)
            add(p + c0, d, L)
    P, Q, S = np.vstack(P), np.vstack(Q), np.concatenate(S)
    scatter("STRAW", P, Q, S, r.integers(0, 8, len(P)), kinds, c, {"tone": r.random(len(P))})
    b = Bag(3)
    b.box(c0, h * 2 - .03, .03)
    b.done("BALE", mats.paint("BALECORE", (.12, .08, .03), .9, .2, 0, 0, .003), c)
    s = Bag(4)
    for x in (-.20, .20):
        e = h + .006
        s.tube(np.array([(c0[0] + x, c0[1] + sy * e[1], c0[2] + sz * e[2]) for sy, sz in ((-1, -1), (-1, 0), (-1, .97), (-.9, 1), (0, 1), (.9, 1), (1, .97), (1, 0), (1, -1))]), .0035, 6)
    s.done("STRING", mats.paint("STRING", (.20, .13, .06), .9), c)


def build(t, q="draft", seed=0):
    c = coll(f"hare_{seed}")
    r = np.random.default_rng(400 + seed)
    grey = mats.wood("BARNWOOD", (.075, .055, .038), (.24, .175, .115), .62, 1.0, .3, wear=.4)
    b = Bag(1)

    def boards(o, u, w0, seed_, thick=.012):
        q_ = np.random.default_rng(seed_)
        u = np.asarray(u, float)
        nrm = np.array([u[1], -u[0], 0])
        R = np.stack([u, -nrm, (0, 0, 1)], 1)
        x = 0
        while x < w0 - .02:
            w = min(q_.uniform(.13, .24), w0 - x)
            V, F = rbox((w - q_.uniform(.002, .009), thick, 2 * Z), .003, 1)
            b.add((V, F), np.asarray(o, float) + u * (x + w / 2) + nrm * (thick / 2 + q_.uniform(0, .004)), R @ rot((0, 1, 0), q_.normal(0, .10)), 1, None, np.roll(V, -2, 1))
            x += w
        for z in (-.62, .55):
            b.box(np.asarray(o, float) + u * w0 / 2 + nrm * (thick + .014) + (0, 0, z), (w0 - .03, .026, .085), .005, R)
    boards((-X, .05, 0), (0, 1, 0), D - .05, 1)
    boards((X, D, 0), (0, -1, 0), D - .05, 2)
    boards((-X, D, 0), (1, 0, 0), 2 * X, 3)
    n = 13                                                          # floor and ceiling boards run from left to right
    for i in range(n):
        w = D / n
        b.box((0, w * (i + .5), -Z - .010), (2 * X, w - .005, .022), .003, rot((1, 0, 0), r.normal(0, .3)))
        b.box((0, w * (i + .5), Z - .008), (2 * X, w - .007, .018), .003)
    for x in (-1.3, .0, 1.3):
        b.box((x, D / 2, Z - .06), (.085, D - .02, .10), .008, None, None, 2, 1)
    b.done("BOARDS", grey, c)
    parts.shell(c, D + .02, mats.paint("DARKBACK", (.012, .009, .007), .9), None, None, None, wob=0, n=2)
    straws(c, seed)
    beast(c, q)
    # ---- desk of three planks on two trestles
    b = Bag(5)
    dx, dy = .56, 1.26
    for i, y in enumerate((-.26, 0, .26)):
        b.box((dx + r.normal(0, .012), dy + y, DESK - .018), (1.30, .252, .034), .006, rot((1, 0, 0), r.normal(0, .3)))
    for x in (-.48, .50):
        b.box((dx + x, dy, DESK - .062), (.07, .74, .055), .006, None, None, 2, 1)
        for y in (-.30, .30):
            b.box((dx + x, dy + y, (DESK - .09 - Z) / 2), (.055, .055, DESK - .09 + Z), .006, rot((1, 0, 0), 5 * np.sign(y)), None, 2, 2)
        b.box((dx + x, dy, -.86), (.03, .62, .06), .005, None, None, 2, 1)
    b.done("DESK", mats.wood("DESKWOOD", (.055, .030, .015), (.20, .12, .062), .50, .7, .3, wear=.4), c)
    L = parts.Laptop(c, (.42, 1.26, DESK), -58, .54, 15, 47 + seed, min(t, 20.2), .024)
    laptop(c, L)
    # ---- the lamp: enamel shade on a cord
    at = np.array([.06, 1.02, .62])
    s, w = Bag(8), Bag(9)
    prof = [(.018, .10), (.022, .065), (.05, .05), (.115, .015), (.150, -.02), (.153, -.024)]
    s.lathe(prof, at, None, 1, 40)
    s.lathe([(p[0] - .0025, p[1] - .003) for p in prof][::-1], at, None, 1, 40)
    s.done("LAMPSHADE", mats.enamel("LAMPSHADE", (.05, .075, .060), .3, .5), c)
    w.tube(spline(np.array([at + (0, 0, .10), at + (.004, 0, .35), (.115, 1.12, Z)]), 14), .0032, 6)
    w.done("CORD", mats.paint("CORD", (.015, .012, .010), .7), c)
    g = np.linspace(-np.pi / 2, np.pi / 2, 12)
    b = Bag(10)
    b.add(lathe(np.c_[.026 * np.cos(g), .030 * np.sin(g)], 18), at + (0, 0, -.018))
    b.done("BULB", mats.glow("BULB", (1.0, .62, .28), 26), c).visible_shadow = False
    col = {0: (1.0, .60, .28), 1: (1.0, .66, .36), 2: (1.0, .55, .24), 3: (1.0, .70, .40)}[seed % 4]
    lamp(c, "LAMP", at + (0, 0, -.018), 120, col, .026)
    # ---- night outside: some gaps between the boards let it in
    g = Bag(14)
    q_ = np.random.default_rng(1)
    for x, z0, z1, w_ in ((-1.62, -.50, .50, .006), (-.62, .60, 1.05, .005), (1.42, .60, 1.12, .007), (1.93, -.55, .42, .005)):
        g.box((x, D - .018, (z0 + z1) / 2), (w_, .004, z1 - z0), .001)
    g.done("GAPS", mats.glow("GAPS", (.30, .46, .72), .26), c)
    lamp(c, "NIGHT", (-2.03, 2.30, .22), 24, (.52, .72, 1.0), (.10, .75), "AREA", (-.35, 1.25, -.20), 75)           # the same night through the door's gap on the left: edge along the back
    lamp(c, "STRAWLIGHT", (-1.25, .10, -.35), 3, (1.0, .66, .36), .7, "AREA", (-.45, 1.2, -.85), 160)                 # what straw and floor send back to our side
    # ---- on the desk and on the wall: little
    own = dict(cloth=(.22, .14, .075), skin=(.40, .31, .22), ground=(.30, .24, .17), eyes=(.02, .012, .008))
    parts.dolls(c, (.70, 1.50, DESK), -30, 4, .145, (1, 0, 0), own, seed)
    b = Bag(11)
    b.lathe([(0, 0), (.040, 0), (.055, .02), (.060, .05), (.057, .052), (.050, .022), (0, .008)], (1.06, 1.10, DESK), k=30)
    b.done("BOWL", mats.paint("CLAY", (.22, .10, .05), .6, .3, .2, .2, .001), c)
    b = Bag(12)
    b.box((1.25, D - .10, .16), (.80, .16, .024), .005)
    for x in (.95, 1.55):
        b.box((x, D - .08, .09), (.024, .11, .11), .004)
    b.done("SHELF", grey, c)
    b = Bag(13)
    for i, (x, h, w_) in enumerate(((.98, .16, .045), (1.10, .12, .055), (1.40, .19, .040))):
        b.lathe([(0, 0), (w_, 0), (w_ * 1.05, h * .1), (w_ * 1.05, h * .72), (w_ * .75, h * .86), (w_ * .78, h), (w_ * .70, h), (0, h * .9)], (x, D - .11, .173), k=26)
    b.done("JARS", mats.paint("CROCK", (.20, .16, .12), .4, .5, .4, .4), c)
    return c


def laptop(c, L):
    wd = mats.wood("LINDEN", (.16, .095, .045), (.36, .245, .13), .45, .6, .1, wear=.2)
    b, k, l = Bag(20), Bag(21), Bag(22)
    W, Dp, H = L.W, L.D, L.h + 2 * L.border
    RL = L.lidR()
    b.box(L.P((0, 0, L.base / 2)), (W, Dp, L.base), .006, L.R)
    for (x, y, w, d) in L.keys(4, 11):
        k.box(L.P((x, y, L.base + .003)), (w, d, .009), .003, L.R)
    l.box(L.L((0, H / 2, 0)), (W, H, .010), .003, RL)
    for y in (L.border * .5, H - L.border * .5):
        l.box(L.L((0, y, .009)), (W, L.border, .012), .003, RL)
    for x in (-1, 1):
        l.box(L.L((x * (W / 2 - L.border / 2), H / 2, .009)), (L.border, H - 2 * L.border, .012), .003, RL)
    b.done("LAPTOP_BASE", wd, c)
    k.done("KEYS", mats.wood("KEYWOOD", (.05, .026, .012), (.15, .085, .042), .4, .8, .1), c)
    L.on_lid(l.done("LAPTOP_LID", wd, c))
    L.screen(.012, "field", 2.2, mute=True)
