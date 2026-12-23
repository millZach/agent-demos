"""Test pictures with a stand-in machine: blender ... -P test.py -- views=front,low out=dir w=1280 s=64 q=film [flags]"""
import bpy, sys, math, os, time, random, resource
import numpy as np
from mathutils import Vector
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.dirname(H)]; import geo, workshop, look
A = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a); S = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
O = workshop.build(); workshop.colliders(); look.dust()
def standin():
    C = bpy.data.collections.new('Standin'); S.collection.children.link(C); z = geo.Z0; m = workshop.Mesh(); m.lathe([(r, a + z) for r, a in geo.WALL_PROFILE + geo.WALL_PROFILE[:1]], n=256); m.lathe([(r, a + z) for r, a in geo.BASE_PROFILE + geo.BASE_PROFILE[:1]], n=256)
    m.lathe([(geo.RAIL_R0, z), (geo.RAIL_R1, z), (geo.RAIL_R1, z + geo.RAIL_H), (geo.RAIL_R0, z + geo.RAIL_H), (geo.RAIL_R0, z)], n=256); br = workshop.mat_plain('S_brass', (.80, .58, .27), .28, 1., .5, .12, 60.); m.obj('S_brass', br, C, .0008)
    m = workshop.Mesh()
    for d in (90, 210, 330): a = math.radians(d); m.tube([(.205 * math.cos(a), .205 * math.sin(a), z - .024), (.27 * math.cos(a), .27 * math.sin(a), 0)], .009, 24)
    for k in range(12): a = geo.THETA_GATE + (k + .5) * math.pi / 6; m.tube([(geo.BOLT_CIRCLE * math.cos(a), geo.BOLT_CIRCLE * math.sin(a), z + .075), (geo.BOLT_CIRCLE * math.cos(a), geo.BOLT_CIRCLE * math.sin(a), z + .081)], .0065, 6)
    m.obj('S_steel', workshop.mat_plain('S_steel', (.55, .55, .56), .3, 1.), C, .0008)
    N = workshop.Nodes('S_glass'); lp = N.n('LightPath').outputs; f = N.math('MAXIMUM', lp['Is Shadow Ray'], lp['Is Diffuse Ray']); x = N.n('MixShader', {0: f, 1: N.n('BsdfGlass', {'IOR': 1.5, 'Color': (.93, .975, .96, 1), 'Roughness': 0.}).outputs[0], 2: N.n('BsdfTransparent', {'Color': (.86, .93, .90, 1)}).outputs[0]}); N.t.links.new(x.outputs[0], N.out.inputs[0])
    for r, a, b in ((geo.FLOOR_R, -geo.FLOOR_T, 0), (geo.LID_R, geo.DEPTH, geo.DEPTH + geo.LID_T)): m = workshop.Mesh(); m.lathe([(0, z + a), (r - .001, z + a), (r, z + a + .001), (r, z + b - .001), (r - .001, z + b), (0, z + b)], n=192); m.obj('S_glass', N.m, C)
    rg = random.Random(1); P = []
    while len(P) < 420:
        r, a = .165 * math.sqrt(rg.random()), rg.random() * 6.283; p = (r * math.cos(a), r * math.sin(a))
        if all(math.dist(p, q) > .0121 for q in P): P.append(p)
        else: 
            rg.random(); fails = getattr(standin, 'f', 0) + 1; standin.f = fails
            if fails > 60000: break
    hx = lambda h: [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)]
    for k, h in enumerate(geo.PALETTE[1:]):
        m = workshop.Mesh(); sph = [(.006 * math.sin(t), -.006 * math.cos(t)) for t in np.linspace(0, math.pi, 17)]; mt = workshop.mat_plain(f'S_ball{k}', hx(h), .12)
        for p in P[k::13]: m.lathe(sph, (*p, z + .006), 32)
        if k == 0: [m.lathe(sph, (.9 + i * .035, -1. + j * .05, .006), 32) for i, j in ((0, 0), (.6, .4), (-1.2, .9), (1.8, 1.4))]
        if k == 1: [m.lathe(sph, (.9 + i * .035, -1. + j * .05, .006), 32) for i, j in ((.5, 1.3), (-.6, 2.2), (-2.4, 1.6), (1.4, 3))]
        m.obj(f'S_ball{k}', mt, C)
if not A.get('nomachine'): standin()
W = int(A.get('w', 1280)); look.setup(S, W, W * 9 // 16, int(A.get('s', 64)), A.get('q', 'film'))
V = dict(front=((0, -3.4, 1.7), (0, 0, 1.0), 24, 3.4, 8), low=((1.3, -1.1, .35), (-1.6, .7, 1.75), 24, 2.2, 5.6), back=((.35, 1.5, 1.35), (0, -.4, .95), 26, 1.5, 4), up=((.04, -.05, .30), (0, 0, .95), 20, .66, 5.6), concrete=((.9, -1.4, .06), (.9, -.9, .012), 40, .40, 8),
         over=((1.05, -1.55, 1.75), (-.1, .1, .92), 28, 1.9, 4), under=((.05, -.06, .785), (-.42, .30, 1.16), 20, .17, 5.6), last=((.9, -1.24, .06), (.9, -.95, .012), 40, .26, 8), beam=((-.9, -1.5, 1.25), (.1, 0, .98), 40, 1.7, 2.8), bench=((-1.0, -1.2, 1.5), (2.2, 4.0, 1.0), 28, 5, 5.6), right=((-1.5, .5, 1.3), (5, -.6, 1.6), 24, 4, 5.6), stool=((1.2, -1.2, .7), (2.2, -1.9, .25), 28, 1.3, 5.6), rope=((-1.1, -1.2, .7), (-2.1, -1.8, .05), 35, 1.3, 5.6), ceil=((1.2, .9, .35), (-.5, -.3, 4.), 20, 3, 5.6), centre=((1.2, .5, 1.1), (0, 0, .97), 60, 1.25, 4))
cd = bpy.data.cameras.new('T'); cam = bpy.data.objects.new('T', cd); S.collection.objects.link(cam); S.camera = cam; os.makedirs(A.get('out', H + '/r'), exist_ok=True); cd.clip_start = .005; cd.sensor_width = 36
S.frame_set(int(A.get('f', 100)))
for kv in filter(None, A.get('set', '').split(';')): k, v = kv.split(':'); exec(f'S.cycles.{k} = {v}')
def shoot(n, tag=''):
    p, t, lens, foc, fst = V[n]; cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.dof.use_dof = True; cd.dof.focus_distance = foc; cd.dof.aperture_fstop = fst; cd.dof.aperture_blades = 7
    fmt = A.get('fmt', 'JPEG'); S.render.image_settings.file_format = fmt; S.render.image_settings.quality = 84; S.render.filepath = f"{A.get('out', H + '/r')}/{A.get('pre', '')}{n}{tag}.{'png' if fmt == 'PNG' else 'jpg'}"; t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f'TEST {n}{tag} {time.time() - t0:.1f} s  {S.cycles.samples} samples {W} wide, memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB', flush=True)
for n in filter(None, A['views'].split(',')):
    if 'sweep' not in A: shoot(n); continue
    shoot(n, '_warm')       # the first picture also loads the scene onto the card; not counted
    for k in A['sweep'].split(','): S.cycles.samples = int(k); S.cycles.adaptive_min_samples = min(24, int(k)); shoot(n, f'_s{k}')
