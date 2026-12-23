"""Builds the flower, its turntable and the studio, then renders frames. blender -b --factory-startup --python src/film.py -- --out out/x --frames 0,300 [--size 1920x1080] [--samples 96]"""
import argparse, math, os, sys, time
import bpy, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import timeline as TL
ap = argparse.ArgumentParser(); a = ap.add_argument
a('--out', required=True); a('--frames', default='0'); a('--size', default='1920x1080'); a('--samples', type=int, default=96); a('--seq', action='store_true'); a('--petals', type=int, default=420); a('--save', default=''); a('--view', default='Khronos PBR Neutral'); a('--exposure', type=float, default=.12); a('--fast', action='store_true'); a('--noise', type=float, default=.02)
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); PH = math.radians(TL.PHI); D = bpy.data; S = bpy.context.scene
for o in list(D.objects): D.objects.remove(o)
def lerp(x, keys):
    xs, ys = zip(*keys); return np.interp(x, xs, ys)
def sm(x, keys):
    """Smooth curve through keys (monotone cubic), so neighbouring petals always differ only a little."""
    xs = np.array([k[0] for k in keys], float); v = np.array([k[1] for k in keys], float); d = np.diff(v) / np.diff(xs); m = np.r_[d[0], np.where(d[:-1] * d[1:] <= 0, 0, 2 * d[:-1] * d[1:] / np.where(np.abs(d[:-1] + d[1:]) < 1e-9, 1, d[:-1] + d[1:])), d[-1]]
    k = np.clip(np.searchsorted(xs, x, 'right') - 1, 0, len(xs) - 2); h = xs[k + 1] - xs[k]; t = (x - xs[k]) / h
    return (2*t**3 - 3*t**2 + 1) * v[k] + (t**3 - 2*t**2 + t) * h * m[k] + (-2*t**3 + 3*t**2) * v[k + 1] + (t**3 - t**2) * h * m[k + 1]
# ---------- the flower: every petal is the same shape at a different age (0 = bud in the middle, 1 = tucked away underneath)
def flower(NP):
    i = np.arange(NP) + .5; age = i / NP; th = i * PH
    psi = np.radians(sm(age, [(0, 0), (.12, 17), (.4, 47), (.75, 84), (1, 118)])); br, bz = .80 * np.sin(psi), .10 + .50 * np.cos(psi)
    wave = np.sin(2 * np.pi * (age * 3.0 + .1)) * sm(age, [(0, 0), (.15, .4), (.4, 1), (.8, 1), (1, 0)])
    pitch = np.radians(sm(age, [(0, -34), (.1, -14), (.3, 20), (.5, 46), (.65, 62), (.82, 78), (1, 96)]) + 1.2 * wave)      # from straight up
    curl = np.radians(sm(age, [(0, -30), (.15, -38), (.4, -10), (.65, 24), (.85, 29), (1, 26)]) + 3.5 * wave)
    ln = sm(age, [(0, .10), (.08, .24), (.25, .52), (.5, .86), (.75, 1.06), (.9, .80), (1, .05)]); wd = ln * sm(age, [(0, .30), (.3, .27), (.7, .25), (1, .27)])
    gild = np.clip(.5 + .75 * np.sin(2 * np.pi * (age * 3.0 - .22)), 0, 1) * sm(age, [(0, 0), (.16, 0), (.34, 1), (1, 1)])
    nu, nv = 19, 42; u = np.linspace(-1, 1, nu); v = 1 - (1 - np.linspace(0, 1, nv)) ** 1.55; U, V = np.meshgrid(u, v)                            # nv x nu
    shape = np.maximum((np.sin(np.pi * np.clip(v, 0, 1) ** .80) ** .66) * (1 - .10 * v), .24 * (v < .3)); shape = np.maximum(shape, .002)
    thick = (.030 * (1 - .55 * v)[:, None]) * (1 - .80 * U ** 4) * np.minimum(1, (1 - V) * 7 + .22)
    rib = .010 * np.cos(np.pi * 5 * U) * np.sin(np.pi * np.clip(V * 1.02, 0, 1)) ** .8 * (1 - U ** 4)
    P = np.zeros((NP, 2, nv, nu, 3), 'f4')
    for k in range(NP):
        ang = pitch[k] + curl[k] * v ** 1.6; seg = ln[k] * np.diff(v); mid = (ang[1:] + ang[:-1]) / 2
        cr = br[k] + np.r_[0, np.cumsum(np.sin(mid) * seg)]; cz = bz[k] + np.r_[0, np.cumsum(np.cos(mid) * seg)]
        nr, nz = -np.cos(ang), np.sin(ang)                                                  # normal on the inner (upper) face
        w = wd[k] * shape; cup = (.52 - .22 * v)[:, None] * w[:, None] * (U ** 2) - .06 * ln[k] * np.exp(-((V - 1) / .16) ** 2) * 0
        for side in (0, 1):
            off = cup + ln[k] * (rib * (1 if side == 0 else .6) + (thick if side == 0 else -thick) * .5)
            r = cr[:, None] + nr[:, None] * off; z = cz[:, None] + nz[:, None] * off; y = w[:, None] * U
            P[k, side, ..., 0] = r * np.cos(th[k]) - y * np.sin(th[k]); P[k, side, ..., 1] = r * np.sin(th[k]) + y * np.cos(th[k]); P[k, side, ..., 2] = z
    q = np.arange(nv * nu).reshape(nv, nu); f0 = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4); M = nv * nu
    loop = np.concatenate([q[0, :], q[1:, -1], q[-1, -2::-1], q[-2:0:-1, 0]]); nx = np.roll(loop, -1); rim = np.stack([loop, loop + M, nx + M, nx], -1)
    F = np.concatenate([f0, f0[:, ::-1] + M, rim]); FA = (F[None] + (np.arange(NP) * 2 * M)[:, None, None]).reshape(-1, 4)
    me = D.meshes.new('flower'); me.vertices.add(NP * 2 * M); me.vertices.foreach_set('co', P.reshape(-1)); me.loops.add(FA.size); me.loops.foreach_set('vertex_index', FA.reshape(-1).astype('i4')); me.polygons.add(len(FA)); me.polygons.foreach_set('loop_start', np.arange(0, FA.size, 4, 'i4')); me.update(calc_edges=True); me.shade_smooth()
    def attr(name, arr): me.attributes.new(name, 'FLOAT', 'POINT').data.foreach_set('value', arr.astype('f4').reshape(-1))
    full = (NP, 2, nv, nu); attr('age', np.broadcast_to(age[:, None, None, None], full).copy()); attr('gild', np.broadcast_to(gild[:, None, None, None], full).copy()); attr('pv', np.broadcast_to(V[None, None], full).copy()); attr('pu', np.broadcast_to(U[None, None], full).copy())
    ob = D.objects.new('flower', me); S.collection.objects.link(ob); return ob
