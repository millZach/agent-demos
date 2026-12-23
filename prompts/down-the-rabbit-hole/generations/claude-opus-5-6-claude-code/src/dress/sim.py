"""Blender cloth simulation of the three skirt layers (one cloth object, self collision keeps the layers apart).
bl sim.py out.npy [--frames 900] [--warm 90] [--behave billow] [--q 6] [--coarse 1.0] [--every 1]
Writes float32 [frames, verts, 3] (plus out.json with the layer ranges).
"""
import bpy, sys, os, json, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from mathutils import Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
opt = lambda n, d: type(d)(argv[argv.index(n) + 1]) if n in argv else d
OUT = argv[0]; NF = opt('--frames', 900); WARM = opt('--warm', 90); BEH = opt('--behave', 'billow'); Q = opt('--q', 6)
CO = opt('--coarse', 1.0); P0 = opt('--press', 1.0); GR = opt('--grav', 1.0); TU = opt('--turb', 1.0); TS = opt('--ts', 1.0)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C.BEH = BEH; sc = bpy.context.scene; sc.render.fps = 60
F0 = 1; sc.frame_start = F0; sc.frame_end = WARM + NF
for d in C.LAYERS.values():
    d['nu'] = int(d['nu'] * CO); d['nv'] = int(d['nv'] * CO)


SK = opt('--skip', 1)      # film frames per simulated frame; the cloth clock runs SK times faster and the gaps are filled by a cubic
def t_of(f): return (f - F0 - WARM) * SK / 60.0


