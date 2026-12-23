"""RBT: builds assets/rabbit.blend, cache/rabbit/body.abc and assets/rabbit.json.   blg/bl src/rabbit/build.py -- [--test]   (--test: everything under the name rabbit_test)"""
import bpy, sys, os, json, struct, time
import numpy as np
R = '/root/work/alice'; sys.path.insert(0, R + '/src/rabbit')
from gait import *; import geo
from mathutils import Matrix, Quaternion
T0 = time.time(); argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; NAME = 'rabbit_test' if '--test' in argv else 'rabbit'; CACHE = f'{R}/cache/rabbit/' + ('test_body' if '--test' in argv else 'body')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; C = bpy.data.collections.new('RBT_rabbit'); sc.collection.children.link(C)


# ---------- materials ----------
class NT:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('ShaderNodeOutputMaterial'); s.b = s.n('ShaderNodeBsdfPrincipled')
    def n(s, k, **a):
        q = s.t.nodes.new(k)
        for i, v in a.items(): setattr(q, i, v)
        return q
    def l(s, a, b): s.t.links.new(a, b)
    def put(s, sock, v):
        if hasattr(v, 'is_output'): s.l(v, sock)
        else: sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and len(getattr(sock, 'default_value', (0,) * 3)) == 4 else v
    def set(s, **a):
        for k, v in a.items(): s.put(s.b.inputs[k.replace('_', ' ')], v)
    def attr(s, name='Col'): return s.n('ShaderNodeAttribute', attribute_name=name).outputs['Color']
    def mul(s, a, b): q = s.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); q.inputs[0].default_value = 1; s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def noise(s, sc_, det=3, co=None, r=.6): q = s.n('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc_; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = r; (s.l(co, q.inputs['Vector']) if co else 0); return q.outputs[0]
    def ramp(s, f, stops):
        q = s.n('ShaderNodeValToRGB'); s.l(f, q.inputs[0]); e = q.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = (*((c,) * 3 if isinstance(c, (int, float)) else c), 1)
        return q.outputs[0]
    def bump(s, h, st, d): q = s.n('ShaderNodeBump'); q.inputs['Strength'].default_value = st; q.inputs['Distance'].default_value = d; s.l(h, q.inputs['Height']); return q.outputs[0]
    def end(s, sh=None): s.l(sh or s.b.outputs[0], s.out.inputs[0]); return s.m
    def translucent(s, fac, col): t = s.n('ShaderNodeBsdfTranslucent'); s.put(t.inputs[0], col); x = s.n('ShaderNodeMixShader'); x.inputs[0].default_value = fac; s.l(s.b.outputs[0], x.inputs[1]); s.l(t.outputs[0], x.inputs[2]); return x.outputs[0]


def mats():
    o = {}
    m = NT('RBT_fur'); c = m.attr(); m.set(Base_Color=c, Roughness=.75, Specular_IOR_Level=.25, Sheen_Weight=.25, Sheen_Roughness=.5); o['RBT_fur'] = m.end(m.translucent(.35, c))
    m = NT('RBT_underfur'); m.set(Base_Color=m.mul(m.attr(), (.80, .74, .68)), Roughness=.95, Specular_IOR_Level=.1); o['RBT_underfur'] = m.end()
    m = NT('RBT_ear'); c = m.attr(); m.set(Base_Color=c, Roughness=.7, Specular_IOR_Level=.3); o['RBT_ear'] = m.end(m.translucent(.26, m.mul(c, (1., .50, .36))))
    def cloth(name, col, sheen, weave):
        m = NT(name); uv = m.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; c = m.mul(m.attr(), col); c = m.mul(c, m.ramp(m.noise(900, 2, uv), [(.3, .55), (.7, 1.5)])); c = m.mul(c, m.ramp(m.noise(38, 5, uv, .65), [(.30, .62), (.55, 1.), (.75, 1.55)])); w = m.n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL'); m.l(uv, w.inputs['Vector']); w.inputs['Scale'].default_value = weave; m.set(Base_Color=c, Roughness=.88, Specular_IOR_Level=.22, Sheen_Weight=sheen, Sheen_Roughness=.45, Normal=m.bump(w.outputs[0], .3, .0006)); m.b.inputs['Sheen Tint'].default_value = (.85, .78, .70, 1); return m.end()
    o['RBT_wool'] = cloth('RBT_wool', (.080, .060, .046), .16, 220); o['RBT_lining'] = cloth('RBT_lining', (.10, .060, .040), .05, 300); o['RBT_waistcoat'] = cloth('RBT_waistcoat', (.23, .145, .055), .10, 160); o['RBT_linen'] = cloth('RBT_linen', (1., 1., 1.), .1, 420)
    m = NT('RBT_brass'); n = m.noise(260, 4); m.set(Base_Color=m.mul((.80, .54, .22), m.ramp(n, [(.35, (.40, .34, .28)), (.6, 1.)])), Metallic=1., Roughness=m.ramp(n, [(.3, .5), (.7, .28)])); o['RBT_brass'] = m.end()
    m = NT('RBT_eye'); m.set(Base_Color=m.attr(), Roughness=.08, Specular_IOR_Level=.6, Coat_Weight=1.); o['RBT_eye'] = m.end()
    m = NT('RBT_claw'); m.set(Base_Color=m.attr(), Roughness=.4); o['RBT_claw'] = m.end(); return o


MT = mats()


def mesh(name, V, F, mi=None, col=None, uv=None, mts=(), smooth=True):
    me = bpy.data.meshes.new(name); n = np.where(F[:, 3] < 0, 3, 4) if F.shape[1] == 4 else np.full(len(F), 3); lv = F.ravel()[F.ravel() >= 0]; me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(len(lv)); me.loops.foreach_set('vertex_index', lv.astype(np.int32)); me.polygons.add(len(n)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(n)[:-1]].astype(np.int32)); me.polygons.foreach_set('loop_total', n.astype(np.int32))
    if mi is not None: me.polygons.foreach_set('material_index', mi.astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(n), smooth))
    if col is not None: me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[lv].astype(np.float32).ravel())
    for q in mts: me.materials.append(q)
    me.update(calc_edges=True); bad = me.validate(); print(name, 'verts', len(V), 'tris', int((n - 2).sum()), 'fixed' if bad else ''); return me, int((n - 2).sum())


