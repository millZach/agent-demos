"""the living room behind the glass, real metres, floor z=0, viewer on -y. Everything hangs on the empty `room`."""
from shell import *
import glob
R0 = "/root/work/christmas/star/"; r2 = np.random.default_rng(11); TREE = np.array([-.17, 2.44, .40]); TIP = np.array([-.17, 2.44, 2.02])
class Room: pass
Q = Room()
def put(o, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0):
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.scale = (sc, sc, sc) if not hasattr(sc, "__len__") else sc
    if o.parent is None: o.parent = Q.e
    return o
def texmat(name, scale=1.0, tint=None, rough=None, bump=.4, sat=1.0, val=1.0, sheen=0, coat=0, rot=(0, 0, 0), dist=.01):
    k = f"tx {name} {scale} {tint} {rough} {sat} {val} {rot}"; m = bpy.data.materials.get(k[:60])
    if m: return m
    n = N(k[:60]); v = n("Mapping", None, Vector=n("TexCoord").outputs["Object"], Scale=(1 / scale,) * 3, Rotation=[math.radians(a) for a in rot]).outputs[0]
    def im(sfx, sp):
        p = f"{R0}tex/{name}_{sfx}.jpg"
        if not os.path.exists(p): return None
        q = n.image(p, sp, v); q.projection = "BOX"; q.projection_blend = .25; return q.outputs[0]
    c = im("diffuse", "sRGB"); r = im("rough", "Non-Color"); d = im("displacement", "Non-Color")
    c = n("HueSaturation", None, Color=c, Saturation=sat, Value=val).outputs[0]
    if tint: c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=1.0, i6=c, i7=tint).outputs[2]
    r = r if rough is None else rough; b = n("Bump", None, Height=d, Strength=bump, Distance=dist).outputs[0] if d else None
    kw = dict(Base_Color=c, Roughness=r if r is not None else .6)
    if b: kw["Normal"] = b
    if sheen: kw["Sheen_Weight"] = sheen
    if coat: kw["Coat_Weight"] = coat
    return n.out(n("BsdfPrincipled", None, **kw))
def bevel(o, w=.006, s=2): m = o.modifiers.new("b", "BEVEL"); m.width = w; m.segments = s; m.limit_method = "ANGLE"; m.harden_normals = False; return o
def box(name, lo, hi, mat, bv=.006, loc=(0, 0, 0), rot=(0, 0, 0)):
    a, b = np.array(lo, float), np.array(hi, float); V = [[(a, b)[i][0], (a, b)[j][1], (a, b)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    o = quads(name, V, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], Q.c, mat, False)
    if bv: bevel(o, bv)
    return put(o, loc, rot)
def tb(name, P, r, mat, sides=10): return put(tube(name, P, r, Q.c, mat, sides))
def sph(name, r, loc, mat, sc=1.0, seg=20, rings=12): return put(ball(name, r, Q.c, mat, seg, rings), loc, (0, 0, 0), sc)
def lathe(name, prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), k=32, sc=1.0):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False); V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1) for r, z in prof]); i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(k), indexing="ij"); x = i * k + j; y = i * k + (j + 1) % k
    return put(quads(name, V, np.stack([x, y, y + k, x + k], -1).reshape(-1, 4), Q.c, mat), loc, rot, sc)
_lib = {}
def small(img):
    p = bpy.path.abspath(img.filepath); return p
def ph(model, names=None, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0, skip=()):
    f = f"{R0}ph/{model}/{model}.blend"
    if not os.path.exists(f): print("MISSING", model); return None
    if model not in _lib:
        old = set(bpy.data.images)
        with bpy.data.libraries.load(f, link=False) as (a, b): b.objects = [x for x in a.objects if not x.startswith(("wdg", "rig", "Sphere"))]
        for i in set(bpy.data.images) - old:
            hit = glob.glob(f"{R0}ph/{model}/**/{os.path.basename(i.filepath.replace(chr(92), '/'))}", recursive=True)
            if hit:
                i.filepath = hit[0]
                if hit[0].endswith((".jpg", ".png")):
                    s = hit[0] + ".1k.png" if hit[0].endswith(".png") else hit[0] + ".1k.jpg"
                    if not os.path.exists(s):
                        import subprocess; subprocess.run(["python3", "-c", "import sys; from PIL import Image; i=Image.open(sys.argv[1]); i.thumbnail((1024,1024)); i.save(sys.argv[2])", hit[0], s])
                    if os.path.exists(s): i.filepath = s
                elif hit[0].endswith(".exr"):
                    s = hit[0] + ".1k.png"
                    if not os.path.exists(s):
                        q = bpy.data.images.load(hit[0]); q.scale(1024, 1024); z = bpy.data.images.new("t", 1024, 1024, alpha=False); z.colorspace_settings.name = "Non-Color"; b_ = np.empty(1024 * 1024 * 4, np.float32); q.pixels.foreach_get(b_); z.pixels.foreach_set(np.clip(b_, 0, 1)); z.filepath_raw = s; z.file_format = "PNG"; z.save(); bpy.data.images.remove(z); bpy.data.images.remove(q)
                    cs = i.colorspace_settings.name; i.filepath = s; i.colorspace_settings.name = "Non-Color" if cs in ("Non-Color", "Linear Rec.709", "Raw") else cs
        _lib[model] = {o.name.split(".")[0] if o.name[-4:-3] == "." else o.name: o for o in b.objects if o and o.type == "MESH"}
    e = bpy.data.objects.new("ph " + model, None); Q.c.objects.link(e); put(e, loc, rot, sc)
    for nm, o in _lib[model].items():
        if (names and nm not in names) or any(s in nm for s in skip): continue
        d = o.copy(); Q.c.objects.link(d); d.parent = e; d.matrix_parent_inverse = Matrix()
        for m in list(d.modifiers):
            if m.type in ("NODES", "ARMATURE", "TRIANGULATE", "WEIGHTED_NORMAL"): d.modifiers.remove(m)
        if names and len(names) == 1: d.location = (0, 0, 0)
    return e
def paper(name, a, b, kind):
    n = N(name); o = n("TexCoord").outputs["Object"]
    if kind == 0: f = n.ramp(n("TexWave", None, Vector=o, Scale=9).outputs[0], [(.48, 0.0), (.52, 1.0)])
    elif kind == 1: f = n.ramp(n("TexVoronoi", None, Vector=o, Scale=22, Randomness=.25).outputs[0], [(.24, 1.0), (.28, 0.0)])
    elif kind == 2: f = n.ramp(n("TexNoise", None, Vector=o, Scale=60).outputs[0], [(.35, 0.0), (.7, .35)])
    else: f = n.ramp(n("TexChecker", None, Vector=o, Scale=26).outputs[1], [(.4, 0.0), (.6, .6)])
    cr = n("TexNoise", None, Vector=o, Scale=13, Detail=5).outputs[0]
    return n.out(n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=f, i6=a, i7=b).outputs[2], Roughness=.42, Normal=n("Bump", None, Height=cr, Strength=.25, Distance=.01).outputs[0]))
def cloth_mat(name, col, scale=220, rough=.85, col2=None, stripes=0):
    n = N(name); o = n("TexCoord").outputs["Object"]; w = n("TexWave", None, Vector=o, Scale=scale / 6, Distortion=1.5).outputs[0]; z = n("TexNoise", None, Vector=o, Scale=5, Detail=6).outputs[0]
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=.6, i6=col, i7=n.ramp(z, [(.3, .45), (.7, 1.0)])).outputs[2]
    if stripes: c = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(n("TexWave", dict(bands_direction="Z"), Vector=o, Scale=stripes).outputs[0], [(.46, 0.0), (.54, 1.0)]), i6=c, i7=col2).outputs[2]
    return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=rough, Sheen_Weight=.35, Normal=n("Bump", None, Height=n.math("ADD", w, z), Strength=.5, Distance=.004).outputs[0]))
