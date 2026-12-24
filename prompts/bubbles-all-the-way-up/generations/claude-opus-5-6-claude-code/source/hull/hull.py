"""The outside of the ship round the window: assets/hull.blend, collection `hull`. b cpu hull/hull.py -- [clay]
Everything is laid out flat (x along the ship, z up, h above the face) and bent onto the hull by parts.bend. Decks every 3.55 m, ring frames every 5.6 m, her window in the middle of a bay."""
import bpy, sys; bpy.ops.wm.read_factory_settings(use_empty=True)
from world import *
sys.path.insert(0, ROOT + "/hull")
import numpy as np
from parts import *
from skin import *
import far, crew
CLAY = "clay" in sys.argv; rng = np.random.default_rng(21); C = bpy.data.collections.new("hull"); bpy.context.scene.collection.children.link(C)
X0, X1, Z0 = -36., 22., -22.; XE = 25.2; BAY, DECK = 5.6, 3.55; RIBS = [2.8 + BAY * k for k in range(-7, 4)]
def clay(n, v=.2): m, g = material(n); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(v, v, v))); return m
if CLAY: M = {k: clay(k) for k in "plate skin part steel pipe dark foil rail bolts rubber weld white dim1 dim2 shade wrap tape chalk fpart fwhite band0 band1 band2 cloth".split()}; M["glass"] = clay("glass", .01)
else:
    M = dict(plate=plates("hull_plate"), skin=painted("hull_skin", (.045, .043, .04), wear=.1, dust=.5), part=painted("hull_part", (.196, .204, .204), wear=.62, dust=.4, vary=.5), steel=painted("hull_steel", (.235, .238, .238), metal=1., wear=.6, rough=.46, dust=.35, vary=.5), pipe=painted("hull_pipe", (.232, .240, .240), metal=.55, wear=.5, rough=.45, dust=.45, vary=.55),
             dark=painted("hull_dark", (.035, .034, .032), wear=.5, dust=.35), foil=foil("hull_foil"), rail=painted("hull_rail", (.27, .205, .092), wear=.95, dust=.4, rough=.5, vary=.6), bolts=painted("hull_bolts", (.22, .222, .22), metal=.8, wear=.7, rough=.45, dust=.3), rubber=rubber("hull_rubber"), weld=painted("hull_weld", (.16, .155, .15), metal=.8, wear=.55, rough=.5), white=painted("hull_white", (.288, .290, .278), wear=.45, dust=.55, vary=.6), glass=blackglass("hull_glass"), shade=shade("hull_shade"), wrap=wrap("hull_wrap"), tape=painted("hull_tape", (.30, .20, .085), wear=0., dust=.35, rough=.34, metal=.5, vary=.5), chalk=painted("hull_chalk", (.52, .51, .47), wear=0., dust=.1, rough=.95, vary=.7), fpart=painted("far_part", (.088, .086, .080), wear=.35, dust=.5, vary=.6, fine=.5), fwhite=painted("far_white", (.135, .128, .112), wear=.2, dust=.5, vary=.7, fine=.4))
    for k, c in enumerate(((.250, .165, .060), (.075, .105, .130), (.095, .125, .078))): M[f"band{k}"] = painted(f"hull_band{k}", c, wear=.55, dust=.35, rough=.55, vary=.5)
    M["cloth"] = cloth("hull_cloth", (.285, .086, .054))
    M["dim1"], M["dim2"] = dimglass("hull_dim_a", (.62, .68, .60), .028), dimglass("hull_dim_b", (.55, .66, .80), .022)
B = {k: Bag() for k in M}; rows = lambda n, a, b: np.linspace(a, b, n)
near = lambda x, z: -14.5 < x < 9.8 and -8.2 < z < 6.5