RT, g = run(); nf = len(g['frames']); print('over-reach', g['over'], 'frames', g['frames'][0], g['frames'][-1])
V, F, W, COL, MI, UV = geo.build(); PO = geo.pose(V, W, RT, g['M']); print('cloth points moved off the legs', geo.clear_legs(PO, F, MI, RT, g['M'])); print('posed', time.time() - T0)
np.savez(CACHE + '_dbg.npz', PO=PO[::3].astype(np.float16), F=F, MI=MI, ball=g['ball'], contact=g['contact'], pel=g['pel'])
# keep every point above the stones
lowest = []
for i in range(nf):
    z = geo_floor = floor(np.clip(PO[i, :, 0], -1.42, 1.42), PO[i, :, 1]); d = PO[i, :, 2] - z; lowest.append(float(d.min())); m = (d < .0015) & (abs(PO[i, :, 0]) < 1.44); PO[i, m, 2] = z[m] + .0015
print('lowest point against the floor, mm:', [round(1000 * q) for q in lowest[::8]])
me, tris = mesh('RBT_body', PO[0], F, MI, COL, UV, [MT[k] for k in geo.MATS]); body = bpy.data.objects.new('RBT_body', me); C.objects.link(body)
pc = CACHE + '.pc2'
with open(pc, 'wb') as f: f.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, len(V), 1., 1., nf)); f.write(PO.astype('<f4').tobytes())
md = body.modifiers.new('pc', 'MESH_CACHE'); md.cache_format = 'PC2'; md.filepath = pc; md.frame_start = 1; md.forward_axis = 'POS_Y'; md.up_axis = 'POS_Z'; md.interpolation = 'LINEAR'
sc.frame_start, sc.frame_end = 1, nf; bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body; tmp = CACHE + '.part.abc'
bpy.ops.wm.alembic_export(filepath=tmp, start=1, end=nf, selected=True, flatten=True, uvs=False, normals=False, vcolors=False, face_sets=False, use_instancing=False, export_hair=False, export_particles=False, export_custom_properties=False, evaluation_mode='RENDER')
os.replace(tmp, CACHE + '.abc'); os.remove(pc); body.modifiers.clear(); print('abc', os.path.getsize(CACHE + '.abc') / 1e6, 'MB', time.time() - T0)
bpy.ops.wm.alembic_import  # the cache file object is made directly, without importing
bpy.ops.cachefile.open(filepath=CACHE + '.abc'); cf = bpy.data.cache_files[0]; cf.name = 'RBT_body.abc'; cf.frame_offset = F0 - 1; paths = [p.path for p in cf.object_paths]
md = body.modifiers.new('RBT_cache', 'MESH_SEQUENCE_CACHE'); md.cache_file = cf; md.read_data = {'VERT'}; md.use_vertex_interpolation = True; bpy.context.view_layer.update(); paths = [p.path for p in cf.object_paths]; print('paths', paths); md.object_path = [p for p in paths if p.endswith('Shape')][0] if any(p.endswith('Shape') for p in paths) else '/RBT_body/RBT_body'
sc.frame_start, sc.frame_end = 2160, 2399
worst = 0
for f in (F0, F0 + 1, 2290, 2333, F1):
    sc.frame_set(f); e = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; q = np.empty(len(V) * 3, np.float32); e.vertices.foreach_get('co', q); worst = max(worst, float(np.abs(q.reshape(-1, 3) - PO[f - F0]).max()))