def present(loc, dim, rz, m, rib):
    x, y, z = [d / 2 for d in dim]; e = bpy.data.objects.new("present", None); Q.c.objects.link(e); put(e, loc, (0, 0, rz)); L = []
    L.append(box("gift", (-x, -y, 0), (x, y, 2 * z), m, .008)); w = .016
    L += [box("ribbon", (-w, -y - .0025, -.0), (w, y + .0025, 2 * z + .003), rib, .001), box("ribbon", (-x - .0025, -w, -.0), (x + .0025, w, 2 * z + .003), rib, .001)]
    for k in range(6):
        a = k * np.pi / 3 + r2.random() * .5; s = np.linspace(0, 1, 16); l = .055 + .02 * r2.random(); P = np.stack([np.cos(a) * l * np.sin(s * np.pi) + 0 * s, np.sin(a) * l * np.sin(s * np.pi), 2 * z + .01 + .045 * np.sin(s * np.pi * 2) * .5 + .03 * np.sin(s * np.pi)], 1); P += np.stack([-np.sin(a) * .018 * np.cos(s * np.pi), np.cos(a) * .018 * np.cos(s * np.pi), 0 * s], 1)
        t = put(tube("bow", P, .0075, Q.c, rib, 6)); L.append(t)
    for o in L: o.parent = e
