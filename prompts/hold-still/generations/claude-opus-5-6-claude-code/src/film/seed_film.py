"""Hold Still, seconds 0 to 3.6: the seed whirls down through the night fire, lies in the ash, coals go out, the thaw wets it. Everything in metres, inside the same scene as the rest of the film. Changed only by the lead.
seed_film.film(t) for every picture; ZMAX = how high the fine ash reaches"""
import bpy, bmesh, math, os, hashlib, numpy as np
import film, look, land, seed_mesh
from mathutils import Matrix, Vector, Euler, Quaternion
mm = .001; C = {}; T0, T1 = 1.65, 3.75                                                 # the seed touches down, the fine ash gives way to snow
_e = lambda x: (1 - math.cos(math.pi * min(max(x, 0.), 1.))) / 2


def pchip(P, t):
    """smooth curve through points that never overshoots"""
    x, y = np.array(P, float).T; h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1): m[i] = 0. if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    t = min(max(t, x[0]), x[-1]); i = int(min(np.searchsorted(x, t, "right") - 1, len(x) - 2)); i = max(i, 0); s = (t - x[i]) / h[i]; return float((1 + 2 * s) * (1 - s) ** 2 * y[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])


def _seed(*a):
    q = f"tmp/seed_{hashlib.md5(open(seed_mesh.__file__, 'rb').read()).hexdigest()[:8]}_{'_'.join(map(str, a))}.npz"
    if not os.path.exists(q): os.makedirs("tmp", exist_ok=True); np.savez(q, *seed_mesh.make(*a))
    d = np.load(q); return [d[f"arr_{i}"] for i in range(4)]


def _mesh(name, V, F, col=None, gloss=None):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); k = F.shape[1]; m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32)); m.update(calc_edges=True)
    if col is not None: a = m.attributes.new("tint", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([col, np.ones((len(col), 1), np.float32)], 1).astype(np.float32).ravel())
    if gloss is not None: a = m.attributes.new("gloss", "FLOAT", "POINT"); a.data.foreach_set("value", gloss.astype(np.float32))
    m.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); return m


def _obj(name, m, mat=None):
    o = bpy.data.objects.new(name, m); C["coll"].objects.link(o); o.rotation_mode = "QUATERNION"
    if mat: m.materials.append(mat)
    return o


def seed_mat():
    m = bpy.data.materials.new("hs_seed"); m.use_nodes = True; n = m.node_tree; p = n.nodes["Principled BSDF"]; c = n.nodes.new("ShaderNodeAttribute"); c.attribute_name = "tint"; g = n.nodes.new("ShaderNodeAttribute"); g.attribute_name = "gloss"; n.links.new(c.outputs["Color"], p.inputs["Base Color"]); n.links.new(g.outputs["Fac"], p.inputs["Roughness"])
    p.inputs["Subsurface Weight"].default_value = .6; p.inputs["Subsurface Radius"].default_value = (1., .42, .12); p.inputs["Subsurface Scale"].default_value = .34 * mm; p.inputs["Subsurface Anisotropy"].default_value = .6; p.inputs["Specular IOR Level"].default_value = .5; p.inputs["Coat Weight"].default_value = .22; p.inputs["Coat Roughness"].default_value = .28; p.inputs["IOR"].default_value = 1.48
    tc = n.nodes.new("ShaderNodeTexCoord"); mp = n.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (24000, 6000, 24000); no = n.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.; no.inputs["Detail"].default_value = 4; bu = n.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = .012 * mm; n.links.new(tc.outputs["Object"], mp.inputs[0]); n.links.new(mp.outputs[0], no.inputs[0]); n.links.new(no.outputs[0], bu.inputs["Height"]); n.links.new(bu.outputs[0], p.inputs["Normal"]); return m


