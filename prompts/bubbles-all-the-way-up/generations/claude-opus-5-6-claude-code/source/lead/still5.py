"""The web of galaxies halfway to foam. b lead/still5.py -- tag WxH spp [ex=3] [d=62 lens=72 f=22 focus=1.5 aim=0,0]"""
import bpy, sys, time; bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, "./lead")
from foam import *
a = sys.argv[sys.argv.index("--") + 1:]; tag = a[0]; W, H = map(int, a[1].split("x")); spp = int(a[2]); kw = dict(x.split("=") for x in a[3:]); num = lambda k, d: [float(q) for q in kw.get(k, str(d)).split(",")]; t0 = time.time(); name = kw.get("foam", "d"); gain = num("gain", 1.)[0]
sc = setup(W, H, spp, num("ex", 3.)[0], bounces=40); sc.cycles.glossy_bounces = 24; sc.cycles.transparent_max_bounces = 96; giant(); surroundings(num("lamp", .16)[0], num("rim", .25)[0]); z = np.load(f"{ROOT}/out/web_{name}.npz")
def closing(m, g, attr):
    """nothing where it is still universe, the real material where the skin is wet, a ragged edge between"""
    o = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); s = o.inputs[0].links[0].from_socket; n, _ = g.noise(g.coord(), 900., 5, .6); f = g.m("ADD", g.attr(attr), g.m("MULTIPLY", g.m("SUBTRACT", n, .5), .55)); k = g.ramp(f, [(.62, 0.), (.80, 1.)]); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(s, x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])