def build_room(c):
    Q.c = coll("ROOM", c); Q.e = bpy.data.objects.new("room", None); Q.c.objects.link(Q.e); Q.e.location = OFF
    wall = texmat("wood_planks", 1.9, (.80, .62, .46), None, .5, .9, .80, rot=(0, 90, 0)); beam = texmat("dark_wooden_planks", 1.3, (.75, .58, .45), None, .7, .9, .8); flo = texmat("wood_floor_worn", 2.2, (.92, .78, .66), None, .3, 1.0, .85)
    stone = texmat("stone_brick_wall_001", 1.7, (.86, .80, .74), .85, 1.0, .8, .9, dist=.03); plaster = texmat("white_plaster_rough_02", 1.5, (.80, .74, .66), .9, .5)
    W, YB, ZS, ZR = 3.5, 4.5, 2.55, 5.0
    box("floor", (-W, -1.6, -.06), (W, YB + .1, 0), flo, 0)
    wx0, wx1, wz0, wz1 = -1.95, -.95, 1.0, 2.35                                                      # window hole
    for lo, hi in (((-W, YB, 0), (wx0, YB + .14, 5.1)), ((wx1, YB, 0), (W, YB + .14, 5.1)), ((wx0, YB, 0), (wx1, YB + .14, wz0)), ((wx0, YB, wz1), (wx1, YB + .14, 5.1))): box("back wall", lo, hi, wall, 0)
    for s in (-1, 1):
        box("side wall", (s * W - .05, -1.6, 0), (s * W + .05, YB, ZS + .3), wall, 0)
        L = math.hypot(W, ZR - ZS); a = math.degrees(math.atan2(ZR - ZS, W)); box("roof", (-.05, -1.6, 0), (L + .1, YB + .1, .06), wall, 0, (s * -W, 0, ZS), (0, -a, 0) if s > 0 else (0, 0, 0))
        if s < 0: bpy.data.objects.remove(bpy.context.scene.objects.get("nothing"), do_unlink=True) if "nothing" in bpy.data.objects else None
    for o in [o for o in Q.c.objects if o.name.startswith("roof")]: bpy.data.objects.remove(o)
    V = lambda s, y: [[s * W, y, ZS], [0, y, ZR]]
    for s in (-1, 1): v = V(s, -1.6) + V(s, YB + .1); put(quads("roof", v, [[0, 1, 3, 2]], Q.c, wall, False))
    for y in (-.6, .7, 2.0, 3.3):                                                                     # rafters and tie beams
        for s in (-1, 1): p, q = np.array(V(s, y)); d = np.linspace(0, 1, 2)[:, None]; o = tb("rafter", p + (q - p) * d + (0, 0, -.06), .10, beam, 4); o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons)); bevel(o, .01)
        box("tie beam", (-W, y - .07, 2.93), (W, y + .07, 3.12), beam, .012)
    box("ridge", (-.09, -1.6, ZR - .3), (.09, YB, ZR - .05), beam, .01)
    for x in (-W + .06, W - .06): box("skirting", (x - .02, -1.6, 0), (x + .02, YB, .12), beam, .004)
    box("skirting", (-W, YB - .025, 0), (.55, YB, .12), beam, .004)
    # window
    fr = texmat("oak_wood_planks", .9, (.95, .88, .80), None, .3, .7, 1.0)
    for lo, hi in (((wx0 - .09, 0, wz0 - .10), (wx1 + .09, .04, wz0)), ((wx0 - .09, 0, wz1), (wx1 + .09, .04, wz1 + .10)), ((wx0 - .09, 0, wz0), (wx0, .04, wz1)), ((wx1, 0, wz0), (wx1 + .09, .04, wz1)), ((wx0, .06, wz0), (wx0 + .035, .10, wz1)), ((wx1 - .035, .06, wz0), (wx1, .10, wz1)), (((wx0 + wx1) / 2 - .02, .06, wz0), ((wx0 + wx1) / 2 + .02, .10, wz1)), ((wx0, .065, 1.44), (wx1, .095, 1.47)), ((wx0, .065, 1.89), (wx1, .095, 1.92))): box("window wood", lo, hi, fr, .004, (0, YB - .035, 0))
    box("sill", (wx0 - .13, -.17, wz0 - .12), (wx1 + .13, .06, wz0 - .085), fr, .006, (0, YB, 0))
    n = N("night outside"); o = n("TexCoord").outputs["Object"]; z = n("SeparateXYZ", None, Vector=o).outputs
    def ridge(base, amp, sc, w, hh, tw):                                      # a hill with a row of firs on it
        h = n.math("ADD", base, n.math("MULTIPLY", n("TexNoise", dict(noise_dimensions="1D"), W=n.math("ADD", z[0], w), Scale=sc, Detail=3).outputs[0], amp)); v = n("TexVoronoi", dict(voronoi_dimensions="1D"), W=n.math("ADD", z[0], w), Scale=1 / tw); rg = n("TexNoise", None, Vector=o, Scale=2.6 / tw, Detail=3).outputs[0]
        t = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", v.outputs["Distance"], n.math("ADD", 2.0, n.math("MULTIPLY", rg, 1.8)))), n.math("MULTIPLY", hh, n.math("ADD", .5, n("SeparateColor", None, Color=v.outputs["Color"]).outputs[0]))); return h, n.math("ADD", h, n.math("MAXIMUM", t, 0.0)), rg
    col = n.ramp(n.math("MULTIPLY", z[2], .40), [(.45, (.085, .15, .30)), (1, (.012, .028, .085))]); st = n("TexVoronoi", None, Vector=o, Scale=7).outputs[0]; col = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(st, [(.02, 1.0), (.045, 0.0)]), i6=col, i7=(.8, .9, 1.2)).outputs[2]
    for args_, sn, tr in (((.95, .55, .5, 3.0, .22, .085), (.10, .16, .30), (.045, .085, .17)), ((.28, .40, .6, 9.0, .78, .26), (.20, .29, .46), (.014, .030, .060))):
        h, top, rg = ridge(*args_); tc_ = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(rg, [(.52, 0.0), (.60, .8)]), i6=tr, i7=sn).outputs[2]; col = n("Mix", dict(data_type="RGBA"), Factor=n.math("LESS_THAN", z[2], top), i6=col, i7=tc_).outputs[2]; col = n("Mix", dict(data_type="RGBA"), Factor=n.math("LESS_THAN", z[2], h), i6=col, i7=sn).outputs[2]
    mo = n("VectorMath", dict(operation="DISTANCE"), i0=o, i1=(-1.98, 6.4, 1.86)).outputs["Value"]; em = n("Emission", None, Color=col, Strength=.9); m2 = n("Emission", None, Color=(.8, .9, 1), Strength=n.ramp(mo, [(.085, 1.0), (.095, .06), (.6, 0.0)])); m2.inputs["Strength"].links and None
    mat = n.out(n("AddShader", None, i0=em, i1=n("Emission", None, Color=(.8, .9, 1), Strength=n.math("MULTIPLY", n.ramp(mo, [(.052, 1.0), (.060, .05), (.45, 0.0)]), 4.0))))
    put(quads("outside", [[-5, 6.4, -.5], [2, 6.4, -.5], [2, 6.4, 4.5], [-5, 6.4, 4.5]], [[0, 1, 2, 3]], Q.c, mat))
    # snow on the outer sill and in the pane corners
    sm = bpy.data.materials["star snow"]; tb("sill snow", [[x, YB + .10, wz0 + .012 + .012 * math.sin(x * 9)] for x in np.linspace(wx0, wx1, 20)], .045, sm)
    for x0 in (wx0 + .03, (wx0 + wx1) / 2 + .02):
        for z0 in (wz0, 1.47, 1.92): s = np.linspace(0, 1, 12); tb("pane snow", np.stack([x0 + .44 * s, 0 * s + YB + .045, z0 + .008 + .035 * (2 * s - 1) ** 4], 1), .012, sm, 8)
    cu = cloth_mat("curtain", (.36, .08, .06), 160)
    for s in (-1, 1):
        x0 = (wx0 - .20) if s < 0 else (wx1 + .02); g, h = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 14)); amp = .035 * (1 - .4 * np.sin(h * np.pi)); X = x0 + .20 * g; VV = np.stack([X, YB - .09 + amp * np.sin(g * 34 + 2 * h), .72 + 1.86 * h], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(13), np.arange(59), indexing="ij"); a = i * 60 + j; put(quads("curtain", VV, np.stack([a, a + 1, a + 61, a + 60], -1).reshape(-1, 4), Q.c, cu))
    tb("curtain rod", [[wx0 - .3, YB - .09, 2.6], [wx1 + .32, YB - .09, 2.6]], .012, bpy.data.materials["star brass"])
    # fireplace: stone, opening, mantel, chimney
    fx, fy = 1.32, YB; ow, oh = .43, .74
    for lo, hi in (((-.82, -.52, 0), (-ow, 0, 1.18)), ((ow, -.52, 0), (.82, 0, 1.18)), ((-ow, -.52, oh), (ow, 0, 1.18)), ((-.60, -.40, 1.18), (.60, 0, 5.0)), ((-.95, -.98, 0), (.95, -.5, .055))): box("stone", lo, hi, stone, .014, (fx, fy, 0))
    soot = pbr("soot", (.012, .010, .009), .95); box("firebox back", (-ow, -.03, 0), (ow, -.01, oh), soot, 0, (fx, fy, 0)); box("firebox floor", (-ow, -.52, 0), (ow, 0, .06), soot, 0, (fx, fy, 0))
    box("mantel", (-.98, -.68, 1.18), (.98, .0, 1.27), beam, .014, (fx, fy, 0))
    n = N("ember"); ob = n("TexCoord").outputs["Object"]; wv = value_curve(n.t, "T", [(0, 0.0), (T_END, 14.0)])
    for fc in ember_curves(n.t): fc.keyframe_points.foreach_set("interpolation", [1] * len(fc.keyframe_points))
    pos = n("NewGeometry"); wob = n("TexNoise", None, Vector=ob, Scale=30, Detail=3).outputs["Color"]; pp = n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="MULTIPLY"), i0=wob, i1=(.035, .035, .035)).outputs[0]).outputs[0]
    ck = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=n("Mapping", None, Vector=pp, Scale=(.55, 1, 1)).outputs[0], Scale=34).outputs[0]; big = n("TexNoise", dict(noise_dimensions="4D"), Vector=ob, Scale=7, Detail=3, W=0.0); n.t.links.new(n.math("MULTIPLY", wv.outputs[0], .30), big.inputs["W"]); fine = n("TexNoise", None, Vector=ob, Scale=70, Detail=6, Roughness=.7).outputs[0]
    nz = n("SeparateXYZ", None, Vector=pos.outputs["Normal"]).outputs; low = n.math("ADD", n.math("MULTIPLY", nz[2], -.38), n.math("MULTIPLY", nz[1], .12)); heat = n.math("ADD", n.math("ADD", big.outputs[0], low), -.02)                       # hot below and behind, dark on top
    hot = n.ramp(heat, [(.38, 0.0), (.80, 1.0)]); crack = n.ramp(ck, [(0.0, 1.0), (.055, .35), (.14, 0.0)]); gl_ = n.math("ADD", n.math("MULTIPLY", crack, n.ramp(heat, [(.30, 0.0), (.58, 1.0)])), n.math("MULTIPLY", n.math("POWER", hot, 2.0), .55))
    ash = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", nz[2], .45), fine), [(.62, 0.0), (.88, 1.0)]), .8); cha = n("Mix", dict(data_type="RGBA"), Factor=ash, i6=(.010, .009, .0085), i7=(.27, .255, .24)).outputs[2]
    ember = n.out(n("AddShader", None, i0=n("BsdfPrincipled", None, Base_Color=cha, Roughness=.95, Normal=n("Bump", None, Height=n.math("ADD", n.ramp(ck, [(0, 0.0), (.16, 1.0)]), n.math("MULTIPLY", fine, .5)), Strength=.9, Distance=.008).outputs[0]), i1=n("Emission", None, Color=n.ramp(gl_, [(.0, (1, .035, .002)), (.5, (1, .13, .012)), (1, (1, .34, .06))]), Strength=n.math("MULTIPLY", gl_, 5.5))))
    for i, (x, y, z, a, l, r) in enumerate(((-.05, -.27, .135, 8, .54, .050), (.04, -.15, .14, -10, .52, .056), (0, -.21, .232, 21, .46, .046), (.12, -.33, .10, 58, .24, .028), (-.17, -.32, .10, -40, .20, .024))):
        P = np.linspace(-l / 2, l / 2, 60); o = tb("log", np.stack([fx + x + P * math.cos(math.radians(a)), fy + y + P * math.sin(math.radians(a)), z + .010 * np.sin(P * 14 + i) + .004 * np.sin(P * 47 + 2 * i)], 1), r * (1 + .07 * np.sin(P * 31 + i * 2) + .05 * np.sin(P * 83 + i)) * np.clip(np.minimum(P + l / 2, l / 2 - P) / .02 + .72, 0, 1), ember, 32)
        v = np.array([q.co for q in o.data.vertices]); c0 = np.repeat(np.stack([P * 0 + fx + x + P * math.cos(math.radians(a)), fy + y + P * math.sin(math.radians(a)), z + .010 * np.sin(P * 14 + i) + .004 * np.sin(P * 47 + 2 * i)], 1), 32, 0)[:len(v)]
        if len(v) == len(c0): d = v - c0; w = 1 + .10 * np.sin(v[:, 0] * 90 + i) * np.sin(v[:, 2] * 110 + v[:, 1] * 60) + .06 * np.sin(v[:, 0] * 210 + v[:, 2] * 170); o.data.vertices.foreach_set("co", (c0 + d * w[:, None]).astype(np.float32).ravel()); o.data.update()
    p = np.stack([fx + r2.normal(0, .15, 260), fy - .24 + r2.normal(0, .06, 260), .066 + r2.random(260) * .022], 1); put(many_blobs("coals", p, r2.uniform(.006, .021, 260), Q.c, ember, r2.uniform(.6, 1.3, (260, 3)))); p = np.stack([fx + r2.normal(0, .19, 900), fy - .26 + r2.normal(0, .075, 900), .062 + r2.random(900) * .004], 1); put(many_blobs("ash", p, r2.uniform(.003, .010, 900), Q.c, pbr("ash", (.20, .19, .18), .95), np.tile([1.4, 1.4, .4], (900, 1))))
    l = lamp("EMBER", Q.c, (fx, fy - .40, .15), 16.0, (1, .27, .06), .07); l.parent = Q.e; t = np.arange(27, 40, .11); key(l.data, "energy", [(x, float(16 + 2.6 * math.sin(x * 3.1) + 1.2 * math.sin(x * 7.7 + 1))) for x in t])
    l2 = lamp("EMBER glow", Q.c, (fx - .1, fy - .95, .33), 26.0, (1, .34, .10), .25); l2.parent = Q.e
    # stockings, cards, wreath, clock, candles
    for i, (x, cc) in enumerate(((-.62, (.42, .035, .03)), (-.28, (.70, .62, .50)), (.12, (.06, .17, .10)), (.55, (.42, .035, .03)))):
        s = np.linspace(0, 1, 22); P = np.stack([fx + x + np.where(s > .62, (s - .62) * .42, 0), 0 * s + fy - .715, 1.16 - .34 * np.minimum(s / .7, 1) - .02 * np.sin(np.clip((s - .62) / .38, 0, 1) * np.pi)], 1); rr = .052 + .012 * np.sin(s * np.pi) - .03 * np.clip((s - .9) / .1, 0, 1); o = tb("stocking", P, rr, cloth_mat(f"stocking {i}", cc, 260, .9, (.75, .70, .62), 0 if i % 2 else 6), 18); V_ = np.array([v.co for v in o.data.vertices]); V_[:, 1] = (V_[:, 1] - (fy - .715)) * .55 + fy - .715; o.data.vertices.foreach_set("co", V_.astype(np.float32).ravel())
        tb("cuff", [[fx + x, fy - .715, 1.165], [fx + x, fy - .715, 1.10]], [.066, .068], cloth_mat("cuff wool", (.80, .77, .70), 300) if i == 0 else bpy.data.materials["cuff wool"], 18).scale = (1, 1, 1)
    s = np.linspace(0, 1, 60); line = np.stack([fx - .95 + 1.9 * s, fy - .43 + 0 * s, 1.95 - .22 * np.sin(s * np.pi) + .0], 1); tb("card string", line, .0022, pbr("string", (.55, .45, .30), .9), 5)
    for i, u in enumerate((.16, .29, .41, .53, .66, .8)): p = line[int(u * 59)]; w, h = (.075, .055) if i % 2 else (.05, .075); box("card", (-w, -.002, -2 * h), (w, .002, 0), paper(f"card {i}", [(.72, .68, .60), (.12, .22, .16), (.5, .08, .06), (.70, .64, .5), (.12, .2, .34), (.75, .72, .66)][i], (.85, .72, .42), i % 4), .001, p + (0, -.006, .004), (r2.normal(0, 4), r2.normal(0, 3), r2.normal(0, 10)))
    ph("mantel_clock_01", ["mantel_clock_01", "mantel_clock_01_glass"], (fx + .02, fy - .36, 1.27), (0, 0, 0), 1.5); ph("brass_candleholders", ["brass_candleholder_02"], (fx - .56, fy - .36, 1.27), (0, 0, 12), .85); ph("brass_candleholders", ["brass_candleholder_01"], (fx + .60, fy - .34, 1.27), (0, 0, 0), .8); ph("standing_picture_frame_01", None, (fx + .36, fy - .40, 1.27), (0, 0, -14), .8)
    ph("hanging_picture_frame_02", None, (fx, fy - .41, 2.55), (0, 0, 0), .85); ph("fancy_picture_frame_01", None, (-2.75, YB - .01, 2.35), (0, 0, 0), .8); ph("vintage_grandfather_clock_01", None, (2.68, YB - .28, 0), (0, 0, -8), 1.0); ph("fancy_picture_frame_02", None, (-.38, YB - .01, 1.75), (0, 0, 0), .72); ph("hanging_picture_frame_03", None, (.12, YB - .03, 1.98), (0, 0, 0), .8); ph("fancy_picture_frame_01", None, (-.1, YB - .01, 1.32), (0, 0, 0), .5)
    # high up: wreath in the gable, garland on the beam
    ND = needles()
    garland(ND, np.stack([1.0 * np.zeros(70) + .34 * np.cos(np.linspace(0, 2 * np.pi, 70)), 0 * np.arange(70) + 3.2, 3.33 + .34 * np.sin(np.linspace(0, 2 * np.pi, 70))], 1), 1500, .085); x = np.linspace(-2.6, 2.6, 160); garland(ND, np.stack([x, 0 * x + 3.2, 2.90 - .16 * np.abs(np.sin(x * 1.75))], 1), 5200, .08); x = np.linspace(fx - .98, fx + .98, 80); garland(ND, np.stack([x, 0 * x + fy - .62, 1.285 + .01 * np.sin(x * 9)], 1), 2600, .07)
    red = pbr("berry", (.45, .015, .012), .25, Coat_Weight=.6); a = r2.random(26) * 6.28; put(many_blobs("berries", np.stack([.34 * np.cos(a) + r2.normal(0, .03, 26), 0 * a + 3.13, 3.33 + .34 * np.sin(a) + r2.normal(0, .03, 26)], 1), .016, Q.c, red)); x = r2.uniform(-2.5, 2.5, 60); put(many_blobs("berries", np.stack([x, 3.13 + r2.normal(0, .015, 60), 2.90 - .16 * np.abs(np.sin(x * 1.75)) + r2.normal(0, .03, 60)], 1), .015, Q.c, red))
    n = N("gable sky"); o_ = n("SeparateXYZ", None, Vector=n("TexCoord").outputs["Object"]).outputs; st = n("TexVoronoi", None, Vector=n("TexCoord").outputs["Object"], Scale=16).outputs[0]; sky = n("Mix", dict(data_type="RGBA"), Factor=n.ramp(st, [(.03, 1.0), (.07, 0.0)]), i6=n.ramp(n.math("ADD", n.math("MULTIPLY", o_[2], 1.8), .5), [(0, (.10, .19, .38)), (1, (.022, .05, .14))]), i7=(.7, .85, 1.1)).outputs[2]
    a_ = np.linspace(0, 2 * np.pi, 49)[:-1]; gz = 3.33; put(quads("gable pane", [[0, 0, 0]] + [[.25 * math.cos(q), 0, .25 * math.sin(q)] for q in a_], [(0, 1 + k, 1 + (k + 1) % 48) for k in range(48)], Q.c, n.out(n("Emission", None, Color=sky, Strength=1.5)), False), (0, YB - .004, gz)); a_ = np.linspace(0, 2 * np.pi, 65)
    tb("gable frame", np.stack([.27 * np.cos(a_), 0 * a_ + YB - .02, gz + .27 * np.sin(a_)], 1), .032, fr, 10); tb("gable bar", [[-.25, YB - .015, gz], [.25, YB - .015, gz]], .011, fr, 6); tb("gable bar", [[0, YB - .015, gz - .25], [0, YB - .015, gz + .25]], .011, fr, 6); s_ = np.linspace(-1, 1, 20); tb("gable snow", np.stack([.19 * s_, 0 * s_ + YB - .012, gz - .245 + .085 * s_ ** 2 + .01 * np.sin(s_ * 7)], 1), .020 + .012 * (1 - s_ ** 2), sm, 10)
    tb("wreath wire", [[0, 3.2, 3.67], [0, 3.25, 4.70]], .003, bpy.data.materials["star brass"], 5); rb = pbr("wreath ribbon", (.42, .025, .025), .45, Sheen_Weight=.5)
    for sg in (-1, 1): q = np.linspace(0, 1, 20); tb("wreath bow", np.stack([sg * (.10 * np.sin(q * np.pi) + .01), 3.09 - .02 * np.sin(q * np.pi), gz - .33 + .055 * np.sin(q * 2 * np.pi) + .02 * np.sin(q * np.pi)], 1), .013, rb, 8); tb("wreath tail", np.stack([sg * (.02 + .07 * q), 3.09 + 0 * q, gz - .34 - .20 * q + .01 * np.sin(q * 9)], 1), .012, rb, 8)
    n = N("lantern flame"); g_ = value_curve(n.t, "ON", [(0, 0.0), (T_STAR + .10, 0.0), (T_STAR + .3, 30.0), (T_END, 30.0)]); put(ball("lantern flame", .018, Q.c, n.out(n("Emission", None, Color=(1, .55, .20), Strength=g_.outputs[0])), 10, 8), (0, 2.0, 2.66), (0, 0, 0), (1, 1, 1.9))
    ph("wooden_lantern_01", None, (0, 2.0, 2.52), (0, 0, 20), 1.0); tb("chain", [[0, 2, 2.93], [0, 2, 2.75], [0, 2, 2.70]], .004, bpy.data.materials["star brass"], 6)
    # bookshelf
    sx, sy = -2.72, YB - .02; sh = texmat("dark_wooden_planks", 1.1, (.9, .7, .52), None, .5)
    for x in (-.72, .72): box("shelf side", (x - .018, -.30, 0), (x + .018, 0, 2.12), sh, .004, (sx, sy, 0))
    box("shelf back", (-.72, -.012, 0), (.72, 0, 2.1), sh, 0, (sx, sy, 0)); zs = [.08, .47, .86, 1.23, 1.58, 1.92]
    BK = [pbr(f"book {i}", c_, .6) for i, c_ in enumerate([(.22, .05, .04), (.05, .09, .17), (.06, .13, .08), (.30, .20, .09), (.42, .36, .26), (.10, .06, .05), (.28, .11, .05), (.13, .15, .17)])]; page = pbr("pages", (.62, .55, .42), .9)
    for z in zs + [2.10]: box("shelf", (-.72, -.30, z - .022), (.72, 0, z), sh, .004, (sx, sy, 0))
    for zi, z in enumerate(zs[1:]):
        x = -.69
        while x < .62:
            if r2.random() < .10: x += r2.uniform(.06, .2); continue
            t, h, d = r2.uniform(.016, .045), r2.uniform(.19, .29), r2.uniform(.13, .19); h = min(h, (zs + [2.10])[zi + 2] - z - .05); box("book", (0, -d, 0), (t, 0, h), BK[r2.integers(8)], .003, (sx + x, sy - .07 - r2.random() * .02, z), (0, r2.normal(0, 1.0), 0)); x += t + .0015
    ph("ceramic_vase_01", None, (sx + .3, sy - .15, 2.10), (0, 0, 0), .8); ph("jug_01", None, (sx - .3, sy - .15, 2.10), (0, 0, 40), .9); ph("wicker_basket_01", None, (sx - .3, sy - .16, .08), (0, 0, 0), 1.1)
    # rug
    n = N("rug"); ob = n("TexCoord").outputs["Object"]; el = n("Mapping", None, Vector=ob, Scale=(1 / 1.45, 1 / 1.05, 0)).outputs[0]; r_ = n("VectorMath", dict(operation="LENGTH"), i0=el).outputs["Value"]; el_ = n("SeparateXYZ", None, Vector=el).outputs   # braided from old cloth, ring by ring
    w0 = n("TexNoise", None, Vector=ob, Scale=190, Detail=3).outputs[0]; rr = n.math("MULTIPLY", r_, 27.0); ring = n.math("FLOOR", rr); fr_ = n.math("FRACT", rr); ang = n.math("ARCTAN2", el_[1], el_[0]); br_ = n.math("SINE", n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", ang, ring), 5.0), n.math("MULTIPLY", fr_, 3.1)))
    key_ = n.math("ADD", n.math("MULTIPLY", n("TexWhiteNoise", dict(noise_dimensions="1D"), W=ring).outputs["Value"], .86), n.math("MULTIPLY", n("TexNoise", None, Vector=ob, Scale=30, Detail=2).outputs[0], .14)); pal = [(.34, .050, .036), (.58, .47, .32), (.045, .080, .135), (.23, .13, .07), (.62, .53, .40), (.30, .045, .035), (.09, .13, .10), (.50, .34, .18), (.12, .06, .05)]
    c1 = n.ramp(key_, [(i / 9, c_) for i, c_ in enumerate(pal)], "CONSTANT"); hb = n.math("ADD", n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", fr_, 3.14159)), 1.6), n.math("MULTIPLY", br_, .45)); w = n.math("ADD", hb, n.math("MULTIPLY", w0, .8)); c2 = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=.7, i6=c1, i7=n.ramp(n.math("MULTIPLY", hb, .5), [(0, .25), (.7, 1.0)])).outputs[2]
    rug = n.out(n("BsdfPrincipled", None, Base_Color=c2, Roughness=.95, Sheen_Weight=.3, Normal=n("Bump", None, Height=w, Strength=.9, Distance=.008).outputs[0])); a = np.linspace(0, 2 * np.pi, 160, endpoint=False); V_ = [[0, 0, .016]] + [[1.45 * q * math.cos(b), 1.05 * q * math.sin(b), z + (.004 * math.sin(b * 7) if q == 1 else 0)] for q, z in ((.5, .016), (.985, .016), (1, .009), (1, 0)) for b in a]
    F_ = [(0, 1 + (j) % 160, 1 + (j + 1) % 160, 0) for j in range(160)]; o = mesh("rug", V_, [f[:3] for f in F_] + [(1 + i * 160 + j, 1 + (i + 1) * 160 + j, 1 + (i + 1) * 160 + (j + 1) % 160, 1 + i * 160 + (j + 1) % 160) for i in range(3) for j in range(160)], Q.c, rug); put(o, (.15, 1.95, .001), (0, 0, 6))
    # armchair, blanket, stool with mug and cookies
    CH = (1.25, 1.20, 0); CR = -62; ph("ArmChair_01", None, CH, (0, 0, CR), 1.0)
    if os.path.exists(R0 + "blanket.npy"): throw_blanket(fr, CH, CR)
    ph("wooden_stool_01", None, (-1.30, 1.75, 0), (0, 0, 15), .95); wh = pbr("china", (.72, .70, .66), .18, Coat_Weight=.4); mug = [(0, 0), (.036, 0), (.040, .006), (.041, .088), (.038, .090), (.036, .085), (.036, .012), (0, .010)]
    lathe("mug", mug, pbr("mug red", (.40, .03, .025), .2, Coat_Weight=.5), (-1.24, 1.68, .42)); tb("mug handle", [[-1.24 + .040 + .026 * math.sin(q), 1.68, .465 + .026 * math.cos(q)] for q in np.linspace(0, np.pi, 12)], .005, bpy.data.materials["mug red"], 8); lathe("plate", [(0, .004), (.05, .004), (.085, .016), (.087, .018), (.05, .0), (0, 0)], wh, (-1.36, 1.80, .42))
    ck = pbr("cookie", (.36, .19, .07), .9); [put(ball("cookie", .03, Q.c, ck, 16, 8), (-1.36 + x, 1.80 + y, .435 + z), (r2.normal(0, 12), r2.normal(0, 12), 0), (1, 1, .28)) for x, y, z in ((0, 0, 0), (.035, .02, .004), (-.03, .025, .003), (.005, .01, .015))]
    # presents, train, cat
    P0 = [paper("wrap red", (.36, .03, .025), (.70, .60, .42), 1), paper("wrap green", (.04, .13, .075), (.60, .55, .40), 0), paper("wrap kraft", (.36, .22, .11), (.22, .13, .06), 2), paper("wrap blue", (.05, .10, .20), (.60, .62, .66), 1), paper("wrap cream", (.66, .58, .46), (.40, .05, .04), 0)]; RB = [pbr("ribbon gold", (.62, .40, .12), .3, .6), pbr("ribbon red", (.46, .03, .03), .35), pbr("ribbon white", (.75, .72, .66), .4)]
    for i, (x, y, z, dx, dy, dz, a) in enumerate(((-.62, 2.05, 0, .34, .26, .20, 14), (-.74, 2.40, 0, .30, .30, .32, -20), (-.60, 2.08, .20, .20, .18, .11, 40), (-.33, 1.86, 0, .24, .18, .10, -12), (.18, 2.98, 0, .4, .3, .26, 10), (-.95, 1.95, 0, .22, .30, .15, 33), (-1.02, 2.62, 0, .26, .26, .44, 5), (-1.05, .98, 0, .30, .24, .17, 24), (-1.07, 1.0, .17, .19, .17, .10, -8), (-.36, 2.86, 0, .32, .28, .22, 0), (-1.42, 1.22, 0, .28, .22, .3, 10))): present((x, y, z), (dx, dy, dz), a, P0[i % 5], RB[(i * 2) % 3])
    train((-.92, .30, 0)); cat((-.52, 1.15, 0))
    # little fir in a bucket on a crate, bulbs dark until second 36
    for i in range(4): z = .012 + i * .072; [box("crate slat", (-.23, s * .21 - .008, z), (.23, s * .21 + .008, z + .062), fr, .003, tuple(TREE * (1, 1, 0))) for s in (-1, 1)]; [box("crate slat", (s * .22 - .008, -.21, z), (s * .22 + .008, .21, z + .062), fr, .003, tuple(TREE * (1, 1, 0))) for s in (-1, 1)]
    lathe("bucket", [(.0, .02), (.13, .02), (.165, .30), (.172, .30), (.172, .315), (.158, .315), (.155, .28), (0, .275)], pbr("zinc", (.35, .37, .39), .42, .9), (TREE[0], TREE[1], .10)); ph("fir_sapling", ["fir_sapling_a"], (TREE[0], TREE[1], .36), (0, 0, 70), (1.05, 1.05, 1.29)); ph("fir_sapling", ["fir_sapling_b"], (TREE[0], TREE[1], .36), (0, 0, 215), (1.18, 1.18, 1.50)); ph("fir_sapling", ["fir_sapling_c"], (TREE[0], TREE[1], .37), (0, 0, 330), (1.30, 1.30, 1.55))
    bend_tree(); dress_tree(fr)
    # light: moon through the window, night from the front, then everything at second 36
    al = bpy.data.lights.new("moon in room", "AREA"); al.shape = "RECTANGLE"; al.size = 1.0; al.size_y = 1.35; al.energy = 210; al.color = (.42, .62, 1.0); al.spread = math.radians(70); o = bpy.data.objects.new("moon in room", al); Q.c.objects.link(o); o.parent = Q.e; o.location = (-1.6, YB + .5, 2.1); o.rotation_euler = Vector((-.42, .72, .42)).to_track_quat("Z", "Y").to_euler()
    al = bpy.data.lights.new("night front", "AREA"); al.size = 2.4; al.energy = 170; al.color = (.40, .56, 1.0); o = bpy.data.objects.new("night front", al); Q.c.objects.link(o); o.parent = Q.e; o.location = (-2.4, -.9, 3.3); o.rotation_euler = Vector((-.62, -.70, .42)).to_track_quat("Z", "Y").to_euler()
    al = bpy.data.lights.new("night rim", "AREA"); al.size = 1.2; al.energy = 70; al.color = (.45, .62, 1.0); o = bpy.data.objects.new("night rim", al); Q.c.objects.link(o); o.parent = Q.e; o.location = (-1.0, 3.9, 3.6); o.rotation_euler = Vector((-.45, .75, .85)).to_track_quat("Z", "Y").to_euler()
    sp = bpy.data.lights.new("moon patch", "SPOT"); sp.energy = 9000; sp.color = (.46, .64, 1.0); sp.shadow_soft_size = .006; sp.spot_size = math.radians(18); sp.spot_blend = .2; o = bpy.data.objects.new("moon patch", sp); Q.c.objects.link(o); o.parent = Q.e; A_ = np.array([-.85, -3.0, 3.2]); B_ = np.array([1.95, 4.2, 1.50]); o.location = A_; dv = unit_(B_ - A_); o.rotation_euler = Vector(tuple(-dv)).to_track_quat("Z", "Y").to_euler()
    rt = unit_(np.cross(dv, [0, 0, 1.0])); up_ = np.cross(rt, dv); bk = pbr("night bars", (.004, .004, .004), 1.0); c_ = A_ + dv * .9; hw, hh_ = .074, .088
    for u in (-1, 0, 1): tb("night bar", [c_ + rt * hw * u - up_ * .4, c_ + rt * hw * u + up_ * .4], .0035, bk, 4)
    for u in (-1, -.33, .33, 1): tb("night bar", [c_ + up_ * hh_ * u - rt * .4, c_ + up_ * hh_ * u + rt * .4], .0035, bk, 4)
    for sg in (-1, 1): put(quads("night board", [c_ + rt * sg * hw + q * up_ * .5 for q in (-1, 1)] + [c_ + rt * sg * (hw + .5) + q * up_ * .5 for q in (-1, 1)], [[0, 1, 3, 2]], Q.c, bk, False)); put(quads("night board", [c_ + up_ * sg * hh_ + q * rt * .6 for q in (-1, 1)] + [c_ + up_ * sg * (hh_ + .5) + q * rt * .6 for q in (-1, 1)], [[0, 1, 3, 2]], Q.c, bk, False))
    al = bpy.data.lights.new("gable light", "AREA"); al.size = .5; al.energy = 22; al.color = (.42, .60, 1.0); o = bpy.data.objects.new("gable light", al); Q.c.objects.link(o); o.parent = Q.e; o.location = (0, YB - .06, 3.38); o.rotation_euler = Vector((0, 1, .25)).to_track_quat("Z", "Y").to_euler()
    al = bpy.data.lights.new("gable front", "AREA"); al.size = .5; al.energy = 16; al.color = (.50, .66, 1.0); al.spread = math.radians(60); o = bpy.data.objects.new("gable front", al); Q.c.objects.link(o); o.parent = Q.e; o.location = (-1.1, 1.6, 3.55); o.rotation_euler = Vector((-1.1, -1.6, .2)).to_track_quat("Z", "Y").to_euler()
    on = lambda e, d=0.0: [(0, 0.0), (T_STAR + d, 0.0), (T_STAR + d + .12, e * .55), (T_STAR + d + .30, e), (T_END, e)]
    for nm, loc, e, col, sz, d in (("LIT star", TIP + (0, -.10, .12), 26, WARM, .05, 0), ("LIT tree a", TREE + (-.05, -.62, .75), 34, WARM, .30, .06), ("LIT tree b", TREE + (.42, .35, 1.0), 30, WARM, .30, .08), ("LIT room", (.3, .8, 3.2), 330, (1, .74, .46), .5, .10), ("LIT hearth", (fx - .3, fy - 1.1, 1.0), 30, (1, .6, .3), .2, .14)):
        l = lamp(nm, Q.c, loc, 0, col, sz); l.parent = Q.e; key(l.data, "energy", on(e, d))
def throw_blanket(fr, CH, CR):
    VV = np.load(R0 + "blanket.npy"); nx, ny = np.load(R0 + "blanket_grid.npy"); g, h = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1.5, ny)); i, j = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij"); a = i * nx + j; f = np.stack([a, a + 1, a + nx + 1, a + nx], -1).reshape(-1, 4)
    n = N("throw"); uv = n("UVMap").outputs[0]; us = n("SeparateXYZ", None, Vector=uv).outputs; t_ = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", us[0], .034)), .5)); b_ = n.math("FRACT", n.math("ADD", n.math("DIVIDE", us[1], .026), n.math("MULTIPLY", t_, 1.7))); hh = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", b_, 3.14159)), n.math("SINE", n.math("MULTIPLY", t_, 6.0))); fz = n("TexNoise", None, Vector=uv, Scale=160, Detail=4).outputs[0]
    bd = n.ramp(n.math("FRACT", n.math("DIVIDE", us[1], .50)), [(0, (.66, .56, .40)), (.60, (.40, .045, .035)), (.72, (.66, .56, .40)), (.78, (.05, .12, .085)), (.90, (.66, .56, .40))], "CONSTANT"); cc = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=.85, i6=bd, i7=n.ramp(hh, [(0, .22), (.6, 1.0)])).outputs[2]
    o = put(quads("blanket", VV, f, Q.c, n.out(n("BsdfPrincipled", None, Base_Color=cc, Roughness=.95, Sheen_Weight=.5, Normal=n("Bump", None, Height=n.math("ADD", hh, n.math("MULTIPLY", fz, .35)), Strength=1.0, Distance=.010).outputs[0]))), CH, (0, 0, CR)); uv_ = np.stack([g, h], -1).reshape(-1, 2)[f.ravel()]; o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv_.astype(np.float32).ravel()); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = .012; m = o.modifiers.new("u", "SUBSURF"); m.levels = 0; m.render_levels = 1; Q.blanket = o
    G2 = VV.reshape(ny, nx, 3); fri = [np.linspace(e_, e_ + (e_ - i_) / (np.linalg.norm(e_ - i_) + 1e-9) * .02 + np.array([0, 0, -.045]), 5) + r2.normal(0, .0025, (5, 3)) for E_, I_ in ((G2[0], G2[2]), (G2[-1], G2[-3])) for e_, i_ in zip(E_[::2], I_[::2])]
    for k, P in enumerate(fri): P[:, 2] = np.maximum(P[:, 2], .012); q = tube("fringe", P, np.array([.004, .0032, .0032, .0045, .002]), Q.c, bpy.data.materials["throw"], 5); q.location = CH; q.rotation_euler = (0, 0, math.radians(CR)); q.parent = Q.e
