"""Our whole body in grey clay, with sun and a shadow on the ground: look/design/US.jpg. First python alien/_us.py (writes cache/us_clay.npz), then
    python tools/blend.py --gpu --who alien alien/us.py -- [samples]      and      python alien/us.py join"""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; OUT = ROOT / "out" / "us"; NAMES = ("side", "quarter", "back", "bust")
if "join" in sys.argv[1:2]:
    import cv2; I = [cv2.imread(str(OUT / f"{n}.png")) for n in NAMES]; g = np.full((I[0].shape[0], 6, 3), 20, np.uint8); s = np.concatenate([q for i in I for q in (i, g)][:-1], 1); (ROOT / "look/design").mkdir(parents=True, exist_ok=True); cv2.imwrite(str(ROOT / "look/design/US.jpg"), s, [cv2.IMWRITE_JPEG_QUALITY, 93]); print("look/design/US.jpg", s.shape); sys.exit()
import bpy, math; from mathutils import Vector
sys.path.insert(0, str(HERE)); import look
sc = look.start(); z = np.load(HERE / "cache" / "us_clay.npz"); m = bpy.data.materials.new("clay grey"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .85; b.inputs["Specular IOR Level"].default_value = .25; a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "col"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
for i in range(int(z["n"])):
    V, Q = z[f"v{i}"], z[f"q{i}"]; me = bpy.data.meshes.new(f"part{i}"); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * .01).astype("f4").ravel()); Q = np.c_[Q, Q[:, 2]] if Q.shape[1] == 3 else Q; tri = Q[:, 2] == Q[:, 3]; k = np.where(tri, 3, 4); loops = Q[np.stack([np.ones(len(Q), bool)] * 3 + [~tri], 1)]
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i4")); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(k)[:-1]].astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool)); me.update(calc_edges=True); at = me.attributes.new("col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.c_[z[f"c{i}"], np.ones(len(V), "f4")].astype("f4").ravel()); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new(f"part{i}", me))
g = look.ground(200); n = g.data.materials[0].node_tree; n.links.remove(n.nodes["Principled BSDF"].inputs["Base Color"].links[0]); n.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.30, .29, .28, 1)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .47, .55, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
bpy.ops.object.light_add(type="SUN"); S = bpy.context.object; S.data.energy = 3.6; S.data.angle = math.radians(1.5); S.data.color = (1, .95, .88); sc.view_settings.look = "None"; ns = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else 64
for name, at, to, mm, az in (("side", (12.5, -.10, 1.62), (0, -.10, 1.56), 112, 0), ("quarter", (7.6, 9.4, 4.6), (0, -.08, 1.50), 108, 0), ("back", (-7.0, -9.8, 4.2), (0, -.12, 1.50), 108, 0), ("bust", (1.9, 6.0, 1.75), (.02, -.10, 2.28), 92, 0)):
    c = look.camera(at, to, mm); c.data.sensor_fit = "VERTICAL"; c.data.sensor_height = 36; v = Vector(to) - Vector(at); v.z = 0; v.normalize(); left = Vector((-v.y, v.x, 0)); S.rotation_euler = (v * .62 - left * .62 - Vector((0, 0, .62))).to_track_quat("-Z", "Y").to_euler()          # the sun stands behind us on the left
    look.shoot(f"out/us/{name}.png", 900, 1400, ns)