if "sun" in kw: bpy.data.objects["sun"].data.energy *= float(kw["sun"])
if int(kw.get("hull", 0)): load("hull")
if "thr" in kw: sc.cycles.adaptive_threshold = float(kw["thr"])
if "wb" in kw: sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature, sc.view_settings.white_balance_tint = num("wb", "")
if "look" in kw: sc.view_settings.look = "AgX - " + kw["look"].replace("_", " ")
if "crop" in kw: x0, x1, y0, y1 = num("crop", ""); q = sc.render; q.use_border = q.use_crop_to_border = True; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, y0, y1
d = num("d", 62)[0]; x, zz = num("aim", "0,0"); at = Vector((x * MM + .30 * d * MM, -d * MM, zz * MM - .10 * d * MM)); f, film_o, water_o = soap_foam(name, int(num("seed", 1)[0]), eye=at, golden=num("golden", 0)[0], dim=[int(q) for q in num("dim", "0")])
A, B, Q = f["A"].astype(np.int64), f["B"].astype(np.int64), f["Q"]; uk, k = np.unique(A * 100000 + B, return_inverse=True); u = np.unique(Q.astype(np.int64) * len(uk) + k[:, None]); film_o.data.attributes.new("wet", "FLOAT", "POINT").data.foreach_set("value", z["wetV"][u // len(uk)]); water_o.data.attributes.new("wet", "FLOAT", "POINT").data.foreach_set("value", z["wetW"])
def trim(o):
    """drop every face that is still pure universe, plain material where all is wet, the ragged edge only between"""
    me = o.data; n = len(me.polygons); vi = np.empty(n * 4, np.int32); me.loops.foreach_get("vertex_index", vi); w = np.empty(len(me.vertices), np.float32); me.attributes["wet"].data.foreach_get("value", w); q = w[vi].reshape(-1, 4); keep = q.max(1) > .34; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); vi = vi.reshape(-1, 4)[keep]; u_, inv = np.unique(vi, return_inverse=True); mat = me.materials[0]; at = {k: me.attributes[k] for k in ("base", "height", "wet", "live", "inw", "tw") if k in me.attributes}; val = {}
    for k_, v in at.items(): x_ = np.empty(len(me.vertices), np.float32); v.data.foreach_get("value", x_); val[k_] = x_[u_]
    new = mesh(o.name + "_wet", co[u_], inv.reshape(-1, 4), mat)
    if "wn" in me.attributes: x_ = np.empty(len(me.vertices) * 3, np.float32); me.attributes["wn"].data.foreach_get("vector", x_); new.data.attributes.new("wn", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", x_.reshape(-1, 3)[u_].ravel())
    for k_, v in val.items(): new.data.attributes.new(k_, "FLOAT", "POINT").data.foreach_set("value", v)
    m2 = mat.copy(); closing(m2, G(m2), "wet"); new.data.materials.append(m2); new.data.polygons.foreach_set("material_index", (q[keep].min(1) < 1.1).astype(np.int32)); new.data.update(); print(o.name, "faces", n, "->", len(vi), "edge", int((q[keep].min(1) < 1.1).sum())); bpy.data.objects.remove(o); return new
film_o, water_o = trim(film_o), trim(water_o)
n = len(z["p"]); pc = bpy.data.pointclouds.new("galaxies"); pc.resize(n); pc.attributes["position"].data.foreach_set("vector", z["p"].ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", z["r"])
for k_, v in (("b", z["b"]), ("w", z["w"])): pc.attributes.new(k_, "FLOAT", "POINT").data.foreach_set("value", v)
m, g = material("galaxies"); col = g.ramp(g.attr("w"), [(0., (.36, .58, 1.)), (.35, (.66, .80, 1.)), (.60, (1., .88, .68)), (1., (1., .60, .28))]); g.out(g.shader("ShaderNodeEmission", Color=col, Strength=g.m("MULTIPLY", g.attr("b"), .16 * gain))); pc.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("galaxies", pc))
# small galaxies whose shape can be seen: flat discs, each with its own tilt
s, nn, size = z["s"], z["n"], z["size"]; rng = np.random.default_rng(3); t = np.cross(nn, rng.standard_normal(nn.shape)); t /= np.linalg.norm(t, axis=1)[:, None]; bt = np.cross(nn, t); c = rng.integers(0, 16, len(s)); h_ = int(z["hero"]); c[-h_:] = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 14], h_, p=[.12, .12, .1, .1, .1, .1, .1, .1, .05, .05, .03, .03]); far = c >= 8                                                   # balls and edge-on ones face the camera
view = -np.array(VIEW); view = np.array((-.30, 1., .10)); view = view / np.linalg.norm(view); side = np.cross(view, rng.standard_normal((len(s), 3))); side /= np.linalg.norm(side, axis=1)[:, None]; t[far] = side[far]; bt[far] = np.cross(view, side)[far]
co = np.stack([s + size[:, None] * (x * t + y * bt) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3); o = mesh("small", co, np.arange(len(co)).reshape(-1, 4), None, smooth=False); uv = o.data.uv_layers.new(name="uv"); cx, cy = c % 4, 3 - c // 4; base = np.array([(0, 0), (1, 0), (1, 1), (0, 1)]) * .98 + .01; uv.data.foreach_set("uv", ((np.stack([cx, cy], 1)[:, None] + base[None]) / 4.).astype(np.float32).ravel()); o.data.attributes.new("b", "FLOAT", "POINT").data.foreach_set("value", np.repeat(z["sb"], 4))
m, g = material("small"); tx = g.add("ShaderNodeTexImage", image=bpy.data.images.load(f"{ROOT}/out/galaxies.png")); tx.image.colorspace_settings.name = "Non-Color"; g.put(tx.inputs[0], g.add("ShaderNodeUVMap", uv_map="uv").outputs[0]); ad = g.add("ShaderNodeAddShader"); g.l.new(g.shader("ShaderNodeEmission", Color=tx.outputs[0], Strength=g.m("MULTIPLY", g.attr("b"), .22 * gain)), ad.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), ad.inputs[1]); g.out(ad.outputs[0]); o.data.materials.append(m)
for m in bpy.data.materials: m.cycles.emission_sampling = "NONE" if m.name.startswith(("galaxies", "small")) else m.cycles.emission_sampling
if "card" not in kw: veil(num("veil", .1)[0], 0.)
print(f"scene ready {time.time() - t0:.1f} s", flush=True); cam = camera(at, (x * MM, 5 * MM, zz * MM), num("lens", 72)[0], roll=6, fstop=num("f", 22)[0], focus=(x * MM, num("focus", 1.5)[0] * MM, zz * MM)); "card" in kw and behind(cam, *num("card", "")); shoot(kw.get("out", f"look/lead/s5_{tag}.jpg"))