def plain(name, col, rough=.95, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough
    for a, v in k.items(): p.inputs[a.replace("_", " ")].default_value = v
    return m


def ash_mat():
    """fine ash: pale powder, burnt black crumbs, brown dust; wet from the thaw it turns dark"""
    import weather
    m = bpy.data.materials.new("hs_ash"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; g = land.node(nt, "ShaderNodeNewGeometry").outputs["Position"]; D = nt.nodes.new("ShaderNodeGroup"); D.node_tree = weather.dials(); N = lambda s, k=6., r=.6: land.node(nt, "ShaderNodeTexNoise", dict(Vector=g, Scale=s, Detail=k, Roughness=r)).outputs[0]
    c = land._mix(nt, land._step(nt, N(170., 8., .68), .34, .60), (.075, .064, .056, 1), (.42, .395, .37, 1)); c = land._mix(nt, land._step(nt, N(420., 6.), .56, .66), c, (.018, .016, .015, 1)); c = land._mix(nt, land._step(nt, N(60., 5.), .52, .70, .7), c, (.19, .115, .065, 1)); a = land.node(nt, "ShaderNodeAttribute", attribute_name="path").outputs["Fac"]
    wet = land._step(nt, weather._m(nt, "ADD", weather._m(nt, "MULTIPLY", D.outputs["wet"], 1.25), weather._m(nt, "MULTIPLY", weather._m(nt, "SUBTRACT", N(75., 4.), .5), 1.1)), .35, .62); v = land.node(nt, "ShaderNodeVectorMath", {0: c}, operation="SCALE"); nt.links.new(weather._m(nt, "SUBTRACT", 1., weather._m(nt, "MULTIPLY", wet, .62)), v.inputs["Scale"]); sn = land._step(nt, weather._m(nt, "ADD", weather._m(nt, "MULTIPLY", D.outputs["snow"], 1.14), weather._m(nt, "DIVIDE", 1., weather._m(nt, "ADD", 1., weather._m(nt, "EXPONENT", weather._m(nt, "MULTIPLY", weather._m(nt, "SUBTRACT", N(48., 6.), .5), -1.7 / .085))))), 1.0, 1.14); nt.links.new(land._mix(nt, sn, v.outputs[0], (.84, .85, .86, 1)), p.inputs["Base Color"])      # the first flakes stay lying between the crumbs
    nt.links.new(land._mix(nt, sn, land._mix(nt, wet, .97, .16, False), .55, False), p.inputs["Roughness"]); nt.links.new(weather._m(nt, "MULTIPLY", wet, .5), p.inputs["Specular IOR Level"]); mid = land.node(nt, "ShaderNodeBump", dict(Strength=.7, Distance=.00035, Height=N(1500., 4., .62))).outputs[0]; nt.links.new(land.node(nt, "ShaderNodeBump", dict(Strength=.8, Distance=.00012, Height=N(5200., 5., .7), Normal=mid)).outputs[0], p.inputs["Normal"]); return m


def _fine(x, y, r, s, k, oct):
    """noise as land.fbm, less .5, whose finest steps end where the rings of the ash bed get too coarse for them: beyond that every point stood out alone and the ash looked like fur"""
    q = .0085 * r + 3.2e-5; v = t = 0.; g = 1.
    for o in range(oct): u = np.clip((1. / (s * 2 ** o) / q - 1.3) / 1.3, 0, 1); v = v + g * (land.vnoise((x * s + 31.7) * 2 ** o + 13.7 * o, (y * s + 12.3) * 2 ** o + 7.3 * o, k + 11 * o) - .5) * u * u * (3 - 2 * u); t += g; g *= .5
    return v / t


def _raw(x, y):
    r = np.hypot(x, y); f = lambda s, k, o=4: _fine(x, y, r, s, k, o); calm = .30 + .70 * np.clip((r - .008) / .035, 0, 1); return calm * (.0075 * f(26., 71, 5) + .0024 * f(140., 73, 4)) + .00070 * f(700., 75, 4) + .00026 * f(3300., 77, 3) + .00010 * f(11000., 79, 2) + .0005 * np.exp(-((r - .0052) / .0020) ** 2) - .0004 * np.exp(-(r / .0040) ** 2)


_G0 = float(_raw(np.array(0.), np.array(0.)))


def ground_z(x, y):
    """the fine relief of the ash bed, metres: a shallow hollow where the seed lies, level zero there"""
    return _raw(np.asarray(x, float), np.asarray(y, float)) - _G0


REST = .00072


def dip(r, t):
    """how much lower the coarse ground of the film lies under the fine ash while that is shown"""
    k = lambda lo, hi, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - lo) / (hi - lo), 0, 1)); return .014 * (1 - k(.10, .165, r)) * float(1 - .24 * np.clip(.5 + (t - 3.63) / .26, 0, 1) - .76 * k(3.70, 3.94, t))          # slowly while it comes up through the crumbs (they were under the snow from one picture to the next at 3.68 s), then quicker


