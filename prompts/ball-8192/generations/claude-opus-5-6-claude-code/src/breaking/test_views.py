"""blender -b --factory-startup -P test_views.py -- view[,view] [width] [samples]. views: lid shard wall r3 all key bolts arm"""
import bpy, sys, os, math, time, json
import numpy as np
from mathutils import Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import geo, broken, metal
from nodes import NT
a = sys.argv[sys.argv.index('--') + 1:]; views = a[0].split(','); W = int(a[1]) if len(a) > 1 else 1280; SPP = int(a[2]) if len(a) > 2 else 96
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
t0 = time.time(); NEED = dict(crack1='GC', crack2='GC', crack3='GC', crack4='GC', lid='L_', lid0='L_', shard='L_', edge='L_', edge2='L_', swap0='L_', swap1='L_', wall='WALL', wall2='WALL', r3_a='R3', r3_b='R3', r3_c='R3', r3_d='R3', r3_e='R3', r3_f='R3', r3b='R3', wscrew='WALL', wscrew2='WALL', rscrew='R1', holes='WALL', rail0='R1', arm='ARM', arm0='ARM', bolts='B_00', rails='R', slats=('S_', 'R'), **{'e_%d_%d' % (a, b): 'R%d' % a for a, b in ((0, 160), (1, 160), (1, 230), (2, 230), (2, 305), (3, 305))}, crumbs='GC')
pre = tuple(q for v in views for q in (lambda x: x if isinstance(x, tuple) else (x,))(NEED.get(v, ''))); names = [p['name'] for p in json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']] + ['WALL', 'ARM', 'GC']
B = broken.build_broken(only=None if '' in pre else {n for n in names if n.startswith(pre)}, glass=any(p in ('', 'L_', 'GC') for p in pre)); print('BUILD s %.1f' % (time.time() - t0), 'points', sum(len(o.data.vertices) for o in B.values()), flush=True); Z = np.array([0, 0, geo.Z0])
# plain grey room: floor, two walls, sky and sun
def plain(name, c, r=.8, bump=0.):
    t = NT(name); p = t.n('TexCoord', 3); n = t.noise(p, 35., 6., .65); k = t.step(n, .3, .7, .75, 1.1); s = dict(Base_Color=t.mix(k, [x * .7 for x in c], c), Roughness=r)
    if bump: s['Normal'] = t.bump(t.mul(t.noise(p, 900., 4.), bump))
    return t.done(t.n('BsdfPrincipled', **s))
concrete = plain('concrete', (.30, .29, .275), .75, 2e-4); wallm = plain('wall', (.42, .41, .40))
def plane(loc, rot, s, m): bpy.ops.mesh.primitive_plane_add(size=s, location=loc, rotation=rot); bpy.context.object.data.materials.append(m)
plane((0, 0, 0), (0, 0, 0), 12, concrete); plane((4, 0, 3), (0, math.pi / 2, 0), 12, wallm); plane((0, 4, 3), (math.pi / 2, 0, 0), 12, wallm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .72, .86, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
L = bpy.data.lights.new('sun', 'SUN'); L.energy = 5.; L.angle = .009; L.color = (1, .86, .68); s = bpy.data.objects.new('sun', L); sc.collection.objects.link(s); d = Vector((math.cos(geo.SUN_AZ) * math.cos(geo.SUN_EL), math.sin(geo.SUN_AZ) * math.cos(geo.SUN_EL), math.sin(geo.SUN_EL))); s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
def window(y): A = bpy.data.lights.new('win', 'AREA'); A.shape = 'RECTANGLE'; A.size = 1.5; A.size_y = 3.5; A.energy = 60; A.color = (.8, .9, 1); o = bpy.data.objects.new('win', A); o.location = (-3.9, y, 2.7); o.rotation_euler = (0, -math.pi / 2, 0); sc.collection.objects.link(o)
for y in (-1.9, .2, 2.3): window(y)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .002
def look(p, at, lens=35., f=8.): cam.location = p; cam.rotation_euler = (Vector(at) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (Vector(at) - Vector(p)).length; cam.data.dof.aperture_fstop = f
r = sc.render; r.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for dv in pr.devices: dv.use = dv.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_use_gpu = True; sc.cycles.max_bounces = 24; sc.cycles.transmission_bounces = 20; sc.cycles.transparent_max_bounces = 24; sc.cycles.glossy_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
r.resolution_x = W; r.resolution_y = W * 9 // 16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 88
balls = []; rng = np.random.default_rng(4)
def ball(p, hexc):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=geo.BALL_R, location=p); o = bpy.context.object; bpy.ops.object.shade_smooth(); m = bpy.data.materials.new('b'); m.use_nodes = True; c = [((int(hexc[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)]; q = m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*c, 1); q.inputs['Roughness'].default_value = .12; o.data.materials.append(m); balls.append(o)
S = {p['name']: p for p in json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']}; lid = [n for n in B if n[:2] == 'L_']; big = sorted(lid, key=lambda n: -S[n]['volume'])
def shoot(name): t = time.time(); r.filepath = os.path.join(HERE, 'shots', name + '.jpg'); bpy.ops.render.render(write_still=True); print('SHOT', name, '%.1f s' % (time.time() - t), 'card MB', sc.cycles.get('peak', ''), flush=True)
import machine
MO = None
def whole():
    global MO, CR
    if MO is None: import crack; MO = machine.build(); CR = crack.build_crack(MO['M_lid']); [setattr(o, 'hide_render', True) for n, o in MO.items() if n in ('M_legs',)]
    return CR
for v in views:
    broken.rest(B); broken.show(B, False); [bpy.data.objects.remove(o) for o in balls]; balls.clear()
    if v in ('lid', 'lid0'):
        broken.show([B[n] for n in lid]); k = 1.15 if v == 'lid' else 1.
        for n in lid: c = np.array(S[n]['com']); B[n].location = Z + [c[0] * k, c[1] * k, c[2] + (k - 1) * .1 * (1 - np.hypot(c[0], c[1]) / .3)]; rr = np.random.default_rng(int(n[2:])); B[n].rotation_quaternion = Quaternion(Vector(rr.normal(size=3)).normalized(), (k - 1) * rr.uniform(0, 1.2))
        c = geo.pol(.10, 0); look((c[0] + .12, c[1] - .24, geo.Z0 + .36), (c[0] - .01, c[1] + .06, geo.Z0 + .07), 35)
        for i in range(60): p = rng.uniform([-.17, -.17, -.02], [.17, .1, .02]); ball(Z + p, geo.PALETTE[1 + i % 13])
    if v == 'shard':
        n = [b for b in big if max(np.ptp(np.array(S[b]['prisms'][0]['poly']), axis=0)) > .06][0]; o = B[n]; broken.show([o]); o.location = Z + [0, 0, .2]; o.rotation_quaternion = Quaternion((1, 0, 0), math.radians(62)) @ Quaternion((0, 0, 1), .5); look(Z + [.03, -.10, .235], Z + [.0, 0, .20], 28, 11)
        for i in range(46): p = rng.uniform([-.10, .03, .10], [.10, .16, .30]); ball(Z + p, geo.PALETTE[1 + i % 13])
    if v in ('wall', 'wall2'):
        st = metal.rest_state(); K = len(st); p = np.linspace(0, 1, K)
        # both ends peeled outwards
        ang = st[:, 2].copy(); g = 1.1 * np.clip((p - .86) / .14, 0, 1) ** 1.6 - 1.0 * np.clip((.12 - p) / .12, 0, 1) ** 1.6; ang += g; h = .190 * math.radians(357.) / (K - 1); xy = np.zeros((K, 2)); m = K // 2; xy[m] = st[m, :2]
        for i in range(m + 1, K): q = (ang[i] + ang[i - 1]) / 2; xy[i] = xy[i - 1] + h * np.array([math.cos(q), math.sin(q)])
        for i in range(m - 1, -1, -1): q = (ang[i] + ang[i + 1]) / 2; xy[i] = xy[i + 1] - h * np.array([math.cos(q), math.sin(q)])
        st[:, :2] = xy; st[:, 2] = ang; st[:, 3] = .25 * np.clip((p - .85) / .15, 0, 1) ** 2; broken.set_wall(B['WALL'], st); broken.show([B['WALL']]); e = xy[-1] if v == 'wall' else xy[0]; tn = np.array([math.cos(ang[-1]), math.sin(ang[-1])]) if v == 'wall' else -np.array([math.cos(ang[0]), math.sin(ang[0])]); o = np.array([-tn[1], tn[0]]) * (1 if v == 'wall' else -1)
        look(Z + [*(e + tn * .10 + o * .08), .08], Z + [*(e - tn * .012), .030], 35, 11)
    s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    if v[:3] == 'r3_':                                         # the last picture: camera outside, 38 cm away, 6 cm high; r3_a .. closer and to the sides
        o = B['R3']; broken.show([o]); o.location = np.array(S['R3']['com']); f = np.array(geo.f_dir(0)); e = np.array(geo.e_dir(0)); g = e * .183
        ds, side, h, lens, fs, bd, sun = dict(r3_a=(.38, 0., .06, 50, 5.6, .0124, 50), r3_b=(.38, .10, .06, 50, 5.6, .045, 50), r3_c=(.14, .05, .035, 50, 8, .0124, 50), r3_d=(.10, .035, .02, 50, 8, .0124, 20), r3_e=(.20, -.12, .09, 40, 8, .0124, 50), r3_f=(.12, -.06, .06, 40, 8, .0124, 70))[v]
        sa = math.radians(sun); dd = Vector((*(-f * math.sin(sa) + e * math.cos(sa)), .5)); s.rotation_euler = dd.to_track_quat('Z', 'Y').to_euler(); p = g + e * ds - f * side; look((*p, h), (*(g - f * (.03 if ds > .3 else .008)), .024 if ds > .15 else .016), lens, fs); cam.data.dof.focus_distance = (Vector((*p, h)) - Vector((*(g - f * .012), .006))).length; ball((*(g - f * bd), .006), geo.PALETTE[0])
    if v == 'r3b': o = B['R3']; broken.show([o]); o.location = np.array(S['R3']['com']); c = np.array(geo.pol(.183, -.02)); look((c[0] + .20, c[1] - .22, .16), (c[0] + .02, c[1] + .03, .02), 40, 11)
    if v == 'holes': broken.show([B['WALL']]); broken.set_wall(B['WALL'], metal.rest_state()); c = np.array(geo.pol(.2045, math.radians(340))); look(Z + [c[0] * 1.45, c[1] * 1.45, .075], Z + [*c, .004], 40, 11)
    if v[:6] == 'wscrew': broken.show([B['WALL']]); broken.set_wall(B['WALL'], metal.rest_state()); c = np.array(geo.pol(.2045, math.radians(232.5))); look(Z + [c[0] * 1.32, c[1] * 1.32, .05 if v == 'wscrew' else -.045], Z + [*c, .004], 60, 11); s.rotation_euler = Vector((*(c * 4), .5 if v == 'wscrew' else -.5)).to_track_quat('Z', 'Y').to_euler()
    if v == 'rscrew': broken.show([B['R1']]); q = math.radians([x for x in metal.RAIL_SCREWS if 162 < x < 228][1]); c = np.array(geo.pol(.175, q)); look(Z + [*(c * 1.45), -.02], Z + [*c, .004], 60, 11); s.rotation_euler = Vector((*(c * 4), .2)).to_track_quat('Z', 'Y').to_euler()
    if v == 'rail0': broken.show([B['R1']]); c = np.array(geo.pol(.175, math.radians(228))); f = np.array(geo.f_dir(math.radians(228))); look(Z + [*(c * 1.35 + f * .09), .07], Z + [*c, .027], 40, 11)
    if v[:5] == 'crack':
        import crack; c = whole(); MO['M_lid'].data.shape_keys.key_blocks['bow'].value = .003; bpy.context.view_layer.update(); crack.set_run(c, dict(crack1=.36, crack2=1., crack3=1., crack4=.7)[v]); print('CRACK bow', c.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys is None, c.data.shape_keys.key_blocks['bow'].value)
        for i in range(260): a, q = rng.uniform(0, 6.28), .165 * rng.uniform(0, 1) ** .5; ball(Z + [q * math.cos(a), q * math.sin(a), .006 + .0119 * rng.integers(0, 4)], geo.PALETTE[1 + i % 13])
        if v == 'crack3': look(Z + [.07, -.24, .20], Z + [0, -.06, .07], 45, 11)
        elif v == 'crack4': look(Z + [.10, -.16, .14], Z + [.0, -.03, .07], 50, 8)
        else: look(Z + [.12, -.42, .30], Z + [0, -.01, .06], 40, 11)
    if v == 'bolts': 
        broken.show([B['B_00h'], B['B_00n']]); B['B_00h'].location = Z + [0, 0, .02]; B['B_00h'].rotation_quaternion = Quaternion((1, .3, 0), 2.0); B['B_00n'].location = Z + [.022, 0, .02]; B['B_00n'].rotation_quaternion = Quaternion((1, 0, .2), .75); look(Z + [.011, -.075, .045], Z + [.011, 0, .02], 45, 16)
    if v in ('arm', 'arm0'): broken.show([B['ARM']]); B['ARM'].data.shape_keys.key_blocks['bent'].value = 1. if v == 'arm' else 0.; look(Z + [.30, -.12, .16], Z + [.01, -.09, .05], 35, 11)
    if v == 'all': broken.show([o for n, o in B.items() if n[:2] != 'GC']); broken.set_wall(B['WALL'], metal.rest_state()); look(Z + [.35, -.55, .42], Z + [0, -.02, 0], 45)
    if v == 'rails': broken.show([B['R0'], B['R1']]); c = np.array(geo.pol(.175, math.radians(160))); B['R1'].location = Z + S['R1']['com'] + [.0, .012, 0]; look(Z + [c[0] * 1.5, c[1] * 1.5 - .02, .08], Z + [*c, .027], 45, 11)
    if v in ('edge', 'edge2'):
        n = [b for b in big if max(np.ptp(np.array(S[b]['prisms'][0]['poly']), axis=0)) > .06][0 if v == 'edge' else 3]; o = B[n]; broken.show([o]); o.location = Z + [0, 0, .2]; o.rotation_quaternion = Quaternion((1, 0, 0), math.radians(20 if v == 'edge' else -25)) @ Quaternion((0, 0, 1), .9); look(Z + [.03, -.105, .225], Z + [.0, -.02, .20], 45, 11)
        for i in range(46): p = rng.uniform([-.10, .05, .10], [.10, .18, .30]); ball(Z + p, geo.PALETTE[1 + i % 13])
    if v[:4] == 'swap':
        c = whole(); c.hide_render = True; MO['M_lid'].hide_render = v == 'swap1'; MO['M_lid'].data.shape_keys.key_blocks['bow'].value = 0.; broken.show([B[n] for n in lid], v == 'swap1'); look(Z + [.05, -.26, .26], Z + [.01, -.03, .06], 40, 11); rr = np.random.default_rng(9)
        for i in range(260): a, q = rr.uniform(0, 6.28), .165 * rr.uniform(0, 1) ** .5; ball(Z + [q * math.cos(a), q * math.sin(a), .006 + .0119 * rr.integers(0, 4)], geo.PALETTE[1 + i % 13])
    if v[:2] == 'e_':
        _, i, q = v.split('_'); th = math.radians(int(q)); g = {160: 1, 230: 1, 305: 1}[int(q)] * (1 if (i, q) in (('0', '160'), ('1', '230'), ('2', '305')) else -1); c = np.array(geo.pol(.175, th)); f = np.array(geo.f_dir(th)) * g; broken.show([B['R' + i]]); x = f * .10 + c / .175 * .10; look(Z + [*(c + x), .055], Z + [*(c - f * .010), .026], 45, 11); s.rotation_euler = Vector((*(c / .175 * .8 + f * .5), .5)).to_track_quat('Z', 'Y').to_euler()
    if v == 'slats':
        n = [k for k in B if k[:2] == 'S_']; broken.show([B[k] for k in B if k[:2] in ('S_', 'R0', 'R1', 'R2', 'R3')]); c = np.mean([S[k]['com'] for k in n], 0); look(Z + [c[0] * 2.4, c[1] * 2.4, .10], Z + [c[0], c[1], .027], 40, 11)
    if v == 'crumbs':
        for i, n in enumerate(k for k in B if k[:2] == 'GC'): broken.show([B[n]]); B[n].location = Z + [(i % 6 - 2.5) * .005, (i // 6) * .006, .2]; B[n].scale = [1.5 + i % 4] * 3
        look(Z + [0, -.06, .225], Z + [0, .002, .2], 50, 16)
    if v == 'key':
        F = 1800; N = [n for n in B if n in S]; x0 = np.array([np.array(S[n]['com']) + Z for n in N]); tt = np.arange(F)[:, None, None] / F; x = x0 + tt * x0 * [1, 1, 0]; q = np.zeros((F, len(N), 4)); an = np.arange(F)[:, None] * .02 + np.arange(len(N)); q[..., 0] = np.cos(an / 2); q[..., 3] = np.sin(an / 2); q[::7] *= -1; t = time.time(); print('KEYED', broken.key_pieces(B, dict(names=np.array(N), x=x, q=q), 100), '%.1f s' % (time.time() - t))
        err = 0
        for f in (100, 777, 1899): sc.frame_set(f); err = max(err, max((B[n].matrix_world.translation - Vector(x[f - 100, i])).length for i, n in enumerate(N)))
        sc.frame_set(500, subframe=.5); i = 40; e2 = (B[N[i]].matrix_world.translation - Vector((x[400, i] + x[401, i]) / 2)).length; sc.frame_set(99); h0 = all(B[n].hide_render for n in N); sc.frame_set(100); print('KEY place error', err, 'half frame', e2, 'hidden before', h0, 'shown at start', not any(B[n].hide_render for n in N))
        broken.show([B['WALL']]); s0 = metal.rest_state(); s1 = s0.copy(); s1[:, 0] += .01; t = time.time(); broken.set_wall(B['WALL'], (s0 + s1) / 2, s0, s1, 300); print('WALL set %.2f s' % (time.time() - t)); dg = bpy.context.evaluated_depsgraph_get(); out = []
        for sb in (-.25, 0, .25): sc.frame_set(300 + math.floor(sb), subframe=sb % 1); out.append(B['WALL'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices[5000].co.x)
        print('WALL shutter steps mm', np.round(np.diff(out) * 1e3, 3)); continue
    os.makedirs(os.path.join(HERE, 'shots'), exist_ok=True); shoot(v)
import resource; print('MEM GB %.2f' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
