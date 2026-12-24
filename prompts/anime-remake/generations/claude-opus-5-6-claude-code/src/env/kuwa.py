"""kuwa.py -- size1,size2 name [name ...]  brush filter (anisotropic Kuwahara, Blender's compositor) over cl/<name>.exr -> cl/<name>_k<i>.exr"""
import bpy, sys, os, time
A = sys.argv[sys.argv.index('--') + 1:]
T = '/root/work/anime/tmp/env/cl'
sizes = [float(x) for x in A[0].split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = 1; s.cycles.device = 'CPU'
s.view_settings.view_transform = 'Raw'
s.render.film_transparent = True
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); s.camera = cam
ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
s.compositing_node_group = ng
im = ng.nodes.new('CompositorNodeImage')
ku = ng.nodes.new('CompositorNodeKuwahara')
go = ng.nodes.new('NodeGroupOutput')
ng.links.new(im.outputs[0], ku.inputs['Image']); ng.links.new(ku.outputs[0], go.inputs[0])
ku.inputs['Type'].default_value = 'Anisotropic'
for k, v in (('Uniformity', 3), ('Sharpness', .9), ('Eccentricity', 1.4), ('High Precision', False)):
    if k in ku.inputs: ku.inputs[k].default_value = v
try: s.render.compositor_device = 'CPU'
except Exception: pass
s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; s.render.image_settings.color_mode = 'RGBA'
for n in A[1:]:
    img = bpy.data.images.load(f'{T}/{n}.exr'); img.alpha_mode = 'CHANNEL_PACKED'
    im.image = img
    s.render.resolution_x, s.render.resolution_y = img.size
    for i, z in enumerate(sizes):
        t0 = time.time()
        ku.inputs['Size'].default_value = z
        s.render.filepath = f'{T}/{n}_k{i}.exr'
        bpy.ops.render.render(write_still=True)
        print('KUWA', n, z, img.size[:], f'{time.time() - t0:.1f}s')
import numpy as np
for n in A[1:]:
    out = []
    for i in range(len(sizes)):
        img = bpy.data.images.load(f'{T}/{n}_k{i}.exr'); img.alpha_mode = 'CHANNEL_PACKED'
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a)
        out.append(a.reshape(img.size[1], img.size[0], 4)[::-1].astype(np.float16)); os.remove(f'{T}/{n}_k{i}.exr')
    np.save(f'{T}/{n}_k.npy', np.stack(out))