def ember_curves(nt):
    a = nt.animation_data.action
    try: return list(a.fcurves)
    except Exception: return [f for ly in a.layers for st in ly.strips for cb in st.channelbags for f in cb.fcurves]
def needles():
    n = N("garland green"); z = n("Attribute", dict(attribute_type="GEOMETRY", attribute_name="tone")).outputs["Fac"]; m = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(z, [(0, (.018, .055, .022)), (1, (.06, .13, .045))]), Roughness=.45)); return m
def garland(mat, P, n, r):
    i = r2.integers(0, len(P) - 1, n); t = r2.random((n, 1)); T = P[i + 1] - P[i]; p = P[i] + T * t; T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; d = r2.normal(0, 1, (n, 3)); d -= T * (d * T).sum(1, keepdims=True); d /= np.linalg.norm(d, axis=1)[:, None]; d = d + T * r2.uniform(.2, .9, (n, 1)); d /= np.linalg.norm(d, axis=1)[:, None]; strands("garland", p, p + d * r2.uniform(.5, 1, (n, 1)) * r * .5, mat, p, r)
def strands(name, a, b, mat, p, r):
    """each twig: a short stem with 14 needles, as thin triangles"""
    n = len(a); d = b - a; L = np.linalg.norm(d, axis=1)[:, None]; u = d / L; K = 14; V = []; 
    for k in range(K):
        s = (k + .5) / K; e = r2.normal(0, 1, (n, 3)); e -= u * (e * u).sum(1, keepdims=True); e /= np.linalg.norm(e, axis=1)[:, None]; q = u * .75 + e * .8; q /= np.linalg.norm(q, axis=1)[:, None]; w = np.cross(q, u); w /= np.linalg.norm(w, axis=1)[:, None] + 1e-9; o = a + d * s; l = .020; V.append(np.stack([o - w * .0008, o + w * .0008, o + q * l], 1))
    V = np.concatenate(V).reshape(-1, 3); ob = quads(name, V, np.arange(len(V)).reshape(-1, 3), Q.c, mat); ob.data.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.repeat(r2.random(len(V) // 3), 3).astype(np.float32)); put(ob)
unit_ = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def bend(P, m=.02):
    """branches give way to the two people: pressed towards the trunk wherever somebody stands or passes (table from sweep.py)"""
    P = np.array(P, float).reshape(-1, 3); f = R0 + "reach.npy"
    if not os.path.exists(f): return P
    T = np.load(f); T[:, 46:] = 9.0; pad = np.pad(T, ((2, 2), (0, 0)), mode="wrap"); pad = np.pad(pad, ((0, 0), (1, 1)), mode="edge"); M = np.min([pad[2 + i:38 + i, 1 + j:51 + j] for i in (-2, -1, 0, 1, 2) for j in (-1, 0, 1)], 0); M = np.minimum(M, 1.0)                # widest margin first, then soft
    for _ in range(2): M = np.minimum(M, (np.roll(M, 1, 0) + np.roll(M, -1, 0) + 2 * M) / 4)
    d = P[:, :2] - TREE[:2]; r = np.hypot(d[:, 0], d[:, 1]) + 1e-9; a = (np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360) / 10 - .5; z = np.clip(P[:, 2] / .04 - .5, 0, 48.999); i0 = np.floor(a).astype(int); k0 = np.floor(z).astype(int); u, w = a - i0, z - k0; g = lambda i, k: M[i % 36, k]; R_ = (g(i0, k0) * (1 - u) + g(i0 + 1, k0) * u) * (1 - w) + (g(i0, k0 + 1) * (1 - u) + g(i0 + 1, k0 + 1) * u) * w
    R_ = np.maximum(R_ - m, .02); h = .55 * R_; q = np.where(r > h, h + (R_ - h) * (1 - np.exp(-(r - h) / (R_ - h))), r); q = np.where(R_ > .9 - m, r, q); O = P.copy(); O[:, :2] = TREE[:2] + d * (q / r)[:, None]; O[:, 2] -= (r - q) * .15; return O
def bend_tree():
    bpy.context.view_layer.update()
    for o in [o for o in Q.c.objects if o.type == "MESH" and o.parent and o.parent.name.startswith("ph fir_sapling")]:
        o.data = o.data.copy(); m = np.array(Q.e.matrix_world.inverted() @ o.matrix_world); n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float); x = v @ m[:3, :3].T + m[:3, 3]; y = bend(x); mi = np.linalg.inv(m); o.data.vertices.foreach_set("co", (y @ mi[:3, :3].T + mi[:3, 3]).astype(np.float32).ravel()); o.data.update(); print("BENT", o.name, n, "moved", int((np.abs(y - x).max(1) > .002).sum()), "most", np.abs(y - x).max().round(3))
def dress_tree(fr):
    n = N("tree bulb"); g = value_curve(n.t, "ON", [(0, 0.0), (T_STAR + .06, 0.0), (T_STAR + .14, 9.0), (T_STAR + .34, 26.0), (T_END, 26.0)]); m = n.out(n("AddShader", None, i0=n("BsdfPrincipled", None, Base_Color=(.55, .45, .30), Roughness=.15, Coat_Weight=.5), i1=n("Emission", None, Color=WARM, Strength=g.outputs[0])))
    f = lambda z: .47 * np.clip(1 - z / 1.27, 0, 1) ** .85 + .02; k = 150; z = 1.2 * (np.arange(k) / k) ** 1.15 + .12; a = np.arange(k) * .62; r = f(z) * .80; B = np.stack([TREE[0] + r * np.cos(a), TREE[1] + r * np.sin(a), .36 + z * 1.29 - .03], 1); B = bend(B[B[:, 2] < 1.92], .035); tb("wire", B[::1], .0022, pbr("wire green", (.006, .016, .008), .8), 5); put(many_blobs("bulbs", B[::2] + (0, 0, .012), .0095, Q.c, m, np.tile([1, 1, 1.6], (len(B[::2]), 1))))
    cols = list(COL.values()); glass = [pbr("ball " + w, tuple(np.array(COL[w]) * .5 + .02), .12, .35, Coat_Weight=1.0, Emission_Color=COL[w], Emission_Strength=.015) for w in WORLDS] + [pbr("ball gold", (.65, .42, .14), .18, 1.0), pbr("ball silver", (.6, .62, .65), .15, 1.0)]
    cap = pbr("ball cap", (.62, .42, .16), .28, 1.0)
    for k, (w, u, a) in enumerate(zip(WORLDS, (.20, .27, .42, .52, .64, .77, .90), (-118, -78, -132, -84, -128, -92, -120))):                  # the seven worlds of the film, lowest to highest
        n = N("world ball " + w); xy = n("SeparateXYZ", None, Vector=n("TexCoord").outputs["Object"]).outputs; rb_ = .058 - .012 * u; uvw = n("CombineXYZ", None, X=n.math("ADD", n.math("MULTIPLY", xy[0], .5 / rb_), .5), Y=n.math("ADD", n.math("MULTIPLY", xy[2], .5 / rb_), .5)).outputs[0]; tx = n.image(f"{R0}balls/{w}.jpg", "sRGB", uvw).outputs[0]
        m_ = n.out(n("BsdfPrincipled", None, Base_Color=tx, Roughness=.35, Coat_Weight=1.0, Coat_Roughness=.03, Emission_Color=tx, Emission_Strength=.55)); a = math.radians(a); r = f(u) * 1.02 + .035; p_ = np.array([TREE[0] + r * math.cos(a), TREE[1] + r * math.sin(a), .36 + u * 1.29 - .06]); p_ = bend(p_, .02 + 2 * rb_)[0]; put(ball("world ball", rb_, Q.c, m_, 40, 24), p_); lathe("ball cap", [(0, .012), (.009, .012), (.010, .0), (.012, -.003)], cap, p_ + (0, 0, rb_)); tb("ball wire", [p_ + (0, 0, rb_ + .01), p_ + (0, .02, rb_ + .045), p_ + (0, .06, rb_ + .06)], .0012, cap, 5)
    for i in range(46): z = .16 + 1.0 * r2.random() ** 1.3; a = i * 2.4; r = f(z) * .98; sph("bauble", .034 - .010 * z, bend((TREE[0] + r * math.cos(a), TREE[1] + r * math.sin(a), .36 + z * 1.29 - .05), .08)[0], glass[i % 9], 1.0, 24, 14)
def train(o):
    wd = [pbr("toy red", (.42, .04, .03), .35, Coat_Weight=.3), pbr("toy green", (.05, .20, .10), .35, Coat_Weight=.3), pbr("toy blue", (.05, .14, .30), .35, Coat_Weight=.3), texmat("oak_wood_planks", .5, (1, .85, .65), .5, .3)]; o = np.array(o); a = math.radians(-14); ux, uy = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]); x = np.linspace(-.75, .75, 40)
    for s in (-1, 1): tb("toy rail", o + x[:, None] * ux + uy * (s * .032 + .12 * (x[:, None] / .75) ** 2) + (0, 0, .010), .005, wd[3], 6)
    for i in range(0, 40, 2): p = o + x[i] * ux + uy * .12 * (x[i] / .75) ** 2; box("sleeper", (-.008, -.05, 0), (.008, .05, .007), wd[3], .001, p, (0, 0, -14 + math.degrees(math.atan(.32 * x[i]))))
    for i, (x0, kind) in enumerate(((.28, "loco"), (.08, "coal"), (-.12, "wagon"), (-.32, "wagon"))):
        e = bpy.data.objects.new("toy " + kind, None); Q.c.objects.link(e); put(e, o + x0 * ux + uy * .12 * (x0 / .75) ** 2 + (0, 0, .015), (0, 0, -14 + math.degrees(math.atan(.32 * x0)))); L = [box("toy base", (-.078, -.034, .022), (.078, .034, .036), wd[3], .004)]
        for wx in (-.048, .048):
            for wy in (-.036, .036): w = lathe("toy wheel", [(0, -.005), (.019, -.005), (.021, 0), (.019, .005), (0, .005)], wd[0], (wx, wy, .021), (90, 0, 0), 20); L.append(w)
        if kind == "loco": b = tube("toy boiler", [[-.02, 0, .068], [.07, 0, .068], [.076, 0, .068]], [.028, .028, .020], Q.c, wd[1], 24); put(b); L += [b, box("toy cab", (-.076, -.033, .036), (-.018, .033, .112), wd[0], .005), box("toy roof", (-.084, -.040, .112), (-.010, .040, .120), wd[1], .004), lathe("toy chimney", [(.009, 0), (.009, .03), (.014, .042), (.010, .043), (0, .03)], wd[0], (.05, 0, .092))]
        else:
            L.append(box("toy box", (-.07, -.032, .036), (.07, .032, .074 if kind == "coal" else .088), wd[i % 3], .005))
            if kind == "wagon": L.append(box("toy roof", (-.076, -.038, .088), (.076, .038, .096), wd[3], .004))
            else: b = many_blobs("toy coal", np.stack([r2.uniform(-.055, .055, 30), r2.uniform(-.022, .022, 30), .074 + r2.random(30) * .012], 1), .010, Q.c, pbr("toy coal", (.01, .01, .012), .5)); put(b); L.append(b)
        for q in L: q.parent = e