def lump(g, box, rough):
    """a small angular piece with worn edges: charcoal, sand"""
    from mathutils import noise
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1.); o = Vector(tuple(map(float, g.uniform(-50, 50, 3)))); c = g.uniform(-.45, .45, 3)
    for v in b.verts:
        q = v.co; k = (abs(q.x) ** box + abs(q.y) ** box + abs(q.z) ** box) ** (-1. / box); k *= 1 + rough * noise.noise(q * 1.3 + o) + rough * .5 * noise.noise(q * 3.7 + o) + rough * .22 * noise.noise(q * 9. + o); v.co = Vector((q.x * k + q.y * float(c[0]), (q.y * k + q.z * float(c[1])) * .72, (q.z * k + q.x * float(c[2])) * .55))
    m = bpy.data.meshes.new("hs_lump"); b.to_mesh(m); b.free(); m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); return m


def load():
    C["coll"] = c = bpy.data.collections.new("seed_film"); bpy.context.scene.collection.children.link(c); g = np.random.default_rng(5); C["mat"] = M = seed_mat(); V, F, Q, G = _seed(1); C["hero"] = _obj("hs_seed", _mesh("hs_seed", V * mm, F, Q, G), M); C["others"] = []; var = []
    for s in (2, 3, 4, 5): v, f2, q, gl = _seed(s, 260, 190); m = _mesh(f"hs_seed{s}", v * mm, f2, q, gl); m.materials.append(M); var.append(m)
    # other seeds of the same cone, splinters of dark red tannin, flakes of ash: x, y share of the picture, z = distance from the lens in mm, turned; seen from the camera at 0.5 s as in the still
    for i, (x, y, z, rx, ry, rz) in enumerate([(-.335, .165, 26, 20, 50, 35), (.36, .20, 44, -60, 20, 80), (-.27, -.17, 75, 10, -40, -60), (.23, -.205, 120, 40, 70, 10), (-.09, .235, 160, -30, 15, 60), (.44, -.03, 200, 0, 60, -30), (-.45, -.02, 330, 30, 10, 0), (.08, -.24, 420, 80, 0, 45), (.30, .05, 520, -20, 40, 120)]): o = bpy.data.objects.new(f"hs_other{i}", var[i % 4]); c.objects.link(o); o.rotation_mode = "QUATERNION"; C["others"].append((o, x, y, z, (rx, ry, rz), g.normal(0, 1, 3), g.uniform(-1, 1, 3) * 260))
    tm = plain("hs_tannin", (.36, .012, .004), .18, Transmission_Weight=.75, IOR=1.6, Coat_Weight=.3); am = plain("hs_ashflake", (.32, .30, .285)); C["tan"], C["ash"] = [], []
    for i in range(34):
        q = g.normal(size=(9, 3)) * (1, .62, .28); s = g.uniform(.03, .11) * (1.7 if i < 3 else 1); m = bpy.data.meshes.new(f"hs_tan{i}"); bm = bmesh.new(); vs = [bm.verts.new(tuple(float(k) * s * mm for k in x)) for x in q]; bmesh.ops.convex_hull(bm, input=vs); bm.to_mesh(m); bm.free(); D = float(g.choice([g.uniform(6.6, 8.6), g.uniform(11, 15), g.uniform(15, 40)])); C["tan"].append((_obj(f"hs_tan{i}", m, tm), float(g.choice([-1, 1]) * g.uniform(.27, .60)), float(g.uniform(-.5, .5)), D, tuple(g.uniform(0, 360, 3)), g.normal(0, 1, 3), g.uniform(-1, 1, 3) * 500))
    from mathutils.geometry import delaunay_2d_cdt as tri
    for i in range(70):
        k = np.linspace(-1, 1, 9); q = np.array([(x * (1 + .25 * g.normal()), y * .7 * (1 + .25 * g.normal()), .35 * (x * x - y * y * .5) + .12 * g.normal()) for y in k for x in k if x * x + y * y < 1.1]); r2 = tri([Vector(p[:2]) for p in q], [], [], 0, 1e-6); s = g.uniform(.05, .26); edge = 1 + .28 * g.normal(size=len(q)); q = q * edge[:, None]; m = bpy.data.meshes.new(f"hs_ash{i}"); m.from_pydata([tuple(float(p) * s * mm for p in q[o[0]]) for o in r2[3]], [], [tuple(f3) for f3 in r2[2]]); m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); C["ash"].append((_obj(f"hs_ash{i}", m, am), float(g.uniform(-.7, .7)), float(g.uniform(-.9, .5)), float(10 ** g.uniform(1.1, 2.4)), tuple(g.uniform(0, 360, 3)), g.normal(0, 1, 3), g.uniform(-1, 1, 3) * 300))
    # the bed of ash around the place where the seed will lie: 17 cm wide, finest in the middle
    r = [2e-5]
    while r[-1] < .17: r.append(r[-1] * 1.0085 + 3.2e-5)
    r = np.array(r); na = 900; a = np.linspace(0, 2 * np.pi, na, endpoint=False); A, R = np.meshgrid(a, r); X, Y = np.sin(A) * R, np.cos(A) * R; Z = ground_z(X, Y) - .010 * np.clip((R - .10) / .07, 0, 1) ** 2; C["bed"] = _obj("hs_bed", _mesh("hs_bed", np.stack([X, Y, Z], -1).reshape(-1, 3), land.grid(len(r), na)[:, ::-1]), ash_mat())
    # crumbs on it: charcoal, sand, burnt needles, flakes, all of them half sunk
    cm, sm_, nm, dm = plain("hs_coal", (.014, .013, .012), .6), plain("hs_sand", (.40, .33, .26), .45), plain("hs_needle", (.045, .026, .016), .7), plain("hs_dirt", (.13, .085, .055), .95); parts = []
    for i in range(14): m = lump(g, 5. if i < 9 else 2.6, .42 if i < 9 else .24); m.materials.append(cm if i < 9 else dm if i < 12 else sm_); parts.append(m)
    n = 2600; rr = .150 * np.sqrt(g.random(n)) ** 1.25; an = g.uniform(0, 2 * np.pi, n); x, y = np.sin(an) * rr, np.cos(an) * rr; z = ground_z(x, y); size = 10 ** (-4.35 + 1.35 * g.random(n) ** 1.5) * np.where(rr < .012, .55, 1.); off = np.abs((np.degrees(an) - 35 + 180) % 360 - 180); keep = (rr > .0035 + size) & ~((off < np.degrees(np.arctan2(.006 + size, rr))) & (size > .00018)); C["crumbs"] = []
    for i in np.where(keep)[0]: o = bpy.data.objects.new("hs_c", parts[int(g.integers(0, 14))]); c.objects.link(o); o.matrix_world = Matrix.Translation((x[i], y[i], z[i] + size[i] * .25)) @ Euler(tuple(g.uniform(0, 6.28, 3))).to_matrix().to_4x4() @ Matrix.Scale(float(size[i]), 4); C["crumbs"].append(o)
    for i in range(170):                                                              # burnt needles and scales of twigs
        L = g.uniform(.004, .013); q = np.linspace(0, 1, 9); b = g.uniform(-.25, .25); P = np.stack([(q - .5) * L, b * L * (q - .5) ** 2 * 4, .0002 * np.sin(q * 6)], 1); w = .00035 * np.sin(np.pi * np.clip(q * .96 + .02, 0, 1)) ** .4; V = np.concatenate([P + [0, 0, 0] + np.outer(w, v) for v in ((0, 1, 0), (0, 0, .7), (0, -1, 0), (0, 0, -.7))]); k = np.arange(8); F = np.concatenate([np.stack([k + 9 * j, k + 1 + 9 * j, k + 1 + 9 * ((j + 1) % 4), k + 9 * ((j + 1) % 4)], 1) for j in range(4)]); o = _obj("hs_n", _mesh("hs_n", V, F), nm); d = .145 * math.sqrt(g.random()); a = g.uniform(0, 6.28)
        if d < .012: d = .012 + d
        px, py = math.sin(a) * d, math.cos(a) * d; o.matrix_world = Matrix.Translation((px, py, float(ground_z(px, py)) + .0003)) @ Euler((0, g.normal(0, .08), g.uniform(0, 6.28))).to_matrix().to_4x4(); C["crumbs"].append(o)
    for i in range(420):                                                              # flakes of white ash that lie loosely on top
        o = bpy.data.objects.new("hs_f", C["ash"][i % len(C["ash"])][0].data); c.objects.link(o); d = .0062 + .125 * g.random() ** 1.2; a = g.uniform(0, 6.283); px, py = math.sin(a) * d, math.cos(a) * d; o.matrix_world = Matrix.Translation((px, py, float(ground_z(px, py)) + .00012)) @ Euler((g.normal(0, .5), g.normal(0, .5), g.uniform(0, 6.283))).to_matrix().to_4x4() @ Matrix.Scale(float(g.uniform(1.5, 6.)), 4); C["crumbs"].append(o)
    # young trees that this fire killed: black poles in front of the flames; the second winter's storms throw them
    k = bpy.data.materials.new("hs_pole"); k.use_nodes = True; nt = k.node_tree; p = nt.nodes["Principled BSDF"]; tc = land.node(nt, "ShaderNodeTexCoord").outputs["Object"]; mp = land.node(nt, "ShaderNodeMapping", dict(Vector=tc, Scale=(26., 26., 5.))); n1 = land.node(nt, "ShaderNodeTexNoise", dict(Vector=mp.outputs[0], Scale=1., Detail=7.)).outputs[0]; nt.links.new(land._mix(nt, land._step(nt, n1, .52, .68), (.013, .012, .011, 1), (.085, .078, .072, 1)), p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .8; nt.links.new(land.node(nt, "ShaderNodeBump", dict(Strength=1., Distance=.012, Height=n1)).outputs[0], p.inputs["Normal"]); C["poles"] = []
    for x, dist, rad, tall, when in ((-.300, 2.9, .058, 5.2, 4.17), (.055, 4.6, .050, 6.4, 4.20), (.315, 3.3, .078, 7.1, 4.19), (.475, 5.2, .10, 8.0, 4.22), (-.47, 5.6, .085, 6.8, 4.21), (.17, 7.4, .07, 7.5, 4.24), (-.14, 8.1, .09, 8.2, 4.23)):
        nz, na2 = 90, 28; zz = np.linspace(-.3, tall, nz); an = np.linspace(0, 2 * np.pi, na2, endpoint=False); AA, ZZ = np.meshgrid(an, zz); rr2 = rad * (1 - .62 * np.clip(ZZ / tall, 0, 1)) * (1 + .55 * np.exp(-np.maximum(ZZ, 0) / .16)) * (1 + .10 * np.sin(AA * 3 + ZZ * 2.1 + dist) + .06 * np.sin(AA * 7 - ZZ * 5.)); bend = .05 * np.sin(ZZ * .8 + dist * 3) * np.clip(ZZ / 2, 0, 1); V = np.stack([np.cos(AA) * rr2 + bend, np.sin(AA) * rr2, ZZ], -1).reshape(-1, 3); o = _obj("hs_pole", _mesh("hs_pole", V, land.grid(nz, na2)), k)
        a = math.radians(215.) + math.atan(x * 36. / 44.); C["poles"].append((o, Vector((math.sin(a) * dist, math.cos(a) * dist, 0.)), a, when))
    # charred wood and heaps of ash between here and the flames: they break the line of the fire
    for i in range(44):
        dist = float(g.uniform(.9, 3.4)); a = math.radians(215.) + float(g.uniform(-.52, .52)); q = float(10 ** g.uniform(-1.75, -.95)) * (.6 + .3 * dist); o = _obj("hs_pole_heap", lump(g, 2.4 if i % 3 else 4., .5), k if i % 3 else dm.copy()); o.matrix_world = Matrix.Translation((math.sin(a) * dist, math.cos(a) * dist, q * .15)) @ Euler((0, 0, float(g.uniform(0, 6.28)))).to_matrix().to_4x4() @ Matrix.Diagonal((q * (3.2 if i % 3 == 0 else 1.5), q, q * .9, 1)); C["heaps"] = C.get("heaps", []) + [o]
    # coals that still glow, each goes out at its own moment
    C["coals"] = []
    for i in range(46):
        m = lump(g, 5., .40); k = bpy.data.materials.new(f"hs_glow{i}"); k.use_nodes = True; nt = k.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (.03, .025, .022, 1); p.inputs["Emission Color"].default_value = (1., .125, .010, 1)
        tn = land.node(nt, "ShaderNodeTexNoise", dict(Vector=land.node(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=1.3, Detail=4.)); s = land._step(nt, tn.outputs[0], .42, .62); v = nt.nodes.new("ShaderNodeMath"); v.operation = "MULTIPLY"; nt.links.new(s, v.inputs[0]); v.inputs[1].default_value = 0.; nt.links.new(v.outputs[0], p.inputs["Emission Strength"]); k.cycles.emission_sampling = "NONE"; o = _obj(f"hs_coal{i}", m, k); d = .011 + .14 * g.random() ** 1.3; a = g.uniform(0, 6.28); a = a + 1.2 if abs((math.degrees(a) - 35 + 180) % 360 - 180) < 32 else a; size = float(10 ** g.uniform(-3.5, -2.55)); px, py = math.sin(a) * d, math.cos(a) * d
        o.matrix_world = Matrix.Translation((px, py, float(ground_z(px, py)) + size * .35)) @ Euler(tuple(g.uniform(0, 6.28, 3))).to_matrix().to_4x4() @ Matrix.Scale(size, 4); C["coals"].append((o, v.inputs[1], float(g.uniform(1.75, 2.45)), float(g.uniform(1.8, 6.5)), float(g.uniform(0, 6))))
    # drops of meltwater
    wm = plain("hs_water", (1, 1, 1), .02, Transmission_Weight=1., IOR=1.33); C["drops"] = []
    for i in range(16):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.); m = bpy.data.meshes.new(f"hs_drop{i}"); bm.to_mesh(m); bm.free(); m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); o = _obj(f"hs_drop{i}", m, wm); d = float(.0032 + .02 * g.random()); a = float(g.uniform(0, 6.28)); C["drops"].append((o, math.sin(a) * d, math.cos(a) * d, float(10 ** g.uniform(-3.9, -3.25)), float(g.uniform(2.22, 2.55)), float(g.uniform(3.2, 3.7))))
    for n, az, el, dist, size, power, col in (("back", 187, 12, 6., 1.5, 170., (1., .42, .11)), ("front", 112, 30, 6., 1.1, 105., (1., .60, .28)), ("low", 262, 3, 5., 2.4, 60., (1., .32, .07))):
        l = bpy.data.lights.new("hs_seed_" + n, "AREA"); l.shape = "DISK"; l.size = size; l.color = col; o = bpy.data.objects.new("hs_seed_" + n, l); c.objects.link(o); v = look.sun_dir(az, el); o.rotation_mode = "QUATERNION"; o.location = v * dist; o.rotation_quaternion = v.to_track_quat("Z", "Y"); o.visible_camera = False; C.setdefault("lamps", []).append((o, power, v * dist))