# ---------- materials
def mat(name):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']
def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k in n.bl_rna.properties: setattr(n, k, v)
        else: n.inputs[k].default_value = v
    return n
def math_(nt, op, x, y=0., z=0.):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for s, q in zip(n.inputs, (x, y, z)):
        if isinstance(q, (int, float)): s.default_value = q
        else: nt.links.new(q, s)
    return n.outputs[0]
def porcelain():
    m, nt, b = mat('porcelain'); L = nt.links.new
    at = {k: node(nt, 'ShaderNodeAttribute', attribute_name=k).outputs['Fac'] for k in ('age', 'gild', 'pv', 'pu')}
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements; e[0].position = .0; e[0].color = (.006, .022, .16, 1); e[1].position = .74; e[1].color = (.88, .86, .81, 1)
    for p, c in ((.12, (.006, .036, .30, 1)), (.27, (.018, .095, .50, 1)), (.43, (.13, .30, .66, 1)), (.58, (.55, .66, .78, 1))): x = e.new(p); x.color = c
    # colour pools toward the foot of each petal, the way glaze does
    t = math_(nt, 'ADD', at['age'], math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', at['pv'], .62), .30)); L(t, ramp.inputs['Fac'])
    edge = math_(nt, 'MULTIPLY', math_(nt, 'POWER', math_(nt, 'ABSOLUTE', at['pu']), 3.), .16)
    gl = math_(nt, 'SUBTRACT', math_(nt, 'ADD', at['pv'], edge), math_(nt, 'SUBTRACT', 1.17, math_(nt, 'MULTIPLY', at['gild'], .56))); mask = math_(nt, 'MULTIPLY', gl, 60.); mask = math_(nt, 'MINIMUM', math_(nt, 'MAXIMUM', mask, 0.), 1.)
    line = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', math_(nt, 'ABSOLUTE', at['pu']), .925), 40.); line = math_(nt, 'MINIMUM', math_(nt, 'MAXIMUM', line, 0.), 1.); la = math_(nt, 'MINIMUM', math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', at['age'], .10), 0.), 6.), 1.); lv = math_(nt, 'MINIMUM', math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', at['pv'], .46), 0.), 9.), 1.); mask = math_(nt, 'MAXIMUM', mask, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', line, la), lv))
    b.inputs['Roughness'].default_value = .27; b.inputs['Subsurface Weight'].default_value = .22; b.inputs['Subsurface Radius'].default_value = (1, .75, .55); b.inputs['Subsurface Scale'].default_value = .05; b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .08; 
    vn = math_(nt, 'POWER', math_(nt, 'ABSOLUTE', math_(nt, 'COSINE', math_(nt, 'MULTIPLY', at['pu'], math.pi * 4.5 ))), 46.); vf = math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', .86, at['pv']), 0.), 1.0); va = math_(nt, 'MINIMUM', math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', at['age'], .34), 0.), 5.), 1.)
    vm = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', vn, vf), va); cm = nt.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'; L(vm, cm.inputs['Factor']); L(ramp.outputs['Color'], cm.inputs[6]); cm.inputs[7].default_value = (.012, .06, .36, 1); L(cm.outputs[2], b.inputs['Base Color'])
    g = node(nt, 'ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (.93, .60, .24, 1); g.inputs['Metallic'].default_value = 1; g.inputs['Roughness'].default_value = .24
    mx = nt.nodes.new('ShaderNodeMixShader'); L(mask, mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface']); return m
def plain(name, col, rough, metal=0., coat=0.):
    m, nt, b = mat(name); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; return m
def lathe(name, prof, m, seg=288):
    pr = np.array(prof, float); th = np.linspace(0, 2 * np.pi, seg, endpoint=False); n = len(pr); co = np.stack([pr[:, 0][:, None] * np.cos(th), pr[:, 0][:, None] * np.sin(th), np.repeat(pr[:, 1][:, None], seg, 1)], -1).reshape(-1, 3)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
    me = D.meshes.new(name); me.from_pydata(co.tolist(), [], f); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35)); me.materials.append(m); o = D.objects.new(name, me); S.collection.objects.link(o); return o
