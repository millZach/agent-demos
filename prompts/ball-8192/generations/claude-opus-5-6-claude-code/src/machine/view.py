"""test pictures: blender ... -P view.py -- out_dir w h samples view,view,..."""
import bpy, sys, math, time, os, numpy as np
sys.path[:0] = ['/root/work/ball', __import__('os').path.dirname(__import__('os').path.abspath(__file__))]; import geo, materials as MT, machine, balls
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out, W, H, SPP, views = a[0], int(a[1]), int(a[2]), int(a[3]), a[4].split(','); os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; t0 = time.time(); O = machine.build(); print('build %.1f s' % (time.time() - t0), sum(len(o.data.vertices) for o in O.values() if o.type == 'MESH'), 'vertices'); B = balls.make_balls(8193)
FK = '/root/work/ball/machine/fake/'; machine.key_film(O, FK + 'rigid.npz'); print('keyed %.1f s' % (time.time() - t0))
def grey(name, c, r=.7): m, t = MT._new(name); MT._out(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': (c, c * .97, c * .93, 1), 'Roughness': r})); return m
def slab(x0, x1, y0, y1, z0, z1, m): return machine.make('room', machine.box(x0, x1, y0, y1, z0, z1, .001, .001), m)
g = geo; wall = grey('wall', .32); slab(-6, 7, -6, 6, -.2, 0, grey('floor', .22, .5)); slab(g.ROOM_X1, g.ROOM_X1 + .2, -5, 5, 0, 5.2, wall); slab(-5, 6, g.ROOM_Y1, g.ROOM_Y1 + .2, 0, 5.2, wall); slab(-5, 6, g.ROOM_Y0 - .2, g.ROOM_Y0, 0, 5.2, wall); x = g.ROOM_X0; ys = [-4.6] + sum([[c - w / 2, c + w / 2] for c, w in g.WINDOWS], []) + [4.2]
for i in range(0, len(ys), 2): slab(x - .35, x, ys[i], ys[i + 1], 0, 5.2, wall)
slab(x - .35, x, -4.6, 4.2, 0, .95, wall); slab(x - .35, x, -4.6, 4.2, 4.5, 5.2, wall); slab(-5, 6, -5, 5, 5.2, 5.3, wall)
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 9; sun.angle = .0093; sun.color = (1, .80, .58); so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = Vector((math.cos(g.SUN_AZ) * math.cos(g.SUN_EL), math.sin(g.SUN_AZ) * math.cos(g.SUN_EL), math.sin(g.SUN_EL))).to_track_quat('Z', 'Y').to_euler()
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.55, .70, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 3.0
fl = bpy.data.lights.new('fill', 'AREA'); fl.energy = 45; fl.size = 4; fo = bpy.data.objects.new('fill', fl); sc.collection.objects.link(fo); fo.location = (0, 0, 5.1)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.dof.use_dof = True; cam.sensor_width = 36; cam.clip_start = .001
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'GPU'; pr = bpy.context.preferences.addons.get('cycles') or bpy.ops.preferences.addon_enable(module='cycles') and bpy.context.preferences.addons['cycles']; pr.preferences.compute_device_type = 'OPTIX'; pr.preferences.get_devices()
for d in pr.preferences.devices: d.use = d.type == 'OPTIX'
c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; DRY = '--dry' in a; c.max_bounces = 16; c.transmission_bounces = 14; c.transparent_max_bounces = 24; c.glossy_bounces = 5; c.diffuse_bounces = 3; c.sample_clamp_indirect = 8; c.caustics_reflective = c.caustics_refractive = False
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 88; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; r.use_persistent_data = True
Z = g.Z0
def shot(name, frame, loc, look, lens, fstop, ev=0., npy=None, focus=None, hide=()):
    sc.frame_set(frame); balls.load_frame(B, npy if npy is not None else FK + f'balls/{frame:05d}.npy'); co.location = loc; q = Vector(look) - Vector(loc); co.rotation_euler = q.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.dof.focus_distance = focus or q.length; cam.dof.aperture_fstop = fstop; sc.view_settings.exposure = ev
    for n in hide: O[n].hide_render = True
    r.filepath = f'{out}/{name}.jpg'; t = time.time()
    if not DRY:
        try: bpy.ops.render.render(write_still=True)
        except RuntimeError as e: print('FAILED', name, e, flush=True)
    print('SHOT %s %.1f s' % (name, time.time() - t), flush=True)
    for n in hide: O[n].hide_render = False
def L(r_, phi, z): x, y = g.pol(r_, phi); return (x, y, Z + z)
ARM = lambda f: -1.75 + 1.6 * f / 60
def halves(hs=(0., .35, .7, 1.), wipes=(0., .3, .65, 1.)):
    rows = []
    for k, (h, w) in enumerate(zip(hs, wipes)):
        for s in (0, 1):
            y = -.07; x = -.03 + k * .020; d = (0, -1, 0) if s else (0, 1, 0); q = (math.sqrt(.5), (1 if s else -1) * math.sqrt(.5), 0, 0); rows.append([*([x, y + d[1] * (.0009 + .006 * h), Z + .00602, *q, max(h, 0.)] * 3), w if s else 1., .3, .5, .2, .79, 1.])
    order = [0, 2, 4, 6, 1, 3, 5, 7]; return np.array([rows[i] for i in order], np.float32)
for v in views:
    if v == 'a': f = 30; shot('a_channel', f, L(.183, ARM(f) + .045 - .040 / .183 - .03, .015), L(.183, ARM(f) + .045, .0075), 24, 5.6, .6)
    if v == 'b': shot('b_machine', 60, (.46, -.62, Z + .33), (0, 0, Z + .0), 40, 8, 0.)
    if v == 'c': shot('c_below', 60, (.03, -.02, Z - .15), (-.03, .03, Z), 20, 8, .8, FK + 'balls/00200.npy')
    if v == 'd': shot('d_counter', 44, (.05, -.2125 - .24, Z + .075), (0, -.2125, Z + .03), 70, 8, .8)
    if v == 'e': shot('e_split', 20, (.025, -.150, Z + .040), (.0, -.07, Z + .005), 50, 11, .3, halves(), hide=('M_arm', 'M_lid'))
    if v == 'f': shot('f_lip', 40, L(.10, .55, .05), L(.150, 1.2, .01), 24, 8, .6)
    if v == 'g':      # the same full balls once as spheres, once as two halves: must look the same
        d = np.load(FK + 'balls/00020.npy'); d = d[d[:, 29] > .5]; d[0, :3] = (0, -.07, Z + .00602); d[0, 8:11] = d[0, 16:19] = d[0, :3]; d = d[:1]
        for nm, h in (('g_full', 1.), ('g_halves', .99985)): d[:, [7, 15, 23]] = h; d[:, 3:7] = d[:, 11:15] = d[:, 19:23] = (.92, .38, 0, .0); shot(nm, 20, (.012, -.105, Z + .022), (0, -.07, Z + .006), 60, 16, .3, d, hide=('M_arm', 'M_lid'))
    if v == 'h': t = geo.THETA_GATE + math.pi / 12; shot('h_bolt', 44, (.30 * math.cos(t + .2), .30 * math.sin(t + .2), Z + .125), (.2045 * math.cos(t), .2045 * math.sin(t), Z + .070), 60, 8, .4)
    if v == 'i': shot('i_gate', 10, L(.183, -.24, .022), L(.183, 0, .010), 28, 8, .6)
import resource; print('memory %.2f GB' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
