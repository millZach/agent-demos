"""what people left up here: lander, rover, flag, tools, drum, sack, stocking, chair, panel, dust man, parcel; dust from the glove"""
from base import *
from suit import metal
import ground
from ground import hz
A = np.array
def cloth(name, col, bump=.5, thin=0.0):
    n = N(name); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=90, Detail=7, Roughness=.65).outputs[0]; w = n("TexWave", dict(bands_direction="DIAGONAL"), Vector=ob, Scale=420, Distortion=1).outputs[1]
    c2 = tuple(np.array(col) * .45 + .05); tr = n("BsdfTranslucent", None, Color=col); return n.out(n("MixShader", None, Fac=thin, i2=tr, i1=n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=n.ramp(a, [(.45, 0.0), (.8, .8)]), A=col, B=c2).outputs["Result"], Roughness=.9, Sheen_Weight=.3, Normal=n("Bump", None, Height=n.math("ADD", a, n.math("MULTIPLY", w, .15)), Strength=bump, Distance=.002).outputs[0])))
def foil(name="gold foil", col=(.95, .56, .14), sc=26):
    n = N(name); ob = n("TexCoord").outputs["Object"]; ws = n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=ob, Scale=sc * .8, Detail=3).outputs[1], Scale=.02).outputs[0]).outputs[0]
    v1 = n("TexVoronoi", dict(feature="F1"), Vector=ws, Scale=sc); v2 = n("TexVoronoi", dict(feature="F1"), Vector=ws, Scale=sc * 2.7); h = n.math("ADD", v1.outputs[0], n.math("MULTIPLY", v2.outputs[0], .5)); a = n("TexNoise", None, Vector=ob, Scale=sc * 1.5, Detail=6).outputs[0]
    cc = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(a, [(.40, 0.0), (.75, .55)]), A=col, B=(.30, .13, .035)).outputs["Result"]; return n.out(n("BsdfPrincipled", None, Base_Color=cc, Metallic=1.0, Roughness=.24, Normal=n("Bump", None, Height=h, Strength=1.0, Distance=.007).outputs[0]))
def crumple(lm, mats, c, ln=.0046, amp=.0056, seed=3):
    """takes the foil faces out of a mesh, cuts them fine and crumples them for real: flat facets with sharp ridges; edges stay where they are"""
    import bmesh; me = lm.data; ids = [i for i, m in enumerate(me.materials) if m in mats]; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index not in ids], context="FACES"); r = bmesh.new(); r.from_mesh(me); bmesh.ops.delete(r, geom=[f for f in r.faces if f.material_index in ids], context="FACES")
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0003); bmesh.ops.triangulate(b, faces=b.faces[:])
    for _ in range(9):
        e = [x for x in b.edges if x.calc_length() > ln * 1.45]
        if not e: break
        bmesh.ops.subdivide_edges(b, edges=e, cuts=1); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
        bmesh.ops.beautify_fill(b, faces=b.faces[:], edges=[x for x in b.edges if x.is_manifold and x.calc_face_angle(9) < .02], method="ANGLE")
    b.normal_update(); P = np.array([v.co[:] for v in b.verts]); Nn = np.array([v.normal[:] for v in b.verts]); bo = np.array([v.is_boundary or not v.is_manifold for v in b.verts]); w = P + .006 * np.stack([vn(P, 60, seed + k) for k in (1, 2, 3)], 1)
    h = 1.0 * (1 - 2 * np.abs(vn(w, 46, seed))) + .55 * (1 - 2 * np.abs(vn(w, 97, seed + 5))) + .9 * fbm(P, 15, 2, seed + 9); Q = P + Nn * (h * amp * .5 * np.where(bo, .55, 1))[:, None]
    for v, q in zip(b.verts, Q): v.co = q
    m2 = bpy.data.meshes.new("lander foil"); b.to_mesh(m2); b.free(); r.to_mesh(me); r.free(); [m2.materials.append(m) for m in me.materials]; m2.polygons.foreach_set("use_smooth", [False] * len(m2.polygons)); o = bpy.data.objects.new("lander foil", m2); c.objects.link(o); print("foil faces", len(m2.polygons)); return o
def place(o, p, ang=0.0, sink=0.0, tilt=None):
    x, y = p; M = Matrix.Translation((x, y, float(hz(x, y)) - sink)) @ Matrix.Rotation(ang, 4, "Z"); o.matrix_basis = (M @ tilt) if tilt else M; return o