# ---------------------------------------------------------------- windows: hers at 0,0 is its own asset, here are the others
decks = [-DECK * k for k in range(0, 6)]; WIN = {}
for k, z in enumerate(decks):
    for x in {0: (-5.6, -11.2, -16.8, -22.4, -28., 11.2, 16.8), 1: (-1.4, -4.2, -9.8, -12.6, -18.2, -23.8, 7.), 2: (-7., -9.8, -22.4, 0., 5.6), 3: (-1.4, -4.2, -15.4, -21., 9.8), 4: (-7., -11.2, 4.2, 12.6), 5: (-5.6, -12.6, 1.4)}[k]: WIN[(x, z)] = "glass"
LIDS = [(-4.2, -DECK, 180, True), (-5.6, 0., 180, False), (7., -DECK, 90, True), (-7., -2 * DECK, 0, True), (-22.4, 0., 180, True), (11.2, 0., 0, True)]; WIN[(-1.4, -DECK)] = "shade"; WIN[(-16.8, 0)] = "shade"; WIN[(-9.8, -2 * DECK)] = "shade"; WIN[(-9.8, -DECK)] = "dim1"; WIN[(-11.2, 0)] = "dim2"; WIN[(-4.2, -3 * DECK)] = "dim1"

# ---------------------------------------------------------------- skin under the plates, with one real hole
b = B["skin"]; zs = np.r_[Z0, np.arange(-20, -1, 2.), -1.03, 1.03, np.arange(2., Z1, .5), np.linspace(Z1, Z1 + TURN * R_EDGE, 14), np.linspace(Z1 + TURN * R_EDGE + 1, 34, 12)]; xs = np.r_[X0, np.arange(-34, -1, 4.), -1.03, 1.03, np.arange(4, XE, 4.), XE]; XX, ZZ = np.meshgrid(xs, zs); m, n = XX.shape; i = np.arange(m * n).reshape(m, n); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], 2).reshape(-1, 4)
mid = np.stack([XX.ravel()[q].mean(1), ZZ.ravel()[q].mean(1)], 1); q = q[(np.abs(mid) > 1.03).any(1)]; b.add((np.stack([XX, ZZ, np.full(XX.shape, -.030)], 2).reshape(-1, 3), [q], 0.)); b.add(holed(2.06, FLANGE_OUT - .001, -.20, -.030, .002, .001))

# ---------------------------------------------------------------- plates
def cells(x0, x1, z0, z1, big=3.1):
    w, d = x1 - x0, z1 - z0
    if w > big or (w > 1.7 and rng.random() < .34): c = x0 + w * rng.uniform(.32, .68); return cells(x0, c, z0, z1, big) + cells(c, x1, z0, z1, big)
    if d > 2.4 or (d > 1.1 and rng.random() < .22): c = z0 + d * rng.uniform(.35, .65); return cells(x0, x1, z0, c, big) + cells(x0, x1, c, z1, big)
    return [(x0, x1, z0, z1)]
lines = sorted({Z0} | {round(z + s * 1.05, 3) for z in decks for s in (-1, 1)}) + [2.25, 3.5]; lines = [z for z in lines if z >= Z0]
soil = lambda x, z: math.sin(x * .55 + 1.3) * math.sin(z * .7 + x * .2 + .5)          # slow pattern: which parts of the ship were renewed
RIV, BOL = [], []; PL = []
def rivets(x0, x1, z0, z1, h, pitch=.075, off=.024, sides="NSEW", lost=.02):
    for s in sides:
        L = (x1 - x0 if s in "NS" else z1 - z0) - 2 * off; k = max(2, int(L / pitch)); t = off + np.arange(k + 1) * L / k; t = t[rng.random(k + 1) > lost]
        q = {"N": (x0 + t, np.full(len(t), z1 - off)), "S": (x0 + t, np.full(len(t), z0 + off)), "W": (np.full(len(t), x0 + off), z0 + t), "E": (np.full(len(t), x1 - off), z0 + t)}[s]; RIV.append(np.c_[q[0], q[1], np.full(len(t), h)])
