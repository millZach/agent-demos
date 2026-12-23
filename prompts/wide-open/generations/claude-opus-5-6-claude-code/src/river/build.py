"""Makes assets/river.blend: the land, the water, the plants and where they stand, the canoe, the birds.   tools/b light river/build.py"""
import math, os, sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/river"]
import bpy, mathutils
import numpy as np
import look, geom, mats, env
from mats import WATER

T0 = time.time(); look.empty(); COL = bpy.data.collections.new("river"); bpy.context.scene.collection.children.link(COL); R = np.random.default_rng(11); total = 0


def mesh(name, m, ms):
    global total
    V, K = np.concatenate(m.V).astype("f4"), np.concatenate(m.K).astype("f4"); T = np.concatenate(m.T) if m.T else np.zeros((0, 3), int); Q = np.concatenate(m.Q) if m.Q else np.zeros((0, 4), int)
    me = bpy.data.meshes.new("river_" + name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); idx = np.concatenate([T.ravel(), Q.ravel()]).astype("i4"); me.loops.add(len(idx)); me.loops.foreach_set("vertex_index", idx)
    st = np.concatenate([np.arange(len(T)) * 3, len(T) * 3 + np.arange(len(Q)) * 4]).astype("i4"); me.polygons.add(len(st)); me.polygons.foreach_set("loop_start", st)
    for x in ms:
        me.materials.append(x)
    me.polygons.foreach_set("material_index", np.concatenate(m.mt + m.mq).astype("i4")); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(st), bool)); a = me.attributes.new("k", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", K.ravel()); total += len(V); print(f"  {name}: {len(V)} points"); return me


def put(me, loc=(0, 0, 0), rot=(0, 0, 0), size=1.0, name=None, **tag):
    o = bpy.data.objects.new(name or me.name, me); COL.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = (size,) * 3 if not hasattr(size, "__len__") else size
    for k, v in tag.items():
        o[k] = v
    return o


def at(az, r, z=0.0):
    a = math.radians(az); return (r * math.sin(a), r * math.cos(a), z)


# ---- where the far bank runs: angle from ahead (plus = right), distance. Two long reaches: down river towards the evening sun, up river towards the sunrise
BANK = [(-125, 40), (-100, 50), (-80, 60), (-62, 74), (-46, 88), (-33, 104), (-26, 150), (-21.5, 250), (-17, 345), (-11, 350), (-7.5, 250), (-3, 160), (4, 116), (15, 99), (30, 95), (41, 104), (46.5, 160), (49.5, 270), (52, 430), (58.5, 440), (61.5, 280), (65, 160), (71, 108), (82, 78), (96, 60), (120, 44)]
baz, bd = np.array(BANK, float).T; fine = np.linspace(-125, 120, 4000); fd = np.exp(np.interp(fine, baz, np.log(bd))); fd = np.exp(np.convolve(np.pad(np.log(fd), 20, "edge"), np.ones(41) / 41, "valid"))
D = lambda a: np.interp(a, fine, fd)
bx = np.stack([fd * np.sin(np.radians(fine)), fd * np.cos(np.radians(fine))], 1); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(bx, axis=0), axis=1))])


def bank(s):
    p = np.array([np.interp(s, arc, bx[:, i]) for i in (0, 1)]); q = np.array([np.interp(s + 3, arc, bx[:, i]) for i in (0, 1)]) - np.array([np.interp(s - 3, arc, bx[:, i]) for i in (0, 1)]); q /= np.linalg.norm(q) + 1e-9; return p, np.array([-q[1], q[0]])          # point, direction away from the river


