"""Hold Still: what lies inside today's fence: pieces of the limb that broke off in January 2006 and the clods of the raked red soil. Fixed places in the world, the same for the still of 2021 and for the film. Changed only by the lead."""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import noise, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film, land, ground, litter
P0, YAW, _, _ = film.camera(film.STILLS["2021"]); P0 = np.array(P0, float); R = math.radians(YAW)
at = lambda ahead, side: (P0[0] + math.sin(R) * ahead + math.cos(R) * side, P0[1] + math.cos(R) * ahead - math.sin(R) * side)
# how far in front of the photographer, how far to the right, size, turned (degrees against the picture's own width), rolled, how deep it sits
LOGS = ((5.5, 3.45, 1.42, 9, 20, .16), (8.9, 5.55, 1.50, -14, 160, .10), (6.9, 7.2, .9, 60, 75, .05))


def tinted(m, t):
    """a copy of the material whose colour is multiplied"""
    m = m.copy(); nt = m.node_tree; p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); L = p.inputs["Base Color"].links
    if L: a = L[0].from_socket; v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY"; v.inputs[1].default_value = t; nt.links.new(a, v.inputs[0]); nt.links.new(v.outputs[0], p.inputs["Base Color"])
    return m


def logs(lod=0):
    """weathered pieces of the limb, right of the crew as in the photograph -> objects"""
    n = f"dead_tree_trunk_02_LOD{lod}"
    with bpy.data.libraries.load(litter.PH + "dead_tree_trunk_02/dead_tree_trunk_02.blend", link=False) as (a, b): b.objects = [o for o in a.objects if o == n]
    src = b.objects[0]; out = []; V0 = np.empty(len(src.data.vertices) * 3, np.float32); src.data.vertices.foreach_get("co", V0); V0 = V0.reshape(-1, 3); V0 = V0 - (V0.max(0) + V0.min(0)) / 2
    m = src.data.copy(); m.vertices.foreach_set("co", V0.ravel()); m.update()
    for i, k in enumerate(list(m.materials)): m.materials[i] = tinted(k, (1.62, 1.18, .82))
    for i, (ahead, side, size, turn, roll, sink) in enumerate(LOGS):
        x, y = at(ahead, side); o = bpy.data.objects.new(f"hs_log{i}", m); bpy.context.scene.collection.objects.link(o); o.rotation_mode = "XYZ"; o.scale = (size, size * 1.12, size * 1.12); o.rotation_euler = (math.radians(roll), 0, math.radians(90 - YAW - 90 + turn)); o.location = (x, y, 0); bpy.context.view_layer.update(); M = np.array(o.matrix_world); V = V0 @ M[:3, :3].T + M[:3, 3]; gap = V[:, 2] - land.height(V[:, 0], V[:, 1]); o.location.z -= float(np.percentile(gap, 9)) + sink * .5; out.append(o)
    return out


def relief(x, y):
    """footprints and heaps of the loosened soil, metres"""
    return .045 * (land.fbm(x * 1.5, y * 1.5, 61, 3) - .5) + .034 * (land.fbm(x * 5.5, y * 5.5, 62, 3) - .5)


def clods(n=26000, mat="raked", lift=None):
    """crumbs and clods of soil from 6 mm to 7 cm, thick around the photographer and the crew"""
    import green_bpy as B
    c = bpy.data.collections.new("hs_clods"); g = np.random.default_rng(12); m = tinted(land.floor_mat(mat), (1.55, 1.5, 1.45))
    for i in range(8):
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1.)
        for v in b.verts: p = v.co.copy(); k = 1 + .55 * noise.noise(p * 1.1 + Vector((i * 7.1, 0, 0))) + .30 * noise.noise(p * 2.7 + Vector((0, i * 3.3, 0))) + .12 * noise.noise(p * 7. + Vector((0, 0, i * 5.))); v.co = Vector((p.x * k, p.y * k * .82, p.z * k * .62))
        q = bpy.data.meshes.new(f"hs_clod{i}"); b.to_mesh(q); b.free(); q.polygons.foreach_set("use_smooth", np.ones(len(q.polygons), bool)); q.materials.append(m); c.objects.link(bpy.data.objects.new(f"hs_clod{i}", q))
    d = 1.1 + 12.5 * g.random(n) ** .8; a = R + g.uniform(-.85, .85, n); x, y = P0[0] + np.sin(a) * d, P0[1] + np.cos(a) * d; u = land.fbm(x * 1.2, y * 1.2, 63, 3); k = (np.hypot(x, y) > 6.4) & (g.random(n) < np.clip((u - .32) * 3.6, .12, 1)); x, y, d = x[k], y[k], d[k]; n = len(x)
    s = .0030 * 9. ** (g.random(n) ** 2.6) * (.8 + .05 * d); z = ground.height(x, y) + relief(x, y) + s * .05; q = g.normal(size=(n, 4)) * (1, .35, .35, 1); q /= np.linalg.norm(q, axis=1)[:, None]
    B.instancer("hs_clods", bpy.context.scene.collection, c, np.stack([x, y, z], 1), q, s, g.integers(0, 8, n)); print("clods", n); return bpy.data.objects["hs_clods"]