def lander(c):
    import bmesh
    bpy.ops.import_scene.gltf(filepath=HERE + "dl/lm.glb"); obs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name not in {x.name for x in c.all_objects}]
    gold, amber, silv, dark, pan, white = foil(), foil("amber foil", (.75, .30, .06), 34), metal("lander alu", (.60, .60, .61), .36), pbr("lander black", (.03, .03, .033), .55), foil("silver foil", (.62, .63, .66), 13), pbr("lander white", (.62, .61, .58), .6)
    mp = {"blinn1SG.002": gold, "blinn4SG.002": silv, "blinn5SG.002": dark, "blinn2SG.002": pan, "blinn6SG.001": dark, "initialShadingGr.001": pan, "blinn9SG.001": amber, "blinn3SG.001": white, "blinn7SG.002": silv, "blinn10SG.001": amber}; keep = []; bpy.context.view_layer.update()
    for o in obs:
        nm = [m.name if m else "" for m in o.data.materials]
        if any(x in ("blinn8SG.001", "blinn12SG.001") for x in nm): continue
        M = o.matrix_world.copy(); me = o.data.copy(); q = bpy.data.objects.new("lm", me); c.objects.link(q); q.matrix_basis = M; me.materials.clear(); [me.materials.append(mp.get(x, silv)) for x in nm]; keep.append(q)
    for o in [x for x in bpy.context.scene.objects if x.name not in {y.name for y in c.all_objects}]: bpy.data.objects.remove(o)
    for im in list(bpy.data.images):
        if im.name in ("BOOSTER3", "TEXTURE_", "TEXTUREA"): bpy.data.images.remove(im)
    lm = join("lander", keep, c); k = .064; T = Matrix.Diagonal((k, k, k, 1)); V = verts(lm); print("lander size", (V.min(0) * k).round(3), (V.max(0) * k).round(3)); lm.data.transform(T); fo = crumple(lm, (gold, amber), c)
    bv = lm.modifiers.new("b", "BEVEL"); bv.width = .0006; bv.segments = 1; bv.limit_method = "ANGLE"; bv.angle_limit = .7
    p = ground.LANDER; ang = np.radians(28); z = float(np.mean([hz(p[0] + .19 * np.cos(t), p[1] + .19 * np.sin(t)) for t in np.linspace(0, 6.28, 9)])) - .004; W = Matrix.Translation((p[0], p[1], z)) @ Matrix.Rotation(ang, 4, "Z"); lm.matrix_basis = W; fo.matrix_basis = W
    # stocking on the ladder
    red, wh = cloth("red wool", (.50, .025, .02)), cloth("white wool", (.75, .73, .68)); u = np.linspace(0, 1, 30); q = curve([[0, 0, 0], [0, 0, -.020], [.001, 0, -.032], [.012, 0, -.040], [.021, 0, -.041]], 40); r = np.interp(np.linspace(0, 1, len(q)), [0, .35, .6, .8, .95, 1], [.0075, .0070, .0078, .0068, .0050, .0012]); st = tube("sock", q, r, c, red, 18); st.data.transform(Matrix.Diagonal((1, .62, 1, 1)))
    cu = lathe("cuff", [(.0074, -.008), (.0094, -.007), (.0098, 0), (.0092, .005), (.0070, .0055)], c, wh, n=24); cu.data.transform(Matrix.Diagonal((1, .66, 1, 1))); lp = tube("loop", curve([[0, 0, .004], [-.003, 0, .010], [0, 0, .014], [.003, 0, .010], [0, 0, .004]], 24), .0006, c, wh, 6); j = join("stocking", [st, cu, lp], c); hp = W @ Vector((-.045 * 1, -2.52 * k - .012, 1.42 * k)); j.location = hp + Vector((0, 0, 0)); j.rotation_euler = (0, 0, ang + .5); j.scale = (1.55,) * 3
    key(j, "rotation_euler", [(t, .10 * np.sin(t * 1.55)) for t in np.arange(21, 30, .5)], 1)
    dk = lathe("dish", [(0, 0), (.012, .0016), (.022, .0056), (.030, .012), (.0305, .0125), (.022, .0066), (.012, .0026), (0, .001)], c, wh and silv, n=40); fd = rod("feed", (0, 0, 0), (0, 0, .017), .0009, c, silv, 6); d = join("lander dish", [dk, fd], c); d.location = W @ Vector((-1.6 * k, -.3 * k, 5.05 * k)); d.rotation_mode = "XYZ"; d.rotation_euler = (.95, 0, 0); key(d, "rotation_euler", [(20, -.7), (30, .75)], 2, "LINEAR"); t_ = rod("mast", W @ Vector((-1.5 * k, -.2 * k, 4.3 * k)), d.location, .0014, c, silv, 6)
