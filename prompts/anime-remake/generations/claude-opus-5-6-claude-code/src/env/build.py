"""build.py -- : builds the whole world, bakes its light into the points, writes share/env.blend"""
import bpy, bmesh, sys, os, math, time
import numpy as np
sys.path.insert(0, '/root/work/anime/src'); sys.path.insert(0, '/root/work/anime/env')
import look, geo, mats
from mathutils import Vector, Matrix
t0 = time.time(); say = lambda *a: print(*a, f'{time.time() - t0:.0f}s', flush=True)
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
s = look.setup(res=(640, 360), spp=48); sc = s.collection
col = bpy.data.collections.new('ENV'); sc.children.link(col)
sub = {}
for n in ('sky', 'moon', 'skeleton', 'islands', 'lake'): c = bpy.data.collections.new('ENV_' + n); col.children.link(c); sub[n] = c
M = mats.world_mats()
import glob
sk, isl, mo = [], [], []; e = None
PH = {'bone': 'bone', 'horn': 'horn', 'moss': 'moss', 'rock': 'rock', 'grass': 'grass', 'trunk': 'trunk', 'moon': 'moon'}
for f in sorted(glob.glob('/root/work/anime/tmp/env/geo/*.blend')):
    with bpy.data.libraries.load(f) as (a, d): d.objects = a.objects
    k = os.path.basename(f)[:3]; grp = dict(ske='skeleton', isl='islands', moo='moon')[k]
    for o in d.objects:
        sub[grp].objects.link(o)
        if o.type == 'EMPTY': e = o; continue
        nm = o.data.materials[0].name.split('.')[0][2:]; o.data.materials[0] = M[nm]; dict(ske=sk, isl=isl, moo=mo)[k].append(o)
for m in list(bpy.data.materials):
    if m.name.startswith('P_'): bpy.data.materials.remove(m)
def join(obs, name):
    if not obs: return []
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs[0].name = name; return [obs[0]]
kind = lambda o: o.data.materials[0].name
far = [o for o in isl if 'far' in o.name]; near = [o for o in isl if 'far' not in o.name]; isl = []
for g, n in ((near, 'islands'), (far, 'islands_far')):
    gg = {k: [o for o in g if kind(o) == k] for k in ('E_rock', 'E_grass', 'E_trunk')}
    for k in gg: isl += join(gg[k], f'{n}_{k[2:]}')
rb = [o for o in mo if o.name.startswith('moon_r')]
for o in rb: o.data = o.data.copy()
mo = [o for o in mo if o not in rb]; mo += join(rb, 'moon_rubble')
for o in isl: o.data.shade_flat() if hasattr(o.data, 'shade_flat') else None
say('loaded', len(sk), len(isl), len(mo), sum(len(o.data.vertices) for o in sk + isl + mo))
# ---- light bake: R = low sun, G = sky, B = lake and horizon
white = bpy.data.materials.new('bakew'); white.use_nodes = True; bs = white.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value = (.8, .8, .8, 1); bs.inputs['Roughness'].default_value = 1; bs.inputs['Specular IOR Level'].default_value = 0
def light(d, col, e, ang):
    l = bpy.data.lights.new('b', 'SUN'); l.color = col; l.energy = e; l.angle = ang; o = bpy.data.objects.new('b', l); sc.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); return o
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; t = look.NT(w.node_tree); x = t.n('ShaderNodeSeparateXYZ'); tc = t.n('ShaderNodeTexCoord'); t.l(tc.outputs['Generated'], x.inputs[0])
up = t.step(x.outputs[2], .25, .5); dn = t.m('SUBTRACT', 1.0, t.step(x.outputs[2], .0, .35)); cb = t.n('ShaderNodeCombineColor'); t.l(up, cb.inputs[1]); t.l(dn, cb.inputs[2]); t.l(cb.outputs[0], w.node_tree.nodes['Background'].inputs[0])
s.cycles.diffuse_bounces = 1; s.cycles.max_bounces = 2; s.cycles.samples = 64; s.cycles.use_adaptive_sampling = False
def bake(obs, hide):
    for o in hide: o.hide_render = True
    bpy.ops.object.select_all(action='DESELECT'); keep = {}; seen = set()
    for o in obs:
        if o.data.name in seen: continue
        seen.add(o.data.name); a = o.data.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT' if o.data.polygons[0].use_smooth else 'CORNER'); o.data.color_attributes.active_color = a
        keep[o] = [m for m in o.data.materials]; o.data.materials.clear(); o.data.materials.append(white); o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.bake(type='COMBINED', pass_filter={'DIRECT', 'INDIRECT', 'DIFFUSE', 'EMIT'}, target='VERTEX_COLORS')
    for o, ms in keep.items():
        o.data.materials.clear(); [o.data.materials.append(m) for m in ms]
    for o in hide: o.hide_render = False
