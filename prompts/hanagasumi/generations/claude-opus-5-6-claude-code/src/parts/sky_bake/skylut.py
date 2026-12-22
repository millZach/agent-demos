"""Saves Blender's own sky for several sun heights as arrays, so colours can be tried without rendering. skylut.py outdir"""
import bpy, math, sys, os, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; w = sc.world = bpy.data.worlds.new('w')
if not w.node_tree: w.use_nodes = True
t = w.node_tree; t.nodes.clear(); bg = t.nodes.new('ShaderNodeBackground'); o = t.nodes.new('ShaderNodeOutputWorld'); s = t.nodes.new('ShaderNodeTexSky'); t.links.new(s.outputs[0], bg.inputs[0]); t.links.new(bg.outputs[0], o.inputs[0]); s.sun_disc = False; s.altitude = 1500; s.air_density = 1.0; s.ozone_density = 1.6; s.sun_rotation = math.pi
c = bpy.data.cameras.new('c'); ob = bpy.data.objects.new('c', c); sc.collection.objects.link(ob); sc.camera = ob; c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; ob.rotation_euler = (math.pi / 2, 0, 0); sc.render.resolution_x, sc.render.resolution_y = 1024, 512; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'OPEN_EXR'
for el in (2, 3.5, 5, 7, 9):
    for ae in (.8, 1.6, 3.0):
        s.sun_elevation = math.radians(el); s.aerosol_density = ae; p = os.path.join(os.path.abspath(sys.argv[1]), 't.exr'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); a = np.empty(1024 * 512 * 4, 'f4'); im.pixels.foreach_get(a); np.save(os.path.join(sys.argv[1], f'sky_{el}_{ae}.npy'), a.reshape(512, 1024, 4)[256:, :, :3].astype('f2')); bpy.data.images.remove(im)      # rows 0..90 degrees up; the sun is in the middle column + half a turn
os.remove(p)
