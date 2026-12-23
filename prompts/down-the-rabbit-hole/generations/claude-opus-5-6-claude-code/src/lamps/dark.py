"""bl src/lamps/dark.py out.png --a LMP_x [--res WxH --spp n --dist m --lens mm --tz z --yaw deg --pitch deg --keys k=v,.. --wl 0..1 --pw 0..1 --blend f --face --exp e --float]
Lamp alone in a dark room, lit only by its own flame."""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
def opt(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
A = opt('--a').split(','); W, H = map(int, opt('--res', '960x540').split('x'))
with bpy.data.libraries.load(os.path.abspath(opt('--blend', 'assets/lamps.blend'))) as (s, d): d.collections = [c for c in s.collections if c in A]
wl = float(opt('--wl', '0')); pw = float(opt('--pw', '1')); keys = dict((k.split('=')[0], float(k.split('=')[1])) for k in opt('--keys', '').split(',') if k)
x = 0; hang = False
gap = float(opt('--gap', '.3'))
cols = sorted(d.collections, key=lambda c: A.index(c.name)); KS = [keys] * 9; WL = [wl] * 9
if '--sets' in argv:   # same lamp many times, e.g. "flicker_a=1;stretch=1;ball=1,wl=1"
    KS = [dict((q.split('=')[0], float(q.split('=')[1])) for q in e.split(',') if q) for e in opt('--sets').split(';')]; WL = [k.pop('wl', 0) for k in KS]
    while len(cols) < len(KS):
        with bpy.data.libraries.load(os.path.abspath(opt('--blend', 'assets/lamps.blend'))) as (s, d): d.collections = [A[0]]
        cols.append(d.collections[0])
for i, c in enumerate(cols):
    sc.collection.children.link(c); keys = KS[i]; wl = WL[i]
    bpy.context.view_layer.update()
    for o in c.objects:
        if o.parent is None: o.location.x += i * gap; hang = hang or min((o.matrix_world @ Vector(v)).z for v in o.bound_box) < -.05
        if '__flame' in o.name:
            o['weightless'] = wl; o['power'] = pw
            for k, v in keys.items(): o.data.shape_keys.key_blocks[k].value = v
            o.update_tag()
        if o.type == 'LIGHT':
            o.data.energy *= pw * (1 - .93 * wl)
            if wl > .5: o.data.color = (.25, .42, 1)
for o in list(sc.collection.all_objects):
    if ('--nolight' in argv and o.type == 'LIGHT') or ('--noflame' in argv and '__flame' in o.name): o.hide_render = True
bpy.context.view_layer.update()
lo = Vector((1e9,) * 3); hi = -lo
for c in cols:
    for o in c.objects:
        if o.type == 'MESH':
            for v in o.bound_box:
                w = o.matrix_world @ Vector(v)
                for i in range(3): lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
def mat(n, tex=None, size=.6, col=(.2, .2, .2), rough=.6):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = [q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value = col + (1,); b.inputs['Roughness'].default_value = rough
    if tex:
        c = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; t.links.new(c.outputs['Object'], mp.inputs[0])
        for suf, k, cs in (('diff', 'Base Color', 'sRGB'), ('rough', 'Roughness', 'Non-Color')):
            p = '/root/work/alice/tex/%s/%s_%s_2k.jpg' % (tex, tex, suf)
            if os.path.exists(p):
                im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(p); im.image.colorspace_settings.name = cs; im.projection = 'BOX'; im.projection_blend = .2; t.links.new(mp.outputs[0], im.inputs[0]); t.links.new(im.outputs[0], b.inputs[k])
    return m
def box(loc, size, m):
    x, y, z = [q / 2 for q in size]
    me = bpy.data.meshes.new('b'); me.from_pydata([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(m); o = bpy.data.objects.new('b', me); o.location = loc; sc.collection.objects.link(o); return o
wood = mat('w', 'dark_wood', .9)
cx = (lo.x + hi.x) / 2
wall = '--wall' in argv
if '--float' not in argv:
    if not hang: box((0, .25, -.02), (3, 1.2, .04), wood)
    elif not wall: box((0, 0, .02), (3, 3, .04), wood)
    box((0, .04 if wall else .85, 0), (5, .08, 4), mat('p', 'damaged_plaster', 1.2))
if '--face' in argv:
    me = bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.09, location=(cx - .42, .10, (lo.z + hi.z) / 2 + .05)); o = bpy.context.object
    bpy.ops.object.shade_smooth(); o.data.materials.append(mat('f', col=(.5, .36, .28), rough=.5))
tz = float(opt('--tz', str((lo.z + hi.z) / 2))); tgt = Vector((cx + float(opt('--tx', '0')), 0, tz)); D = float(opt('--dist', '.75')); yaw = math.radians(float(opt('--yaw', '0'))); pit = math.radians(float(opt('--pitch', '8')))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = tgt + D * Vector((math.sin(yaw) * math.cos(pit), -math.cos(yaw) * math.cos(pit), math.sin(pit))); co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.lens = float(opt('--lens', '35')); cam.clip_start = .005; cam.dof.use_dof = '--nodof' not in argv; cam.dof.focus_distance = D - .01; cam.dof.aperture_fstop = float(opt('--f', '8'))
if '--fill' in argv:   # another lamp, 0.7 m off to the front left
    L = bpy.data.lights.new('fill', 'POINT'); L.energy = float(opt('--fill')); L.color = (1, .54, .205); L.shadow_soft_size = .015; fo = bpy.data.objects.new('fill', L); fo.location = tgt + Vector((-.48, -.50, .22)); sc.collection.objects.link(fo)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = [n for n in w.node_tree.nodes if n.type == 'BACKGROUND'][0]; amb = float(opt('--amb', '.004')); bg.inputs[0].default_value = (amb, amb * 1.1, amb * 1.3, 1)
sc.render.engine = 'CYCLES'; cy = sc.cycles; gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for q in p.devices: q.use = q.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = int(opt('--spp', '64')); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
cy.max_bounces = 10; cy.diffuse_bounces = 3; cy.glossy_bounces = 5; cy.transmission_bounces = 10; cy.transparent_max_bounces = 24; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--exp', '0'))
r = sc.render; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath(argv[0]); bpy.ops.render.render(write_still=True); print('WROTE', argv[0])
