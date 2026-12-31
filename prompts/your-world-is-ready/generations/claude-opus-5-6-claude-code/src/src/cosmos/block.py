"""The blue crystal that holds the universe.

    from cosmos import block
    block.add(sc, size, t, q)       the block with its long side `size` metres, upper face up (+Z). For `pixel` and everybody else.
                                    THE ORIGIN IS THE POINT WE COME FROM: it lies inside, .05 * size under the upper face.
                                    The block reaches from block.LO * size to block.HI * size.
    block.alone(sc, t, q)           the picture of `cosmos` itself (32.1 to 33.2 s), with its lamps

q: "still" everything, "draft" the same with fewer things, "far" only crystal and light (for a block smaller than 300 picture points)
"""
import os

import bpy
import numpy as np

from common import film, move
from cosmos import cast
from cosmos.nodes import G, Num, material

L = 783.0
LO, HI = np.array([-.42, -.38, -.30]), np.array([.58, .24, .05])
TOP = HI[2]
PAD = np.array([.265, .095])                                            # middle of the pad with the wire
PAD_R = .072
PAD2 = np.array([-.315, -.275])
WIRE_R = .0165
WIRE = [(0, 0, .018), (0, .0, .075), (.012, .012, .16), (.07, .05, .255), (.19, .12, .305), (.36, .21, .275), (.55, .31, .13), (.68, .375, -.12), (.72, .395, -.285)]