def rover(c):
    al, dk = metal("rover alu", (.58, .58, .58), .35), pbr("rover dark", (.05, .05, .055), .6); wire = metal("zinc wire", (.50, .50, .52), .38); org = pbr("fender", (.30, .30, .29), .55); web = cloth("webbing", (.34, .33, .27)); red = cloth("sack red", (.46, .025, .02)); P = []; R_ = .030; wd = .015
    def wheel(x, y):
        o = []; a = np.linspace(0, 2 * np.pi, 49)
        for s_, rr in ((-1, .88), (-.55, .985), (0, 1.0), (.55, .985), (1, .88)): o.append(tube("w", np.stack([rr * R_ * np.cos(a), 0 * a + s_ * wd, rr * R_ * np.sin(a)], 1), .00055, c, wire, 5))
        for i in range(52):
            for sg in (-1, 1): t = np.linspace(-1, 1, 7); b = i * 2 * np.pi / 52 + sg * t * .22; rr = R_ * (1 - .12 * t ** 2); o.append(tube("w", np.stack([rr * np.cos(b), t * wd, rr * np.sin(b)], 1), .00036, c, wire, 3))
        for i in range(16):
            b = i * 2 * np.pi / 16
            for sg in (-1, 1): o.append(box("tread", (.0010, .012, .0042), c, al, (R_ * 1.01 * np.cos(b), sg * .0062, R_ * 1.01 * np.sin(b)), ry(-b) @ rx(sg * .6)))
        o.append(lathe("hub", [(0, -.006), (.011, -.006), (.019, -.002), (.0195, .002), (.011, .006), (0, .006)], c, al, rot=rx(np.pi / 2), n=28)); w = join("wheel", o, c); w.location = (x, y, R_); return w
    P += [wheel(x, y) for x in (-.076, .076) for y in (-.062, .062)]
    for y in (-.028, .028): P.append(rod("fr", (-.095, y, .040), (.095, y, .040), .0022, c, al))
    for x in (-.095, -.032, .032, .095): P.append(rod("fr", (x, -.030, .040), (x, .030, .040), .0020, c, al))
    for x in (-.076, .076):
        for s_ in (-1, 1): P += [rod("arm", (x * .8, s_ * .026, .038), (x, s_ * .050, .032), .0018, c, al), rod("arm", (x * 1.15, s_ * .026, .043), (x, s_ * .050, .034), .0014, c, al)]; b = np.linspace(.35, 2.6, 16); q = [np.stack([x + (R_ + .005) * np.cos(b), 0 * b + s_ * .062 + e, R_ + (R_ + .005) * np.sin(b)], 1) for e in (-.018, .018)]; P.append(quads("fender", np.concatenate(q), [[i, i + 1, i + 17, i + 16] for i in range(15)], c, org))
    P += [box("deck", (.186, .054, .003), c, al, (0, 0, .044)), box("battery", (.040, .050, .018), c, foil("rover foil", (.62, .63, .66), 30), (.074, 0, .055)), box("console", (.010, .026, .020), c, dk, (.030, 0, .066), ry(-.4)), rod("stick", (.022, 0, .055), (.018, 0, .072), .0014, c, dk)]
    for y in (-.021, .021):
        for q in ([(-.018, y - .014, .046), (-.018, y - .014, .060), (-.046, y - .014, .056), (-.060, y - .014, .098)], [(-.018, y + .014, .046), (-.018, y + .014, .060), (-.046, y + .014, .056), (-.060, y + .014, .098)]): P.append(tube("seat tube", curve(q, 24), .0012, c, al, 6))
        for t in np.linspace(.1, .9, 5): P.append(box("web", (.0045, .029, .0008), c, web, (-.018 - .028 * t, y, .0605 - .004 * t), ry(-.14)))
        for t in np.linspace(.12, .95, 6): P.append(box("web", (.0050, .029, .0008), c, web, (-.0465 - .0135 * t, y, .057 + .041 * t), ry(1.25)))
    P += [box("rack", (.030, .056, .002), c, al, (-.090, 0, .062)), rod("rk", (-.080, -.026, .042), (-.080, -.026, .084), .0013, c, al), rod("rk", (-.080, .026, .042), (-.080, .026, .084), .0013, c, al), rod("rk", (-.080, -.026, .084), (-.080, .026, .084), .0013, c, al), box("case", (.020, .018, .013), c, pbr("case", (.45, .42, .36), .6), (-.092, .016, .070)), rod("mast", (.088, -.022, .044), (.088, -.022, .090), .0014, c, al), box("tv", (.016, .009, .009), c, foil("tv foil", (.9, .55, .15), 60), (.090, -.022, .094))]
    body = join("rover", P, c); wn, wb = wreath(c, .021)
    sk = sack(c, .021, red, "rover sack"); sk.location = (-.092, -.014, .063)
    r = ground.ROVER; ang = np.arctan2(ground.HEAD[1], ground.HEAD[0]); e = bpy.data.objects.new("rover at", None); c.objects.link(e); X, Y = A([np.cos(ang), np.sin(ang)]), A([-np.sin(ang), np.cos(ang)]); g = lambda a, b: float(hz(*(r + X * a + Y * b))); zf, zb, zl, zr = g(.076, 0), g(-.076, 0), g(0, .062), g(0, -.062); e.matrix_basis = Matrix.Translation((r[0], r[1], (zf + zb + zl + zr) / 4 - .002)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(-np.arctan2(zf - zb, .152), 4, "Y") @ Matrix.Rotation(np.arctan2(zl - zr, .124), 4, "X") @ Matrix.Scale(.92, 4)
    for o in (body, wn, wb, sk): o.parent = e
    for o in (wn, wb): o.location = (.104, 0, .058)
def sack(c, r, m, name):
    n = 72; z = np.linspace(0, 1, 44); prof = np.interp(z, [0, .03, .12, .35, .6, .72, .78, .82, .9, 1], [0, .62, .92, 1.0, .72, .36, .22, .24, .40, .46]) * r; a = np.linspace(0, 2 * np.pi, n, endpoint=False); f = ss(.35, .8, z)[:, None] * .22; w = 1 + f * np.sin(a * 11 + 3 * np.sin(a * 2))[None] * .8 + .06 * np.sin(a * 3 + z[:, None] * 5)
    V = np.stack([prof[:, None] * w * np.cos(a), prof[:, None] * w * np.sin(a), np.repeat((z * r * 2.35)[:, None], n, 1)], -1).reshape(-1, 3); V += (fbm(V / r, 1.7, 3, 5) * r * .06)[:, None] * [1, 1, .4]; i, j = np.meshgrid(np.arange(43), np.arange(n), indexing="ij"); x = i * n + j; y = i * n + (j + 1) % n
    s = quads("sk", V, np.stack([x, y, y + n, x + n], -1).reshape(-1, 4), c, m); t = np.linspace(0, 6.5, 40); rp = tube("cord", np.stack([r * .25 * np.cos(t), r * .25 * np.sin(t), r * 1.86 + 0 * t], 1), r * .035, c, cloth("cord", (.62, .52, .34)), 6); e = tube("cord", curve([[r * .25, 0, r * 1.86], [r * .5, r * .1, r * 1.6], [r * .82, r * .2, r * 1.1], [r * .95, r * .15, r * .7]], 24), r * .035, c, bpy.data.materials["cord"], 6); return join(name, [s, rp, e], c)
def carrot(c, p):
    n = N("carrot"); ob = n("TexCoord").outputs["Object"]; w = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(90, 700, 90)), Scale=1, Detail=3).outputs[0]; m = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(w, [(.35, (.55, .13, .015)), (.6, (.85, .24, .03))]), Roughness=.55, Subsurface_Weight=.0, Normal=n("Bump", None, Height=w, Strength=.5, Distance=.0006).outputs[0]))
    u = np.linspace(0, 1, 22); P = np.stack([.0012 * np.sin(u * 3), -u * .024, .0016 * np.sin(u * 2.6)], 1) + A(p); return tube("carrot", P, .0040 * (1 - u) ** .62 + .0002 + .0002 * np.sin(u * 40), c, m, 14)
