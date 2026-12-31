"""Star-nosed mole in its burrow: types with its nose. Built by mole_build.py. Light: a candle end in a jam jar."""
import numpy as np

from wallc.kit import *


def star_skin(name):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    v = n.voro(co, 260, "F1")                                      # Eimer's organs: the rays are paved with tiny domes
    c = n.mix((.60, .185, .155), (.82, .41, .345), n.ramp(n.noise(co, 14, 3, .6), .3, .7))
    c = n.mix(c, (.88, .58, .51), n.ramp(v, .35, .1, 0, .4))
    c = n.mix(c, (.42, .07, .055), n.ramp(n.attr("cav"), .0, -.004, 0, .75))
    n.out(n.principled(Base_Color=c, Roughness=.30, Subsurface_Weight=.5, Subsurface_Radius=(.022, .007, .004), Subsurface_Scale=1.0, Coat_Weight=.5, Coat_Roughness=.10, Normal=n.bump(n.math("SUBTRACT", 1, v), .0016, .7)))
    return m


def hand_skin(name):
    """thick naked skin: fine flat scales on the back, folds, earth in the folds"""
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    cav = n.attr("cav")
    v = n.voro(n.vec("ADD", co, n.vec("SCALE", n.node("ShaderNodeTexNoise", {"Vector": co, "Scale": 30.0}).outputs["Color"], scale=.012)), 120, "SMOOTH_F1")
    a, b = n.noise(co, 9, 4, .6), n.noise(co, 60, 4, .7)
    c = n.mix((.50, .235, .195), (.70, .44, .37), n.ramp(a, .3, .7))
    c = n.mix(c, (.22, .085, .065), n.ramp(cav, .0, -.006, 0, .8))
    c = n.mix(c, n.mix(c, (.25, .10, .08), .45), n.ramp(v, .30, .55))
    c = n.mix(c, (.10, .062, .038), n.math("MULTIPLY", n.ramp(n.noise(co, 17, 6, .74), .53, .66), n.ramp(b, .35, .6, .35, .9)))    # earth on it
    n.out(n.principled(Base_Color=c, Roughness=n.ramp(b, .3, .7, .40, .60), Subsurface_Weight=.35, Subsurface_Radius=(.018, .007, .004), Subsurface_Scale=1.0, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", v, -1), n.math("MULTIPLY", b, .35)), .0022, .8)))
    return m


def nail(name):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    a = n.noise(co, 30, 4, .7)
    c = n.mix((.50, .39, .27), (.20, .13, .08), n.ramp(a, .42, .68))
    n.out(n.principled(Base_Color=c, Roughness=.38, Subsurface_Weight=.25, Subsurface_Radius=(.012, .008, .005), Subsurface_Scale=1.0, Normal=n.bump(a, .001, .5)))
    return m


def build(t, q="draft", seed=0):
    c = coll("mole")
    r = np.random.default_rng(100 + seed)
    d = data("mole_body")
    under, n = material("mole_under")
    n.out(n.principled(Base_Color=(.010, .008, .007), Roughness=.9))
    mesh("MOLE", d["V"], d["F"], under, None, True, c)
    mesh("HANDS", d["hV"], d["hF"], hand_skin("mole_hand"), {"cav": d["hc"]}, True, c)
    mesh("NAILS", d["nV"], d["nF"], nail("mole_nail"), None, True, c)
    mesh("STAR", d["sV"], d["sF"], star_skin("mole_star"), {"cav": d["sc"]}, True, c)
    mesh("TAIL", d["tV"], d["tF"], hand_skin("mole_tail"), {"cav": 0 * d["tV"][:, 0]}, True, c)
    Q, col = d["Q"], d["col"]
    k = 1 if q == "still" else 2
    hair("FUR", Q[::k], np.array([1, 1, .9, .65, .15]) * .00085 * (1 if k == 1 else 1.4), fur("mole_fur", .30, .42), {"col": col[::k]}, c)
    wh = d["wh"]
    hair("WHISKERS", wh, np.linspace(1, .2, wh.shape[1]) * .0011, fur("mole_wh"), {"col": np.tile((.35, .28, .2), (len(wh), 1))}, c)
    eye, n = material("mole_eye")
    n.out(n.principled(Base_Color=(.004, .003, .003), Roughness=.05, Coat_Weight=1))
    V, F = pebble(1, 12, (1, 1, 1), 0)
    mesh("EYE", V * .015 + d["eye"], F, eye, None, True, c)

    b = data("mole_burrow")
    earth = soil("mole_soil", (.175, .112, .068), (.060, .036, .022), (.30, .215, .14), .95, 0, .007)
    mesh("BURROW", b["V"], b["F"], earth, None, True, c)
    # crumbs and stones
    P, N_ = b["P"], b["N"]
    up = N_[:, 2] > .55
    pick = np.where(up)[0]
    pick = r.choice(pick, min(len(pick), 9000), replace=False)
    st = protos("mole_stones", [pebble(i, 7, (1, r.uniform(.7, 1), r.uniform(.5, .8)), .35) for i in range(8)], soil("mole_crumb", (.20, .13, .08), (.085, .052, .032), (.30, .215, .14)))
    s = .004 + .014 * r.random(len(pick)) ** 5
    scatter("CRUMBS", P[pick] + N_[pick] * s[:, None] * .3, rand_rot(r, len(pick)), s, r.integers(0, 8, len(pick)), st, c)
    # crumbs that cling to walls and roof, and rootlets thin as hair
    side = np.where((N_[:, 2] < .55) & (P[:, 1] < 2.4))[0]
    side = r.choice(side, min(len(side), 26000), replace=False)
    s = .0035 + .011 * r.random(len(side)) ** 4
    scatter("CLING", P[side] + N_[side] * s[:, None] * .2, rand_rot(r, len(side)), s, r.integers(0, 8, len(side)), st, c)
    side = r.choice(np.where((N_[:, 2] < .3) & (P[:, 1] > .06) & (P[:, 1] < 2.4))[0], 2600)
    n_ = len(side)
    u = np.linspace(0, 1, 12)[None, :, None]
    g = r.normal(0, 1, (n_, 12, 3)).cumsum(1)
    g = g - g[:, :1]
    L = r.uniform(.03, .16, (n_, 1, 1)) * (1 + 1.2 * (r.random((n_, 1, 1)) < .08))
    Q = P[side][:, None] - N_[side][:, None] * .006 + (unit(N_[side] + r.normal(0, .8, (n_, 3)))[:, None] * u * .8 + np.array([0, 0, -.55]) * u ** 1.6 + g * .035) * L
    Q = np.clip(Q, (-X + .004, .008, -Z + .004), (X - .004, 9, Z - .004))
    hair("ROOTLETS", Q, np.linspace(1, .3, 12) * .0014, fur("mole_rootlet", .4, .6), {"col": np.array((.33, .23, .14)) * r.uniform(.4, 1.2, (n_, 1))}, c)
    pick = r.choice(np.where(P[:, 1] < 2.2)[0], 260, replace=False)
    gr = protos("mole_gravel", [pebble(20 + i, 12, (1, r.uniform(.6, 1), r.uniform(.45, .8)), .22) for i in range(8)], stone("mole_pebble", (.24, .20, .16), (.09, .07, .055), .6, obj=False, scale=14, bump=.04))
    s = .012 + .055 * r.random(len(pick)) ** 3
    scatter("PEBBLES", P[pick] - N_[pick] * s[:, None] * .25, rand_rot(r, len(pick)), s, r.integers(0, 8, len(pick)), gr, c)
    # roots out of ceiling and walls
    bag = Bag(5 + seed)
    pick = np.where((N_[:, 2] < -.2) & (P[:, 1] > .10) & (P[:, 1] < 2.4))[0]
    for i in r.choice(pick, 54, replace=False):
        big = r.random() < .16
        roots(bag, r, P[i] - N_[i] * .06, unit(N_[i] + (0, 0, -.8) + r.normal(0, .3, 3)), r.uniform(.45, .95) if big else r.uniform(.10, .55), r.uniform(.014, .026) if big else r.uniform(.003, .009), 2 if big else 1, .8, (0, 0, -.55))
    for i in r.choice(np.where((np.abs(N_[:, 2]) < .5) & (P[:, 1] > .10))[0], 26, replace=False):
        T = unit(np.cross(N_[i], (0, r.normal(0, .3), 1)))
        roots(bag, r, P[i] - N_[i] * .01, T + N_[i] * .12, r.uniform(.5, 1.1), r.uniform(.006, .020), 2, .6, tuple(-N_[i] * .35))
    for i in range(len(bag.V)):
        bag.V[i] = np.clip(bag.V[i], (-X + .004, .008, -Z + .004), (X - .004, 9, Z - .004))
    bag.done("ROOTS", mats.wood("mole_root", (.045, .024, .013), (.15, .085, .045), .7, dust=.2, wear=.5), c)
    hang_jar(c, r, t)
    e = np.array([-1.60, .52, -.86])
    B = Bag(31)
    V, F = pebble(91, 26, (1.2, 1, .9), .25)
    B.add((V * .17, F), e - (0, 0, .13))
    B.done("LEDGE", stone("mole_ledge", (.26, .215, .17), (.10, .08, .06), .8), c)
    candle_end(c, e, .62)
    lamp(c, "mole_stub", e + (0, 0, .085), 34, (1, .66, .36), .018)
    e = np.array([.875, .665, DESK + .004])
    candle_end(c, e, .80)
    lamp(c, "mole_desk", e + (0, 0, .095), 62, (1, .69, .40), .020)
    # far daylight through an old shaft: cold and weak against the candle, runs down the back of the animal and over the wall behind it
    lamp(c, "mole_shaft", (-1.52, 1.86, 1.13), 9, (.62, .80, 1.0), .36, "AREA", (-1.40, 1.55, -1), spread=120)

    pantry(c, r, P, N_)
    # desk: a split root on two stones, dolls, laptop of bark with seeds for keys
    bark = mats.wood("mole_bark", (.022, .012, .007), (.090, .050, .027), .72, 1.6, dust=.25, wear=.5)
    slab_ = mats.wood("mole_slab", (.060, .030, .015), (.20, .115, .058), .5, .8, dust=.2, wear=.4)
    B = Bag(2)
    V, F = slab(1.62, .98, .085, 7, .035, 6, .010)
    B.add((V, F), (.56, 1.13, DESK - .085), rz(4))
    B.done("DESK", slab_, c)
    B = Bag(3)
    for x, y, s in ((-.05, .95, .20), (1.10, 1.02, .22), (.50, 1.45, .25)):
        V, F = pebble(int(40 + 10 * x), 26, (1, .9, 1.25), .22)
        B.add((V * s, F), (x, y, DESK - .085 - s * 1.12))
        V, F = pebble(int(60 + 10 * x), 26, (1.1, 1, .85), .22)
        B.add((V * s * 1.15, F), (x + .03, y, -1.02))
    B.done("DESK_STONES", stone("mole_stone", (.17, .145, .12), (.06, .05, .042), .8), c)
    B = Bag(4)
    V, F = slab(.95, .85, .16, 17, .06, 4, .02)
    B.add((V, F), (-1.02, 1.42, -1.16))
    B.done("SEAT", bark, c)
    L = laptop(c, (.50, 1.10, DESK), -36, bark, bark, slab_, .60, 15, 11 + seed, t, "forest" if seed == 0 else None, wob=.012, power=8, top=.006)
    B = Bag(6)
    for x, y, w, h in L.keys(4, 10, (-.44, .20)):
        V, F = pebble(int(r.integers(0, 90)), 9, (w * .5, h * .42, .013), .12, 1.0)
        B.add((V, F), L.P((x, y, .032)), L.R)
    V, F = pebble(77, 12, (.075, .042, .010), .1)
    B.add((V, F), L.P((0, L.D * .36 * -1 - .015, .031)), L.R)
    B.done("KEYS", mats.paint("mole_seed", (.36, .23, .11), .34, .5, .1, .5, .0004), c)
    L.shut()
    dolls(c, (.99, .90, DESK + .004), -8, 5, .17, (1, .10, 0), "mole", seed)
    return c


def hang_jar(c, r, t):
    """jam jar with a candle end, on a wire from a root: the only lamp"""
    at = np.array([.42, .42, .50])
    gl, n = material("mole_glass")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    lw = n.node("ShaderNodeLayerWeight", {0: .35}).outputs[1]
    dirt = n.ramp(n.noise(co, 12, 6, .7), .38, .75, .0, .45)
    tr = n.node("ShaderNodeBsdfTransparent", {0: n.mix((.96, .94, .86), (.42, .27, .13), dirt)})
    n.out(n.node("ShaderNodeMixShader", {0: n.ramp(lw, .2, 1, .03, .45), 1: tr.outputs[0], 2: n.node("ShaderNodeBsdfGlossy", {0: (1, 1, 1), 1: .05}).outputs[0]}))
    prof = [(0, 0), (.070, 0), (.082, .008), (.086, .03), (.086, .165), (.078, .190), (.062, .205), (.062, .235)]
    B = Bag(1)
    B.lathe(spline(prof, 40), at, k=36)
    B.done("JAR", gl, c).visible_shadow = False
    B = Bag(2)
    B.lathe([(0, .243), (.066, .243), (.068, .240), (.068, .212), (.064, .210)], at, k=36)
    B.done("JAR_LID", mats.metal("mole_tin", (.45, .42, .37), .42, (.12, .07, .04), .6, rust=.6), c)
    B = Bag(3)
    top = at + (0, 0, .235)
    for a in (0, 180):
        B.tube(spline([top + rz(a) @ (.068, 0, -.02), top + rz(a) @ (.075, 0, .08), top + (0, 0, .20)], 14), .0028, 6)
    B.tube(spline([top + (0, 0, .20), top + (.012, .01, .32), top + (-.01, .03, .62)], 16), .0032, 6)
    B.done("WIRE", mats.metal("mole_wire", (.35, .26, .18), .5, (.08, .04, .02), .8), c)
    candle_end(c, at)
    lamp(c, "mole_candle", at + (0, 0, .105), 270, (1, .73, .46), .022)


def candle_end(c, at, k=1.0):
    B = Bag(4)
    B.lathe([(0, .004), (.046, .004), (.050, .012), (.048, .062), (.040, .070), (.022, .064), (0, .062)], at, None, k, k=30)
    B.done("CANDLE", flesh("mole_wax", (.24, .165, .085), .5, (.03, .014, .006), .4), c)
    fl, n = material("mole_flame")
    z = n.sep(n.attr("g", "Vector"))[2]
    n.out(n.node("ShaderNodeEmission", {0: (1, .50, .13), 1: 60}))
    fl.cycles.emission_sampling = "NONE"
    B = Bag(5)
    B.lathe(spline([(0, .070), (.010, .082), (.0125, .097), (.008, .120), (.0005, .147)], 20), at, None, k, k=16)
    f = B.done("FLAME", fl, c)
    f.visible_shadow = False


def pantry(c, r, P, N_):
    """board in the back wall with jars of earthworms and acorns, larger stones in the earth"""
    B = Bag(51)
    B.box((1.12, 2.44, .36), (1.02, .34, .035), .006, rot((0, 1, 0), -1.4))
    for x in (.78, 1.46):
        B.tube(spline([(x, 2.72, .12), (x, 2.50, .27), (x + .01, 2.34, .335)], 10), .017, 8)
    B.done("PANTRY", mats.wood("mole_board", (.05, .028, .015), (.19, .115, .06), .7, dust=.3, wear=.5), c)
    G, W, T, A = Bag(52), Bag(53), Bag(54), Bag(55)
    x = .70
    for k in range(4):
        s = r.uniform(.070, .092)
        h = s * r.uniform(2.0, 2.7)
        x += s
        p = np.array([x, 2.40 + r.normal(0, .02), .378 - .0245 * (x - 1.12)])
        G.lathe(spline([(0, .002), (s * .92, .002), (s, .014), (s, h * .78), (s * .78, h * .92), (s * .78, h)], 34), p, k=32)
        T.lathe([(0, h + .010), (s * .80, h + .010), (s * .83, h + .004), (s * .83, h - .02)], p, k=32)
        for _ in range(15):                                          # worms
            m = 26
            a = np.cumsum(r.normal(0, .55, m)) + r.uniform(0, 6)
            q = np.stack([np.cos(a), np.sin(a), r.normal(0, .25, m)], 1).cumsum(0)
            q = q - q.mean(0)
            q = q / np.abs(q).max() * (s * .80)
            q[:, 2] = q[:, 2] * .5 + r.uniform(.12, .62) * h
            q[:, :2] *= np.minimum(1, s * .86 / np.maximum(np.linalg.norm(q[:, :2], axis=1), 1e-6))[:, None]
            W.tube(p + spline(q, 60), .0075 * np.sin(np.linspace(.25, 2.9, 60)) ** .4, 7)
        x += s + r.uniform(.02, .07)
    gl, n = material("jar_glass")
    lw = n.node("ShaderNodeLayerWeight", {0: .35}).outputs[1]
    n.out(n.node("ShaderNodeMixShader", {0: n.ramp(lw, .1, 1, .05, .6), 1: n.node("ShaderNodeBsdfTransparent", {0: (.90, .93, .88)}).outputs[0], 2: n.node("ShaderNodeBsdfGlossy", {0: (1, 1, 1), 1: .05}).outputs[0]}))
    G.done("WORM_JARS", gl, c).visible_shadow = False
    T.done("WORM_LIDS", mats.metal("jar_tin", (.45, .42, .37), .42, (.12, .07, .04), .6, rust=.7), c)
    W.done("WORMS", flesh("worm", (.44, .17, .13), .5, (.012, .004, .003), .25, .6), c)
    for k in range(17):                                              # acorns, some fallen down
        x, y = r.uniform(1.36, 1.60), r.uniform(2.34, 2.50)
        q = np.array([x, y, .392 - .0245 * (x - 1.12)]) if k < 11 else np.array([r.uniform(-.2, 1.7), r.uniform(.25, .75), -1.075])
        R = rot(unit(r.normal(0, 1, 3)), r.uniform(0, 180))
        A.lathe(spline([(0, -.026), (.012, -.022), (.0165, -.004), (.015, .010), (.0155, .0105), (.0195, .012), (.019, .020), (.010, .028), (.003, .029), (.002, .038), (0, .038)], 26), q, R, k=16)
    A.done("ACORNS", mats.wood("acorn", (.09, .045, .018), (.26, .145, .06), .35, .6, dust=.1), c)
    i = np.where((P[:, 1] > 1.6) & (P[:, 1] < 2.5) & (np.abs(N_[:, 2]) < .6) & (P[:, 0] > -1.2))[0]
    B = Bag(56)
    for k in r.choice(i, 13, replace=False):
        s = r.uniform(.05, .17)
        V, F = pebble(int(k % 97), 22, (1, r.uniform(.6, .9), r.uniform(.5, .8)), .24)
        B.add((V * s, F), P[k] - N_[k] * s * .35, rot(unit(r.normal(0, 1, 3)), r.uniform(0, 180)))
    B.done("BOULDERS", stone("mole_boulder", (.27, .225, .18), (.11, .088, .068), .75, obj=True, scale=2.2, bump=.004), c)
