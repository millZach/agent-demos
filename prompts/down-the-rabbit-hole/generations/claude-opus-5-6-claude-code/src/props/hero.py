"""bl hero.py <blend> <prefix> <asset> [--res WxH] [--spp n] [--lamp behind] yaw,pitch,roll ... : the asset held 0.35 m from a first-person camera, lit by two oil lamps"""
import bpy, sys, os, math
from mathutils import Vector, Euler, Matrix
av = sys.argv[sys.argv.index('--') + 1:]; blend, pre, name = av[:3]; rest = av[3:]; W, H = 1280, 720; spp = 64; back = False; D = .35; gap = .075; P = []
while rest:
    a = rest.pop(0)
    if a == '--res': W, H = map(int, rest.pop(0).split('x'))
    elif a == '--spp': spp = int(rest.pop(0))
    elif a == '--behind': back = True
    elif a == '--gap': gap = float(rest.pop(0))
    elif a == '--dist': D = float(rest.pop(0))
    else: P.append([math.radians(float(v)) for v in a.split(',')])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; names = ['PRP_' + n for n in name.split('+')]
with bpy.data.libraries.load(blend, link=False) as (s, d): d.collections = [c for c in s.collections if c in names]
piv = bpy.data.objects.new('p', None); sc.collection.objects.link(piv); bs = {c.name: c for c in d.collections}
for i, n in enumerate(names):
    c = bs[n]; bb = [o.matrix_basis @ Vector(v) for o in c.all_objects if o.type == 'MESH' and not o.parent for v in o.bound_box]; mid = sum(bb, Vector()) / len(bb); e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = -mid + Vector(((i - (len(names) - 1) / 2) * gap, 0, .01 * (-1) ** i)); e.parent = piv; sc.collection.objects.link(e)
def mat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; return m
bpy.ops.mesh.primitive_cylinder_add(radius=1.6, depth=6, vertices=64, end_fill_type='NOTHING'); bpy.context.object.data.materials.append(mat('w', (.10, .075, .05), .7)); bpy.context.object.location.y = 1.0
for k in range(26):  # something behind to refract and reflect
    a = k * 2.4; bpy.ops.mesh.primitive_cube_add(size=1, location=(1.45 * math.sin(a), 1.0 - 1.45 * math.cos(a), -1.3 + k * .105)); b = bpy.context.object; b.scale = (.25, .25, .06 + .04 * (k % 3)); b.rotation_euler[2] = a; b.data.materials.append(mat('b%d' % k, ((.35, .22, .12), (.05, .06, .05), (.5, .45, .36))[k % 3], .5))
def lamp(p, w, r=.014): L = bpy.data.lights.new('l', 'POINT'); L.energy = w; L.shadow_soft_size = r; L.color = (1, .62, .30); o = bpy.data.objects.new('l', L); o.location = p; sc.collection.objects.link(o)
if back:
    lamp((-.6, -.3, .4), 5); lamp((.7, .9, .5), 14); bpy.ops.mesh.primitive_uv_sphere_add(radius=.055, location=(-.05, .42, .02), segments=48, ring_count=24); m = mat('glow', (1, .8, .5), .5); q = m.node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value = (1, .60, .27, 1); q.inputs['Emission Strength'].default_value = 9; bpy.context.object.data.materials.append(m)
else: lamp((-.38, -.30, .22), 5.); lamp((.62, .10, .30), 5); lamp((-.5, 1.6, .9), 14)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.010, .010, .012, 1)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 30; cam.clip_start = .01; co.location = (0, -D, 0); co.rotation_euler = (math.pi / 2, 0, 0); cam.dof.use_dof = True; cam.dof.focus_distance = D - .04; cam.dof.aperture_fstop = 8
sc.render.engine = 'CYCLES'; cy = sc.cycles; gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for e in p.devices: e.use = e.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
cy.max_bounces = 10; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 10; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.image_settings.file_format = 'PNG'
for i, (y, p_, r) in enumerate(P): piv.rotation_euler = (Matrix.Rotation(p_, 3, 'X') @ Matrix.Rotation(r, 3, 'Y') @ Matrix.Rotation(y, 3, 'Z')).to_euler(); sc.render.filepath = f'/root/work/alice/out/props/{pre}_{i}.png'; bpy.ops.render.render(write_still=True); print('SHOT', i, flush=True)