# ---- surfaces
bark, pale = mats.bark("bark"), mats.bark("pale_bark", (.22, .19, .155), (.46, .43, .37), .15); stalk = mats.plain("stalk", (.10, .15, .035), .5)
G1 = mats.leaf("leaf_deep", (.012, .070, .018), (.030, .140, .024), (.070, .215, .032), .85); G2 = mats.leaf("leaf_mid", (.022, .100, .014), (.056, .200, .024), (.135, .310, .038), .85); G3 = mats.leaf("leaf_fresh", (.045, .150, .014), (.110, .285, .026), (.245, .420, .046), .85); G4 = mats.leaf("leaf_olive", (.034, .080, .016), (.080, .155, .028), (.175, .255, .050), .85); G5 = mats.leaf("leaf_silver", (.050, .125, .052), (.110, .220, .092), (.210, .335, .160), .85); PL = mats.leaf("leaf_palm", (.026, .100, .014), (.068, .195, .024), (.165, .300, .040), .85, rough=.36)
pink, yellow = mats.flower("bloom_pink", (.62, .14, .36), (.82, .34, .56)), mats.flower("bloom_yellow", (.85, .48, .03), (.92, .66, .08))
NF, NB, NH, NP, NV = mats.leaf("near_fern", (.075, .200, .014), (.150, .330, .024), (.29, .45, .045), .92, .5), mats.leaf("near_broad", (.055, .190, .018), (.115, .310, .026), (.25, .45, .045), .92, .33, 30, spots=.8), mats.leaf("near_heart", (.030, .140, .024), (.065, .230, .032), (.14, .33, .044), .9, .28, 8, spots=.5), mats.leaf("near_palm", (.050, .165, .016), (.110, .275, .026), (.23, .39, .042), .9, .34), mats.leaf("near_vine", (.075, .200, .016), (.150, .320, .028), (.28, .44, .050), .92, .38)

# ---- far plants, one mesh each
g = geom
M = {
    "round": mesh("round", g.tree(1, 14.5, 3.2, 4.7, 12, .8, 260, 125, .145), (bark, G2)), "deep": mesh("deep", g.tree(2, 13, 1.8, 4.3, 12, .8, 250, 115, .165, .5), (bark, G1)), "tall": mesh("tall", g.tree(3, 18, 4, 3.7, 10, .8, 250, 115, .14, shape="tall"), (bark, G4)),
    "fresh": mesh("fresh", g.tree(4, 13.5, 3, 4.9, 13, .7, 240, 135, .115, .38, airy=.10, droop=.5), (pale, G3)), "silver": mesh("silver", g.tree(5, 12, 2.6, 4.1, 10, .7, 210, 105, .16, .5, airy=.08), (pale, G5)), "lean": mesh("lean", g.tree(6, 11, 2.0, 4.4, 11, .6, 230, 115, .15, lean=.55, droop=.6), (bark, G2)),
    "giant": mesh("giant", g.tree(7, 23, 14, 8.2, 17, .55, 420, 105, .185, trunk=.46, shape="umbrella", spread=.75), (pale, G2)), "giant2": mesh("giant2", g.tree(8, 21, 10, 6.4, 13, .7, 320, 110, .17, trunk=.40, airy=.08), (pale, G1)),
    "pink": mesh("pink", g.tree(9, 14, 4, 4.6, 12, .75, 250, 110, .15, flowers=1.0, airy=.05), (bark, G2, pink)), "yellow": mesh("yellow", g.tree(10, 16, 5, 4.4, 11, .8, 240, 110, .15, flowers=1.1, airy=.05), (bark, G4, yellow)),
    "hand": mesh("hand", g.candelabra(1, 11, 12), (pale, G5)), "hand2": mesh("hand2", g.candelabra(2, 9, 9, 2.5), (pale, G3)), "palm": mesh("palm", g.palm(1, 12, 4, 11, 2.5, .72, .05, .07), (pale, PL)), "palm1": mesh("palm1", g.palm(2, 13.5, 1, 19, 3.6, .95, .06, .16, .45, n=44), (bark, PL)), "palm2": mesh("palm2", g.palm(3, 4.5, 1, 17, 4.2, .9, .07, .17, .4, 85, -5, 44), (bark, PL)),
    "fan": mesh("fan", g.fan_palm(1, 12, 18), (bark, PL)), "shrub": mesh("shrub", g.shrub(1, per=95, leaf=.125), (bark, G2)), "shrub2": mesh("shrub2", g.shrub(2, 2.3, 1.9, 104, 85, .16, .6), (bark, G3)), "shrub3": mesh("shrub3", g.shrub(3, 1.7, 3.0, 96, 90, .13, .4), (bark, G1)),
    "thicket": mesh("thicket", g.shrub(4, 3.0, 5.5, 160, 150, .17, .5), (bark, G1)), "thicket2": mesh("thicket2", g.shrub(5, 2.8, 6.5, 160, 150, .16, .45), (bark, G2)),
    "curtain": mesh("curtain", g.curtain(1, 5, 8, 90, .15), (bark, G2)), "curtain2": mesh("curtain2", g.curtain(2, 6, 6.5, 90, .17), (bark, G3)), "reeds": mesh("reeds", g.reeds(1, 170), (stalk, G3))}