def wreath(c, r):
    """small fir wreath with a red bow, in the x = 0 plane"""
    import fir; rng = np.random.default_rng(6); t = np.linspace(0, 2 * np.pi, 260, endpoint=False); Ps, Ds = [], []
    for k in range(5): f = k * 1.257; Ps.append(np.stack([.16 * r * np.cos(f + 5 * t), (r + .16 * r * np.sin(f + 5 * t)) * np.cos(t), (r + .16 * r * np.sin(f + 5 * t)) * np.sin(t)], 1)); Ds.append(np.stack([.25 * np.sin(9 * t + f), -np.sin(t), np.cos(t)], 1))
    D = np.concatenate(Ds); D /= np.linalg.norm(D, axis=1)[:, None]; V, F, rr = fir.needles(np.concatenate(Ps), D, rng, .30 * r, .020 * r, 3); o = quads("wreath needles", V, F, c, fir.needle_mat(), smooth=False); attr(o, "rnd", rr); red = cloth("bow red", (.55, .02, .02)); bw = [tube("bw", curve([[.22 * r, 0, r], [.30 * r, s_ * .35 * r, 1.30 * r], [.30 * r, s_ * .62 * r, 1.05 * r], [.26 * r, s_ * .35 * r, .86 * r], [.22 * r, 0, r]], 28), .075 * r, c, red, 8) for s_ in (-1, 1)] + [tube("bw", curve([[.22 * r, 0, r], [.28 * r, s_ * .16 * r, .70 * r], [.24 * r, s_ * .30 * r, .42 * r]], 20), .06 * r, c, red, 8) for s_ in (-1, 1)]
    bw += [ball("berry", .075 * r, c, red, 12, 8, (.20 * r, r * np.cos(a_), r * np.sin(a_))) for a_ in (.2, 2.6, 3.9, 5.2, 5.9)]; b = join("wreath bow", bw, c); return o, b