def plate(x0, x1, z0, z1, gen, nz=2, lift=0., tone=None, gap=.0028):
    w, d = x1 - x0 - 2 * gap, z1 - z0 - 2 * gap; h = .006 + .004 * rng.random() + lift; c = rng.normal(0, .0016, 4) * (1.8 if gen == 0 else 1.);
    if near(x0, z0) and rng.random() < .10: c[rng.integers(4)] += rng.uniform(.004, .013)
    def sk(v): u, t = v[:, 0] / w, v[:, 1] / d; return np.stack([0 * u, 0 * u, np.where(v[:, 2] > -.01, c[0] * (1 - u) * (1 - t) + c[1] * u * (1 - t) + c[2] * (1 - u) * t + c[3] * u * t, 0)], 1)
    odd = abs(math.sin(x0 * 12.9898 + z0 * 78.233 + 4.1) * 43758.5453) % 1.; odd = -1.05 if odd < .11 else (.60 if odd > .93 else 0.)      # a few are much older or newer than their neighbours
    B["plate"].add(slab(w, d, -.028 if lift == 0 else 0., h, .0025, nz, sk), tone=(rng.normal(0, .30) + .35 * soil(x0, z0) if tone is None else tone) + odd, at=(x0 + gap, z0 + gap, 0), wh=(w, d, gen))
    if near(x0, z0): rivets(x0, x1, z0, z1, h - .0005, rng.choice((.062, .075, .092)))
def age(x, z): r = soil(x, z) + rng.normal(0, .36); return 0 if r < .50 else (1 if r < 1.0 else 2)      # 0 original paint, 1 newer paint, 2 bare metal
edges = [X0] + RIBS + [XE]      # the last field ends where ship/house.py goes on
for i, (x0, x1) in enumerate(zip(edges[:-1], edges[1:])):                          # every field has its own seed: a change in one place leaves all others as they are
    x0, x1 = x0 + .10, x1 - .10
    for j, (z0, z1) in enumerate(zip(lines[:-1], lines[1:])):
        rng = np.random.default_rng(1000 * i + j + 5)
        deck = next((z for z in decks if abs(z0 - (z - 1.05)) < .01), None); cuts = [x for (x, z) in list(WIN) + [(0., 0.)] if deck is not None and abs(z - deck) < .01 and x0 < x < x1]; k = x0
        for x in sorted(cuts) + [None]:
            e = x1 if x is None else x - 1.05
            if e - k > .12:
                for c in cells(k, e, z0, z1): plate(*c, age(c[0], c[2]))
            if x is not None:
                g = 2 if x == deck == 0 else age(x, deck); B["plate"].add(holed(2.095, FLANGE_OUT if x == 0 else .60, -.028, .0105, .003, .16), tone=.1 if x == deck == 0 else rng.normal(.1, .3), at=(x, deck, 0), local=holed(2.095, .64, 0, 0, .003, .16)[0] + (1.0475, 1.0475, 0), wh=(2.095, 2.095, g)); k = x + 1.05
                if near(x, deck):
                    rivets(x - 1.05, x + 1.05, deck - 1.05, deck + 1.05, .010, .07, .03); a = np.arange(40) * 2 * math.pi / 40; RIV.append(np.c_[x + .72 * np.cos(a), deck + .72 * np.sin(a), np.full(40, .010)])
    z = Z1 - .05; rng = np.random.default_rng(1000 * i + 999)
    for d in (1.42, 1.33): [plate(*c, age(c[0], c[2]), nz=7) for c in cells(x0, x1, z, z + d, 4.2)]; z += d
    for d in (2.4, 2.6, 3., 4., 6., 8.): [plate(*c, age(c[0], 6.), nz=2) for c in cells(x0, x1, z, z + d, 4.)]; z += d

rng = np.random.default_rng(77)
# later repairs: patches over the seams, welded or riveted, a little crooked
def patch(x, z, w, d, turn, gen, how="weld", lift=.010, tone=None):
    p = move(slab(w, d, 0., lift, .003, 2), (-w / 2, -d / 2, 0)); q = move(p, (x, z, .008), turn); B["plate"].add(q, tone=rng.normal(.1, .5) if tone is None else tone, wh=(w, d, gen), local=slab(w, d, 0., lift, .003, 2)[0])
    if how == "weld": e = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)]; B["weld"].add(move(weld([(a, c, .003) for a, c in soft([(*k, 0) for k in e], .03)[:, :2]], .0075), (x, z, .008), turn))
    else:
        for s, L in ((0, w), (1, d)):
            for sg in (-1, 1): n = max(3, int(L / .085)); t = np.linspace(-L / 2 + .03, L / 2 - .03, n); o = np.full(n, sg * ((d if s == 0 else w) / 2 - .026)); v = np.c_[t, o] if s == 0 else np.c_[o, t]; c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn)); BOL.append(np.c_[x + v[:, 0] * c - v[:, 1] * k, z + v[:, 0] * k + v[:, 1] * c, np.full(n, .008 + lift - .0005)])