far = 0
def stand(kind, s, off, size, row, turn=None, dz=0.0):
    global far
    p, n = bank(s); p = p + n * off
    ang = math.degrees(math.atan2(p[0], p[1])); 
    if np.hypot(*p) > 470:
        return
    face = math.atan2(n[1], n[0]) - math.pi / 2; z = WATER + .25 + min(3.0, off * .10) + dz; far += 1
    return put(M[kind], (p[0], p[1], z), (0, 0, face + R.normal(0, .12) if turn == "face" else R.uniform(0, 6.28)), size, f"river_far_{kind}_{far}", row=row, seed=int(R.integers(1e6)))


L = arc[-1]; vary = lambda s, k: .5 + .5 * math.sin(s * .071 + k) * math.sin(s * .029 + 2.1 * k) + .25 * math.sin(s * .173 + k * 3)
def row(gap, off, kinds, weights, size, n, spread=1.5, turn=None):
    s = R.uniform(0, gap); w = np.array(weights, float); w /= w.sum()
    while s < L:
        p, _ = bank(s); d = np.hypot(*p); k = kinds[R.choice(len(kinds), p=w)]; stand(k, s, off + R.normal(0, spread), size * R.uniform(.82, 1.18) * (.84 + .30 * vary(s, n)), n, "face" if k.startswith("curtain") or k == "lean" else None); s += gap * R.uniform(.7, 1.35) * (1 if d < 190 else 1.35)


row(2.7, .6, ["shrub", "shrub2", "shrub3", "reeds", "palm2"], [3, 3, 2.5, 3, .5], .95, 0, .7); row(6.0, 1.8, ["curtain", "curtain2", "lean"], [3, 2.5, 2.2], 1.0, 1, .5)
row(4.4, 4.2, ["round", "deep", "fresh", "silver", "hand", "hand2", "palm", "palm2", "fan"], [2, 2.4, 2, 1.2, 1.5, 1.2, 1.6, 1, .5], .80, 2, 1.2); row(5.4, 9.5, ["round", "deep", "tall", "fresh", "palm", "palm1", "fan", "silver"], [2.4, 2.4, 2, 1.4, 1.3, 1.2, .8, .7], .95, 3, 1.6)
for off_, sz_ in ((3.6, .85), (8.0, 1.15), (13.0, 1.45), (20.0, 1.7)):                 # what closes the wall between the trunks
    row(4.0, off_, ["thicket", "thicket2"], [1.3, 1], sz_, 7, .8)
row(7.0, 17, ["round", "tall", "deep", "giant2", "palm1"], [2, 2.4, 2, .8, 1.0], 1.05, 4, 2.5); row(19, 28, ["giant", "giant2", "tall"], [2, 1.2, .8], .95, 5, 4)
def s_at(az):
    return float(np.interp(az, fine, arc))
for kind, az, off, size in (("pink", 10.5, 3.2, .92), ("yellow", 33, 6.5, .95), ("pink", -43, 5, .9), ("yellow", -5.2, 5, 1.0), ("giant", 20, 22, .92), ("giant", -36, 20, .85), ("giant2", 38, 18, .95), ("giant", 73, 22, .72), ("pink", 63.2, 3, 1.0), ("fan", 24, 6, 1.08), ("palm1", 7, 8, 1.1), ("palm1", 14.5, 9, 1.05), ("palm", -39, 5, 1.1)):
    stand(kind, s_at(az), off, size, 6)
for i in range(46):                                                       # behind us: only shade and reflections
    a = R.uniform(122, 238); put(M[["round", "deep", "shrub", "palm2", "fresh", "shrub3"][i % 6]], at(a, R.uniform(12.5, 24), -1.3), (0, 0, R.uniform(0, 6.28)), R.uniform(.75, 1.0), f"river_back_{i}", row=9)