def props(c):
    lander(c); rover(c); al = metal("prop alu", (.60, .60, .61), .33); rub = pbr("prop rubber", (.05, .05, .055), .6); red = cloth("prop red", (.50, .025, .02)); wood = pbr("wood", (.30, .17, .08), .7); rng = np.random.default_rng(4)
    # flag: pole, top rod, plain red pennant
    x, y = .492, .075; z = float(hz(x, y)); join("flag pole", [rod("p", (x, y, z - .01), (x, y, z + .31), .0021, c, al), rod("p", (x, y, z + .302), (x + .118, y - .012, z + .306), .0013, c, al), lathe("k", [(0, .006), (.0034, .004), (.0034, 0), (0, -.002)][::-1], c, al, (x, y, z + .312), n=16)], c)
    u, v = np.meshgrid(np.linspace(0, 1, 70), np.linspace(-1, 1, 40), indexing="ij"); h = .040 * (1 - .82 * u); V = np.stack([.114 * u, .005 * np.sin(u * 13 + v * 1.4) * u ** .6 + .0025 * np.sin(u * 31 + v * 4), .262 - 0 * u + h * v + (.0 - .003 * u) + .04 * (1 - (1 - .82 * u)) * 0], -1).reshape(-1, 3); V[:, 2] += (.302 - .262 - h.ravel()) * 1.0 - .001; i, j = np.meshgrid(np.arange(69), np.arange(39), indexing="ij"); a = (i * 40 + j).ravel(); f = quads("pennant", V, np.stack([a, a + 40, a + 41, a + 1], 1), c, cloth("pennant red", (.62, .03, .02), thin=.55)); f.location = (x, y, z); key(f, "rotation_euler", [(t, -.10 + .045 * np.sin(t * 1.3)) for t in np.arange(21, 30, .5)], 2)
    # tool box with tools
    B = [box("tb", (.052, .024, .018), c, pbr("tool box", (.50, .30, .04), .45), (0, 0, .009)), box("lid", (.052, .0025, .022), c, bpy.data.materials["tool box"], (0, .0135, .028), rx(-.35)), box("in", (.047, .019, .002), c, rub, (0, 0, .0183)), box("latch", (.006, .002, .005), c, al, (-.014, -.0125, .013)), box("latch", (.006, .002, .005), c, al, (.014, -.0125, .013))]; B += [rod("t", (-.02 + i * .009, -.004 + .004 * (i % 2), .012), (-.018 + i * .009, .001, .028 + .006 * (i % 3)), .0013 + .0005 * (i % 2), c, [al, wood, red, al, rub][i % 5]) for i in range(5)]; place(join("tool box", B, c), (.045, -.355), .35, .002)
    hm = [rod("h", (0, 0, .003), (.040, 0, .0025), .0016, c, wood), box("hh", (.007, .017, .007), c, al, (.040, 0, .0035))]; place(join("hammer", hm, c), (.10, -.385), 2.3, .0005)
    # battery box with the cable to the dome, open sample case with tubes, core drill, dish on three legs
    whp = pbr("white paint", (.62, .62, .60), .45); dk = pbr("dark foam", (.035, .035, .038), .9); x, y = -.035, -.445; bb = [box("bb", (.040, .026, .026), c, whp, (0, 0, .013)), box("bl", (.042, .028, .004), c, al, (0, 0, .027)), box("hz", (.0405, .0265, .004), c, pbr("warn", (.60, .36, .03), .5), (0, 0, .008)), tube("hd", curve([[-.012, 0, .029], [-.010, 0, .037], [.010, 0, .037], [.012, 0, .029]], 20), .0013, c, rub, 6)] + [lathe("so", [(0, .003), (.0035, .003), (.0042, 0)][::-1], c, al, (dx, -.0132, .017), rx(np.pi / 2), 16) for dx in (-.010, .010)]; place(join("battery box", bb, c), (x, y), .15, .002)
    q = curve([[x - .010, y - .018, 0], [-.085, -.452, 0], [-.130, -.425, 0], [-.120, -.385, 0], [-.085, -.360, 0], [-.090, -.325, 0], [-.105, -.300, 0]], 160); q[:, 2] = hz(q[:, 0], q[:, 1]) + .0018; q[0, 2] += .014; q[1, 2] += .003; tube("ground cable", q, .0021, c, rub, 8)
    K = [box("k", (.066, .040, .014), c, al, (0, 0, .007), bev=.10), box("k", (.060, .034, .002), c, dk, (0, 0, .0142)), box("k", (.066, .003, .040), c, al, (0, .0225, .034), rx(-.28), .2), box("k", (.058, .0012, .032), c, dk, (0, .0204, .0338), rx(-.28), .2)] + [box("kc", (.004, .0415, .015), c, rub, (dx, 0, .0072)) for dx in (-.024, .024)]
    for i in range(6): K.append(lathe("vial", [(0, 0), (.0033, 0), (.0033, .019), (.0036, .019), (.0036, .024), (0, .024)], c, whp if i % 3 else red, (-.022 + i * .0088, .002 + .003 * (i % 2), .013), ry(.06 * (i % 3 - 1)), 16))
    place(join("sample case", K, c), (-.205, -.478), .20, .002)
    x, y = -.298, -.492; z = float(hz(x, y)); W = [rod("core", (0, 0, -.012), (0, 0, .105), .0030, c, al, 14), lathe("bit", [(.0030, 0), (.0062, .002), (.0062, .010), (.0030, .013)], c, dk, (0, 0, .004), n=24), lathe("motor", [(0, .100), (.0085, .100), (.0100, .103), (.0100, .128), (.0080, .132), (0, .132)], c, whp, n=32), lathe("ring", [(.0103, .110), (.0108, .112), (.0108, .116), (.0103, .118)], c, pbr("drill red", (.45, .03, .02), .5), n=32), box("batt", (.012, .014, .018), c, dk, (.0, .013, .118))]
    for s_ in (-1, 1): W += [rod("grip", (s_ * .008, 0, .121), (s_ * .032, -.002, .124), .0019, c, al, 8), rod("grip", (s_ * .018, -.001, .1225), (s_ * .033, -.002, .1242), .0032, c, rub, 10)]
    for i in range(9): t = np.linspace(0, 2 * np.pi, 14); W.append(tube("fl", np.stack([.0042 * np.cos(t), .0042 * np.sin(t), .018 + i * .008 + .008 * t / 6.283], 1), .0008, c, al, 4))
    dr = join("core drill", W, c); dr.matrix_basis = Matrix.Translation((x, y, z)) @ Matrix.Rotation(.09, 4, "Y") @ Matrix.Rotation(-.25, 4, "Z"); ho = lathe("spoil", [(.004, .006), (.010, .0055), (.018, .001), (.022, -.004)], c, ground.regolith(1.0), (x, y, z), n=40)
    x, y = -.622, .150; z = float(hz(x, y)); T = [rod("leg", (0, 0, .062), (.034 * np.cos(t), .034 * np.sin(t), float(hz(x + .034 * np.cos(t), y + .034 * np.sin(t))) - z - .002), .0015, c, al, 6) for t in (.5, 2.6, 4.7)] + [lathe("head", [(0, .060), (.005, .060), (.005, .070), (0, .071)], c, dk, n=16)]; tp = join("dish legs", T, c); tp.location = (x, y, z)
    pf = [(r_, .42 * r_ * r_ / .034) for r_ in np.linspace(0, .034, 12)]; dh = join("small dish", [lathe("d", pf + [(.0346, pf[-1][1] + .0004)] + [(r_, h_ + .0009) for r_, h_ in pf[::-1]], c, whp, n=48), lathe("horn", [(0, .018), (.0035, .018), (.0028, .024), (0, .024)], c, dk, n=16)] + [rod("st", (.029 * np.cos(t), .029 * np.sin(t), .0105), (.002 * np.cos(t), .002 * np.sin(t), .021), .0005, c, al, 4) for t in (0, 2.094, 4.189)], c); dh.location = (x, y, z + .074); dh.rotation_euler = (.95, 0, 0); key(dh, "rotation_euler", [(20, -.25), (30, .75)], 2, "LINEAR")
    place(sack(c, .036, red, "red sack"), (.385, -.075), .6, .003)
    # chair with a mug, parcel beside it
    web = cloth("chair cloth", (.10, .20, .32)); C = []
    for s_ in (-.024, .024): C += [rod("c", (-.022, s_, 0), (.026, s_, .040), .0015, c, al), rod("c", (.022, s_, 0), (-.022, s_, .040), .0015, c, al), rod("c", (-.022, s_, .040), (-.036, s_, .084), .0015, c, al)]
    C += [rod("c", (-.022, -.024, 0), (-.022, .024, 0), .0013, c, al), rod("c", (.022, -.024, 0), (.022, .024, 0), .0013, c, al)]; u = np.linspace(0, 1, 20); 
    for prof in (np.stack([.026 - .048 * u, 0 * u, .0405 - .006 * np.sin(np.pi * u)], 1), np.stack([-.027 - .009 * u - .003 * np.sin(np.pi * u), 0 * u, .056 + .028 * u], 1)): V = np.concatenate([prof + [0, -.024, 0], prof + [0, .024, 0]]); C.append(quads("cl", V, [[i, i + 1, i + 21, i + 20] for i in range(19)], c, web))
    C.append(lathe("mug", [(0, .0), (.0055, 0), (.0060, .001), (.0060, .013), (.0053, .013), (.0053, .002), (0, .002)], c, pbr("enamel", (.72, .72, .70), .25), (.0, -.008, .0365), n=24)); place(join("folding chair", C, c), (-.215, .055), -.9, .002)
    pc = [box("pc", (.034, .026, .020), c, cloth("parcel paper", (.42, .29, .17), .3), (0, 0, .010), bev=.06), box("rb", (.0346, .0032, .0206), c, red, (0, 0, .0100)), box("rb", (.0032, .0266, .0206), c, red, (0, 0, .0100))] + [tube("bow", curve([[0, 0, .0205], [s_ * .006, .003, .027], [s_ * .011, 0, .025], [s_ * .006, -.003, .021], [0, 0, .0205]], 24), .0011, c, red, 6) for s_ in (-1, 1)]; place(join("parcel", pc, c), (-.150, .020), .5, .001)
    # solar panel on three legs
    n = N("cells"); o_ = n("TexCoord").outputs["Object"]; br = n("TexBrick", dict(offset=0.0), Vector=o_, Scale=1.0, Mortar_Size=.0006, Brick_Width=.012, Row_Height=.012, Color1=(.012, .022, .075), Color2=(.02, .03, .10), Mortar=(.5, .5, .5)); cm = n.out(n("BsdfPrincipled", None, Base_Color=br.outputs[0], Roughness=.16, Coat_Weight=.6)); S_ = [box("pf", (.112, .076, .003), c, al), box("pc", (.108, .072, .0036), c, cm, bev=.02)]; p = join("solar panel", S_, c); x, y = -.515, .120; z = float(hz(x, y)); p.matrix_basis = Matrix.Translation((x, y, z + .075)) @ Matrix(frames(A([[-.35, -.55, .75]]), A([[1.0, -.3, 0]]))[0].tolist()).to_4x4(); [rod("leg", (x, y, z + .072), (x + .045 * np.cos(t), y + .045 * np.sin(t), float(hz(x + .045 * np.cos(t), y + .045 * np.sin(t))) - .003), .0014, c, al, 6) for t in (.4, 2.5, 4.6)]
    # man of moon dust with a bolt for a nose
    reg = ground.regolith(2.1); reg.name = "dust man"; G = []
    for r, zc, k in ((.033, .025, 1), (.0235, .066, 2), (.0165, .097, 3)):
        o = ball("dm", 1, c, reg, 96, 64); V = verts(o); V = V * r * (1 + .05 * fbm(V, 2.5, 4, k) + .018 * fbm(V, 14, 3, k))[:, None] + [0, 0, zc]; o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); o.data.update(); G.append(o)
    G += [carrot(c, (0, -.0135, .0965)), rod("ant", (.021, 0, .070), (.052, -.006, .094), .0011, c, al, 6), rod("ant", (-.021, 0, .070), (-.050, -.004, .083), .0011, c, al, 6), lathe("hat", [(.0135, 0), (.0150, .002), (.0150, .015), (.0130, .017), (0, .017)], c, al, (.001, 0, .1085), ry(.14), 32), lathe("brim", [(0, 0), (.0205, 0), (.0205, .0018), (0, .0018)], c, al, (.0, 0, .1080), ry(.14), 32)]
    G += [ball("e", .0022, c, rub, 12, 8, (s_ * .0060, -.0150, .1025)) for s_ in (-1, 1)] + [ball("e", .0021, c, rub, 12, 8, (0, -.0235 + .002 * i, .060 + .010 * i)) for i in range(2)]; t = np.linspace(0, 6.6, 50); G.append(tube("scarf", np.stack([.0165 * np.cos(t - 1.2), .0165 * np.sin(t - 1.2), .083 + .0022 * np.sin(t)], 1), .0034, c, red, 10)); G.append(tube("scarf", curve([[.006, -.0155, .083], [.009, -.0235, .074], [.010, -.0265, .060], [.011, -.0275, .050]], 24), .0030, c, red, 8)); place(join("dust man", G, c), (.500, -.072), -.25, .006)
    # shovel in the ground, sample bags, reflector
    x, y = .578, -.165; z = float(hz(x, y)); join("shovel", [rod("s", (x, y, z), (x + .016, y + .006, z + .118), .0016, c, al), rod("s", (x + .006, y + .006, z + .118), (x + .027, y + .006, z + .119), .0018, c, rub), box("bl", (.024, .0016, .030), c, al, (x - .0015, y - .001, z - .002), ry(.13), .2)], c)
    for i in range(4): bg = sack(c, .010, bpy.data.materials["parcel paper"], "sample bag"); place(bg, (.225 + .019 * i + rng.normal(0, .003), .045 + rng.normal(0, .006)), rng.uniform(0, 6), .001)
    # dust that falls off the glove, slow and on clean curves (one sixth of the weight)
    m = 260; t0 = np.sort(25.42 + 1.5 * rng.random(m) ** 1.5); pr = SWITCH + A([.0, .02, .05]); path = lambda t: np.stack([np.interp(t, [25.3, 25.5, 25.95, 27.0], [pr[k], pr[k] + [0, 0, .01][k], pr[k] + [.03, .05, .12][k], [-.40, -.52, .56][k]]) for k in range(3)], 1); P0 = np.stack([hero(p) for p in path(t0) + rng.normal(0, .020, (m, 3))]); vel = np.stack([rng.normal(-.004, .013, m), rng.normal(-.010, .012, m), rng.normal(.004, .012, m)], 1); g = 1.62 * S * .55
    zg = hz(P0[:, 0] + vel[:, 0], P0[:, 1] + vel[:, 1]); tl = (vel[:, 2] + np.sqrt(vel[:, 2] ** 2 + 2 * g * np.maximum(P0[:, 2] - zg, .001))) / g; falling(c, P0, vel, t0, tl, .00045 + .0008 * rng.random(m) ** 3, g)