L = light((-.12, 1, .10), (1, 0, 0), 4.2, .06)
bake(sk + isl, mo) if sk + isl else None; say('baked world'); bpy.data.objects.remove(L)
L = light((-.62, -.62, -.30), (1, 0, 0), 3.6, .02); bake(mo, sk + isl) if mo else None; say('baked moon'); bpy.data.objects.remove(L)
for o in ([*sk[:3], *isl[:1], *mo[:1]]):
    a = o.data.color_attributes['bk']; v = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', v); v = v.reshape(-1, 4); print(o.name, len(v), [[round(float(q), 2) for q in np.percentile(v[:, k], (5, 50, 95))] for k in range(3)])
bpy.data.materials.remove(white)
# faces that no light ever reaches (columns standing against columns) go away
for o in isl:
    me = o.data; a = me.color_attributes['bk']; v = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', v); mx = v.reshape(-1, 4)[:, :3].max(1)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); dark = np.maximum.reduceat(mx, ls) < .004
    n0 = len(dark); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(dark)[0]], context='FACES'); bm.to_mesh(me); bm.free(); print(o.name, n0, '->', len(me.polygons))
# ---- sky domes, sun, lake
def ball(name, R, mat, seg=96):
    V, F = [], []; n = seg // 2
    for i in range(n + 1):
        th = -math.radians(6) + (math.pi / 2 + math.radians(6)) * i / n
        for j in range(seg): V.append((R * math.cos(th) * math.cos(2 * math.pi * j / seg), R * math.cos(th) * math.sin(2 * math.pi * j / seg), R * math.sin(th)))
    for i in range(n):
        for j in range(seg): F.append((i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j))
    return geo.obj(name, V, F, mat, True, sub['sky'])
ball('sky_base', 9000, mats.dome_mat('E_sky_base', 'base', False)); ball('sky_far', 7000, mats.dome_mat('E_sky_far', 'far')); ball('sky_near', 6500, mats.dome_mat('E_sky_near', 'near'))
D = 8000; se = math.radians(mats.SUN_EL); r = D * math.tan(math.radians(1.12)); a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
so = geo.obj('sun_disc', np.stack([np.cos(a) * r, 0 * a, np.sin(a) * r], 1), [tuple(range(96))], mats.sun_mat(), False, sub['sky']); so.location = (0, D * math.cos(se), D * math.sin(se)); so.rotation_euler = (se, 0, 0)
sys.path.insert(0, '/root/work/anime/env'); import env as E
if e: E.place_moon(e, 7.5, 14.8, 5.0)
a = np.linspace(0, 2 * math.pi, 128, endpoint=False); lk = geo.obj('lake', np.stack([np.cos(a) * 6000, np.sin(a) * 6000, 0 * a], 1), [tuple(range(128))], mats.lake_mat(), False, sub['lake'])
import life; life.build(col, geo)
for o in list(bpy.data.objects):
    if o.name not in {q.name for q in col.all_objects}: bpy.data.objects.remove(o)
O = '/root/work/anime/share/env.blend'; bpy.data.libraries.write(O + '.tmp', {col}, compress=False, fake_user=True); os.replace(O + '.tmp', O); say('SAVED', os.path.getsize(O) // 1000000, 'MB')