HEARTH = (-3.80, 6.48)                                                       # the cooking fire of 1400: in front of the kneeling old man, between the bark shelter and the tree


def hearth():
    """a ring of stones with half-burnt sticks under the cooking fire"""
    g = np.random.default_rng(8); b = bmesh.new(); cx, cy = HEARTH; Z = lambda x, y: float(ground.height(x, y)); q = bpy.data.meshes.new("hs_hearth")
    def mat(n, c, r):
        m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; p = t.nodes["Principled BSDF"]; k = t.nodes.new("ShaderNodeTexNoise"); k.inputs["Scale"].default_value = 26.; k.inputs["Detail"].default_value = 6.; v = t.nodes.new("ShaderNodeMix"); v.data_type = "RGBA"; v.inputs[6].default_value = (*[a * .45 for a in c], 1); v.inputs[7].default_value = (*[a * 1.5 for a in c], 1); t.links.new(k.outputs[0], v.inputs[0]); t.links.new(v.outputs[2], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = r; u = t.nodes.new("ShaderNodeBump"); u.inputs["Strength"].default_value = .5; u.inputs["Distance"].default_value = .006; t.links.new(k.outputs[0], u.inputs["Height"]); t.links.new(u.outputs[0], p.inputs["Normal"]); return m
    q.materials.append(mat("hs_hearth_stone", (.17, .155, .14), .85)); q.materials.append(mat("hs_hearth_char", (.022, .018, .016), .9))
    for i in range(9):
        a = i / 9 * 6.283 + g.uniform(-.16, .16); r = g.uniform(.36, .43); x, y = cx + math.sin(a) * r, cy + math.cos(a) * r; s = g.uniform(.075, .125); w = bmesh.ops.create_icosphere(b, subdivisions=4, radius=1.)["verts"]; e = g.uniform(.75, 1.25, 3)
        for v in w: p = v.co.copy(); k = 1 + .34 * noise.noise(p * .9 + Vector((i * 5.3, 2, 0))) + .11 * noise.noise(p * 2.6 + Vector((0, i * 3.1, 7))); v.co = Vector((x + p.x * k * s * e[0], y + p.y * k * s * e[1], Z(x, y) + s * .32 + p.z * k * s * .72 * e[2]))
    for i in range(9):
        a = i / 9 * 6.283 + g.uniform(-.3, .3); n = g.uniform(.34, .62); r0 = g.uniform(.0, .07); d = Vector((math.sin(a), math.cos(a), 0)); u = Vector((-d.y, d.x, 0)); w = g.uniform(.011, .024); rings = []
        for j in range(7):
            f = j / 6; c = Vector((cx, cy, Z(cx, cy))) + d * (r0 + n * f) + Vector((0, 0, .055 + .11 * (1 - f) + .012 * math.sin(f * 7 + i))) + u * .02 * math.sin(f * 5 + i * 2); k = w * (1.1 - .35 * f) * (.55 if j == 0 else 1); rings.append([b.verts.new(c + u * math.cos(h) * k + Vector((0, 0, 1)) * math.sin(h) * k) for h in np.linspace(0, 6.283, 9)[:-1]])
        for A, C in zip(rings, rings[1:]):
            for h in range(8): b.faces.new((A[h], A[(h + 1) % 8], C[(h + 1) % 8], C[h])).material_index = 1
        for A in (rings[0], rings[-1][::-1]): b.faces.new(A).material_index = 1
    b.to_mesh(q); b.free(); q.polygons.foreach_set("use_smooth", np.ones(len(q.polygons), bool)); o = bpy.data.objects.new("hs_hearth", q); bpy.context.scene.collection.objects.link(o); return o


CRINKLE = dict(                                                                   # layers: pyramids (scale, slope, turn), facets (cells a metre, tilt, turn); warp: how far and how finely the creases bend; mask: panels that stay smooth (from, to, least); tint: what aluminium does to the light of a smoky forest
    a=dict(pyr=((2.4, .40, .5), (6.5, .30, 1.9), (17., .14, 1.1)), cell=(), warp=(.10, 1.3), mask=(.40, .60, .30), tint=(1., .945, .87)),
    b=dict(pyr=((1.5, .46, .5), (4.2, .36, 1.9), (12., .16, 1.1)), cell=(), warp=(.10, 1.0), mask=(.38, .58, .45), tint=(1., .93, .84)),
    c=dict(pyr=((14., .14, 1.1),), cell=((3.0, .62, .4), (8.5, .42, 1.7)), warp=(.12, 1.3), mask=(.40, .60, .35), tint=(1., .945, .87)),
    d=dict(pyr=((4.5, .28, 1.9), (15., .12, .7)), cell=((2.2, .70, .4), (6.5, .40, 1.3)), warp=(.10, 1.0), mask=(.38, .58, .40), tint=(1., .93, .84)))
CRINKLE["film"] = dict(CRINKLE["c"], cell=((2.6, .62, .4), (8.0, .38, 1.7)), pyr=((14., .11, 1.1),), mask=(.42, .62, .28), tint=(1.42, 1.27, 1.09))   # Zach's photograph: large flat panels, brighter and warmer than the forest around
_new = []


def crinkle(kind="film"):
    """creases on the foil of 2021 on top of the big folds: flat panels, each tilted its own way, with straight edges between them"""
    m = bpy.data.materials.get("trunk_foil")
    if m is None or m.get("hs_crinkle") == kind: return
    t = m.node_tree; b = next(n for n in t.nodes if n.type == "BUMP" and n.name not in _new); a = next(n for n in t.nodes if n.type == "ATTRIBUTE").outputs["Vector"]; pr = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); first = "hs_crinkle" not in m
    if first: m["hs_col"] = pr.inputs["Base Color"].links[0].from_node.name; m["hs_out"] = [o.identifier for o in pr.inputs["Base Color"].links[0].from_node.outputs].index(pr.inputs["Base Color"].links[0].from_socket.identifier)
    for n in list(_new):
        if n in t.nodes: t.nodes.remove(t.nodes[n])
    _new.clear(); m["hs_crinkle"] = kind; Q = CRINKLE[kind]
    def new(k, **v):
        n = t.nodes.new(k); _new.append(n.name)
        for x, y in v.items(): setattr(n, x, y)
        return n
    def put(n, **v):
        for x, y in v.items():
            i = n.inputs[int(x[1:])] if x[0] == "i" and x[1:].isdigit() else n.inputs[x]
            if isinstance(y, bpy.types.NodeSocket): t.links.new(y, i)
            else: i.default_value = y
        return n
    V = lambda op, *v: put(new("ShaderNodeVectorMath", operation=op), **{f"i{i}": x for i, x in enumerate(v)}); M = lambda op, *v: put(new("ShaderNodeMath", operation=op), **{f"i{i}": x for i, x in enumerate(v)}).outputs[0]
    z = put(new("ShaderNodeTexNoise"), Vector=a, Scale=Q["warp"][1], Detail=1.); k = V("MULTIPLY_ADD", V("SUBTRACT", z.outputs["Color"], (.5, .5, .5)).outputs[0], (Q["warp"][0],) * 2 + (0.,), a).outputs[0]
    turned = lambda r, sc=(1., 1., 1.): put(new("ShaderNodeMapping"), Vector=k, Rotation=(0, 0, r), Scale=sc).outputs[0]
    w = put(new("ShaderNodeTexNoise"), Vector=a, Scale=1.25, Detail=2.); g = new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); lo, hi, least = Q["mask"]; put(g, i0=w.outputs[0], i1=lo, i2=hi, i3=least, i4=1.); g = g.outputs[0]
    N = new("ShaderNodeNewGeometry").outputs["Normal"]
    for scale, tilt, r in Q["cell"]:
        v = put(new("ShaderNodeTexVoronoi", feature="F1", distance="EUCLIDEAN"), Vector=turned(r, (1., .62, 1.)), Scale=scale); d = V("SCALE", V("SUBTRACT", v.outputs["Color"], (.5, .5, .5)).outputs[0]); t.links.new(M("MULTIPLY", g, tilt), d.inputs["Scale"]); N = V("ADD", N, d.outputs[0]).outputs[0]
    N = V("NORMALIZE", N).outputs[0]; h = None
    for scale, slope, r in Q["pyr"]:
        v = put(new("ShaderNodeTexVoronoi", feature="F1", distance="MANHATTAN"), Vector=turned(r), Scale=scale); q = M("MULTIPLY", v.outputs["Distance"], slope / scale); h = q if h is None else M("ADD", h, q)
    if h is not None: c = put(new("ShaderNodeBump"), Strength=1., Distance=1., Height=M("MULTIPLY", h, g), Normal=N); N = c.outputs[0]
    t.links.new(N, b.inputs["Normal"]); x = put(new("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"), i0=1.); t.links.new(t.nodes[m["hs_col"]].outputs[m["hs_out"]], x.inputs[6]); x.inputs[7].default_value = (*Q["tint"], 1.); t.links.new(x.outputs[2], pr.inputs["Base Color"])
