"""Look at the low-poly cage: grey + black wire. args: tag views(comma) [posefile]"""
import sys, pickle; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import numpy as np
a = args(); tag = a[0]; views = a[1].split(','); wipe(); D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb'))
ob = mesh_from('low', D['V'], D['F'], smooth='flat' not in a); m = clay('lowm', (.45, .55, .42)); ob.data.materials.append(m)
m.use_backface_culling = False
wire = 'nowire' not in a
w = ob.copy(); w.data = ob.data.copy(); bpy.context.scene.collection.objects.link(w); w.data.materials.clear(); w.data.materials.append(clay('wire', (0, 0, 0), 1, 0))
md = w.modifiers.new('w', 'WIREFRAME'); md.thickness = .0011; md.offset = 1; md.use_even_offset = False
cols = dict(eye=(.62, .30, .05), lid=(.62, .58, .35), tong=(.75, .25, .3), mout=(.35, .08, .12), tuck=(.3, .3, .3)); mats = {}
for k, c in cols.items(): ob.data.materials.append(clay(k, c, .15 if k == 'eye' else .5)); mats[k] = len(ob.data.materials) - 1
for p, f in zip(ob.data.polygons, D['FPART']): p.material_index = mats.get(f[:4] if f[:3] not in ('eye', 'lid') else f[:3], 0)
if 'hi' in a:
    z = np.load(f'{ROOT}/work/sculpt.npz'); h = mesh_from('hi', z['v'] + [0, 1.6, 0], z['q']); h.data.materials.append(m)
w.hide_render = not wire
sc = studio(res=(860, 660), samples=16); V2 = dict(VIEWS); V2.update(face=(14, 8, (0, -.36, .27), 1.35, 80), faceside=(72, 8, (0, -.33, .27), 1.5, 80), foot=(40, 45, (.25, -.17, .05), .9, 90), facetop=(20, 55, (0, -.36, .3), 1.4, 80), under=(30, -50, (0, 0, .2), 3.0), legb=(120, 15, (.22, .1, .1), 1.0, 80), chin=(20, -25, (0, -.36, .22), 1.3, 80), armb=(130, 25, (.22, -.09, .11), .8, 80), armu=(60, -12, (.22, -.09, .11), .8, 80), hipf=(50, 25, (.24, .1, .11), .8, 80), heel=(170, 20, (.24, .15, .06), .7, 80), rfoot=(60, 30, (.25, .14, .05), .7, 80), eyec=(30, 5, (.1, -.39, .35), .6, 80), mouthin=(0, 0, (0, -.45, .25), .7, 80))
if any(v in ('under', 'chin') for v in views): bpy.data.objects['ground'].hide_render = True
for n in views: shoot(f'{ROOT}/renders/{tag}_{n}.png', *V2[n])