def cat(o):
    """asleep, curled into a ring, on a cushion; breathes"""
    e = bpy.data.objects.new("cat", None); Q.c.objects.link(e); put(e, o, (0, 0, 35)); cu = ball("cushion", 1, Q.c, cloth_mat("cushion", (.07, .13, .22), 200), 48, 24); put(cu, (0, 0, .05), (0, 0, 0), (.26, .23, .055)); fur = pbr("cat skin", (.18, .085, .035), .9); t = np.linspace(0, 1, 40); a = -.4 + t * 4.7; R_ = .105 + .0 * t; P = np.stack([R_ * np.cos(a), R_ * np.sin(a) * .9, .15 + 0 * t - .015 * t], 1); r = .075 * np.interp(t, [0, .06, .2, .5, .85, 1], [.35, .62, .85, 1.0, 1.08, .55]); b = tube("cat body", P, r, Q.c, fur, 28); put(b)
    hd = ball("cat head", 1, Q.c, fur, 28, 18); hp = np.array([.055, -.07, .175]); put(hd, hp, (0, 0, 20), (.048, .052, .042)); L = [cu, b, hd]
    for s in (-1, 1): er = lathe("cat ear", [(.019, 0), (.013, .018), (.002, .036)], fur, hp + (s * .026, .012, .030), (-8, s * 16, 0), 12, (1, .5, 1)); L.append(er)
    q = np.linspace(0, 1, 26); T = np.stack([.155 * np.cos(-2.3 - q * 2.0), .150 * np.sin(-2.3 - q * 2.0) * 1.0, .118 - .012 * q], 1); tl = tube("cat tail", T, .021 * (1 - .45 * q), Q.c, fur, 14); put(tl); L.append(tl)
    for x in L: x.parent = e
    hm = N("cat fur"); hi = hm("HairInfo"); no = hm("TexNoise", None, Vector=hm("TexCoord").outputs["Object"], Scale=9).outputs[0]; hm = hm.out(hm("BsdfHairPrincipled", dict(parametrization="COLOR"), Color=hm.ramp(no, [(.42, (.60, .28, .10)), (.55, (.30, .11, .035))]), Roughness=.35))
    for ob, cnt, l in ((b, 9000, .016), (hd, 3000, .009), (tl, 2600, .017)): fur_on(ob, cnt, l, hm, e)
    for ob in (b,): t = np.arange(26, 40, .9); key(ob, "scale", [(x, 1.0 + .018 * (i % 2)) for i, x in enumerate(t)], 2)