def mesh(name, V, F, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata(V.tolist(), [], F.tolist() if hasattr(F, 'tolist') else F); m.update()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o


def loft(rings):
    n = len(rings[0]); V = np.concatenate(rings + [rings[0].mean(0)[None], rings[-1].mean(0)[None]])
    F = []
    for j in range(len(rings) - 1):
        for i in range(n): F.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    a = len(rings) * n
    for i in range(n): F.append((a, i, (i + 1) % n)); F.append((a + 1, (len(rings) - 1) * n + (i + 1) % n, (len(rings) - 1) * n + i))
    return V, F


def collider(o, thick):
    md = o.modifiers.new('col', 'COLLISION'); o.collision.thickness_outer = thick; o.collision.thickness_inner = 0.02
    o.collision.damping = 0.5; o.collision.cloth_friction = 3


an = np.linspace(0, 2 * np.pi, 28, endpoint=False)
rings = [np.stack([a * np.sin(an), y - b * np.cos(an), np.full(28, z)], -1) for z, a, b, y in C.TORSO]
o = mesh('torso', *loft(rings)); collider(o, 0.003)


def capsule(L, r0, r1, dome0=True):
    rs = []
    for t in np.linspace(-90, 0, 5)[1:]: rs.append((r0 * math.cos(math.radians(t)), -r0 * math.sin(math.radians(t))))
    for t in np.linspace(0, 1, 8)[1:]: rs.append((r0 + (r1 - r0) * t, -L * t))
    for t in np.linspace(0, 90, 5)[1:-1]: rs.append((r1 * math.cos(math.radians(t)), -L - r1 * math.sin(math.radians(t))))
    return loft([np.stack([r * np.sin(an), -r * np.cos(an), np.full(28, z)], -1) for r, z in rs])


for s in 'LR':
    for k, (L, r0, r1) in enumerate(((C.THIGH, 0.062, 0.045), (C.SHIN, 0.045, 0.034))):
        o = mesh('leg%s%d' % (s, k), *capsule(L, r0, r1)); collider(o, 0.003)
        o.rotation_mode = 'QUATERNION'
        pq = None
        for f in range(F0, sc.frame_end + 1, 3):
            M = Matrix(C.leg_frames(s, t_of(f))[k].tolist()); o.location = M.to_translation(); q = M.to_quaternion()
            if pq and q.dot(pq) < 0: q.negate()
            pq = q.copy(); o.rotation_quaternion = q
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

# cloth
VS, RS, FS, rng, pin, prs, base = [], [], [], {}, [], [], 0
for name in C.SIM:
    d = C.LAYERS[name]; P = C.start_shape(name); R = C.rest_shape(name); nv, nu = P.shape[:2]
    VS.append(P.reshape(-1, 3)); RS.append(R.reshape(-1, 3)); FS.append(C.grid_faces(nu, nv, d['span'] >= 1, base))
    pin += [base + i for i in range(nu)]
    u, v, closed = C.layer_uv(d); phi = u * 2 * np.pi if closed else (u - 0.5) * 2 * np.pi * d['span']
    fr = C.smooth(np.cos(phi), 0.1, 0.95)
    share = {'petti': 1.0, 'skirt': 0.57, 'apron': 0.22}[name]
    prs.append(((1 - (0.93 if name == 'skirt' else 0.70) * fr)[None] * (1 - (1.0 if name == 'apron' else 0.85) * v[:, None] ** (0.8 if name == 'apron' else 1.5)) * share).ravel())
    rng[name] = [base, nv, nu]; base += nu * nv
V = np.concatenate(VS); R = np.concatenate(RS); F = np.concatenate(FS); prs = np.concatenate(prs)
o = mesh('cloth', V, F)
o.shape_key_add(name='Basis'); k = o.shape_key_add(name='Rest'); k.data.foreach_set('co', R.astype('f').ravel()); k.value = 0
g = o.vertex_groups.new(name='pin'); g.add(pin, 1.0, 'REPLACE')
g2 = o.vertex_groups.new(name='prs')
for w in np.unique(np.round(prs, 2)):
    g2.add(np.where(np.round(prs, 2) == w)[0].tolist(), float(w), 'REPLACE')
g3 = o.vertex_groups.new(name='starch')
for nm in ('petti',):
    a, nv, nu = rng[nm]; g3.add(list(range(a, a + nv * nu)), 1.0, 'REPLACE')
md = o.modifiers.new('cloth', 'CLOTH'); s = md.settings; c = md.collision_settings
s.quality = Q; s.time_scale = TS * SK
edge = 0.00835 / CO
s.mass = 0.18 * edge ** 2 * 1.0   # 180 g/m2 cotton, kilograms per vertex
s.air_damping = 1.0
s.tension_stiffness = s.compression_stiffness = 6; s.shear_stiffness = 2; s.bending_stiffness = opt('--bend', 0.40); s.bending_stiffness_max = opt('--bendmax', 0.9); s.vertex_group_bending = 'starch'
s.tension_damping = s.compression_damping = 8; s.shear_damping = 6; s.bending_damping = 0.4
s.vertex_group_mass = 'pin'; s.rest_shape_key = k
s.use_pressure = True; s.vertex_group_pressure = 'prs'
c.use_collision = True; c.distance_min = 0.003; c.collision_quality = opt('--cq', 3)
c.use_self_collision = bool(opt('--self', 1)); c.self_distance_min = 0.0035; c.self_friction = 2; c.self_impulse_clamp = 0
md.point_cache.frame_start = F0; md.point_cache.frame_end = sc.frame_end

sc.gravity = (0, 0, -9.81 * 0.35 * GR)
WGT = 0.18 * 9.81 * 0.35      # cloth weight per m2 (N) for scaling the pressure


def press(f):
    t = t_of(f); w = 2 * math.pi / C.LOOP
    a = 1 + 0.20 * math.sin(w * t) + 0.10 * math.sin(2 * w * t + 1.1)
    if f < F0 + 40 / SK: a *= 0.6 + 0.4 * (f - F0) * SK / 40
    return a * P0 * WGT  # lift and weight balance near P0 = 0.35


def weight(t):
    """how heavy the cloth feels, 1 = billow; 2.85 = the real thing"""
    if BEH != 'fall': return 1.0
    e = lambda a, b: float(C.smooth(np.array(t), a, b))
    return (1 - .84 * e(0, 1.7) + .84 * e(C.T_DROP, C.T_DROP + .2)) + e(C.T_LAND - .05, C.T_LAND + .05) * 1.85 + 3.0 * math.exp(-((t - C.T_LAND - .06) / .05) ** 2)


def lift(t):
    if BEH != 'fall': return 1.0
    e = lambda a, b: float(C.smooth(np.array(t), a, b)); w = 1 - .84 * e(0, 1.7) + .84 * e(C.T_DROP, C.T_DROP + .2)
    r = 1 + .22 * e(0, 1.7) + .40 * e(C.T_DROP, C.T_DROP + .15) - .45 * e(C.T_DROP + .4, C.T_DROP + 1.3)
    return w * r * (1 - e(C.T_LAND - .12, C.T_LAND + .06))


if BEH == 'fall':       # the leaf heap comes up to meet her: a slope in her leaning frame, with gravity turned to match
    gp = mesh('ground', np.array([[-3, -3, 0], [3, -3, 0], [3, 3, 0], [-3, 3, 0]], float), np.array([[0, 1, 2, 3]])); collider(gp, 0.004); gp.collision.cloth_friction = 12
    gp.rotation_euler = (math.radians(45), 0, 0); U = np.array([0, -math.sqrt(.5), math.sqrt(.5)])
    for f in range(F0, sc.frame_end + 1):
        t = t_of(f); d = C.GROUND - 1.9 * max(0.0, C.T_LAND - t); gp.location = (U * max(d, -3.0)).tolist(); gp.keyframe_insert('location', frame=f)
        k = float(C.smooth(np.array(t), C.T_LAND - .5, C.T_LAND)); g = -U * k + np.array([0, 0, -1.]) * (1 - k); g /= np.linalg.norm(g); sc.gravity = (g * 9.81 * .35 * GR).tolist(); sc.keyframe_insert('gravity', frame=f)
if BEH != 'billow':
    for f in range(F0, sc.frame_end + 1):
        s.effector_weights.gravity = weight(t_of(f)); s.effector_weights.keyframe_insert('gravity', frame=f)
for f in range(F0, sc.frame_end + 1, 3 if BEH == 'billow' else 1):
    s.uniform_pressure_force = press(f) * lift(t_of(f)); s.keyframe_insert('uniform_pressure_force', frame=f)


def field(kind, name):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    bpy.context.view_layer.objects.active = e; e.select_set(True)
    bpy.ops.object.forcefield_toggle(); e.field.type = kind; e.select_set(False); return e


# rising air: soft wind with two moving eddies, so ripples travel up and round the hem
e = field('WIND', 'wind'); e.field.strength = 0.0
e1 = field('TURBULENCE', 'turb1'); e1.field.strength = 0.010 * TU; e1.field.size = 0.22; e1.field.flow = 0
e2 = field('TURBULENCE', 'turb2'); e2.field.strength = 0.006 * TU; e2.field.size = 0.09; e2.field.flow = 0
for f in (F0, sc.frame_end):
    t = t_of(f)
    e1.location = (0.05 * t, 0.03 * t, 0.16 * t); e2.location = (-0.04 * t, 0.05 * t, 0.22 * t); e2.rotation_euler = (0, 0, 0.12 * t)
    e1.rotation_euler = (0, 0, -0.10 * t)
    for e in (e1, e2): e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_euler', frame=f)
for e in (e1, e2):
    a = e.animation_data.action
    try: fcs = a.fcurves
    except AttributeError: fcs = a.layers[0].strips[0].channelbags[0].fcurves
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

print('verts', len(V), 'mass', s.mass, flush=True)
out = np.lib.format.open_memmap(OUT + '.part.npy', mode='w+', dtype='f4', shape=(NF, len(V), 3))
json.dump({'ranges': rng, 'warm': WARM, 'skip': SK, 'beh': BEH}, open(OUT.replace('.npy', '.json'), 'w'))
t0 = time.time(); buf = np.zeros(len(V) * 3, 'f')
for f in range(F0, sc.frame_end + 1):
    sc.frame_set(f)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); ev.data.vertices.foreach_get('co', buf)
    if f - F0 - WARM >= 0 and f - F0 - WARM < NF: out[f - F0 - WARM] = buf.reshape(-1, 3)
    if f % 10 == 1 or f == 5:
        out.flush()
        P = buf.reshape(-1, 3); a, nv, nu = rng['skirt']; h = P[a:a + nv * nu].reshape(nv, nu, 3)[-1]
        print(f, '%.1fs' % (time.time() - t0), 'hem z %.3f..%.3f front y %.3f back %.3f x %.3f' % (h[:, 2].min(), h[:, 2].max(), h[:, 1].min(), h[:, 1].max(), h[:, 0].max()), 'nan', int(np.isnan(buf).sum()), flush=True)
out.flush(); del out
os.replace(OUT + '.part.npy', OUT)
print('SIM DONE', OUT)
