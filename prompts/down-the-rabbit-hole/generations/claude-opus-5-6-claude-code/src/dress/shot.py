"""Test pictures of the dress in a stand-in shaft.
bl shot.py out/dress/x.png [--f 1] [--tilt 70] [--lens 26] [--res 1280x720] [--spp 64] [--view eye|side|front|boots|close] [--blur] [--blend path]
"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]
opt = lambda n, d: type(d)(argv[argv.index(n) + 1]) if n in argv else d
W, H = map(int, opt('--res', '1280x720').split('x')); view = opt('--view', 'eye'); tilt = opt('--tilt', 68.0)
bpy.ops.wm.open_mainfile(filepath=opt('--blend', '/root/work/alice/assets/dress.blend'))
sc = bpy.context.scene; F = opt('--f', '1'); F = list(range(*map(int, F.split(':')))) if ':' in F else [int(x) for x in F.split(',')]


def mat(name, col, em=0.0, rough=.7):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if em: b.inputs['Emission Color'].default_value = (1, .55, .22, 1); b.inputs['Emission Strength'].default_value = em
    return m


bpy.data.objects['DRS_eye'].rotation_euler[0] = math.radians(opt('--lean', -8.0))   # whole body leans forward
random.seed(3); shelves = []; tones = [mat('t%d' % i, c) for i, c in enumerate([(.10, .055, .03), (.16, .05, .035), (.06, .07, .045), (.2, .15, .09), (.05, .04, .035), (.12, .08, .05)])]
me = []; V = []; Fc = []; mi = []


def box(M, a, b, k):
    n = len(V)
    for x in (a[0], b[0]):
        for y in (a[1], b[1]):
            for z in (a[2], b[2]): V.append(M @ Vector((x, y, z)))
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): Fc.append([n + i for i in f]); mi.append(k)


R = 2.4
for s in range(12):
    M = Matrix.Rotation(s * math.pi / 6, 4, 'Z') @ Matrix.Translation((0, R, 0)); w = R * math.tan(math.pi / 12)
    for j in range(-1, 90):
        z = .6 - j * .34; box(M, (-w, 0, z), (w, .3, z + .025), 4)
        x = -w
        while x < w - .05 and z > -14:
            b = random.uniform(.022, .055); box(M, (x, random.uniform(.01, .05), z + .025), (x + b, .28, z + .025 + random.uniform(.18, .29)), random.randrange(6)); x += b + (random.random() < .06) * .1
m = bpy.data.meshes.new('sh'); m.from_pydata(V, [], Fc); m.polygons.foreach_set('material_index', mi)
for t in tones: m.materials.append(t)
o = bpy.data.objects.new('sh', m); sc.collection.objects.link(o)


def lamp(p, e, r=.035):
    L = bpy.data.lights.new('l', 'POINT'); L.energy = e; L.color = (1, .54, .205); L.shadow_soft_size = r; q = bpy.data.objects.new('l', L); q.location = p; sc.collection.objects.link(q)


lamp((.62, -.30, -.42), 7); lamp((-1.0, -.25, -.85), 14); lamp((.35, -.75, -2.3), 30); lamp((-.2, .9, -1.9), 22)
glow = mat('glow', (1, .6, .3), 60)
for i in range(26):
    a = random.uniform(0, 6.28); r = random.uniform(.5, 2.0); z = -random.uniform(4, 28); bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=.035, location=(r * math.cos(a), r * math.sin(a), z)); bpy.context.object.data.materials.append(glow)
    if i % 2 == 0: lamp((r * math.cos(a), r * math.sin(a), z), 45)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .01; cam.clip_end = 100; cam.lens = opt('--lens', 27.0)


def aim(p, t): co.location = p; co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()


if view == 'eye': co.rotation_euler = (math.radians(90 - tilt), 0, math.pi); co.location = (0, 0, 0)
elif view == 'side': aim((-2.0, -.5, -.55), (0, -.05, -.62)); cam.lens = 50
elif view == 'front': aim((.3, -2.2, -.5), (0, 0, -.62)); cam.lens = 50
elif view == 'boots': aim((.25, -1.25, -.50), (-.01, -.50, -.86)); cam.lens = 62      # from outside, in front and above
elif view == 'close': aim((0, 0, 0), (.09, -.10, -.62)); cam.lens = 85
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.010, .009, .009, 1)
sc.render.engine = 'CYCLES'; cy = sc.cycles; gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = opt('--spp', 64); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.transmission_bounces = 6; cy.transparent_max_bounces = 12; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
sc.render.use_motion_blur = '--blur' in argv; sc.render.motion_blur_shutter = .5
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = opt('--exp', 1.3); sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = opt('--wb', 4300.0); sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
for f in F:
    sc.frame_set(f); sc.render.filepath = os.path.join('/root/work/alice', argv[0] if len(F) == 1 else argv[0].replace('.png', '_%04d.png' % f)); bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, flush=True)