# --- how it whirls -------------------------------------------------------------------------------
_yaw = math.radians(215.); RT, BK, UP = Vector((math.cos(_yaw), -math.sin(_yaw), 0)), Vector((-math.sin(_yaw), -math.cos(_yaw), 0)), Vector((0, 0, 1)); B0 = Matrix((RT, UP, BK)).transposed()      # to the right of the picture, up, towards the camera
_q = lambda rx, ry, rz: Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
KEYQ = [(-.95, _q(38, 66, -12)), (0., _q(-8, 40, -40)), (.5, _q(-30, 24, -57)), (1.05, _q(-52, -6, -40)), (T0, _q(-86, 58, 0))]


def pose(t):
    k = KEYQ; i = max(0, min(len(k) - 2, sum(t >= a for a, b in k) - 1)); u = min(max((t - k[i][0]) / (k[i + 1][0] - k[i][0]), 0), 1); q = [b.copy() for a, b in k]
    for j in range(1, len(q)):
        if q[j].dot(q[j - 1]) < 0: q[j].negate()
    # smooth between the keys (quaternion Catmull-Rom, normalised), plus the roll about its own long axis: one and a half turns
    a, b, c, d = q[max(i - 1, 0)], q[i], q[i + 1], q[min(i + 2, len(q) - 1)]; v = [.5 * (2 * b[n] + u * (c[n] - a[n] + u * (2 * a[n] - 5 * b[n] + 4 * c[n] - d[n] + u * (3 * (b[n] - c[n]) + d[n] - a[n])))) for n in range(4)]; Q = Quaternion(v).normalized(); roll = 360 * pchip([(-.95, -1.45), (0, -.55), (.25, -.27), (.5, 0), (1., .60), (1.4, .94), (1.62, 1.), (45, 1.)], t); rock = 5. * math.exp(-(t - T0) * 9) * math.sin((t - T0) * 34) if t > T0 else 0.
    return (B0 @ (Q @ _q(0, roll + rock, 0)).to_matrix()).to_4x4()


