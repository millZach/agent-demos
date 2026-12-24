"""The foam in Blender: walls of film with their own weather, wet seams, corners. Used by still 1 (soap) and still 5 (galaxies)."""
from soap import *
import os, numpy as np
MM = 1e-3

# Places where the giant is drawn out into a long pale stick, which nobody can read as a planet (measured by web/rods.py and web/rodline.py, 23 December). They hold for every picture of the foam in web and in foam, not for still 1. In mm, in the foam at rest. STICKS=0 in front of a command = without them, to compare
STICKS = [(-3.50, .94, .53), (-.17, 11.62, -.34), (-1.89, 11.71, -2.81), (-1.97, 11.18, -6.71), (1.08, 11.12, 2.42), (-8.17, 11.22, -2.02), (-13.21, .34, 8.12)]          # walls: a point in the middle of each (numbers of walls are not known where they are needed). cards() makes them thin and clear, their wet rim stays. Left out on purpose: wall 8204, the film that bursts at 54.9 s (pop_1: its burst could not be seen any more), and 241, which shows the round white planet at the right edge from 54 s on. The last one (wall 1100455) does not mirror the giant but the thin strip of sunlight on the cabin's left wall: a nail in the upper left corner from 54.4 s on (web/mirror.py)
RODS = [((-.95, 9.91, -1.20), (-.50, 10.15, 2.02)), ((.27, 4.61, -1.91), (1.02, 5.45, 1.34))]                    # wet seams, from corner to corner: the water in the middle of each is taken back, its corners stay
if os.environ.get("STICKS", "1") == "0": STICKS, RODS = [], []

def taken(V, lines=None):
    """how much (0 to 1) of the water at each point is taken back. V in metres, at rest"""
    k = np.zeros(len(V), np.float32)
    for a, b in np.array(RODS if lines is None else lines).reshape(-1, 2, 3) * MM: u = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), .2, .8); k = np.maximum(k, np.clip((.55 - np.linalg.norm(V - a - u[:, None] * (b - a), axis=1) / MM) / .2, 0, 1))
    return k * k * (3 - 2 * k)

def geo(name="a"):
    z = np.load(f"{ROOT}/out/foam_{name}.npz"); return {k: z[k] for k in z.files}