def ramp(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return float(x * x * (3 - 2 * x))


# ---------------------------------------------------------------- the crystal: a box whose edges have small breaks
def widths(rng, n, base=.0034, chips=16, deep=.0100):
    s = np.linspace(0, 1, n)
    w = base * (1 + .35 * np.interp(s, np.linspace(0, 1, 60), rng.random(60)) + .25 * rng.random(n))
    for _ in range(chips):
        c, h, r = rng.random(), deep * rng.random() ** 2.6, rng.uniform(.4, 1.3)
        b = h * r * 1.6 + .0012
        w = np.maximum(w, h * np.sqrt(np.clip(1 - ((s - c) / b) ** 2, 0, 1)) * (1 + .12 * rng.standard_normal(n)))
    k = np.clip(np.minimum(s, 1 - s) / .012, 0, 1)
    return w * k + base * 1.5 * (1 - k)


def crystal_mesh(n=420):
    rng = np.random.default_rng(12)
    V, F, M = [], [], []
    size = HI - LO

    def put(p):
        V.append(p)
        return len(V) - 1
    # one line of points on each face along each of its edges
    line = {}
    for c in range(3):                                                 # direction of the edge
        a, b = [k for k in range(3) if k != c]
        for sa in (0, 1):
            for sb in (0, 1):
                low = (a == 2 and sa == 0) or (b == 2 and sb == 0)
                wa = widths(rng, n, chips=26 if low else 13, deep=.016 if low else .0085)
                wb = widths(rng, n, chips=0) * .5 + wa * rng.uniform(.5, .9)
                if b == 2 and sb == 1:                                         # the upper edge is a narrow slanting ledge: one sees it from above as a line of light
                    wa, wb = np.maximum(wa * 1.2, .0052 * (1 + .25 * rng.standard_normal(n).cumsum() / n ** .5)), wa * .75
                e = .0050
                s = LO[c] + e + (size[c] - 2 * e) * np.linspace(0, 1, n)
                pa, pb = np.zeros((n, 3)), np.zeros((n, 3))
                A, B = (HI if sa else LO)[a], (HI if sb else LO)[b]
                ia, ib = (-1 if sa else 1), (-1 if sb else 1)
                wa[[0, -1]] = wb[[0, -1]] = e
                pa[:, c], pa[:, a], pa[:, b] = s, A, B + ib * wb               # lies on face a
                pb[:, c], pb[:, a], pb[:, b] = s, A + ia * wa, B               # lies on face b
                mid = (pa + pb) / 2                                            # the break is hollow
                mid[:, a] += ia * wa * .10
                mid[:, b] += ib * wb * .10
                ids = [[put(p) for p in q] for q in (pa, mid, pb)]
                line[(a, sa, b, sb)], line[(b, sb, a, sa)] = ids[0], ids[2]
                for r in range(2):
                    for i in range(n - 1):
                        F.append((ids[r][i], ids[r][i + 1], ids[r + 1][i + 1], ids[r + 1][i])), M.append(2)
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for sa in (0, 1):
            lo_b, hi_b = line[(a, sa, b, 0)], line[(a, sa, b, 1)]              # run along c
            lo_c, hi_c = line[(a, sa, c, 0)], line[(a, sa, c, 1)]              # run along b
            loop = lo_c + hi_b + hi_c[::-1] + lo_b[::-1]
            F.append(tuple(loop)), M.append(0 if a == 2 and sa == 1 else 1 if a != 2 else 3)
    # corners
    ends = {}
    for (a, sa, b, sb), ids in line.items():
        c = 3 - a - b
        for sc_, i in ((0, ids[0]), (1, ids[-1])):
            key = [0, 0, 0]
            key[a], key[b], key[c] = sa, sb, sc_
            ends.setdefault(tuple(key), []).append(i)
    me = bpy.data.meshes.new("CRYSTAL")
    me.from_pydata([tuple(v) for v in V], [], F)
    me.polygons.foreach_set("material_index", M)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    open_ = sum(e.is_boundary for e in bm.edges)
    vol = bm.calc_volume(signed=True)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    print("crystal", len(me.vertices), "points, open edges", open_, "volume", round(vol, 4), flush=True)
    return me


def link(sc, ob, up):
    sc.collection.objects.link(ob)
    ob.parent = up
    return ob


def crystal_materials(ior_, leak_=1.0, foot_=1.0):
    """both may be functions of the second"""
    out = []
    # 0 upper face: polished, with a thin see-through film of metal, dust, fine scratches
    m, g = material("TOPFACE")
    ior, leak = g.num(ior_), g.num(leak_)
    p = g.geo("Position")
    o = g.new("ShaderNodeTexCoord")
    from cosmos.nodes import X
    p = X(g, o.outputs["Object"])
    n1 = g.noise(p, 9, 6, .6)
    n2 = g.noise(p, 160, 4, .6)
    spots = g.step(.70, .78, g.noise(p, 45, 2))
    bump = g.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .25, .0006
    g.put(bump.inputs["Height"], n2 + n1 * .6)
    s = g.bsdf(Base_Color=(1, 1, 1), Transmission_Weight=1.0, IOR=ior, Roughness=.025 + g.step(.45, .8, n1) * .05 + spots * .12, Normal=X(g, bump.outputs[0]))
    g.out(s)
    out.append(m)
    # 1 side: sawn. Fine upright marks, a line where the saw was changed for breaking
    m, g = material("SIDEFACE")
    ior, leak = g.num(ior_), g.num(leak_)
    o = g.new("ShaderNodeTexCoord")
    p = X(g, o.outputs["Object"])
    q = g.new("ShaderNodeMapping")
    g.put(q.inputs[0], p)
    q.inputs["Scale"].default_value = (1, 1, .12)
    marks = g.noise(X(g, q.outputs[0]), 230, 6, .72)
    fine = g.noise(X(g, q.outputs[0]), 900, 3, .6)
    rough = g.noise(p, 70, 5, .65)
    x, y, z = g.sep(p)
    cut = g.step(-.105, -.118, z + rough * .012)                         # above: cut with the saw. Below: broken off, rougher
    line = g.step(.010, .0, (z + .111 + (rough - .5) * .012).abs())
    ridge = g.step(.52, .74, marks) * (1 - cut * .75) + g.step(.55, .8, rough) * cut * .7
    bump = g.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .6, .0022
    g.put(bump.inputs["Height"], marks * (1 - cut * .7) + fine * .3 + rough * (.5 + cut * 1.2))
    high = g.step(-.30, .05, z) ** 2.2
    g.out(g.bsdf(Base_Color=(1, 1, 1), Transmission_Weight=1.0, IOR=ior, Roughness=.12 + .12 * rough + cut * .16, Normal=X(g, bump.outputs[0]),
                 Emission_Color=(.012, .16, 1.0), Emission_Strength=leak * (.010 + .16 * ridge + .30 * line) * (.25 + 1.5 * high)))
    out.append(m)
    # 2 breaks along the edges: shell shaped, clear
    m, g = material("BREAKS")
    ior, leak = g.num(ior_), g.num(leak_)
    o = g.new("ShaderNodeTexCoord")
    p = X(g, o.outputs["Object"])
    n = g.noise(p, 210, 3)
    _, _, z = g.sep(p)
    # the breaks along the lower edges shine only when the crystal has become deep: from close above, two of them looked like flat blue ovals behind the web (32.3 to 32.5 s)
    leak = leak * g.mix(g.step(-.20, -.26, z), 1.0, g.num(foot_))
    bump = g.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .8, .0025
    g.put(bump.inputs["Height"], n)
    g.out(g.bsdf(Base_Color=(1, 1, 1), Transmission_Weight=1.0, IOR=ior, Roughness=.10, Normal=X(g, bump.outputs[0]),
                 Emission_Color=(.10, .42, 1.0), Emission_Strength=leak * (.35 + 2.6 * n ** 2.0)))
    out.append(m)
    # 3 underside: silver mirror
    m, g = material("UNDERSIDE")
    g.out(g.bsdf(Base_Color=(.80, .82, .85), Metallic=1.0, Roughness=.28))
    out.append(m)
    return out


# ---------------------------------------------------------------- light inside
def glow_volume(sc, up, power, absorb=0.0):
    """the whole crystal shines a little, and it swallows light on the way: what lies deeper is darker and bluer"""
    me = bpy.data.meshes.new("GLOW")
    a, b = LO + .0045, HI - .0045
    v = [(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    m, g = material("GLOW")
    power, absorb_ = g.num(power), g.num(absorb)
    n = g.new("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD")
    n.inputs[0].default_value = (1, 0, 0)
    inv = 1 / g.vec("LENGTH", X(g, n.outputs[0]))                        # one over the size of the block in the world, whatever its parents are
    e = g.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (.002, .06, 1.0, 1)
    g.put(e.inputs["Strength"], inv * power)
    s = X(g, e.outputs[0])
    if callable(absorb) or absorb > 0:
        q = g.new("ShaderNodeVolumeAbsorption")
        q.inputs["Color"].default_value = (.0, .52, .90, 1)               # swallows (1 - colour) * density of each colour
        g.put(q.inputs["Density"], inv * (absorb_ * 9.0))
        s = g.add(s, X(g, q.outputs[0]))
    o = g.new("ShaderNodeOutputMaterial")
    g.t.links.new(s.s, o.inputs["Volume"])
    me.materials.append(m)
    ob = link(sc, bpy.data.objects.new("GLOW", me), up)
    ob.visible_shadow = False
    return ob


VDB = "/root/worlds/cache/cosmos/web.vdb"


DEPTH, BRIGHTER = .13, 1.5


def below(g, z):
    return ((z - TOP) / DEPTH).exp() * BRIGHTER + .12


def web_volume(sc, up, size, power, deep=0.0):
    """the soft light of the web: density of the grown universe as a shining volume (cache/cosmos/web.vdb from vdb.py)"""
    if not os.path.exists(VDB):
        return None
    v = bpy.data.volumes.new("WEBGLOW")
    v.filepath = VDB
    v.render.space = "OBJECT"                                           # same look at any scale of the parents: `pixel` works in millimetres under an empty of .001
    m, g = material("WEBGLOW")
    power, deep_ = g.num(power), g.num(deep)
    n = g.new("ShaderNodeAttribute", attribute_name="density")
    d = X(g, n.outputs["Fac"])
    if callable(deep) or deep > 0:                                        # most of the light is made just under the upper face
        o = g.new("ShaderNodeTexCoord")
        _, _, z = g.sep(X(g, o.outputs["Object"]))
        d = d * g.mix(deep_, 1.0, below(g, z))
    k = g.step(.5, 9.0, d)                                               # two plain colours, so that `recolour` of `pixel` can change them
    e = g.add(g.emission((.004, .085, 1.0), d * power * (1 - k)), g.emission((.10, .42, 1.0), d * power * k))
    o = g.new("ShaderNodeOutputMaterial")
    g.t.links.new(e.s, o.inputs["Volume"])
    v.materials.append(m)
    ob = link(sc, bpy.data.objects.new("WEBGLOW", v), up)
    ob.visible_shadow = False
    return ob


from cosmos.nodes import X                                               # noqa: E402


def layer(sc, up, power):
    """the thin layer under the upper face where the light is made: brightest near the metal, cloudy as real ones are"""
    a, b = LO + .012, HI - .012
    z = TOP - .010
    me = bpy.data.meshes.new("LAYER")
    me.from_pydata([(a[0], a[1], z), (b[0], a[1], z), (b[0], b[1], z), (a[0], b[1], z)], [], [(0, 1, 2, 3)])
    m, g = material("LAYER")
    power = g.num(power)
    o = g.new("ShaderNodeTexCoord")
    p = X(g, o.outputs["Object"])
    x, y, _ = g.sep(p)
    d1 = ((x - float(PAD[0])) ** 2 + (y - float(PAD[1])) ** 2).sqrt()
    d2 = ((x - float(PAD2[0])) ** 2 + (y - float(PAD2[1])) ** 2).sqrt()
    n = g.noise(p, 7, 7, .62)
    fine = g.noise(p, 60, 4, .6)
    f1 = ((y - .098).abs() * -20.0).exp() * g.step(-.42, -.25, x)                # along the gold fingers
    f2 = ((x - .266).abs() * -20.0).exp() * g.step(.2, .0, y)
    f3 = ((y + .276).abs() * -20.0).exp() * g.step(.22, .05, x)
    f = (.10 + 1.9 * (d1 * -9.0).exp() + 1.1 * (d2 * -11.0).exp() + .55 * (f1 + f2 + f3)) * (.45 + 1.1 * g.step(.3, .75, n)) * (.8 + .4 * fine)
    g.out(g.add(g.clear(), g.emission((.004, .11, 1.0), f * power)))
    me.materials.append(m)
    ob = link(sc, bpy.data.objects.new("LAYER", me), up)
    ob.visible_shadow = False
    return ob


# ---------------------------------------------------------------- gold
def disc(r0, r1, z0, z1, K=96, wob=.006, seed=1, bev=.0015):
    """a thin round plate with an uneven edge"""
    rng = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    w = 1 + wob * np.interp(np.arange(K) / K, np.linspace(0, 1, 13), np.r_[(q := rng.normal(0, 1, 12)), q[0]])
    rings = [(r1 * w, z0), (r1 * w, z1 - bev), (r1 * w - bev, z1)]
    V = np.concatenate([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(K, z)], 1) for r, z in rings])
    k = np.arange(K)
    F = [tuple(k + 2 * K)]
    for j in range(2):
        F += [tuple(q) for q in np.stack([k + j * K, np.roll(k, -1) + j * K, np.roll(k, -1) + (j + 1) * K, k + (j + 1) * K], 1)]
    return V, F


def CALM(s):
    """1 while the thin gold strips lie close before the lens"""
    return 1 - ramp(s, 32.76, 32.94)


def gold_near():
    """our own picture only: evaporated gold, brushed. What it mirrors is a studio of soft lamps with dark gaps and the blue of the block; the wire stands before it.
    The world stays black, because the same lamps would lie as a gray veil on the crystal. Towards 33.2 s it becomes the gold that `pixel` has"""
    m = bpy.data.materials["PADGOLD"]
    g = G(m.node_tree, False)
    near = g.num(lambda s: 1 - ramp(s, 33.0, 33.2))
    bsdf, bump = (next(n for n in m.node_tree.nodes if n.type == k) for k in ("BSDF_PRINCIPLED", "BUMP"))
    P = g.geo("Position")
    x, y, _ = g.sep(P)
    N0 = X(g, bump.outputs[0])
    _, _, up = g.sep(g.geo("Normal"))
    top = g.step(.90, .99, up)                                           # brushed are only the flat faces
    _, _, z = g.sep(P)
    wire = g.step(TOP + .023, TOP + .052, z).max(z < TOP - .02) * (1 - top)      # the drawn wire: from the neck of the ball on. Ball and pads stay polished
    ca, sa, ln = g.sep(g.attr("draw"))
    lines = g.noise(g.comb(ca * 16, sa * 16, ln * 5), 1.0, 5, .72)        # what the drawing die leaves: fine lines along the wire, only relief
    db = g.new("ShaderNodeBump")
    db.inputs["Distance"].default_value = .00016
    g.put(db.inputs["Strength"], wire * near)
    g.put(db.inputs["Height"], lines)
    g.put(db.inputs["Normal"], N0)
    N0 = X(g, db.outputs[0])
    s1 = g.noise(g.comb(x * 14, y * 900, 0.0), 1.0, 4, .65)
    s2 = g.noise(g.comb((x + y * .35) * 30, (y - x * .35) * 1500, 3.0), 1.0, 2, .5)
    s3 = g.noise(g.comb(x * 5, y * 5, 7.0), 1.0, 3, .5)
    deep = g.step(.70, .78, s2)
    N = g.vec("NORMALIZE", g.vadd(N0, g.comb(((s3 - .5) * .030) * top * near, ((s1 - .5) * .085 + deep * .06 + (s3 - .5) * .03) * top * near, 0.0)))
    for q in ("Normal", "Roughness"):
        for l in list(bsdf.inputs[q].links):
            old = X(g, l.from_socket)
            m.node_tree.links.remove(l)
        g.put(bsdf.inputs[q], N if q == "Normal" else g.mix(near, old, g.mix(wire, s1 * .06 + deep * .10 + .085 + (1 - top) * .05, .33)))
    R = g.vec("REFLECT", g.scale(g.geo("Incoming"), -1.0), N)
    # is the wire in the way of the mirrored look? Shortest way from this line to eight straight pieces of the wire
    way = wire_line(np.array([PAD[0] + .006, PAD[1] - .004, TOP + .0047]), .05, 9)
    free = 1.0
    for A, B in zip(way[:-1], way[1:]):
        u = B - A
        w = g.vadd(P, tuple(float(-v) for v in A))
        b, c = g.dot(R, tuple(map(float, u))), float(u @ u)
        d, e = g.dot(R, w), g.dot(w, tuple(map(float, u)))
        q = ((e - b * d) / (c - b * b).max(1e-5)).max(0.0).min(1.0)
        h = (b * q - d).max(0.0)
        gap = g.vec("LENGTH", g.vadd(g.vadd(w, g.scale(R, h)), g.scale(tuple(float(-v) for v in u), q)))
        free = free * g.mix(top, 1.0, g.step(WIRE_R * .85, WIRE_R * 1.2, gap))
    # the lamps: long soft panels across, dark between them. Both pads and the strips lie on an edge of one
    v0 = np.array([PAD[0], PAD[1] + .44, .514])
    v0 /= np.linalg.norm(v0)
    side = np.array([.86, -.50, 0.0])
    side -= (side @ v0) * v0
    side /= np.linalg.norm(side)
    e = g.dot(R, tuple(map(float, side)))                                # 0 in the middle of the pad with the wire
    lamp = g.step(-.018, .030, e) * g.step(.27, .20, e) + g.step(-.36, -.30, e) * g.step(-.10, -.16, e) * .8 + g.step(-.568, -.532, e) * g.step(-.42, -.47, e) * .9 + g.step(-.70, -.76, e) * .7
    _, _, rz = g.sep(R)
    lamp = lamp * g.step(.10, .45, rz)
    # quite near (32.57 to 32.8 s) the edge of a lamp lies along the thin strips and jumps from one side to the other: they looked twisted. There they mirror one wide even light, with the brushed lines in it
    thin = top * g.step(PAD_R * .99, PAD_R * 1.12, g.vec("LENGTH", g.comb(x - float(PAD[0]), y - float(PAD[1]), 0.0))) * g.step(.0575, .066, g.vec("LENGTH", g.comb(x - float(PAD2[0]), y - float(PAD2[1]), 0.0)))
    lamp = g.mix(thin * g.num(lambda s: CALM(s)), lamp, .50 + (s1 - .5) * 1.1 - deep * .12)
    key, fill = (g.dot(R, tuple(float(w_) for w_ in v / np.linalg.norm(v))).max(0.0) for v in (np.array([-1.5, -.6, 1.3]), np.array([1.2, -1.0, .9])))
    round_ = key ** 24 * .9 + key ** 5 * .26 + fill ** 8 * .16 + .03       # on the round wire
    # the wire is duller: the same lamps, spread wide. Bright along the side of the key lamp, deep brown towards both edges
    face = g.dot(N, g.geo("Incoming")).max(0.0)
    back = g.dot(R, tuple(float(w_) for w_ in cast.unit(np.array([.9, .9, .35])))).max(0.0)      # a weak one behind on the right
    soft = (key ** 9 * 1.15 + key ** 2.5 * .42 + fill ** 5 * .34 + back ** 6 * .34 + .10) * (face ** 1.15 * .97 + .07)
    soft = soft + g.step(-.1, -.8, rz) * g.step(TOP + .24, TOP + .03, z) * face * .30         # the pad and the ball mirrored in its lower part
    # solid metal: what it mirrors of the coloured blocks round it stays far below its own gold
    old = X(g, bsdf.inputs["Base Color"].links[0].from_socket)
    m.node_tree.links.remove(bsdf.inputs["Base Color"].links[0])
    g.put(bsdf.inputs["Base Color"], g.scale(old, g.mix(wire * near, 1.0, face * .26 + .02)))
    light = g.scale((1.0, .56, .13), g.mix(top, round_ * 1.8 + lamp * .22 + .085, lamp * .46 + .040))
    light = g.mixc(wire, light, g.scale(g.mixc(g.step(.05, .85, soft), (1.0, .50, .085), (1.0, .64, .22)), soft))
    low = g.step(.75, .0, rz)
    light = g.vadd(light, g.scale((.030, .10, .36), g.mix(top, low * .02 * (1 - wire), (1 - lamp.min(1.0)) * .13) * (s1 * .8 + .6)))      # blue of the block, in what would else be black
    light = g.scale(light, free)
    old = 0.0                                                            # what matched `pixel` at 33.2 s
    for at, p in ((PAD, .44), (PAD2, .34)):
        v = np.array([at[0], at[1] + .44, .514])
        old = old + g.dot(R, tuple(float(w_) for w_ in v / np.linalg.norm(v))).max(0.0) ** 110 * p
    old = (old + round_) * (g.noise(P, 38, 6, .6) * 1.1 + .4)
    g.out(g.add(X(g, bsdf.outputs[0]), g.emission(g.mixc(near, g.scale((1.0, .60, .20), old), light), g.num(lambda s: ramp(s, 32.25, 32.75) * (1 - over(s))))))


def gold_material():
    m, g = material("PADGOLD")
    o = g.new("ShaderNodeTexCoord")
    p = X(g, o.outputs["Object"])
    n, f = g.noise(p, 38, 6, .6), g.noise(p, 520, 3, .6)
    b = g.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .25, .0003
    g.put(b.inputs["Height"], n + f * .5)
    g.out(g.bsdf(Base_Color=g.mixc(n, (.97, .56, .17), (1.0, .66, .27)), Metallic=1.0, Roughness=.20 + .22 * n + .10 * f, Normal=X(g, b.outputs[0])))
    return m


def mesh(sc, up, name, V, F, mat, smooth=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    me.validate()
    me.materials.append(mat)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=smooth)
    return link(sc, bpy.data.objects.new(name, me), up)


def gold(sc, up):
    m = gold_material()
    z = TOP + .0002
    V, F = disc(0, PAD_R, z, z + .0045, wob=.004)
    mesh(sc, up, "PAD1", V + [PAD[0], PAD[1], 0], F, m, .6)
    V, F = disc(0, .058, z, z + .0045, wob=.004, seed=4)
    mesh(sc, up, "PAD2", V + [PAD2[0], PAD2[1], 0], F, m, .6)
    # thin gold fingers that spread the current
    rng = np.random.default_rng(5)
    for i, way in enumerate(([PAD, (-.02, .098), (-.30, .10)], [PAD, (.27, -.10), (.262, -.30)], [PAD, (.40, .098), (.525, .10)],
                             [PAD2, (-.10, -.277), (.12, -.275)])):
        q = np.array(way, float)
        M = 900
        s = np.linspace(0, len(q) - 1, M)
        c = np.stack([np.interp(s, np.arange(len(q)), q[:, k]) for k in range(2)], 1)
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        nn = np.stack([-d[:, 1], d[:, 0]], 1)
        w = .0062 * (1 - .35 * s / s[-1])
        # etched: straight, with a few small bites of a thousandth of the block, each edge its own
        def edge():
            b = np.zeros(M)
            for at in rng.integers(4, M - 6, 26):
                h = int(rng.integers(1, 5))
                b[at:at + h] -= rng.uniform(.0003, .0010)
            return b + np.convolve(rng.normal(0, .00022, M + 8), np.ones(9) / 9, "valid")
        wl, wr = w + edge(), w + edge()
        end = np.sqrt(np.clip(1 - np.clip((np.arange(M) - (M - 9)) / 9, 0, 1) ** 2, .02, 1))
        wl, wr = wl * end, wr * end
        prof = [(-1, 0), (-1, .7), (-.8, 1), (.8, 1), (1, .7), (1, 0)]
        V = np.concatenate([np.column_stack([c + nn * (a * (wl if a < 0 else wr))[:, None], np.full(M, z + b * .0032)]) for a, b in prof])
        F = [(j * M + k, j * M + k + 1, (j + 1) * M + k + 1, (j + 1) * M + k) for j in range(5) for k in range(M - 1)]
        mesh(sc, up, f"FINGER{i}", V, F, m, .6)
    # the weld: a squashed ball, the round mark of the tool on it, the neck
    r = WIRE_R
    prof = np.array([(2.35, .0), (2.62, .28), (2.68, .62), (2.50, .98), (2.18, 1.18), (1.95, 1.17), (1.80, 1.28), (1.62, 1.62), (1.38, 2.05), (1.19, 2.6), (1.07, 3.3), (1.0, 4.2)]) * r
    pz = np.interp(np.linspace(0, 11, 45), np.arange(12), prof[:, 1])
    pr = np.interp(np.linspace(0, 11, 45), np.arange(12), prof[:, 0])
    ker = np.array([1, 2, 3, 2, 1]) / 9
    pr = np.convolve(np.pad(pr, 2, mode="edge"), ker, "valid")
    pz = np.convolve(np.pad(pz, 2, mode="edge"), ker, "valid")
    base = np.array([PAD[0] + .006, PAD[1] - .004, z + .0045])
    line = wire_line(base, pz[-1])
    foot = np.column_stack([np.zeros(45), np.zeros(45), pz]) + base
    mid = np.concatenate([foot, line[1:]])
    rad = np.concatenate([pr, np.full(len(line) - 1, r)])
    # one skin from the pad to the far end: rings along the middle line, turned as little as possible
    K = 80
    a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    t = np.gradient(mid, axis=0)
    t[:45] = (0, 0, 1)
    t /= np.linalg.norm(t, axis=1)[:, None]
    e = np.array([1.0, 0, 0])
    V = []
    for j in range(len(mid)):
        e = e - (e @ t[j]) * t[j]
        e /= np.linalg.norm(e)
        lop = 1 + (.035 * np.cos(a - .6) + .02 * np.cos(2 * a + 1)) * max(0.0, 1 - j / 40) ** .7
        V.append(mid[j] + (rad[j] * lop)[:, None] * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * np.cross(t[j], e)))
    V = np.concatenate(V)
    F = [(j * K + k, j * K + (k + 1) % K, (j + 1) * K + (k + 1) % K, (j + 1) * K + k) for j in range(len(mid) - 1) for k in range(K)]
    ob = mesh(sc, up, "WIRE", V, F, m, 1.3)
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
    d = ob.data.attributes.new("draw", "FLOAT_VECTOR", "POINT")          # round the wire, along the wire
    d.data.foreach_set("vector", np.stack([np.tile(np.cos(a), len(mid)), np.tile(np.sin(a), len(mid)), np.repeat(ln, K)], 1).astype(np.float32).ravel())