def falling(c, P0, vel, t0, tl, size, g):
    me = bpy.data.meshes.new("glove dust"); me.vertices.add(len(P0)); me.vertices.foreach_set("co", P0.astype(np.float32).ravel()); at = me.attributes
    at.new("vel", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", vel.astype(np.float32).ravel()); [at.new(n, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32)) for n, v in (("t0", t0), ("tl", tl), ("size", size))]; o = bpy.data.objects.new("glove dust", me); c.objects.link(o)
    n = N("dust grain"); mat = n.out(n("BsdfPrincipled", None, Base_Color=(.42, .41, .39), Roughness=.8)); G = bpy.data.node_groups.new("glove dust", "GeometryNodeTree"); G.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); G.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); q = G.nodes.new; L = G.links.new
    def A_(nm, ty="FLOAT"): a = q("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs["Name"].default_value = nm; return a.outputs["Attribute"]
    def M(op, a, b=0.0, d=0.0):
        m_ = q("ShaderNodeMath"); m_.operation = op
        for i, v in enumerate((a, b, d)): L(v, m_.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(m_.inputs[i], "default_value", v)
        return m_.outputs[0]
    T = M("DIVIDE", q("GeometryNodeInputSceneTime").outputs["Frame"], 60.0); age = M("SUBTRACT", T, A_("t0")); tau = M("MINIMUM", M("MAXIMUM", age, 0.0), A_("tl")); vs = q("ShaderNodeVectorMath"); vs.operation = "SCALE"; L(A_("vel", "FLOAT_VECTOR"), vs.inputs[0]); L(tau, vs.inputs["Scale"]); cz = q("ShaderNodeCombineXYZ"); L(M("MULTIPLY", M("MULTIPLY", tau, tau), -.5 * g), cz.inputs[2]); ad = q("ShaderNodeVectorMath"); L(vs.outputs[0], ad.inputs[0]); L(cz.outputs[0], ad.inputs[1])
    sp = q("GeometryNodeSetPosition"); i, u, io, ic, sm = q("NodeGroupInput"), q("NodeGroupOutput"), q("GeometryNodeInstanceOnPoints"), q("GeometryNodeMeshIcoSphere"), q("GeometryNodeSetMaterial"); ic.inputs["Radius"].default_value = 1; ic.inputs["Subdivisions"].default_value = 2; sm.inputs["Material"].default_value = mat; L(i.outputs[0], sp.inputs["Geometry"]); L(ad.outputs[0], sp.inputs["Offset"]); L(sp.outputs[0], io.inputs["Points"]); L(ic.outputs[0], sm.inputs[0]); L(sm.outputs[0], io.inputs["Instance"])
    L(M("MULTIPLY", A_("size"), M("MINIMUM", M("MAXIMUM", M("DIVIDE", age, .12), 0.0), 1.0)), io.inputs["Scale"]); L(io.outputs[0], u.inputs[0]); m = o.modifiers.new("fall", "NODES"); m.node_group = G; return o
