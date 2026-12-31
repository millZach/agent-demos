"""where plants and forest floor (red, fades out from 7 to 14 metres), the trail with everything on it (green, 9 to 17) and near trunks (blue, 8 to 15) are in each picture, with everything that stands in front of them.
blender -b -P matte18.py -- FIRST LAST OUT STEP [SIZE]      files are numbered from 1 like the rough film"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index("--") + 1:]; F0, F1, OUT, STEP = int(a[0]), int(a[1]), a[2], int(a[3]); SIZE = a[4] if len(a) > 4 else "1280x704"; os.environ["FPS"] = "48"; os.makedirs(OUT, exist_ok=True); CPU = "cpu" in a[5:]
sys.argv = ["x", "--", "--frames", "1-1", "--size", SIZE, "--spp", "8", "--out", "/tmp/none", "--open", "--noown"] + (["--cpu"] if CPU else [])
ns = {"__name__": "layout_scene", "__file__": "/root/collie/work/scene.py"}; sys.path.insert(0, "/root/collie/work"); exec(compile(open("/root/collie/work/scene.py").read(), "scene.py", "exec"), ns); sc = ns["sc"]; MATS = ns["MATS"]
KIND = (("G", ("Trail", "Clods", "Stones", "Roots", "Kicker", "Puddle", "Rut water"), (1e-6, 1, 1e-6), 9, 17), ("B", ("Trunks", "Slim trunks", "Dead branches", "Slim dead"), (1e-6, 1e-6, 1), 8, 15), ("R", ("Forest floor", "Ferns", "Bracken", "Old fronds", "Far ferns", "Salal", "Huckleberry", "Low plants", "Litter", "Sticks", "Fallen log", "Hanging moss", "Old logs", "Open Ferns", "Open Bracken", "Mossy logs", "Young fir"), (1, 1e-6, 1e-6), 7, 14))
def glow(name, k, cut=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; e = N("ShaderNodeEmission"); o = N("ShaderNodeOutputMaterial"); last = e.outputs[0]
    if k: e.inputs[0].default_value = (*k[2], 1); c = N("ShaderNodeCameraData"); r = N("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs["From Min"].default_value = k[3]; r.inputs["From Max"].default_value = k[4]; r.inputs["To Min"].default_value = 1; r.inputs["To Max"].default_value = 0; L(c.outputs["View Distance"], r.inputs["Value"]); L(r.outputs[0], e.inputs["Strength"])
    else: e.inputs[1].default_value = 0
    if cut: t = N("ShaderNodeTexImage"); t.image = cut; tr = N("ShaderNodeBsdfTransparent"); x = N("ShaderNodeMixShader"); L(t.outputs["Color"], x.inputs[0]); L(tr.outputs[0], x.inputs[1]); L(last, x.inputs[2]); last = x.outputs[0]
    L(last, o.inputs[0]); m.cycles.emission_sampling = "NONE"; return m          # shining plants must not count as lamps: sorting millions of tiny lamps took 2.5 s for every picture
OFF = glow("m_off", None); ON = {k[0]: glow("m_" + k[0], k) for k in KIND}; RED = KIND[2]; CUT = {}
for nm, m in list(MATS.items()):
    if nm.startswith("scan_"): CUT[m.name] = glow("mc_" + nm, RED, [n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and "alpha" in n.image.filepath][0])
own = {o.name for o in ns["sn"].obs + ns["lg"].obs + ns["D3"].obs}; cnt = {}
for o in bpy.data.objects:
    if o.type not in ("MESH", "CURVES", "CURVE") or not hasattr(o.data, "materials"): continue
    k = None if o.name in own else next((k[0] for k in KIND if o.name.startswith(k[1])), None); cnt[k] = cnt.get(k, 0) + 1; ms = [x for x in o.data.materials]
    for i, x in enumerate(ms): o.data.materials[i] = (CUT.get(x.name if x else "", ON["R"]) if k == "R" else ON[k]) if k else OFF
    if not ms: o.data.materials.append(ON[k] if k else OFF)
print("CLASSES", cnt)
c = sc.cycles; c.samples = 8; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 24; sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.compression = 25
t0 = time.time(); mine = ns["sn"].obs + ns["lg"].obs; ns["sn"].pose = ns["lg"].pose = lambda i: None
for f in range(F0, F1 + 1, STEP):
    if os.path.exists("%s/%04d.png" % (OUT, f)): continue
    ns["state"](f - 1); sc.view_settings.exposure = 0          # never touch hide_render here: that costs 3 seconds for every picture
    sc.camera.data.dof.use_dof = False; sc.render.filepath = "%s/%04d.png" % (OUT, f); bpy.ops.render.render(write_still=True)
print("MATTES done %.2f s each" % ((time.time() - t0) / max(1, len(range(F0, F1 + 1, STEP)))))
