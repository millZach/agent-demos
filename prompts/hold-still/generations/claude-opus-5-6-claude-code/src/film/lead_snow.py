"""How much of the ground is white at every value of the snow dial, seen from above. blender -b -P src/lead_snow.py -- out=out/snow"""
import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import look, weather, land
S = look.empty(); look.start(spp=4, pct=10, noise=.5, blur=False, mist=(0., 100.)); S.render.use_simplify = True; S.cycles.texture_limit_render = "512"; S.cycles.use_denoising = False
bpy.ops.mesh.primitive_plane_add(size=14, location=(12, 0, 0)); o = bpy.context.object; m = weather.floor(); o.data.materials.append(m); nt = m.node_tree; O = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); em = nt.nodes.new("ShaderNodeEmission")
c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = 14; k = bpy.data.objects.new("c", c); S.collection.objects.link(k); k.location = (12, 0, 20); S.camera = k; S.render.resolution_x = S.render.resolution_y = 512; S.render.resolution_percentage = 100; S.view_settings.view_transform = "Raw"; S.render.image_settings.media_type = "IMAGE"; S.render.image_settings.file_format = "OPEN_EXR"; S.use_nodes = False
for a in ("compositing_node_group",):
    if hasattr(S, a): setattr(S, a, None)
old = O.inputs[0].links[0].from_socket; nt.links.new(em.outputs[0], O.inputs[0])
def draw(n): S.render.filepath = os.path.abspath(n); bpy.ops.render.render(write_still=True); i = bpy.data.images.load(n if os.path.exists(n) else n + ".exr"); a = np.empty(512 * 512 * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(512, 512, 4)[..., 0]
R = nt.nodes["HS_raw"].outputs[0]; ad = nt.nodes.new("ShaderNodeMath"); ad.inputs[1].default_value = 1.; nt.links.new(R, ad.inputs[0]); nt.links.new(ad.outputs[0], em.inputs[0]); a = draw("out/snow_raw.exr") - 1.; print("RAW mean %.3f spread %.3f" % (a.mean(), a.std()), "percentiles", np.round(np.percentile(a, [1, 5, 25, 50, 75, 95, 99]), 3))
nt.links.new(nt.nodes["HS_cover"].outputs[0], em.inputs[0]); v = weather.dials().nodes["snow"].outputs[0]; T = []
for q in (0, .05, .15, .3, .45, .6, .75, .9, 1.): v.default_value = q; a = draw(f"out/snow_{int(q * 100):03d}.exr"); T.append(a); print("COVER dial %.2f white %.3f" % (q, a.mean()))