def mesh(name, V, F, mat, smooth=True, rods=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); n = F.shape[1]
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, n, dtype=np.int32)); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if mat: me.materials.append(mat)
    if name.startswith("water"): me.attributes.new("taken", "FLOAT", "POINT").data.foreach_set("value", taken(np.asarray(V, np.float64), rods).astype(np.float32))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def split(f):
    """every wall gets its own points, so its shading stays smooth to its very edge. -> V, Q, wall number of each point"""
    A, B, Q = f["A"].astype(np.int64), f["B"].astype(np.int64), f["Q"]; uk, k = np.unique(A * 100000 + B, return_inverse=True); full = Q.astype(np.int64) * len(uk) + k[:, None]
    u, inv = np.unique(full, return_inverse=True); return f["V"][u // len(uk)], inv.reshape(Q.shape), (u % len(uk)).astype(np.int32), uk

def film(rng, uk, wall, V, name="film"):
    """thickness: every wall drains by itself (thin at its top, thicker at its bottom), stirred, a few nearly gone and silver-black"""
    m, g = material(name); p = g.coord(); base = g.attr("base"); h = g.attr("height")
    _, a = g.noise(p, 220., 3, .5); w = g.v("ADD", p, g.v("SCALE", g.v("SUBTRACT", a, (.5, .5, .5)), scale=.0045)); _, b = g.noise(w, 700., 5, .55); w = g.v("ADD", w, g.v("SCALE", g.v("SUBTRACT", b, (.5, .5, .5)), scale=.0011))
    f, _ = g.noise(g.v("MULTIPLY", w, (1, 1, 2.6)), 430., 7, .6)
    t = g.m("ADD", base, g.m("MULTIPLY", g.attr("live"), g.m("ADD", g.m("MULTIPLY", h, -44.), g.m("MULTIPLY", g.m("SUBTRACT", f, .5), 150.))))
    x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], g.m("GREATER_THAN", g.attr("inw"), 1.)); g.l.new(principled(g, g.m("MAXIMUM", t, 12.)), x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.out(x.outputs[0]); return m

def tubes(name, V, seam, deg, r, mat, rng):
    """wet seams: chains of seam edges -> smooth tubes, thicker at the corners"""
    u, inv = np.unique(seam, return_inverse=True); E = inv.reshape(seam.shape); me = bpy.data.meshes.new(name); me.vertices.add(len(u)); me.vertices.foreach_set("co", V[u].astype(np.float32).ravel()); me.edges.add(len(E)); me.edges.foreach_set("vertices", E.astype(np.int32).ravel())
    n = len(u); fat = (deg[u] >= 4).astype(float)
    mean = lambda k: (np.bincount(E[:, 0], k[E[:, 1]], n) + np.bincount(E[:, 1], k[E[:, 0]], n)) / np.maximum(cn, 1); cn = np.bincount(E.ravel(), minlength=n); k = fat.copy()
    for _ in range(14): k = np.maximum(k, mean(k) * .93)
    a = me.attributes.new("r", "FLOAT", "POINT"); a.data.foreach_set("value", (r * (1 + 1.35 * k ** 2.2)).astype(np.float32)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); ng.interface.new_socket("g", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("g", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = ng.nodes, ng.links
    i, out, m2c, c2m, circ, sm, at = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("GeometryNodeMeshToCurve"), N.new("GeometryNodeCurveToMesh"), N.new("GeometryNodeCurvePrimitiveCircle"), N.new("GeometryNodeSetMaterial"), N.new("GeometryNodeInputNamedAttribute")
    at.data_type = "FLOAT"; at.inputs[0].default_value = "r"; circ.inputs["Resolution"].default_value = 10; circ.inputs["Radius"].default_value = 1.; sm.inputs["Material"].default_value = mat
    L.new(i.outputs[0], m2c.inputs[0]); L.new(m2c.outputs[0], c2m.inputs["Curve"]); L.new(circ.outputs[0], c2m.inputs["Profile Curve"]); L.new(at.outputs[0], c2m.inputs["Scale"]); c2m.inputs["Fill Caps"].default_value = True; L.new(c2m.outputs[0], sm.inputs[0]); L.new(sm.outputs[0], out.inputs[0])
    o.modifiers.new("t", "NODES").node_group = ng; return o

def water():
    """clear water. Its paper-thin outer edge is left to the film, so the seam ends in a clean line"""
    m, g = material("water"); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], g.m("MULTIPLY", g.m("GREATER_THAN", g.attr("tw"), 1.), g.m("SUBTRACT", 1., g.m("MULTIPLY", g.attr("taken"), .88)))); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); b = g.shader("ShaderNodeBsdfPrincipled", Base_Color=(1, 1, 1), Roughness=0., IOR=1.33, Transmission_Weight=1.); g.l.new(b, x.inputs[2]); g.out(x.outputs[0])
    at = g.add("ShaderNodeAttribute", attribute_name="wn"); t = g.add("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"); g.l.new(at.outputs["Vector"], t.inputs[0])
    # where the thin edge folds over, the directions of its two sides meet and cancel (black specks): always take the side of the face itself, and the face's own direction where the two differ much
    own = g.add("ShaderNodeNewGeometry").outputs["True Normal"]; d = g.v("DOT_PRODUCT", t.outputs[0], own); k = g.m("MULTIPLY", g.m("SUBTRACT", g.m("ABSOLUTE", d), .35), 2.8, clamp=True); n = g.v("ADD", g.v("SCALE", t.outputs[0], scale=g.m("MULTIPLY", g.m("SIGN", d), k)), g.v("SCALE", own, scale=g.m("SUBTRACT", 1., k)))
    g.put(b.node.inputs["Normal"], g.v("NORMALIZE", n)); return m