print('cache against numpy, worst mm', worst * 1000, 'attributes', list(e.attributes.keys())[:8])


# ---------- the lantern: origin where the paw holds the ring ----------
def lathe(prof, n=20): a = np.linspace(0, 2 * np.pi, n + 1)[:-1]; P = np.array([[r * np.cos(b), r * np.sin(b), z] for r, z in prof for b in a]); return P, geo.gridf(n, len(prof), True)
def tubep(C_, r, n=7, closed=False): C_ = np.array(C_, float); mb = geo.MB(); geo.tube(mb, C_, np.full(len(C_), r), n, 0, (1, 1, 1), geo.W0(len(C_))); return mb.V[0], mb.F[0]
parts = []; a = np.linspace(0, 2 * np.pi, 25); parts.append(tubep(np.stack([.0105 * np.cos(a), 0 * a, .0105 * np.sin(a) - .0095], 1), .0011)); zt = -.022
parts.append(tubep([(-.0145, 0, zt - .012), (-.0135, 0, zt - .004), (-.006, 0, zt + .0015), (0, 0, zt + .0025), (.006, 0, zt + .0015), (.0135, 0, zt - .004), (.0145, 0, zt - .012)], .0009))
parts.append(lathe([(0, -.0255), (.004, -.0255), (.0055, -.0275), (.0055, -.0305), (.0085, -.0320), (.0175, -.0385), (.0205, -.0400), (.0205, -.0415), (.0170, -.0420), (0, -.0420)])); parts.append(lathe([(0, -.0905), (.0170, -.0905), (.0170, -.0925), (.0205, -.0935), (.0215, -.0990), (.0205, -.1010), (0, -.1010)])); parts.append(lathe([(0, -.0820), (.0040, -.0820), (.0060, -.0845), (.0060, -.0905)], 12))
for k in range(4): b = np.pi / 4 + k * np.pi / 2; x, y = .0178 * np.cos(b), .0178 * np.sin(b); parts.append(tubep([(x, y, -.0405), (x, y, -.066), (x, y, -.0930)], .00095, 6))
for z in (-.0585, -.0745): parts.append(tubep(np.stack([.0183 * np.cos(a), .0183 * np.sin(a), 0 * a + z], 1), .00055, 5))
k = 0; VV, FF = [], []
for v, f in parts: f = np.asarray(f)[:, :4]; VV.append(v); FF.append(np.where(f < 0, -1, f + k)); k += len(v)
VV = np.concatenate(VV); FF = np.concatenate(FF); fl = geo.vnorm(VV, FF); me, t2 = mesh('RBT_lantern', VV, FF, None, np.full((len(VV), 3), 1.), None, [MT['RBT_brass']]); lan = bpy.data.objects.new('RBT_lantern', me); C.objects.link(lan)
m = NT('RBT_glass'); g1 = m.n('ShaderNodeBsdfGlossy'); g1.inputs['Roughness'].default_value = .06; tr = m.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.96, .94, .90, 1); fr = m.n('ShaderNodeLayerWeight'); fr.inputs[0].default_value = .22; lp = m.n('ShaderNodeLightPath'); mth = m.n('ShaderNodeMath', operation='MULTIPLY_ADD'); m.l(lp.outputs['Is Camera Ray'], mth.inputs[0]); mq = m.n('ShaderNodeMath', operation='MULTIPLY'); m.l(fr.outputs['Fresnel'], mq.inputs[0]); m.l(lp.outputs['Is Camera Ray'], mq.inputs[1]); mx = m.n('ShaderNodeMixShader'); m.l(mq.outputs[0], mx.inputs[0]); m.l(tr.outputs[0], mx.inputs[1]); m.l(g1.outputs[0], mx.inputs[2]); GL = m.end(mx.outputs[0]); m.t.nodes.remove(mth)
v, f = lathe([(.0160, -.0420), (.0162, -.0660), (.0160, -.0905)], 24); me, t3 = mesh('RBT_lantern__glass', v, f, None, None, None, [GL]); gl = bpy.data.objects.new('RBT_lantern__glass', me); C.objects.link(gl); gl.parent = lan; gl.visible_shadow = False
m = NT('RBT_flame'); em = m.n('ShaderNodeEmission'); geom = m.n('ShaderNodeTexCoord'); sp_ = m.n('ShaderNodeSeparateXYZ'); m.l(geom.outputs['Generated'], sp_.inputs[0]); m.l(m.ramp(sp_.outputs[2], [(0, (.10, .16, .5)), (.22, (1., .42, .10)), (.6, (1., .62, .24)), (1, (1., .40, .09))]), em.inputs[0]); em.inputs[1].default_value = 55; FLM = m.end(em.outputs[0])
v, f = lathe([(.0003, -.0815), (.0026, -.0790), (.0036, -.0755), (.0030, -.0705), (.0015, -.0655), (.0002, -.0610)], 12); me, t4 = mesh('RBT_lantern__flame', v, f, None, None, None, [FLM]); fm = bpy.data.objects.new('RBT_lantern__flame', me); C.objects.link(fm); fm.parent = lan
for q in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'): setattr(fm, q, False)
ld = bpy.data.lights.new('RBT_lantern__light', 'POINT'); ld.shadow_soft_size = .008; ld.color = (1., .50, .165); lt = bpy.data.objects.new('RBT_lantern__light', ld); C.objects.link(lt); lt['note'] = 'keyed on its own: it stays in the doorway while it dies, so the light leaves the walls slowly'

