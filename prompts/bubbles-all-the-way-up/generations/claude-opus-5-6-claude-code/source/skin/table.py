"""Measures what colour the soap film mirrors, for every thickness and angle, with the very material the film uses -> out/skin/mirror.npy (angles, thicknesses, rgb).  tools/b cpu skin/table.py   (about a minute)
film.py uses it where only black lies behind the film: there a plain mirror in this colour gives the same picture without any noise."""
import sys, time; sys.path[:0] = ["./lead", "./src"]
from soap import *
import numpy as np
T0 = time.time(); LO, HI, N, ANG = 0., 300., 300, [0, 8, 16, 24, 32, 40, 48, 56]; R = 4
for o in list(bpy.data.objects): bpy.data.objects.remove(o)          # Blender's own cube would stand in front of the film
sc = setup(N, R, 6000, 0., 4); c = sc.cycles; c.use_denoising = False; c.use_adaptive_sampling = False; sc.render.use_motion_blur = False; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"; c.pixel_filter_type = "BOX"
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; g = G(w); d = g.v("DOT_PRODUCT", g.add("ShaderNodeTexCoord").outputs["Generated"], (0, 0, 1)); e = g.add("ShaderNodeBackground"); g.put(e.inputs[1], g.m("GREATER_THAN", d, -.85)); e.inputs[0].default_value = (1, 1, 1, 1)
o_ = next(n for n in w.node_tree.nodes if n.type == "OUTPUT_WORLD"); g.l.new(e.outputs[0], o_.inputs[0])
m, g = material("probe"); u = g.add("ShaderNodeUVMap").outputs[0]; x, _, _ = g.sep(u); g.out(principled(g, g.m("MULTIPLY_ADD", x, HI - LO, LO))); bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.data.materials.append(m)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 1.; k = bpy.data.objects.new("c", cam); k.location = (0, 0, 3); sc.collection.objects.link(k); sc.camera = k; out = []
for a in ANG:
    o.rotation_euler = (math.radians(a), 0, 0); sc.render.filepath = f"{ROOT}/out/skin/probe.exr"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(sc.render.filepath, check_existing=False); p = np.empty(N * R * 4, np.float32); i.pixels.foreach_get(p); out.append(p.reshape(R, N, 4)[:, :, :3].mean(0)); bpy.data.images.remove(i)
A = np.array(out); x = np.linspace(-1, 1, N); fit = np.stack([np.stack([np.polynomial.chebyshev.chebval(x, np.polynomial.chebyshev.chebfit(x, A[i, :, c_], 11)) for c_ in range(3)], -1) for i in range(len(ANG))])          # the measured curve without its grain
print("grain", (A - fit).std().round(5), "largest miss of the smooth curve (mean over 15 nm)", np.abs(np.apply_along_axis(lambda v: np.convolve(v, np.ones(15) / 15, "valid"), 1, A - fit)).max().round(5)); np.save(f"{ROOT}/out/skin/mirror.npy", np.maximum(fit, 0).astype(np.float32))
for nm in (15, 47, 80, 110, 140, 170, 199, 240): print(nm, "nm, 24 degrees:", fit[3, int(nm / HI * N)].round(4))
print(f"{time.time() - T0:.0f} s")