for a in ((-1.62, 1.34, .62, .48, 2.5, 2, "weld"), (-3.55, -1.32, 1.25, .72, -1.5, 2, "bolt"), (1.72, -1.55, .55, .85, 1., 1, "bolt"), (-6.9, 1.25, .95, .66, 4., 1, "weld"), (-8.05, -2.35, .72, .98, -3., 2, "bolt"), (-1.05, -5.35, 1.4, .8, 1.5, 1, "bolt"), (3.7, -5.1, .8, .62, -7., 2, "weld"), (-10.2, 1.5, 1.35, .9, 1.2, 3, "bolt"),
          (6.6, -1.75, .9, .7, 2., 3, "bolt"), (-4.75, -4.95, .5, .5, 14., 2, "weld"), (-3.2, 2.86, .85, .5, -2., 2, "bolt"), (.95, 1.42, .42, .36, -5., 1, "weld"), (-5.9, -6.1, 1.1, .7, 2., 1, "weld"), (-12.2, -1.9, 1.2, .9, -2., 1, "bolt")): patch(*a)
patch(-3.25, -1.18, .55, .38, 9., 2, "weld", .018)

# ---------------------------------------------------------------- ring frames: T beams with gussets, throwing the short regular shadows
for x in RIBS:
    L = (Z0, Z1 + TURN * R_EDGE + 3.); z = np.r_[np.arange(L[0], Z1, 1.4), np.linspace(Z1, L[1], 26)]; k = 1. + .0 * z
    prof = [(-.105, 0.), (-.105, .012), (-.014, .014), (-.012, .150), (-.080, .152), (-.080, .164), (.080, .164), (.080, .152), (.012, .150), (.014, .014), (.105, .012), (.105, 0.)]; B["part"].add(bar(prof, z, x), tone=rng.normal(0, .3))
    for t in np.arange(-19.4, Z1, .59):
        if abs(x) < 16 and -8 < t: a = [(0, 0, .013), (.09, 0, .013), (.075, 0, .15), (0, 0, .15)]; p = np.array([(u, w, h) for w in (-.004, .004) for u, _, h in a]); f = [np.array([[0, 1, 2, 3], [7, 6, 5, 4], [1, 5, 6, 2], [2, 6, 7, 3]])]; B["part"].add((p + (x + .012, t, 0), f, .3)); B["part"].add((p * (-1, 1, 1) + (x - .012, t, 0), f, .3))
    if abs(x) < 16: t = np.arange(-8., 6., .11); [RIV.append(np.c_[np.full(len(t), x + s * .085), t, np.full(len(t), .012)]) for s in (-1, 1)]; [RIV.append(np.c_[np.full(len(t), x + s * .055), t + .05, np.full(len(t), .164)]) for s in (-1, 1)]

# ---------------------------------------------------------------- the other windows
W = lathe([(.640, 0.), (.640, .021), (.6345, .0265), (.563, .0285), (.556, .022), (.556, .043), (.552, .047), (.470, .0485), (.464, .044), (.444, 0.), (.433, -.008), (.428, -.020)], 72, rub=.004)
for (x, z), kind in WIN.items():
    B["part"].add(W, tone=rng.normal(-.05, .4), at=(x, z, .0)); a = np.arange(48) * 2 * math.pi / 48; B[kind].add((np.r_[[(0, 0, 0)], np.c_[.435 * np.cos(a), .435 * np.sin(a), 0 * a]], [np.array([(0, 1 + i, 1 + (i + 1) % 48) for i in range(48)])], 0.), at=(x, z, -.018))
    a = np.arange(28) * 2 * math.pi / 28 + rng.random(); BOL.append(np.c_[x + .5995 * np.cos(a), z + .5995 * np.sin(a), np.full(28, .027)])
