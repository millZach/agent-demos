"""whole riders with bodies, clothes and bikes (red), the dog seen from outside (green) and the pickup (blue), with everything that stands in front of them in black.
blender -b -P matteM.py -- FIRST LAST OUT STEP [SIZE] [cpu]      files are numbered from 1 like the rough film"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index("--") + 1:]; F0, F1, OUT, STEP = int(a[0]), int(a[1]), a[2], int(a[3]); SIZE = a[4] if len(a) > 4 else "1280x704"; os.environ["FPS"] = "48"; os.makedirs(OUT, exist_ok=True); CPU = "cpu" in a[5:]
sys.argv = ["x", "--", "--frames", "1-1", "--size", SIZE, "--spp", "8", "--out", "/tmp/none", "--open", "--noown"] + (["--cpu"] if CPU else [])
ns = {"__name__": "layout_scene", "__file__": "/root/collie/work/scene.py"}; sys.path.insert(0, "/root/collie/work"); exec(compile(open("/root/collie/work/scene.py").read(), "scene.py", "exec"), ns); sc = ns["sc"]; MATS = ns["MATS"]
def glow(name, col, cut=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; e = N("ShaderNodeEmission"); o = N("ShaderNodeOutputMaterial"); last = e.outputs[0]
    if col: e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = 1
    else: e.inputs[1].default_value = 0
    if cut: t = N("ShaderNodeTexImage"); t.image = cut; tr = N("ShaderNodeBsdfTransparent"); x = N("ShaderNodeMixShader"); L(t.outputs["Color"], x.inputs[0]); L(tr.outputs[0], x.inputs[1]); L(last, x.inputs[2]); last = x.outputs[0]
    L(last, o.inputs[0]); m.cycles.emission_sampling = "NONE"; return m
OFF = glow("m_off", None); ON = {"R": glow("m_R", (1, 1e-6, 1e-6)), "G": glow("m_G", (1e-6, 1, 1e-6)), "B": glow("m_B", (1e-6, 1e-6, 1))}; CUT = {}
for nm, m in list(MATS.items()):
    if nm.startswith("scan_"): CUT[m.name] = glow("mo_" + nm, None, [n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and "alpha" in n.image.filepath][0])
own = {o.name for o in ns["sn"].obs + ns["lg"].obs}; dog = {o.name for o in ns["D3"].obs}; pre = {o.name[:-len("Jacket")] for o in bpy.data.objects if o.type == "META" and o.name.endswith("Jacket")}; print("RIDERS", pre); cnt = {}
for o in bpy.data.objects:
    if o.type not in ("MESH", "CURVES", "CURVE", "META") or not hasattr(o.data, "materials"): continue
    k = None if o.name in own or o.name.startswith("Pickup") else "G" if o.name in dog else ("B" if any(o.name.startswith(p) for p in pre if p.startswith(os.environ.get("MANP", "#"))) else "R") if any(o.name.startswith(p) for p in pre) else None; cnt[k] = cnt.get(k, 0) + 1; ms = [x for x in o.data.materials]
    for i, x in enumerate(ms): o.data.materials[i] = ON[k] if k else CUT.get(x.name if x else "", OFF)
    if not ms: o.data.materials.append(ON[k] if k else OFF)
print("CLASSES", cnt)
c = sc.cycles; c.samples = 8; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 24; sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.compression = 25
t0 = time.time(); mine = ns["sn"].obs + ns["lg"].obs; ns["sn"].pose = ns["lg"].pose = lambda i: None
for f in range(F0, F1 + 1, STEP):
    if os.path.exists("%s/%04d.png" % (OUT, f)): continue
    ns["state"](f - 1); sc.view_settings.exposure = 0          # never touch hide_render here: that costs 3 seconds for every picture
    sc.camera.data.dof.use_dof = False; sc.render.filepath = "%s/%04d.png" % (OUT, f); bpy.ops.render.render(write_still=True)
print("MATTES done %.2f s each" % ((time.time() - t0) / max(1, len(range(F0, F1 + 1, STEP)))))