fl = flower(A.petals); zs = np.empty(len(fl.data.vertices) * 3, 'f4'); fl.data.vertices.foreach_get('co', zs); LIFT = max(0., -.135 - float(zs[2::3].min())); fl.location.z = LIFT; print('DEVICE lift', round(LIFT, 3), 'lowest petal clears the disc by', round(float(zs[2::3].min()) + LIFT + .16, 3)); fl.data.materials.append(porcelain())
steel = plain('dark bronze', (.075, .058, .046), .30, 1.); brass = plain('brass', (.72, .47, .20), .26, 1.); stone = plain('stone', (.012, .012, .013), .55)
R = 2.12; disc = lathe('disc', [(0, -.16), (R - .34, -.16), (R - .33, -.15), (R - .32, -.16), (R - .02, -.16), (R, -.175), (R, -.27), (R - .02, -.285), (0, -.285)], steel)
# 144 equal marks: 137.5 degrees is exactly 55 of them, so the rim looks still while it is racing round
tv, tf = [], []
for k in range(144):
    c, s = math.cos(k * math.pi / 72), math.sin(k * math.pi / 72); o = len(tv)
    for z in (-.170, -.1575):
        for r, y in ((R - .20, -.006), (R - .05, -.006), (R - .05, .006), (R - .20, .006)): tv.append((r * c - y * s, r * s + y * c, z))
    tf += [(o+4, o+5, o+6, o+7), (o, o+1, o+5, o+4), (o+1, o+2, o+6, o+5), (o+2, o+3, o+7, o+6), (o+3, o, o+4, o+7)]
tm = D.meshes.new('marks'); tm.from_pydata(tv, [], tf); tm.materials.append(brass); ticks = D.objects.new('marks', tm); S.collection.objects.link(ticks)
stem = lathe('stem', [(.30, -.17), (.24, -.12), (.20, -.02), (.34, .06), (.60, .10)], D.materials['porcelain'] if False else plain('foot', (.80, .78, .73), .3, 0., .3))
heart = lathe('heart', [(0, .59), (.20, .57), (.42, .50), (.60, .385), (.73, .25), (.79, .10), (.76, -.04), (.60, -.13), (.24, -.17)], plain('heart', (.012, .045, .20), .35, 0., .3))
lathe('ring', [(R + .02, -.24), (R + .025, -.215), (R + .06, -.205), (R + .16, -.205), (R + .19, -.22), (R + .20, -.25), (R + .20, -.36)], brass)
lathe('plinth', [(0, -.30), (R + .1, -.30), (R + .60, -.30), (R + .66, -.315), (R + .68, -.35), (R + .68, -.62), (R + .64, -.66), (R + .52, -.68), (R + .52, -2.4), (0, -2.4)], stone)
lathe('band', [(R + .52, -.86), (R + .545, -.87), (R + .545, -.95), (R + .52, -.96)], brass)
floor = lathe('floor', [(0, -2.4), (9, -2.4), (12, -2.1), (15, -.6), (17, 3), (18, 8), (18, 14)], plain('backdrop', (.058, .052, .048), .85), 128)
# ---------- light: a dark studio, one big soft window, a warm rim and a cool edge
S.world = D.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .65, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .045
def area(name, loc, at, size, power, col):
    l = D.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col; o = D.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o); return o