def fur_on(ob, n, l, mat, parent):
    me = ob.data; V = np.array([v.co for v in me.vertices]) * np.array(ob.scale); F = np.array([p.vertices[:] for p in me.polygons]); A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; nr = np.cross(B - A, C - A); ar = np.linalg.norm(nr, axis=1); nr /= ar[:, None] + 1e-12; i = r2.choice(len(F), n, p=ar / ar.sum()); u, v = r2.random((2, n, 1)); p = A[i] * (1 - u) + (B[i] * (1 - v) + C[i] * v) * u; nn = nr[i]
    if ((p - V.mean(0)) * nn).sum() < 0 and ob.name.startswith("cat head"): nn = -nn
    tg = (B - A)[i]; tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12; d = nn * .5 + tg * .3 + (C - B)[i] / (np.linalg.norm((C - B)[i], axis=1)[:, None] + 1e-9) * .8 + r2.normal(0, .18, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; hair(ob.name + " fur", np.stack([p, p + d * l * .5 + nn * l * .06, p + d * l - nn * l * .05], 1), .00035, mat, parent, ob.location, ob.rotation_euler)
def hair(name, P, r, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    """P (strands, points, 3) as a Curves object"""
    n, k = P.shape[:2]; h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", np.tile(r * np.linspace(1, .25, k), n).astype(np.float32)); h.materials.append(mat); o = bpy.data.objects.new(name, h); Q.c.objects.link(o); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o
