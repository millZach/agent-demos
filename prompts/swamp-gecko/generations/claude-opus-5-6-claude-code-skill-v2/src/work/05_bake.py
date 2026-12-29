"""Bake normal and AO from the sculpt onto the low mesh. args: size"""
import sys, pickle, time; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import numpy as np
S = int(args()[0]); t0 = time.time(); wipe(); D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb')); z = np.load(f'{ROOT}/work/sculpt.npz')
hi = mesh_from('hi', z['v'], z['q']); hi.data.materials.append(clay('h')); low = mesh_from('low', D['V'], D['F']); me = low.data
me.uv_layers.new(name='UVMap'); me.uv_layers[0].uv.foreach_set('vector', np.load(f'{ROOT}/work/uv.npz')['uv'].astype(np.float32).ravel())
occ = [f for f, p in zip(D['F'], D['FPART']) if p[:3] in ('eye', 'lid')]; use = sorted({i for f in occ for i in f}); rm = {o: n for n, o in enumerate(use)}
mesh_from('occ', D['V'][use], [tuple(rm[i] for i in f) for f in occ]).data.materials.append(clay('o'))
m = clay('bake'); low.data.materials.append(m); nt = m.node_tree; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; gpu(); sc.cycles.device = 'GPU'
w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = .16
bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .013; b.max_ray_distance = .034; b.margin = 0; b.use_clear = True; b.normal_g = 'POS_Y'
for kind, smp in (('NORMAL', 8), ('AO', 96)):
    im = bpy.data.images.new(kind, S, S, alpha=False, float_buffer=True, is_data=True); n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; nt.nodes.active = n
    sc.cycles.samples = smp; bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.013, max_ray_distance=.034, margin=0, normal_space='TANGENT')
    px = np.empty(S * S * 4, np.float32); im.pixels.foreach_get(px); np.save(f'{ROOT}/work/bake_{kind}.npy', px.reshape(S, S, 4)[:, :, :3].astype(np.float16)); print(kind, round(time.time() - t0, 1))