area('key', (-4.6, .6, 5.2), (0, 0, .2), (3.6, 2.6), 760, (1, .93, .84)); area('rim', (5.0, 3.6, 2.3), (0, 0, .3), (1.0, 3.4), 420, (1, .80, .58)); area('fill', (1.6, -8.5, 4.6), (0, 0, .1), (9, 4.5), 1000, (.70, .82, 1)); area('back', (0, 9.5, .6), (0, 16, 2.4), (6, 2), 60, (.62, .74, 1))
# ---------- motion
heart.location.z = LIFT; stem.location.z = LIFT; spin = [fl, disc, ticks, stem, heart]
for o in spin:
    fc = None; o.rotation_euler = (0, 0, 0); o.keyframe_insert('rotation_euler', index=2, frame=0); act = o.animation_data.action
    fc = act.fcurve_ensure_for_datablock(o, 'rotation_euler', index=2) if hasattr(act, 'fcurve_ensure_for_datablock') else act.fcurves.find('rotation_euler', index=2)
    fr = np.arange(-1, TL.N + 2); val = np.radians(np.concatenate([[TL.ANGLE[-2] - TL.ANGLE[-1]], TL.ANGLE, [TL.ANGLE[-1] + TL.STEP[0]]])); fc.keyframe_points.clear(); fc.keyframe_points.add(len(fr)); fc.keyframe_points.foreach_set('co', np.stack([fr, val], 1).reshape(-1).astype('f4')); fc.keyframe_points.foreach_set('interpolation', np.full(len(fr), 1, 'i4')); fc.update()
    o.cycles.use_motion_blur = True; o.cycles.use_deform_motion = False; o.cycles.motion_steps = 6
cam = D.objects.new('cam', D.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 70; cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 0
def pose(k):
    c = {q: float(v[k % TL.N]) for q, v in TL.C.items()}; el, az = math.radians(c['el']), math.radians(c['az']); d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); at = Vector((math.sin(az) * c['sh'], -math.cos(az) * c['sh'], c['lz'] + LIFT * .85))
    f = -d; right = Vector((math.cos(az), math.sin(az), 0)); up = right.cross(f); cam.matrix_world = Matrix.Translation(at + d * c['di']) @ Matrix((right, up, -f)).transposed().to_4x4()
    # focus on the front of the dome where the look-at line meets it
    cam.data.dof.focus_distance = c['di'] - .34; cam.data.dof.aperture_fstop = c['fs'] * .30; S.render.use_motion_blur = bool(TL.SHUTTER[k % TL.N] > .004); S.render.motion_blur_shutter = max(.01, float(TL.SHUTTER[k % TL.N])); S.render.motion_blur_position = 'START'
# ---------- renderer
r = S.render; r.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); gp = [d for d in pr.devices if d.type == 'OPTIX']
for d in pr.devices: d.use = d.type == 'OPTIX'
if not gp: raise SystemExit('no graphics card')
print('DEVICE', [d.name for d in gp], 'faces', len(fl.data.polygons), flush=True)
c = S.cycles; c.device = 'GPU'; c.samples = A.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = A.noise; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.sample_clamp_indirect = 8; c.caustics_reflective = False; c.caustics_refractive = False
S.view_settings.view_transform = A.view; S.view_settings.look = 'None'; S.view_settings.exposure = A.exposure
W, H = map(int, A.size.split('x')); r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; r.image_settings.file_format = 'PNG'; r.fps = 60; r.use_persistent_data = A.fast; S.frame_start, S.frame_end = 0, TL.N
os.makedirs(A.out, exist_ok=True)
if A.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
for part in A.frames.split(','):
    lo, hi, st = (list(map(int, part.replace(':', '-').split('-'))) + [None, None])[:3]
    for k in range(lo, (hi if hi is not None else lo) + 1, st or 1):
        t = time.time(); S.frame_set(k); pose(k); c.seed = k; r.filepath = os.path.abspath(f'{A.out}/f{k:04d}.png'); bpy.ops.render.render(write_still=True); print(f'DONE {k} {time.time() - t:.1f}s', flush=True)
