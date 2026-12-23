"""does the texture cache read a height map correctly?  flat patch of the hand height map drawn as emission, cache on/off, several formats and interpolations"""
import bpy, sys, os, numpy as np, math
from mathutils import Vector
R = '/root/work/alice/'; OUT = R + 'tmp/txt/'; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
bpy.context.preferences.filepaths.texture_cache_directory = R + 'cache/tx'; sc.render.use_auto_generate_texture_cache = True; sc.cycles.texture_limit_render = 'OFF'
sc.cycles.device = 'GPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = False; sc.render.resolution_x = 480; sc.render.resolution_y = 240; sc.view_settings.view_transform = 'Raw'
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.cycles.max_bounces = 0
w = bpy.data.worlds.new('w'); sc.world = w
me = bpy.data.meshes.new('p'); me.from_pydata([(0, 0, 0), (2, 0, 0), (2, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
for i, c in enumerate([(0.10, 0.68), (0.30, 0.68), (0.30, 0.78), (0.10, 0.78)]): uv.data[i].uv = c
ob = bpy.data.objects.new('p', me); sc.collection.objects.link(ob)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); cam.location = (1, .5, 3); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2; sc.camera = cam
src = R + 'tex/HND_skin/HND_height.png'
im16 = bpy.data.images.load(src); im16.colorspace_settings.name = 'Non-Color'
def conv(name, fmt, depth, mode):
    f = R + 'tmp/txt/' + name
    if not os.path.exists(f):
        st = sc.render.image_settings; old = (st.file_format, st.color_depth, st.color_mode)
        st.file_format = fmt; st.color_mode = mode; st.color_depth = depth; im16.save_render(f, scene=sc); st.file_format, st.color_depth, st.color_mode = old
    i = bpy.data.images.load(f); i.colorspace_settings.name = 'Non-Color'; return i
IM = dict(bw16=im16, bw8=conv('h8.png', 'PNG', '8', 'BW'), rgb8=conv('hrgb8.png', 'PNG', '8', 'RGB'), rgb16=conv('hrgb16.png', 'PNG', '16', 'RGB'), half=conv('hh.exr', 'OPEN_EXR', '16', 'BW'))
m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); me.materials.append(m)
t = nt.nodes.new('ShaderNodeTexImage'); em = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'SUBTRACT'; mt.inputs[1].default_value = 0.4; ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'ADD'; ma.inputs[1].default_value = 0.4
nt.links.new(t.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], o.inputs['Surface'])
res = {}
def run(tag, img, cache, interp, ext='REPEAT'):
    t.image = IM[img]; t.interpolation = interp; t.extension = ext; sc.render.use_texture_cache = cache
    if hasattr(sc.render, 'texture_cache_path') and cache: pass
    sc.render.filepath = OUT + tag; bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(OUT + tag + '.exr'); a = np.empty(480 * 240 * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(240, 480, 4)[..., 0]; bpy.data.images.remove(i); res[tag] = a
    b = res.get('ref'); print('TXT %-26s mean %.5f sd %.6f' % (tag, a.mean(), a.std()), '' if b is None else 'diff mean %.6f sd %.6f max %.5f' % ((a - b).mean(), (a - b).std(), np.abs(a - b).max()), flush=True)
sc.render.image_settings.color_mode = 'RGB'
run('ref', 'bw16', False, 'Linear'); ip = 'Cubic'
for k in ('bw16', 'bw8', 'rgb8', 'rgb16', 'half'): run(k + '_on_lin', k, True, 'Linear')
run('bw16_on_cubic', 'bw16', True, 'Cubic'); run('bw16_on_smart', 'bw16', True, 'Smart'); run('bw16_on_extend', 'bw16', True, 'Linear', 'EXTEND'); run('bw16_on_clip', 'bw16', True, 'Linear', 'CLIP'); run('half_on_cubic', 'half', True, 'Cubic')
np.savez(OUT + 'res.npz', **res)