def where(t):
    """centre of the seed: on the line of sight above the tree's axis, then resting in the ash"""
    p, yaw, pit, lens = film.camera(t); r = math.hypot(p[0], p[1]); z = p[2] + r * math.tan(math.radians(pit)); rest = REST; fall = max(z, rest) if t < T0 else rest; s = .15 * mm * (1 - _e(t / T0)); return Vector((RT.x * s, RT.y * s, fall))


LAND, STAY = 1.8901, ('hs_other0',)          # the only other seed in the picture at that moment: it lies in the ash and stays there; the rest are out of the picture or below the ground


def _fall(t):
    """everything that falls together with the camera, at second t"""
    P = where(t); h = C["hero"]; h.location = P; q = pose(t).to_quaternion(); f = 44. / 36.; p0, yaw0, pit0, _ = film.camera(.5); p0 = Vector(p0); V = look.sun_dir(yaw0, pit0); U = RT.cross(V); H0 = where(.5); dt = t - .5; h.rotation_quaternion = q if h.rotation_quaternion.dot(q) >= 0 else -q
    down = _e((t - LAND) / .60); tq = min(t, LAND + .60); PQ = where(tq) if t > LAND else P; dq = tq - .5          # from LAND on what still floats sinks to the ground: the seeds lie down and stay, crumbs of tannin and ash go into the ash (they were put out in the air at 1.90 s)
    for (o, x, y, z, e, v, w), slow in [(q, .010) for q in C["others"]] + [(q, .012) for q in C["tan"]] + [(q, -.10) for q in C["ash"]]:
        D = z * mm; c = p0 + V * D + RT * (x * D / f) + U * (y * D / f); drift = Vector(v) * (.0035 + .05 * D) * dq; o.location = c + (PQ - H0) * (1. if slow > 0 else .55) + drift; q = (B0 @ Euler([math.radians(a + b * dq) for a, b in zip(e, w)], "XYZ").to_matrix()).to_quaternion()
        if down > 0:
            g = float(ground_z(o.location.x, o.location.y)); o.location.z += down * (g + (.0009 if slow == .010 else -.0002) - o.location.z)
            if slow == .010: r = Euler((0., 0., math.radians(e[2] * 3 + 40))).to_quaternion() @ pose(LAND + .60).to_quaternion(); q = q.slerp(r if r.dot(q) >= 0 else -r, down)
        o.rotation_quaternion = q if o.rotation_quaternion.dot(q) >= 0 else -q