def wire_line(base, start, n=200):
    """middle of the wire: a clamped cubic B-spline through the frame WIRE, first straight up"""
    P = np.array(WIRE) + base
    P[0, 2] = base[2] + start
    k = np.concatenate([np.zeros(3), np.arange(len(P) - 2), np.full(3, len(P) - 3)]).astype(float)
    u = np.linspace(0, len(P) - 3, n)
    u[-1] -= 1e-9
    B = ((u[:, None] >= k[None, :-1]) & (u[:, None] < k[None, 1:])).astype(float)
    for d in range(1, 4):
        l, h = k[d:-1] - k[:-d - 1], k[d + 1:] - k[1:-d]
        B = np.where(l > 0, (u[:, None] - k[None, :-d - 1]) / np.where(l > 0, l, 1), 0) * B[:, :-1] + np.where(h > 0, (k[None, d + 1:] - u[:, None]) / np.where(h > 0, h, 1), 0) * B[:, 1:]
    return B @ P


# ----------------------------------------------------------------
def look_at(t):
    """how the crystal and what is in it are at second t (also read by field.py): refraction, light of the whole, of the layer, of the web and its dust,
    blue = how far gold and white have turned blue, deep = how much the light has moved up to the upper face"""
    return dict(ior=1.001 + .72 * ramp(t, 32.25, 32.95), glow=.020 * ramp(t, 31.9, 32.8), layer=.034 * ramp(t, 32.2, 32.9), leak=ramp(t, 32.2, 32.8), foot=ramp(t, 32.6, 32.9),
                web=(.20 + .26 * ramp(t, 32.3, 32.9)) * ramp(t, 31.55, 32.3), dust=(1.2 + .9 * ramp(t, 32.3, 32.9)) * ramp(t, 31.55, 32.3),
                absorb=ramp(t, 32.3, 32.9) * (1 - ramp(t, 33.15, 33.4)), blue=(.93 - .33 * ramp(t, 32.5, 32.9)) * ramp(t, 31.95, 32.7), deep=ramp(t, 32.3, 32.9), wires=1.6 * ramp(t, 31.45, 32.1) + 5.0 * ramp(t, 32.1, 32.9))