# ---- land and water
az = np.concatenate([np.linspace(-128, 128, 257)]); q = np.concatenate([np.linspace(0, 11, 6), np.linspace(11.6, 30, 40), [34, 40]]); A, Q = np.meshgrid(np.radians(az), q, indexing="ij"); x, y = Q * np.sin(A), Q * np.cos(A); n1 = look.noise(np.stack([x.ravel() * .35, y.ravel() * .35, 0 * x.ravel()], 1), 1).reshape(x.shape); n2 = look.noise(np.stack([x.ravel() * 1.4, y.ravel() * 1.4, 0 * x.ravel()], 1), 2).reshape(x.shape)
ed = Q - 12.6 - 1.0 * n1; z = -1.2 + .05 * n2 + .05 * n1 - 1.5 / (1 + np.exp(-(ed - .8) * 1.5)); sx, sy, _ = at(28.5, 24.8); u = (x - sx) * math.cos(.35) + (y - sy) * math.sin(.35); v = -(x - sx) * math.sin(.35) + (y - sy) * math.cos(.35); bar = np.exp(-(u / 4.6) ** 4 - (np.abs(v) / 1.9) ** 2.6); z = np.maximum(z, -2.7 + bar * (1.22 + .10 * n1 + .05 * n2)); z[Q > 32] = -3
land = mats.land(); m = g.Mesh(); m.sheet(np.stack([x, y, z], -1), np.zeros(x.shape + (3,))); put(mesh("bank_near", m, [land]), name="river_bank_near")
s = np.linspace(0, L, 700); P, N = zip(*[bank(v) for v in s]); P, N = np.array(P), np.array(N); off = np.array([-3, -1, 0, 1.2, 3, 7, 14, 30, 60]); h = np.array([-1.2, -.35, .12, .35, .55, .9, 1.6, 3.2, 5]); gd = np.stack([np.concatenate([P + N * o, np.full((len(s), 1), WATER + hh)], 1) for o, hh in zip(off, h)], 1); gd[..., 2] += (look.noise(gd.reshape(-1, 3) * .4, 3) * .18).reshape(gd.shape[:2]); m = g.Mesh(); m.sheet(gd, np.zeros(gd.shape)); put(mesh("bank_far", m, [land]), name="river_bank_far")
m = g.Mesh(); m.sheet(np.array([[(-520, 6, WATER), (-520, 560, WATER)], [(620, 6, WATER), (620, 560, WATER)]]), np.zeros((2, 2, 3))); put(mesh("water", m, [mats.water()]), name="river_water_top"); m = g.Mesh(); m.sheet(np.array([[(-520, -60, WATER), (-520, 6, WATER)], [(620, -60, WATER), (620, 6, WATER)]]), np.zeros((2, 2, 3))); put(bpy.data.meshes["river_water"], name="river_water_back", loc=(0, 12.0, -0.0), rot=(0, 0, math.pi))

# ---- near plants: every leaf is its own object so that it can move
LF = {"fern0": mesh("fern0", g.fern(1), (stalk, NF)), "fern1": mesh("fern1", g.fern(2, 1, 24, 60, 85), (stalk, NF)), "palm0": mesh("nfrond0", g.frond(1, 3.0, 62, 92), (stalk, NP)), "palm1": mesh("nfrond1", g.frond(2, 2.7, 70, 80, side=.05), (stalk, NP)), "oar0": mesh("oar0", g.big_leaf(1, 1.7, .25, 78, 70, .9, 7), (stalk, NB)), "oar1": mesh("oar1", g.big_leaf(2, 1.5, .24, 80, 105, .8, 12), (stalk, NB)), "oar2": mesh("oar2", g.big_leaf(3, 1.35, .22, 84, 40, .7, 3), (stalk, NB)),
      "heart0": mesh("heart0", g.big_leaf(4, .62, .27, 74, 70, 1.0, 0, .25, .02, "heart", 48, 17), (stalk, NH)), "heart1": mesh("heart1", g.big_leaf(5, .5, .22, 66, 95, .8, 0, .3, .03, "heart", 48, 17), (stalk, NH)), "vine0": mesh("vine0", g.vine(1, 2.2), (stalk, NV)), "vine1": mesh("vine1", g.vine(2, 1.5, .13, .10), (stalk, NV)), "vine2": mesh("vine2", g.vine(3, 2.9, .09, .07, .2), (stalk, NV))}
near = 0
def one(kind, loc, yaw, tilt=0.0, size=1.0, sway=1.0, roll=0.0):
    global near
    near += 1; return put(LF[kind], loc, (roll, -math.radians(tilt), math.radians(yaw)), size, f"river_near_{kind}_{near}", sway=sway, seed=int(R.integers(1e6)))