# power: steady small flicker, out behind the corner within 14 frames
POWER = float(os.environ.get('RBT_W', 13.0)); fr_ = np.arange(2160, 2400); tt = (fr_ - F0) / FPS; idx = np.clip(fr_ - F0, 0, nf - 1); Ml = g['lan'][idx]; lx = np.array([(q @ [0, 0, -.0725, 1])[:3] for q in Ml]); XS, XE = 1.26, 1.400; lx[:, 1] += .24 * ss(1.26, 1.56, lx[:, 0]); lx[:, 0] = np.where(lx[:, 0] > XS, XS + (XE - XS) * np.tanh((lx[:, 0] - XS) / (XE - XS)), lx[:, 0]); cross = int(fr_[np.argmax(lx[:, 0] > 1.33)]); fade = 1 - ss(cross, cross + 14, fr_); fade[fade < 1e-3] = 0
flick = 1 + .05 * np.sin(tt * 23) * np.sin(tt * 7.3 + 1) + .035 * np.sin(tt * 61 + 2 * np.sin(tt * 9)); pw = POWER * flick * fade; print('light passes behind the posts at', cross, 'dark from', int(fr_[np.argmax(pw <= 0)]))


def keys(idb, path, vals, index=-1):
    vals = np.atleast_2d(np.asarray(vals, float).T).T; idb.animation_data or idb.animation_data_create(); act = idb.animation_data.action or bpy.data.actions.new('RBT_' + idb.name); idb.animation_data.action = act
    for j in range(vals.shape[1]):
        fc = act.fcurve_ensure_for_datablock(idb, path, index=j if vals.shape[1] > 1 else 0); fc.keyframe_points.add(len(fr_)); fc.keyframe_points.foreach_set('co', np.stack([fr_, vals[:, j]], 1).ravel()); fc.keyframe_points.foreach_set('interpolation', np.full(len(fr_), 1)); fc.update()


lan.rotation_mode = 'QUATERNION'; q = np.array([Matrix(M_[:3, :3]).to_quaternion() for M_ in Ml]); sg = np.cumprod(np.r_[1, np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)]); q *= sg[:, None]
keys(lan, 'location', Ml[:, :3, 3]); keys(lan, 'rotation_quaternion', q); keys(ld, 'energy', pw); keys(lt, 'location', lx)