TAIL = 44.05


def tail_at(t):
    """the last second: another seed drifts past the lens. Its distance (metres), place in the picture (shares of the width), how far the focus has come over to it"""
    u = min(max((t - TAIL) / (45. - TAIL), 0.), 1.); e = 1 - (1 - u) ** 2.3; return .010225 * (1 + 3.4 * (1 - e)), -.13 * (1 - e), .74 * (1 - e), _e((t - 44.22) / .55)


def _tail(t):
    p, yaw, pit, lens = film.camera(t); p = Vector(p); V = look.sun_dir(yaw, pit); a = math.radians(yaw); R2 = Vector((math.cos(a), -math.sin(a), 0)); U2 = R2.cross(V); D, x, y, _ = tail_at(t); f = lens / 36.; big = 44. / lens; h = C["hero"]
    p0, yaw0, pit0, _ = film.camera(0.); V0 = look.sun_dir(yaw0, pit0); A = Matrix((R2, U2, -V)).transposed() @ Matrix((RT, RT.cross(V0), -V0)); h.location = p + V * D + R2 * (x * D / f) + U2 * (y * D / f); q = (A @ pose(t - 45.).to_3x3()).to_quaternion(); h.rotation_quaternion = q if h.rotation_quaternion.dot(q) >= 0 else -q; h.scale = (big,) * 3
    for i, (o, ox, oy, z, e, v, w) in enumerate(C["others"]):
        k = 1 - min(max((t - TAIL) / (45. - TAIL), 0.), 1.); Dz = z * mm * (1 + .6 * k); o.location = p + V * Dz + R2 * ((ox - .05 * k) * Dz / f) + U2 * ((oy + (.9 + .12 * i) * k ** 1.4) * Dz / f); q = (A @ (B0 @ Euler([math.radians(b + c * (t - 45.5)) for b, c in zip(e, w)], "XYZ").to_matrix())).to_quaternion(); o.rotation_quaternion = q if o.rotation_quaternion.dot(q) >= 0 else -q; o.scale = (big,) * 3
    return p, A


