"""export_models.py WHAT OUT.blend [PICTURE.jpg]: the pickup (truck), the dog (dog) or the two rough riders on their bikes (riders) as one Blender file with a camera and a lamp, without the haze of the film.
blender -b -P export_models.py -- truck ../cache/pub/truck.blend ../cache/pub/truck.jpg"""
import sys, os, math
_a = sys.argv[sys.argv.index("--") + 1:]; WHAT, DST, PIC = _a[0], _a[1], (_a + [""])[2]; sys.argv = sys.argv[:sys.argv.index("--")] + ["--", "--cpu"]; os.environ["FPS"] = "48"
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene.py")).read(); exec(compile(_s[:_s.index("# ------------------------------------------------------------------ ground")], "scene.py", "exec"))
_mat = mat
def mat(name, rgb, rough=.8):
    """the film's material without its haze"""
    new = name not in MATS; m = _mat(name, rgb, rough)
    if new:
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.name not in ("Principled BSDF", "Material Output"): nt.nodes.remove(n)
        nt.links.new(nt.nodes["Principled BSDF"].outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m
def coll(name, obs):
    c = bpy.data.collections.new(name); sc.collection.children.link(c)
    for o in obs:
        for q in list(o.users_collection): q.objects.unlink(o)
        c.objects.link(o)
    return c
def frozen(o, name):
    """metaballs -> mesh"""
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e); me.name = name; m = bpy.data.objects.new(name, me); m.matrix_world = o.matrix_world.copy(); m.color = o.color; sc.collection.objects.link(m)
    if not len(me.materials) and len(o.data.materials): me.materials.append(o.data.materials[0])
    for p in me.polygons: p.use_smooth = True
    return m
if WHAT == "truck":
    T = Matrix.Identity(4); import truck11; obs = truck11.build(globals()); coll("Pickup", [o for o in bpy.data.objects if o.type == "MESH"]); eye, tgt, lens, key = (1.45, -3.1, 1.72), (.12, .55, .90), 38, (-2.4, -3.2, 4.4)
elif WHAT == "dog":
    import dog4; import numpy as np
    keep = float(os.environ.get("KEEP", .5)); Z0 = {k: dog4.Z[k] for k in dog4.Z.files}; n = len(Z0["fF"]); r_ = np.random.default_rng(1); k = np.sort(r_.choice(n, int(n * keep), replace=False)); print("hairs", n, "->", len(k), "corners each", Z0["fF"].shape)
    ix = Z0["fF"][k]; fv = Z0["fv"][ix].copy(); mid = (fv[:, 0] + fv[:, 1])[:, None] / 2; fv[:, :2] = mid + (fv[:, :2] - mid) / keep ** .8; Z0["fv"] = fv.reshape(-1, 3); Z0["fC"] = Z0["fC"][ix].reshape(-1, Z0["fC"].shape[-1]); Z0["fW"] = Z0["fW"][ix].reshape(-1, Z0["fW"].shape[-1]); Z0["fF"] = np.arange(ix.size).reshape(ix.shape); dog4.Z = Z0
    D3 = dog4.Dog3(sc.collection); ph, u = float(os.environ.get("PH", .92)), float(os.environ.get("U", .35)); Q_, M_ = D3.air(ph, u); low = Q_[:, 2].min(); D3.pose(Q_, M_, Matrix.Translation((0, 0, float(.42 - low))))
    for o in D3.obs:
        a = o.data.color_attributes.get("col")
        if a: c_ = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get("color", c_); o.data.color_attributes.remove(a); b_ = o.data.color_attributes.new("col", "BYTE_COLOR", "POINT"); b_.data.foreach_set("color", c_)
        for q in ("skin", ): pass
    coll("Border collie", D3.obs); eye, tgt, lens, key = (1.95, 1.05, 1.02), (0, .06, .70), 52, (1.6, 1.9, 3.2)
elif WHAT == "riders":
    a_, b_ = _s.index("def ik(a, b, l1, l2, pole):"), _s.index("class Dog:"); exec(compile(_s[a_:b_], "scene.py", "exec"))
    y, b = Rider("Yellow", (.72, .50, .02), (.03, .03, .03), (.085, .042, .018), False), Rider("Rainbow", (.02, .14, .55), (.75, .75, .75), (.66, .46, .17), True); i = int(float(os.environ.get("SEC", 5.2)) * 48)
    y.pose(i, C.R1, t=C.t[i], ped=float(C.R1["ped"][i])); b.pose(i, C.R2, t=C.t[i], ped=float(C.R2["ped"][i])); bpy.context.view_layer.update(); res = []
    for R_, nm, dx in ((y, "Man in yellow", -.75), (b, "Woman in rainbow", .75)):
        w0 = R_.frame.matrix_world.copy(); inv = Matrix.Translation((dx, 0, 0)) @ Matrix.Rotation(math.radians(0), 4, "Z") @ w0.inverted(); parts = []
        for k_, v_ in list(vars(R_).items()):
            for o in (v_ if isinstance(v_, list) else [v_]):
                if isinstance(o, Meta): o = o.ob
                if not isinstance(o, bpy.types.Object): continue
                if o.type == "META": q = frozen(o, o.name + " mesh"); mw = o.matrix_world.copy(); q.matrix_world = inv @ mw; q["mb"] = 1; parts.append(q)
                else: o.matrix_world = inv @ o.matrix_world; parts.append(o)
        coll(nm, parts)
    for o in [o for o in bpy.data.objects if o.type == "META"]: bpy.data.objects.remove(o)
    eye, tgt, lens, key = (2.45, -3.15, 1.70), (0, .05, .84), 40, (-2.2, -2.6, 4.4)
# ---- floor, lamp, sky, camera
g = add("Floor", [[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0]], [[0, 1, 2, 3]], mat("floor", (.085, .088, .082), .85)); L = bpy.data.lights.new("Soft lamp", "AREA"); L.shape = "DISK"; L.size = 2.6; L.energy = float(os.environ.get("KEY", 420)); lo = bpy.data.objects.new("Soft lamp", L); lo.location = key; lo.rotation_euler = (Vector(tgt) - Vector(key)).to_track_quat("-Z", "Y").to_euler(); w = bpy.data.worlds.new("Overcast"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.80, .88, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = float(os.environ.get("SKY", .55))
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); cam.data.lens = lens; cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); coll("Light and camera", [g, lo, cam]); sc.camera = cam
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = 1280, 960; r.resolution_percentage = 100; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 90; c = sc.cycles; c.device = "CPU"; c.samples = 96; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.unit_settings.system = "METRIC"; r.filepath = "//picture"
os.makedirs(os.path.dirname(os.path.abspath(DST)), exist_ok=True); bpy.data.orphans_purge(do_recursive=True); print("pictures inside", [i.name for i in bpy.data.images], "| faces", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"), "| objects", len(bpy.data.objects), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(DST), compress=True); print("saved", DST, os.path.getsize(DST), flush=True)
if PIC: r.filepath = os.path.abspath(PIC); bpy.ops.render.render(write_still=True); print("picture", PIC, flush=True)