# ---------- the dark way out on the right, between the last post and the end wall ----------
def box(x0, x1, y0, y1, z0, z1, e=.006, seed=0):
    r = np.random.default_rng(seed); u = [np.array([-1, -.86, -.4, 0, .4, .86, 1.])] * 3; VV, FF, k = [], [], 0; h = np.array([x1 - x0, y1 - y0, z1 - z0]) / 2; c = np.array([x0 + x1, y0 + y1, z0 + z1]) / 2
    for ax in range(3):
        for sg in (-1, 1):
            n = 10; o = [i for i in range(3) if i != ax]; A, B = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); P = np.zeros((n * n, 3)); P[:, ax] = sg; P[:, o[0]] = A.ravel(); P[:, o[1]] = B.ravel(); P = P * h; q = np.clip(P, -(h - e), h - e); d = P - q; l = np.linalg.norm(d, axis=1); m_ = l > 1e-9; P[m_] = q[m_] + d[m_] / l[m_][:, None] * e; P = P + c; P += np.stack([geo.noise(P, 14, i + seed) + .5 * geo.noise(P, 45, i + seed) for i in range(3)], 1) * .003; f = geo.gridf(n, n); nn = np.cross(P[f[0, 1]] - P[f[0, 0]], P[f[0, 3]] - P[f[0, 0]]); f = f if nn[ax] * sg > 0 else f[:, ::-1]; VV.append(P); FF.append(f + k); k += len(P)
    return np.concatenate(VV), np.concatenate(FF)


m = NT('RBT_oldwood'); tc = m.n('ShaderNodeTexCoord').outputs['Object']; mp = m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9, 9, .9); m.l(tc, mp.inputs[0]); n = m.noise(11, 6, mp.outputs[0], .68); m.set(Base_Color=m.ramp(n, [(.3, (.018, .012, .008)), (.55, (.060, .040, .026)), (.75, (.11, .078, .052))]), Roughness=.8, Specular_IOR_Level=.3, Normal=m.bump(n, .7, .004)); WOOD = m.end()
m = NT('RBT_dark'); m.set(Base_Color=(.0015, .0013, .0012), Roughness=1., Specular_IOR_Level=0.); DARK = m.end()
Y0, Y1, ZT = 14.20, 15.20, 1.74; x0 = 1.418; k = 0; VV, FF, MM = [], [], []
for i, (b, mt) in enumerate((((x0, 1.56, Y0 - .10, Y0, -.03, ZT + .02), 0), ((x0, 1.56, Y1, Y1 + .10, -.03, ZT + .02), 0), ((x0 - .012, 1.56, Y0 - .15, Y1 + .15, ZT, ZT + .13), 0), ((x0 + .030, 1.56, Y0 - .01, Y1 + .01, -.05, ZT + .01), 1))):
    v, f = box(*b, seed=i); VV.append(v); FF.append(f + k); MM.append(np.full(len(f), mt)); k += len(v)
me, t5 = mesh('RBT_corner', np.concatenate(VV), np.concatenate(FF), np.concatenate(MM), None, None, [WOOD, DARK]); co = bpy.data.objects.new('RBT_corner', me); C.objects.link(co)

# ---------- save ----------
cz = float((PO[:, :, 2].max(1)[:80]).mean()); info = [dict(name='RBT_rabbit', kind='hero animation', tris=tris + t2 + t3 + t4 + t5, body_tris=tris, h=round(cz, 3), first_film_frame=F0, last_cache_frame=F1, cache=CACHE + '.abc', origin='passage coordinates (centre of the well on the floor, +Y down the passage)', light=dict(object='RBT_lantern__light', radius=.008, color=list(ld.color), frames=[int(fr_[0]), int(fr_[-1])], position=[[round(float(z), 4) for z in p] for p in lx], power=[round(float(p), 4) for p in pw]), passes_corner=cross, steps=g['steps'], lantern_swings=g['swings'], corner=dict(object='RBT_corner', x=1.45, y=[Y0, Y1], z=[0, ZT]), note='mesh cache holds frames 2220 to 2380; the animal is behind the wall from about 2373')]
json.dump(info, open(f'{R}/assets/{NAME}.json.part', 'w')); os.replace(f'{R}/assets/{NAME}.json.part', f'{R}/assets/{NAME}.json'); sc.frame_set(2290); bpy.ops.wm.save_as_mainfile(filepath=f'{R}/assets/{NAME}.part.blend', compress=False); os.replace(f'{R}/assets/{NAME}.part.blend', f'{R}/assets/{NAME}.blend'); print('DONE', NAME, 'tris', info[0]['tris'], 'height', cz, round(time.time() - T0, 1), 's')