B0, B1 = 32.1, 33.32                                                    # as a place of its own; after that it is a part of `pixel`


def add(sc, size=1.0, t=32.95, q="draft", place="block", live=False):
    """the crystal under an empty, as it is at second t. live: everything in it follows the film (only our own place wants that; `pixel` changes what it needs itself)"""
    hold = (lambda f: f) if live else (lambda f: f(t))
    val = lambda k: hold(lambda s: look_at(s)[k])
    up = bpy.data.objects.new("BLOCK", None)
    up.scale = (size,) * 3
    sc.collection.objects.link(up)
    me = crystal_mesh(420 if q != "far" else 120)
    for m in crystal_materials(val("ior"), val("leak"), val("foot")):
        me.materials.append(m)
    link(sc, bpy.data.objects.new("CRYSTAL", me), up)
    glow_volume(sc, up, val("glow"), 0.0 if q == "far" else val("absorb"))
    layer(sc, up, val("layer"))
    gold(sc, up)
    more = 1.3 if q == "far" else 1
    web_volume(sc, up, size, hold(lambda s: look_at(s)["web"] * more), val("deep"))
    if q == "far":
        return up
    from cosmos import field, wafer, wires
    U = cast.all_wafers()
    fpx = 2560 / 2 / film.HALF
    x, ds = U["x"].astype(np.float64), U["size"].astype(np.float64)

    def away(s):
        pos = cast.cam_axes("block", min(s, 33.4))[0] * L                 # later the camera belongs to `pixel`: they keep the size they had
        return pos, np.maximum(np.linalg.norm(x - pos, axis=1), .5)
    looks, most, all_ = [], np.zeros(len(ds)), np.ones(len(ds))
    for s in (np.linspace(B0, B1, 24) if live and t < B1 else [t]):
        pos, d = away(s)
        most = np.maximum(most, fpx * ds / d)
        looks.append((pos, all_))
    idx = np.arange(len(ds)) if q == "still" else np.nonzero(ds > .45)[0]
    vis = np.zeros(len(ds))
    vis[idx] = 1.0
    surf = wafer.surface(blue=val("blue"), gain=hold(lambda s: 1 + 11 * ramp(s, 32.1, 32.8)), name="WAFERBLUE", inside=True)
    discs = wafer.build(sc, U, idx, most[idx], "WAFERS", surf, unit=1 / L)
    discs.ob.parent = up
    discs.ob.visible_shadow = False
    dust = wafer.Dust(sc, val("blue"), 1 / L, up=up)
    web = wires.Web(sc, U, wires.surface(blue=val("blue"), lit=val("wires"), sun=hold(lambda s: 1 - .5 * ramp(s, 32.1, 32.9))), looks, fpx, unit=1 / L, want=1.4, most=4, fine=.6)
    web.ob.parent = up
    # how much of its light each shows: the light moves up to the upper face
    E = [(np.exp((z / L - TOP) / DEPTH) * BRIGHTER + .12).astype(np.float32) for z in (U["x"][:, 2], dust.x[:, 2], web.P[:, 2])]

    def step(s):
        deep = look_at(s)["deep"]
        k, kd, kw = (1 - deep + deep * e for e in E)
        pos, d = away(s)
        px = (fpx * ds / d)[idx]
        discs.put(wafer.attributes(U, idx, px, 0.0, U["young"][idx] * k[idx], U["old"][idx] * k[idx], U["sheen"][idx] * k[idx]))
        discs.grow(np.maximum(1, wafer.WANT / px))
        dust.set(pos, fpx, look_at(s)["dust"], kd)
        web.set(pos, vis, dim=kw, even=1 - ramp(s, 32.1, 32.5) if live else 0.0)     # from where the last place left them
    if live:
        move.call(step)
    else:
        step(t)
    return up