def cards(V, Q, wall, n, eye, known=None):
    """how much (0 to 1) each wall is a large flat mirror for the giant, seen from eye: such a wall would look like a piece of paper, so it gets very thin and dark. known = walls that are so in any case (a point in the middle of each)"""
    q = V[Q]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); ar = np.linalg.norm(fn, axis=1) / 2; vn = np.zeros_like(V, dtype=np.float64); va = np.zeros(len(V))
    for i in range(4): np.add.at(vn, Q[:, i], fn); np.add.at(va, Q[:, i], ar / 4)
    vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-20; d = V - np.asarray(eye); d /= np.linalg.norm(d, axis=1)[:, None]; m = d - 2 * (d * vn).sum(1)[:, None] * vn; hit = m @ np.asarray(PLANET_DIR) > math.cos(math.radians(15.7))
    see = va * hit * np.abs((d * vn).sum(1)); a = np.bincount(wall, see, n) * 1e6; k = np.clip((a - .8) / .9, 0, 1); x_ = np.cross(d, (0, 0, 1.)); x_ /= np.linalg.norm(x_, axis=1)[:, None]; y_ = np.cross(x_, d); o = V.mean(0); p = np.stack([((V - o) * x_).sum(1), ((V - o) * y_).sum(1)], 1) * 1e3; w = np.maximum(np.bincount(wall, see, n), 1e-20)      # and long white sticks: the giant stretched along a wall that is round in one direction only
    m = np.stack([np.bincount(wall, see * p[:, i], n) / w for i in (0, 1)], 1); q = p - m[wall]; xx, yy, xy = [np.bincount(wall, see * e, n) / w for e in (q[:, 0] ** 2, q[:, 1] ** 2, q[:, 0] * q[:, 1])]; t = (xx + yy) / 2; e = np.sqrt(np.maximum((xx - yy) ** 2 / 4 + xy ** 2, 0)); long = np.sqrt((t + e) / np.maximum(t - e, 1e-9)); s = np.clip((long - 1.9) / .7, 0, 1) * (a > .03)
    print("walls that mirror the giant large:", int((k > .5).sum()), "or as a stick:", int(((s > .5) & (k <= .5)).sum())); k = np.maximum(k, s); k = k * k * (3 - 2 * k)
    for p in STICKS if known is None else known:
        far = ((V - np.array(p) * MM) ** 2).sum(1); j = int(far.argmin())
        if far[j] < (.1 * MM) ** 2: k[wall[j]] = 1.
    return k

def keyed(uk, seed, k):
    """a random number from 0 to 1 for every wall that depends only on which two bubbles it parts: a rebuilt foam keeps its colours"""
    x = uk.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(seed * 1000003 + k * 7919 + 1)
    with np.errstate(over="ignore"):
        for a, b in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)): x = (x ^ (x >> np.uint64(a))) * np.uint64(b)
    return ((x ^ (x >> np.uint64(31))) >> np.uint64(11)).astype(np.float64) / 2 ** 53

def soap_foam(name="c", seed=1, scale=1., eye=None, golden=.5, dim=()):
    """walls + water from out/wet_<name>.npz. dim = numbers of single walls that shall vanish (lead/pick.py finds them)"""
    z = np.load(f"{ROOT}/out/wet_{name}.npz"); f = {k: z[k] for k in z.files}; rng = np.random.default_rng(seed); V, Q, wall, uk = split(f); n = len(uk)
    lo = np.full(n, 1e9); hi = np.full(n, -1e9); np.minimum.at(lo, wall, V[:, 2]); np.maximum.at(hi, wall, V[:, 2]); h = (V[:, 2] - (lo + hi)[wall] / 2) / np.maximum((hi - lo)[wall], 1.2e-3)
    dice = lambda k: keyed(uk, seed, k); base = np.array([84., 106., 128., 146., 166., 46.])[np.searchsorted(np.cumsum([.22, .28, .24, .14, .06]), dice(0), side="right")] + 9 * np.sqrt(-2 * np.log(dice(1) + 1e-12)) * np.cos(2 * np.pi * dice(2)); live = np.ones(n)
    if eye is not None:                                                    # large flat mirrors: a few keep their gold, the white ones turn half into gold and half into nearly nothing
        k = cards(V, Q, wall, n, eye, known=()); gold = dice(3) < golden; base = base * (1 - k) + np.where(gold, 154. + 14. * dice(4), 15.) * k; live = np.where(gold, 1 - .45 * k, 1 - .9 * k)
    off = np.isin(uk, np.array(dim, np.int64)); base[off], live[off] = 15., .1
    o = mesh("film", V, Q, film(rng, uk, wall, V)); src = np.unique(f["Q"].astype(np.int64) * n + np.unique(f["A"].astype(np.int64) * 100000 + f["B"].astype(np.int64), return_inverse=True)[1][:, None]) // n
    for k, v in (("base", base[wall]), ("height", h), ("live", live[wall]), ("inw", f["inw"][src])): o.data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    w = mesh("water", f["W"], f["F"], water(), rods=()); w.data.attributes.new("tw", "FLOAT", "POINT").data.foreach_set("value", f["tw"]); w.data.attributes.new("wn", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", f["wn"].ravel()); return f, o, w

def room():
    """the dim cabin in simple shapes: only its light counts, it is always far out of focus"""
    m, g = material("room"); n1, _ = g.noise(g.coord(), 1.3, 4, .6); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=g.ramp(n1, [(.3, (.10, .075, .055)), (.7, (.26, .20, .15))])))
    v = [(x, y, z) for x in (-1.9, 1.9) for y in (WALL_IN, 3.4) for z in (-1.25, 1.45)]; me = bpy.data.meshes.new("room"); me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 6, 2), (2, 3, 7, 6), (1, 5, 7, 3)]); me.materials.append(m); o = bpy.data.objects.new("room", me); bpy.context.scene.collection.objects.link(o)
    for at, r, col, e in (((-1.25, 2.7, .62), .035, (1., .60, .28), 40.), ((-.55, 3.1, -.35), .02, (1., .72, .45), 14.), ((-1.7, 1.9, -.2), .015, (.9, .8, .7), 9.)):
        m, g = material("lamp"); g.out(g.shader("ShaderNodeEmission", Color=col, Strength=e)); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=at); bpy.context.object.data.materials.append(m)

