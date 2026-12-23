"""Pictures of the sleeves with the real hands, straight from the solver files or from sleeves.blend.
bl shot.py out/sleeves/x.png --act rest --frames 1,120 [--cam eye|x,y,z,tx,ty,tz] [--lens 27] [--res 1280x720] [--spp 48] [--light lamp|sky|soft] [--blend] [--blur] [--clay] [--nohands]"""
import bpy, sys, os, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d; out = os.path.abspath(argv[0]); act = opt('--act', 'rest'); FR = [int(x) for x in opt('--frames', '1').split(',')]
# several pictures in one go: --more act:frame:pitch[:light] (needs --blend)
bpy.ops.wm.open_mainfile(filepath='/root/work/alice/assets/hands.blend'); sc = bpy.context.scene; sc.render.fps = 60
for o in list(bpy.data.objects):
    if 'sleeve' in o.name: bpy.data.objects.remove(o)
rig = bpy.data.objects['HND_rig']; a = bpy.data.actions['HND_' + act]; rig.animation_data.action = a
if a.slots and rig.animation_data.action_slot is None: rig.animation_data.action_slot = a.slots[0]
OB = []
if '--blend' in argv:
    with bpy.data.libraries.load('/root/work/alice/assets/sleeves.blend') as (s, d): d.objects = [n for n in s.objects if n in ('SLV_%s_R' % act, 'SLV_%s_L' % act)]
    for o in d.objects: o.parent = None; sc.collection.objects.link(o); o.hide_render = False; o.hide_viewport = False
else:
    import geo, mats
    MT = mats.build()
    for s in opt('--sides', 'RL'):
        g = geo.Sleeve(act, s, opt('--raw' + s)); o = mats.mesh('t' + s, g.verts(FR[0]), g.F, g.uv, g.st, g.mi, MT); sc.collection.objects.link(o); OB.append((o, g))
if '--dress' in argv:                                            # her dress without its own stand-in sleeves
    with bpy.data.libraries.load('/root/work/alice/assets/dress.blend') as (s, d): d.collections = [n for n in s.collections if n == 'DRS_alice']
    for o in list(d.collections[0].all_objects):
        if 'sleeve' in o.name: bpy.data.objects.remove(o)
    sc.collection.children.link(d.collections[0])
if '--nohands' in argv:
    for s in 'RL': bpy.data.objects['HND_hand_' + s].hide_render = True
W, H = map(int, opt('--res', '1280x720').split('x')); light = opt('--light', 'sky' if act == 'reach_up' else 'lamp'); cam = opt('--cam', 'eye'); c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = float(opt('--lens', '27')); c.clip_start = .005
pitch = float(opt('--pitch', dict(rest=-68, take_jar=-14, drift=0, reach_up=0).get(act, 0)))
if cam == 'eye': co.rotation_euler = (math.pi / 2 + math.radians(pitch), 0, math.pi)
else: p = list(map(float, cam.split(','))); co.location = p[:3]; co.rotation_euler = (Vector(p[3:]) - Vector(p[:3])).to_track_quat('-Z', 'Y').to_euler()


def lamp(loc, size, w, col): l = bpy.data.lights.new('l', 'POINT'); l.shadow_soft_size = size; l.energy = w; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; sc.collection.objects.link(o)


wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; L = opt('--at'); L = tuple(map(float, L.split(','))) if L else None; w = float(opt('--watt', '0'))
if light == 'lamp':
    bg.inputs[0].default_value = (.012, .012, .014, 1)
    if act == 'rest': lamp(L or (.62, -.55, -.35), .035, w or 9, (1, .60, .28)); lamp((-1.0, -.35, -.75), .035, 13, (1, .60, .28)); lamp((.3, -.9, -2.2), .035, 30, (1, .62, .3)); lamp((-.2, .9, .6), .05, 6, (1, .62, .3))
    else: lamp(L or (-.55, -.75, .25), .02, w or 8, (1., .62, .30)); lamp((.9, -1.0, .5), .05, 4., (1., .64, .34)); lamp((-.9, .1, -.6), .05, 4, (1, .62, .3))
elif light == 'sky':
    bg.inputs[0].default_value = (.045, .055, .07, 1); bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.5, fill_type='NGON', location=(0, -3.2, .1), rotation=(math.pi / 2, 0, 0)); s = bpy.context.object
    m = bpy.data.materials.new('S'); m.use_nodes = True; nt = m.node_tree; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.78, .89, 1., 1); e.inputs[1].default_value = float(opt('--sky', '9')); nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); s.data.materials.append(m)
else: bg.inputs[0].default_value = (.40, .42, .45, 1); lamp((-.6, .2, .7), .12, 12., (1, .95, .88))
sc.render.engine = 'CYCLES'; cy = sc.cycles; gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if gpu:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    cy.device = 'GPU'
cy.samples = int(opt('--spp', '40')); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu; cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--ev', '0.6')); sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.render.use_motion_blur = '--blur' in argv; sc.render.motion_blur_shutter = .5
if light == 'lamp': sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 4200; sc.view_settings.white_balance_tint = 10
CAMS = opt('--cams')          # several cameras for the same frame: x,y,z,tx,ty,tz,lens/x,y,...
JOBS = [(f, None) for f in FR] if not CAMS else [(FR[0], list(map(float, q.split(',')))) for q in CAMS.split('/')]
for i, (f, q) in enumerate(JOBS):
    sc.frame_set(f)
    if q: co.location = q[:3]; co.rotation_euler = (Vector(q[3:6]) - Vector(q[:3])).to_track_quat('-Z', 'Y').to_euler(); c.lens = q[6]
    for o, g in OB: o.data.vertices.foreach_set('co', g.verts(f).astype('f4').ravel()); o.data.update()
    sc.render.filepath = out if len(JOBS) == 1 else out[:-4] + ('_c%d.png' % i if q else '_%04d.png' % f); t = time.time(); bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, '%.1f s' % (time.time() - t), flush=True)
