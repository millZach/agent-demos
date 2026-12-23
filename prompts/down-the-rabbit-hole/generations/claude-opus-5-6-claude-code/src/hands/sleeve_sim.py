"""Cloth: a full tube is gathered into the cuff over a real arm shape, settles, then moves in rising air. bl sleeve_sim.py R|L [frames]"""
import bpy, sys, os, time, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sleeve as sl
W = '/root/work/alice/cache/hands/'; argv = sys.argv[sys.argv.index('--') + 1:]; side = argv[0]; last = int(argv[1]) if len(argv) > 1 else 130; t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.render.fps = 60; sc.frame_start = 1; sc.frame_end = last; t = sl.tube(side); v = t['v']; s = t['s']; cf = t['cuff']; n, m = t['shape']; T = np.tile(np.linspace(0, 2 * np.pi, m, endpoint=False), n)
r = np.random.default_rng(2 if side == 'R' else 3); k = 10.                                           # simulate ten times larger: steadier solver
rx = np.interp(s, sl.SS, sl.RX) * 1.06; rz = np.interp(s, sl.SS, sl.RZ) * 1.06; rx = np.maximum(rx, .0425); rz = np.maximum(rz, .0405)      # the flat pattern: nearly straight, wide at the gathers
rest = v.copy(); b = ~cf; rest[b, 0] = rx[b] * np.sin(T[b]); rest[b, 2] = rz[b] * np.cos(T[b]); rest[b, 1] = sl.Y0 - sl.CUFF - (s[b] - sl.CUFF) * 1.07
start = v.copy(); wob = sum(.0009 * np.cos(q * T + r.uniform(0, 6) + 30 * s * r.uniform(-1, 1)) for q in (3, 5, 9, 14, 21)); kk = sl.smst((s - sl.CUFF) / .012)
start[b, 0] = (rx + wob)[b] * np.sin(T[b]); start[b, 2] = (rz + wob)[b] * np.cos(T[b])
me = bpy.data.meshes.new('c'); me.from_pydata((start * k).tolist(), [], t['f'].tolist()); o = bpy.data.objects.new('c', me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o
o.shape_key_add(name='Basis'); a = o.shape_key_add(name='wide'); wide = start.copy(); cs = np.interp(s, [0, sl.CUFF], [1, 1]); wide[cf, 0] = .0425 * np.sin(T[cf]); wide[cf, 2] = .0405 * np.cos(T[cf]); a.data.foreach_set('co', (wide * k).astype(np.float32).ravel())
rs = o.shape_key_add(name='rest'); rs.data.foreach_set('co', (rest * k).astype(np.float32).ravel()); rs.value = 0
a.value = 1; a.keyframe_insert('value', frame=1); a.value = 0; a.keyframe_insert('value', frame=26)
g = o.vertex_groups.new(name='pin'); end = s > s.max() - .012; g.add(np.where(cf | end)[0].tolist(), 1., 'REPLACE')
c = o.modifiers.new('cloth', 'CLOTH'); S = c.settings; S.quality = 6; S.mass = .15; S.air_damping = 1.2; S.tension_stiffness = 12; S.compression_stiffness = 6; S.shear_stiffness = 4; S.bending_stiffness = .06; S.tension_damping = 4; S.compression_damping = 4; S.shear_damping = 4; S.bending_damping = .4
S.vertex_group_mass = 'pin'; S.rest_shape_key = rs; S.effector_weights.gravity = 1; c.collision_settings.use_collision = True; c.collision_settings.distance_min = .008; c.collision_settings.collision_quality = 2; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .008
c.point_cache.frame_start = 1; c.point_cache.frame_end = last
# the arm inside
q = np.linspace(-.02, .52, 40); ar = np.interp(q, [-.02, .0, .04, .15, .205, .26, .40, .52], [.0165, .0165, .0175, .0245, .0260, .0275, .0310, .034]); u = np.linspace(0, 2 * np.pi, 40, endpoint=False)
P = np.array([[x * 1.08 * math.sin(w), sl.Y0 - y, x * .95 * math.cos(w)] for y, x in zip(q, ar) for w in u]); i = np.arange(1600).reshape(40, 40); j = np.roll(i, -1, 1)
ma = bpy.data.meshes.new('a'); ma.from_pydata((P * k).tolist(), [], np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist()); ao = bpy.data.objects.new('a', ma); sc.collection.objects.link(ao); ao.modifiers.new('x', 'COLLISION'); ao.collision.thickness_outer = .02; ao.collision.cloth_friction = 12
sc.gravity = (0, 0, -9.81 * .9)
w = bpy.data.objects.new('w', None); sc.collection.objects.link(w); w.location = (0, -2, -6); bpy.context.view_layer.objects.active = w
with bpy.context.temp_override(object=w, active_object=w): bpy.ops.object.forcefield_toggle()
w.field.type = 'WIND'; w.field.strength = 0; w.field.noise = 2.5; w.field.keyframe_insert('strength', frame=40); w.field.strength = 26; w.field.keyframe_insert('strength', frame=58)
u2 = bpy.data.objects.new('t', None); sc.collection.objects.link(u2)
with bpy.context.temp_override(object=u2, active_object=u2): bpy.ops.object.forcefield_toggle()
u2.field.type = 'TURBULENCE'; u2.field.size = 1.1; u2.field.flow = 0; u2.field.strength = 0; u2.field.keyframe_insert('strength', frame=40); u2.field.strength = 26; u2.field.keyframe_insert('strength', frame=60); u2.location = (0, 0, 0); u2.keyframe_insert('location', frame=40); u2.location = (1.5, 2, 6); u2.keyframe_insert('location', frame=last)
G = []
for fr in range(1, last + 1):
    sc.frame_set(fr); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; x = np.empty(3 * len(v), np.float32); e.vertices.foreach_get('co', x); x = x.reshape(-1, 3) / k
    if fr % 26 == 0: print('frame', fr, 'max |x| %.3f' % np.abs(x[b][:, [0, 2]]).max(), '%.0f s' % (time.time() - t0), flush=True)
    if fr >= 66 and fr % 2 == 0: G.append(x)
G = np.array(G); mean = G.mean(0); D = (G - mean).reshape(len(G), -1); U, Z, Vt = np.linalg.svd(D, full_matrices=False); nk = 6; amp = Z[:nk] / math.sqrt(len(G)); base = G[np.argmin((D ** 2).sum(1))]
scale = np.abs(Vt[:nk]).max(1); keys = (Vt[:nk] / scale[:, None] * .004).reshape(nk, -1, 3); amp = amp * scale / .004      # one unit of a key moves its strongest point 4 mm
np.savez(W + 'sleeve_sim_%s.npz' % side, v=base, keys=keys.astype(np.float32), amp=amp, bent=np.zeros(1)); print('kept %.2f of the motion' % ((Z[:nk] ** 2).sum() / (Z ** 2).sum()), 'amp', np.round(amp, 2), '%.0f s' % (time.time() - t0))