def surroundings(lamp=1., rim=1.):
    """the real cabin and the real window round the foam, simple shapes where they are missing. lamp = how much of the cabin's lamps, rim = how much of the sunlit metal inside the window (it draws a second line in every bubble)"""
    w = load("window"); c = load("cabin")
    if not w: dark_wall()
    if not c: room()
    for l in bpy.data.objects:
        if l.type == "LIGHT" and l.name != "sun": l.data.energy *= lamp
    for m in bpy.data.materials:
        if m.name in ("win_spacer", "win_steel", "win_coat", "win_bolts") and rim < 1 or (c and lamp < 1 and any(n.type == "EMISSION" for n in m.node_tree.nodes) and m.users and not m.name.startswith(("giant", "ring"))):
            k = rim if m.name.startswith("win_") else lamp; g = G(m); o = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links), None)
            if o: s = o.inputs[0].links[0].from_socket; x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = k; g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(.004, .004, .004)), x.inputs[1]); g.l.new(s, x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0]); print("dimmed", m.name, k)
    print("window", bool(w), "cabin", bool(c), flush=True); return w, c

def veil(start=.1, keep=0.):
    """black cloth far behind the foam, open towards the lower right: there the warm cabin shows. keep = how much of the cabin still comes through it"""
    m, g = material("veil"); x_, y_, z_ = g.sep(g.coord()); n_, _ = g.noise(g.coord(), 9., 3, .5); k = g.ramp(g.m("ADD", g.m("ADD", g.m("MULTIPLY", x_, 5.), g.m("MULTIPLY", z_, -3.2)), g.m("MULTIPLY", n_, .5)), [(start, keep), (start + .75, 1.)], "EASE"); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(0., 0., 0.)), x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.out(x.outputs[0])
    o = mesh("veil", np.array([(-.6, 0, -.4), (.6, 0, -.4), (.6, 0, .4), (-.6, 0, .4)]), np.array([[0, 1, 2, 3]]), m, smooth=False); o.location = (-.14, .40, .05); return o

def behind(cam, k=1.3, dist=.46, keep=0.):
    """a small black card right behind the foam, just larger (k times) than what the camera sees of it. The light of the cabin comes past it on all sides: black background, bright wet edges, as photographers light glass. keep = how much of the cabin comes through it"""
    old = bpy.data.objects.get("card")
    if old: bpy.data.objects.remove(old)
    r = bpy.context.scene.render; a = dist * 18 / cam.data.lens * k; b = a * r.resolution_y / r.resolution_x * 1.12; m, g = material("card"); x_, y_, _ = g.sep(g.coord()); f = g.m("MAXIMUM", g.m("DIVIDE", g.m("ABSOLUTE", x_), a), g.m("DIVIDE", g.m("ABSOLUTE", y_), b)); w = g.ramp(f, [(.72, keep), (1., 1.)], "EASE")
    x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], w); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(0., 0., 0.)), x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.out(x.outputs[0]); o = mesh("card", np.array([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)]), np.array([[0, 1, 2, 3]]), m, smooth=False); o.matrix_world = cam.matrix_world @ Matrix.Translation((0, 0, -dist)); return o