LID = lathe([(.0001, .062), (.26, .058), (.30, .050), (.44, .044), (.47, .052), (.52, .052), (.555, .040), (.60, .034), (.612, .026), (.612, .004), (.60, .0)], 96, rub=.006)
def lid(x, z, turn, shut):
    """storm cover of a window: shut over the glass, or folded back flat on its hinge beside it (turn = side of the hinge)"""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); k = 0. if shut else 1.36; at = (x + k * c, z + k * s, .050 if shut else .034); B["part" if shut else "white"].add(LID, at=at, tone=rng.normal(-.1, .3))
    for a in (30, 90, 150, 210, 270, 330): q = math.radians(a + turn); B["steel"].add(move(box(.10, .05, .028, .006), (at[0] + .55 * math.cos(q), at[1] + .55 * math.sin(q), at[2] + .030), a + turn)); BOL.append(np.array([(at[0] + .55 * math.cos(q), at[1] + .55 * math.sin(q), at[2] + .058)]))
    for o in (-.17, .17): m_ = .68; a0, a1 = (x + .20 * c * (1 if shut else 3.2) - o * s, z + .20 * s * (1 if shut else 3.2) + o * c), (x + (.74 if shut else 1.75) * c - o * s, z + (.74 if shut else 1.75) * s + o * c); L = math.hypot(a1[0] - a0[0], a1[1] - a0[1]); B["steel"].add(move(box(L, .055, .030, .006), ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2, at[2] + .050), turn), tone=.2); B["steel"].add(move(box(.10, .09, .10, .008), (x + .72 * c - o * s, z + .72 * s + o * c, .010), turn))
    B["steel"].add(tube([(x + .72 * c + .25 * s, z + .72 * s - .25 * c, .088), (x + .72 * c - .25 * s, z + .72 * s + .25 * c, .088)], .016, 12))
for a in LIDS: lid(*a)

# ---------------------------------------------------------------- systems
rng = np.random.default_rng(78)
exec(compile(open(ROOT + "/hull/systems.py").read(), "systems.py", "exec"))

# rivets and bolts
R = np.concatenate(RIV); R = R[(np.hypot(R[:, 0], R[:, 1]) > .655)]; d = np.hypot(R[:, 0], R[:, 1]); n = len(R); s = rng.normal(1., .06, n) * np.where(rng.random(n) < .04, 1.35, 1.); fine = d < 5.; best = d < 2.2
B["bolts"].add(many(dome(.0085, .0042, 22, 6), R[best], rng.uniform(0, 360, best.sum()), s[best])); fine &= ~best; B["bolts"].add(many(dome(.0085, .0042, 10, 3), R[fine], rng.uniform(0, 360, fine.sum()), s[fine])); fine |= best; B["bolts"].add(many(dome(.0090, .0045, 6, 2), R[~fine], rng.uniform(0, 360, (~fine).sum()), s[~fine])); Q = np.concatenate(BOL); hexa = bolt(.0105, .009, 0); B["bolts"].add(many(hexa, Q, rng.uniform(0, 360, len(Q)), rng.normal(1, .05, len(Q)))); print("rivets", n, "bolts", len(Q))
for k, b in B.items(): b.mesh("hull_" + k, M[k], C, sharp=5 if k == "chalk" else 35)
far.build(C, M, bend); crew.build(C, M)
for o in C.objects: o.hide_render = False
f = f"{ROOT}/out/hull.blend"; bpy.data.libraries.write(f, {C}, compress=True); os.replace(f, f"{ROOT}/assets/hull.blend"); print("faces:", sum(len(o.data.polygons) for o in C.objects if o.type == "MESH"), "SAVED assets/hull.blend", os.path.getsize(f"{ROOT}/assets/hull.blend") >> 20, "MB")