def clump(kinds, a, r, n, size, tilt=(-12, 12), z=-1.22, sway=1.0, rad=.12, first=0):
    c = np.array(at(a, r, z))
    for i in range(n):
        yaw = 137.5 * i + first + R.uniform(-22, 22); b = c + np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0]) * rad * R.uniform(.4, 1); one(kinds[i % len(kinds)], b, yaw, R.uniform(*tilt), size * R.uniform(.78, 1.12), sway, R.normal(0, .12))
ferns, hearts, oars, palms = ("fern0", "fern1"), ("heart0", "heart1"), ("oar0", "oar1", "oar2"), ("palm0", "palm1")
for a, r, n, s in ((-38, 8.1, 13, 1.45), (-47, 8.3, 14, 1.75), (-57, 8.0, 13, 1.6), (-66, 8.2, 13, 1.7), (-78, 8.0, 12, 1.6), (-30, 8.3, 12, 1.6), (12.5, 8.4, 11, 1.5), (33, 8.3, 13, 1.75), (43.5, 8.4, 13, 1.65), (69, 8.2, 14, 1.6), (77, 8.0, 13, 1.75), (88, 8.2, 13, 1.7), (-4, 8.6, 10, 1.4)):
    clump(ferns, a, r, n, s, (-14, 16), sway=.8)
for a, r, n, s in ((-43, 9.2, 8, 1.35), (-61, 8.8, 9, 1.55), (-52, 9.6, 8, 1.7), (73, 9.0, 9, 1.45), (83, 8.7, 9, 1.6), (42.5, 8.8, 8, 1.45)):
    clump(hearts, a, r, n, s, (-16, 14), sway=1.0, rad=.18)
for a, r, n, s in ((-54, 10.8, 9, 1.45), (-70, 9.8, 9, 1.6), (-84, 9.4, 8, 1.6), (79, 10.4, 9, 1.55), (92, 9.4, 8, 1.6), (-48.5, 12.0, 7, 1.2)):
    clump(oars, a, r, n, s, (-14, 6), sway=1.1, rad=.22)
for a, r, n, s, z in ((-60, 10.2, 15, 1.15, -.7), (-75, 11, 14, 1.3, -.2), (85, 10.6, 15, 1.2, -.6), (71.5, 12.4, 13, 1.05, -.8), (-45.5, 13.2, 12, 1.0, -.9)):
    clump(palms, a, r, n, s, (-38, 14), z, 1.0, .08); c = at(a, r, -1.4); m = g.Mesh(); m.tube([c, (c[0], c[1], z + .05)], [.16, .11], 9, 0); put(mesh(f"stump{int(a)}", m, [bark]))
for i, a in enumerate((-55, -58.5, -62, -63.5, -68, -72, -77, -82, 74.5, 78, 80, 84, 87, 92)):                    # climbers hanging from the eave
    one(("vine0", "vine1", "vine2")[i % 3], at(a, 8.12, 2.16 + R.uniform(-.05, .05)), R.uniform(0, 360), 0, R.uniform(.6, 1.0), 1.6)
for i, (a, r) in enumerate(((-65.5, 12.6), (81, 13.2))):                                                         # two big trunks close by, with climbers on them
    m = g.Mesh(); b = np.array(at(a, r, -1.6)); u = np.linspace(0, 1, 14)[:, None]; m.tube(b + np.array([.5 * (-1) ** i, 0, 0]) * u ** 2 + np.array([0, 0, 13.0]) * u, .34 * (1.75 - 1.9 * u[:, 0] + 1.1 * u[:, 0] ** 2), 18, 0); put(mesh(f"trunk{i}", m, [bark])); put(M["round"], (b[0], b[1], 2.5), (0, 0, i * 2.0), 1.05, row=9)
    for j in range(16):
        th = R.uniform(0, 6.28); one("heart1", (b[0] + .36 * math.cos(th), b[1] + .36 * math.sin(th), R.uniform(-1, 3.6)), math.degrees(th), R.uniform(-55, -25), R.uniform(.5, .9), .6)
    for j in range(5):
        th = R.uniform(0, 6.28); one(("vine0", "vine2")[j % 2], (b[0] + .9 * math.cos(th), b[1] + .9 * math.sin(th), R.uniform(2.6, 3.8)), R.uniform(0, 360), 0, R.uniform(1.1, 1.6), 1.6)