def tail(t, shut=0.):
    if t < TAIL: return
    if not C: load()
    turn(0.)
    C["coll"].hide_render = False; seeds = [C["hero"]] + [q[0] for q in C["others"]]; keep = set(seeds)
    for o in C["coll"].objects: o.hide_render = o not in keep and o.type != "LIGHT"
    for o in seeds: o.animation_data_clear()
    for i, d in ((0, -shut), (2, shut), (1, 0.)):
        if i != 1 and not shut: continue
        p, A = _tail(min(t + d, 45.))
        if shut:
            for o in seeds: o.keyframe_insert("location", frame=i); o.keyframe_insert("rotation_quaternion", frame=i)
    g = _e((t - 44.2) / .75)
    for i, (o, pw, off) in enumerate(C["lamps"]): o.location = p + A @ off; o.rotation_quaternion = (A @ off).to_track_quat("Z", "Y"); o.data.energy = pw * g; o.hide_render = g < .004


def turn(deg):
    """the whole small world of the seed turns about the tree's axis, so that it looks the same from the one side the film is taken from"""
    if "axle" not in C:
        C["axle"] = e = bpy.data.objects.new("hs_axle", None); bpy.context.scene.collection.objects.link(e)
        for o in C["coll"].objects:
            if o.parent is None: o.parent = e
    C["axle"].rotation_euler = (0, 0, -math.radians(deg)); bpy.context.view_layer.update()


