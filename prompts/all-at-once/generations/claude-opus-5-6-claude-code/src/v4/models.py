"""blender -b --factory-startup --python-exit-code 3 -P v4/models.py -- OUTDIR : two of the film's own models as .blend files, without anything from outside. Moss cushion with a stalk and a drop (centimetres big, real size), and the valley (real size in metres)."""
import bpy, sys, os, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../v3", H + "/../forest", H + "/../utopia"]; import moss
OUT = os.path.abspath(sys.argv[-1]); os.makedirs(OUT, exist_ok=True)
def clean(): bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n, col, rough=.6, sub=0., glass=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = sub; b.inputs["Subsurface Scale"].default_value = .001
    if glass: b.inputs["Transmission Weight"].default_value = 1.; b.inputs["IOR"].default_value = 1.333; b.inputs["Roughness"].default_value = 0.
    return m
def by_value(m, a, b):
    n = m.node_tree; t = n.nodes.new("ShaderNodeAttribute"); t.attribute_name = "age"; r = n.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1); n.links.new(t.outputs["Fac"], r.inputs[0]); n.links.new(r.outputs[0], n.nodes["Principled BSDF"].inputs["Base Color"])
def mesh(name, V, F, mats, C=None, M=None, smooth=True):
    d = bpy.data.meshes.new(name); F = np.asarray(F); k = F.shape[1]; d.vertices.add(len(V)); d.vertices.foreach_set("co", np.asarray(V, "f4").ravel()); d.loops.add(F.size); d.loops.foreach_set("vertex_index", F.astype("i4").ravel()); d.polygons.add(len(F)); d.polygons.foreach_set("loop_start", np.arange(len(F), dtype="i4") * k)
    if smooth: d.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for m in mats: d.materials.append(m)
    if C is not None: d.attributes.new("age", "FLOAT", "POINT").data.foreach_set("value", np.clip(C, 0, 3).astype("f4"))
    if M is not None: d.polygons.foreach_set("material_index", np.asarray(M, "i4"))
    d.update(calc_edges=True); d.validate(); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); return o
def light(loc, rot, e): L = bpy.data.lights.new("sun", "SUN"); L.energy = e; L.angle = .02; o = bpy.data.objects.new("sun", L); o.rotation_euler = rot; o.location = loc; bpy.context.scene.collection.objects.link(o)
def cam(loc, to, lens):
    from mathutils import Vector; c = bpy.data.cameras.new("cam"); c.lens = lens; c.clip_start = .001; c.clip_end = 1e5; o = bpy.data.objects.new("cam", c); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o
def sky(col, s): w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = s
def save(name):
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 48; s.cycles.use_denoising = True; s.cycles.device = "CPU"; s.render.resolution_x, s.render.resolution_y = 1280, 720; s.render.image_settings.file_format = "JPEG"; s.render.filepath = f"{OUT}/{name}.jpg"; bpy.ops.render.render(write_still=True); s.render.filepath = "//"; bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/{name}.blend", compress=True); print(name, os.path.getsize(f"{OUT}/{name}.blend") // 1024, "KB", flush=True)
which = os.environ.get("WHICH", "moss,valley")
if "moss" in which:
    clean(); s = bpy.context.scene; s.unit_settings.scale_length = 1.; G = mat("haircap moss", (.1, .2, .03), .55, .15); by_value(G, (.07, .035, .012), (.16, .30, .035)); W = mat("dew", (1, 1, 1), 0, 0, True); R = mat("stalk", (.28, .07, .02), .4)
    V, F, C, M = moss.tuft(1, "hair", n=140, dew=.10); mesh("moss_cushion", V, F, (G, W), C, M)
    q = moss.stalk(7); V, F, C = q[:3]; tip = np.asarray(q[3]).ravel()[:3] if len(q) > 3 else V[-1]; mesh("stalk", V, F, (R,), C); r = .0034; v, f = moss.ball(1., 96, 64); o = mesh("drop", v * r, f, (W,)); o.location = tip + np.array([0, 0, -r * .9])
    light((0, 0, 1), (.9, 0, .6), 4.); sky((.5, .6, .7), .5); cam((.075, -.115, .055), (0, 0, .024), 50); save("moss-cushion-with-drop")
if "valley" in which:
    clean(); sys.path.insert(0, H + "/../utopia"); import land_make as LM; ROOT = H + "/../utopia/"; smooth = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))
    src = open(ROOT + "u_land.py", encoding="utf8").read(); exec(src[:src.index("def m_land()")]); d = 11.; X, Y = np.meshgrid(np.arange(-3600, 3601, d), np.arange(-900, 7801, d)); n, m = X.shape; h = height(X.ravel(), Y.ravel()).reshape(n, m)          # the film's own land: valley, cliffs, river bed
    V = np.stack([X, Y, h], -1).reshape(-1, 3); i = np.arange(n * m).reshape(n, m); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); gy, gx = np.gradient(h, d); sl = np.hypot(gx, gy); r = rdist(X, Y); g = np.clip(1 - (sl - .55) / .5, 0, 1) * smooth((r - 40) / 30); T = mat("land", (.1, .2, .03), .9); by_value(T, (.15, .125, .10), (.10, .17, .035)); mesh("valley", V, F, (T,), g.ravel())
    y = np.arange(-900, 7801, 20.); c = np.array([X[0][np.argmin(rdist(X[0], np.full(m, v)))] for v in y]); W = mat("river", (.02, .05, .05), .06); V = np.concatenate([np.stack([c + q, y, WATER_Z(y)], 1) for q in (-75, 75)]); k = len(y); i = np.arange(k - 1); mesh("river", V, np.stack([i, i + k, i + k + 1, i + 1], 1), (W,))
    light((0, 0, 2000), (1.0, 0, 2.3), 4.); sky((.45, .6, .85), .8); cam((120, -700, 420), (0, 3000, 40), 24); save("valley")