# ---- the canoe, on a bar of mud
n, k = 40, 13; u = np.linspace(-1, 1, n); th = np.linspace(-1, 1, k); half = .40 * (1 - np.abs(u) ** 2.6) ** .62 + .004; keel = .02 + .34 * np.abs(u) ** 5; top = .40 + .22 * np.abs(u) ** 3; m = g.Mesh()
def hull(inset):
    v = np.zeros((n, k, 3)); w = np.maximum(half - inset, .002); a = th * math.pi / 2; v[..., 0] = (u * (3.25 - inset * 3))[:, None]; v[..., 1] = w[:, None] * np.sign(a) * np.abs(np.sin(a)) ** .72; v[..., 2] = (keel + inset)[:, None] + (top - keel - inset)[:, None] * (1 - np.cos(a)) ** 1.05; return v
a, b = hull(0), hull(.035); c = np.zeros(a.shape); m.sheet(a, c); m.sheet(b[:, ::-1], c)
for e in (0, -1):
    m.sheet(np.stack([a[:, e], b[:, e] + (0, 0, .0)], 1)[:, ::(1 if e else -1)], np.zeros((n, 2, 3)))
for xx in (-1.35, .55, 1.75):
    w = float(np.interp(xx / 3.25, u, half)) * .92; m.add([(xx + i * .11, j * w, .315 + kz * .025) for i in (-1, 1) for j in (-1, 1) for kz in (0, 1)], (0, 0, .5), quad=[(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)])
p = g.curve((-.9, .13, .36), (1.0, -.05, .43), 0, 5); m.tube(p, .016, 6); m.leaves([p[-1]], [(1, -.09, .04)], [(0, .2, 1)], .55, .15, "leaf", 0, .5)
sx, sy, _ = at(28.0, 24.6); cn = put(mesh("canoe", m, [mats.wood()]), (sx, sy, -1.66), (math.radians(5), math.radians(-3.5), math.radians(24)), 1.0, "river_canoe")

# ---- birds: a body and two wings each
bw, bd2 = mats.plain("bird_white", (.80, .78, .72), .6, .3), mats.plain("bird_dark", (.035, .032, .03), .6)
def bird(name, mat, span, body, tail, neck):
    m = g.Mesh(); m.tube([(0, y * body, z * body) for y, z in ((-.5 - tail, .0), (-.45, 0), (-.2, 0), (.15, .01), (.42, .03), (.5 + neck * .5, .04 + neck * .12), (.58 + neck, .05))], np.array([.006, .05, .11, .12, .07, .035, .004]) * body, 6); b = mesh(name + "_body", m, [mat]); w = []
    for s in (1, -1):
        m = g.Mesh(); xs = np.linspace(0, 1, 6); c = np.array([.30, .32, .30, .24, .16, .03]) * span * .55; gr = np.stack([np.stack([s * xs * span / 2, .10 * np.sin(xs * 2.4) * span + c * .45 - .06 * span * xs ** 2, .02 * np.sin(xs * 3) * span], 1), np.stack([s * xs * span / 2, .10 * np.sin(xs * 2.4) * span - c * .55 - .06 * span * xs ** 2, 0 * xs], 1)], 1); m.sheet(gr, np.zeros(gr.shape)); w.append(mesh(f"{name}_wing{s}", m, [mat]))
    return b, w
def flock(name, parts, n, **tag):
    for i in range(n):
        b = put(parts[0], (0, -300, -50), name=f"river_bird_{name}_{i}", flock=name, idx=i)
        for s, w in zip((1, -1), parts[1]):
            o = put(w, name=f"river_wing_{name}_{i}_{'r' if s > 0 else 'l'}", side=s); o.parent = b
flock("dusk", bird("dusk", bd2, .95, .42, .25, .1), 7); flock("bat", bird("bat", bd2, .42, .13, .05, 0), 5); flock("egret", bird("egret", bw, 1.0, .5, .35, .02), 4)

tmp = f"{look.HERE}/assets/river.tmp.blend"; bpy.data.libraries.write(tmp, {COL, env.env(), env.horizon(), mats.air()}, compress=False); os.replace(tmp, f"{look.HERE}/assets/river.blend")
print(f"DONE {total} points, {len(COL.objects)} objects ({far} far, {near} near), {os.path.getsize(f'{look.HERE}/assets/river.blend') / 1e6:.0f} MB, {time.time() - T0:.0f} s, memory {look.memory():.1f} GB")