def over(s):
    """0 until just after 32.95 s, 1 where `pixel` takes over: from there on only its light, none of our lamps"""
    return ramp(s, 32.97, 33.19)


def comes(m, f):
    """the same material, but things made of it are only there as far as f(second) says"""
    m = m.copy()
    g = G(m.node_tree, False)
    out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked).inputs["Surface"]
    g.t.links.new(g.blend(g.num(f), g.clear(), X(g, out.links[0].from_socket)).s, out)
    return m


def neighbours(sc, t):
    """what `pixel` builds round the block: black cup, silver plates, glue, and the light of the green and the red block beside it (src/pixel/led.py, millimetres)"""
    k = lambda s: ramp(s, 32.4, 33.2)                                   # 1 where `pixel` takes over: from there on its own numbers (scene.py `ours`)
    mm = bpy.data.objects.new("MM", None)
    mm.scale = (1 / .7,) * 3
    sc.collection.objects.link(mm)
    try:
        from pixel import led
        from pixel import scene as ps
        M = ps.surfaces(1.001)
        led.cup(sc, mm, True, 1, M)
        gv, gf = ps.fillet(.056, -.049, .35, .217, 7)
        led.mesh("GLUE", gv, gf, M["glue"], sc=sc, up=mm)
        G_, R_ = led.GREEN, led.RED
        late = {w: comes(M[w], over) for w in ("glue", "wire", "silver")}    # not in the still at 32.95 s
        for i, (x, y) in enumerate(((0, 0), G_, R_)):                    # glue under the two others, and where the three wires end on their plates
            if i:
                gv, gf = ps.fillet(x + .056, y - .049, .35, .217, int(x * 100) + 7)
                led.mesh("GLUE", gv, gf, late["glue"], sc=sc, up=mm)
            for (V, F), w, n in zip(led.bond(ps.BEND[i], i), ("wire", "silver"), ("BOND", "DENT")):
                led.mesh(n, V + (x, y, 0), F, late[w], sc=sc, up=mm, smooth=1.2)
    except Exception as e:                                              # their files are being changed: then without
        print("without the cup of `pixel`:", repr(e), flush=True)
        G_, R_ = (.02, .73), (-.03, -.80)
    for n, (x, y), c, p in (("GREEN", G_, (.012, .62, .045), .85), ("RED", R_, (.95, .018, .006), .80), ("BLUE", (0, 0), (.016, .11, 1.0), 1.0)):
        if n != "BLUE":                                                 # the same crystal in another colour
            old = set(bpy.data.objects)
            up = add(sc, .7, 33.6, "far")
            up.parent, up.location = mm, (x, y, 0)
            try:
                new = [o for o in bpy.data.objects if o not in old]
                ps.recolour(new, c, lambda s, p=p: p * k(s))
            except NameError:
                for o in [o for o in bpy.data.objects if o not in old]:
                    bpy.data.objects.remove(o)
        # stands for its light on plate, cup and our block. A little larger than the crystal, never seen itself
        x0, y0, x1, y1, z0, z1 = x - .298, y - .270, x + .410, y + .172, -.19, .039
        me = bpy.data.meshes.new(n + "LIGHT")
        me.from_pydata([(a, b, c_) for a in (x0, x1) for b in (y0, y1) for c_ in (z0, z1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        m, g = material(n + "LIGHT", True)
        g.out(g.emission(c, g.num(lambda s, w=p * (13.0 if n == "BLUE" else 2.6): w * k(s) ** 4)))
        me.materials.append(m)
        o = bpy.data.objects.new(n + "LIGHT", me)
        o.parent = mm
        o.visible_shadow = o.visible_camera = o.visible_transmission = o.visible_glossy = False
        sc.collection.objects.link(o)


def alone(sc, t, q="draft"):
    add(sc, 1.0, t, q, live=True)
    neighbours(sc, t)
    from cosmos import field
    on = lambda s: ramp(s, 32.25, 32.75)
    field.lights(sc, sun=lambda s: .6 * on(s) * (1 - over(s)), sky=0.0)
    g = G(sc.world.node_tree)                                          # a weak even light, so that the silver plates are not black mirrors (as in `pixel` at 33.2 s)
    n = g.new("ShaderNodeBackground")
    n.inputs[0].default_value = (1.0, .93, .84, 1)
    g.put(n.inputs[1], (1 - g.path("Is Camera Ray")) * (1 - g.path("Is Transmission Ray")) * g.num(lambda s: .40 * ramp(s, 32.4, 33.2) ** 4 * (1 - over(s))))
    o = g.new("ShaderNodeOutputWorld")
    far = "/root/worlds/cache/pixel/around2.exr"                       # the square round the sign, as `pixel` has it at 33.2 s (scene.py `surroundings`, `daylight`)
    sky = X(g, n.outputs[0])
    if os.path.exists(far):
        e = g.new("ShaderNodeTexEnvironment")
        e.image = bpy.data.images.load(far, check_existing=True)
        b = g.new("ShaderNodeBackground")
        g.t.links.new(e.outputs[0], b.inputs[0])
        g.put(b.inputs[1], g.num(lambda s: 1.7 * over(s)))
        sky = g.add(sky, X(g, b.outputs[0]))
    g.t.links.new(sky.s, o.inputs[0])
    gold_near()
    # lamps as for a picture of a small thing: they show in the gold and only as a narrow strip in the upper face
    for name, at, s, s2, e, col in (("KEY", (-1.5, -.6, 1.3), 1.3, .9, 5, (1.0, .94, .86)), ("SIDE", (1.9, -.9, .7), .9, .9, 2, (.86, .92, 1.0)),
                                    ("STRIP", (.1, 1.9, .62), 1.9, .12, 1.0, (1.0, .96, .92))):
        l = bpy.data.lights.new(name, "AREA")
        l.shape = "RECTANGLE"
        l.size, l.size_y, l.color = s, s2, col
        move.num(l, "energy", lambda s, e=e: e * on(s) * (1 - over(s)))
        o = bpy.data.objects.new(name, l)
        from mathutils import Vector
        o.location = at
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (Vector(at) - Vector((.1, 0, 0))).to_track_quat("Z", "Y")
        o.visible_camera = o.visible_transmission = False
        sc.collection.objects.link(o)
    # a macro lens: only a thin part of the depth is sharp. Width of its opening / distance: .085 is what `pixel` starts with at 33.2 s
    d = lambda s: film.view("block", s) / 2 / film.HALF
    wide = lambda s: .006 * ramp(s, 32.3, 32.9) + .079 * ramp(s, 32.7, 33.2) ** 2.2
    return {"fstop": Num(lambda s: film.LENS * .001 / max(wide(s) * d(s), 1e-5)), "focus": Num(lambda s: d(s) - .143 * ramp(s, 32.9, 33.2))}