def film_(t, shut=0.):
    if not C: load()
    turn(film.SHIFT)
    on = t < 3.97; C["coll"].hide_render = t > 4.75
    for o, base, a, when in C["poles"]: u = min(max((t - when) / .20, 0.), 1.); o.rotation_mode = "XYZ"; o.location = base; tilt = math.radians(89.) * u * u; o.rotation_euler = Matrix.Rotation(tilt, 3, Vector((math.cos(a + .5), -math.sin(a + .5), 0))).to_euler(); o.hide_render = t > 4.72; o.location.z = base[2] - .30 * _e((t - 4.40) / .32)
    for o in C["heaps"]: o["z0"] = o.get("z0", o.location.z); o.location.z = o["z0"] - .16 * _e((t - 3.95) / .5); o.hide_render = t > 4.5
    if not on:
        for o in C["coll"].objects:
            if not o.name.startswith("hs_pole"): o.hide_render = True
        return
    P = where(t); close = t < LAND + .62; moving = [C["hero"]] + [q[0] for q in C["others"] + C["tan"] + C["ash"]]
    for o in moving: o.animation_data_clear()
    for i, d in ((0, -shut), (2, shut), (1, 0.)):
        if i != 1 and not shut: continue
        _fall(max(t + d, 0.))
        if shut and close:
            for o in moving: o.keyframe_insert("location", frame=i); o.keyframe_insert("rotation_quaternion", frame=i)
    lie = {q[0] for q in C["others"]}
    for o in moving[1:]: o.hide_render = (t > LAND and o.name not in STAY) if o in lie else not close or o.location.z < .0008
    bed = t > .55
    for o in [C["bed"]] + C["crumbs"]: o.hide_render = not bed
    for o, s, off, power, ph in C["coals"]: o.hide_render = not bed; s.default_value = power * (.75 + .25 * math.sin(t * 11 + ph)) * (1 - _e((t - off + .35) / .35))
    for o, x, y, s, a, b in C["drops"]: k = _e((t - a) / .25) * (1 - _e((t - b + .4) / .4)); o.hide_render = k < .02; o.matrix_world = Matrix.Translation((x, y, float(ground_z(x, y)) + s * k * .55)) @ Matrix.Diagonal((s * k, s * k, s * k * .72, 1))
    glow = 1 - _e((t - 1.70) / .75)
    for i, (o, pw, off) in enumerate(C["lamps"]): o.location = Vector((0, 0, P.z * .7)) + off; o.data.energy = pw * glow * (1. if i != 1 else 1 - .70 * _e((t - .75) / .6)) * (1 + .10 * math.sin(t * 23 + i * 2) + .07 * math.sin(t * 41 + i)); o.hide_render = glow < .004


def tail_lens(t, lens_):
    """focus distance and f-number while the focus goes from the tree to the seed: at the end the same soft background as in the first picture"""
    D, _, _, u = tail_at(t); F = 1. / ((1 - u) / film.END_R + u / D); a = D * .0245 * (44. / 36.) / (lens_ / 36.) * min(1., u * 2.5) + 1e-6; return F, lens_ * .001 / a


def lens(t):
    """distance of the sharp plane in metres and f-number: always the same soft background as in the still"""
    p, yaw, pit, f = film.camera(t); d = (Vector(p) - where(t)).length if t < 3.0 else math.hypot(p[0], p[1]); a = d * (.0245 + .0225 * _e((t - 1.65) / 1.85)); return d - .0002 * (1 - _e((t - 1.4) / .5)), f * .001 / a
