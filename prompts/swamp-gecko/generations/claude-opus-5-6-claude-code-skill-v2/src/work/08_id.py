"""Colour-coded parts for finding stray surfaces. args: tag views"""
import sys, pickle; sys.path.insert(0, '/path/to/gecko/work')
from bl import *
a = args(); wipe(); D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb')); ob = mesh_from('low', D['V'], D['F'], smooth=False); order = ['body', 'tuck', 'mouth', 'eyeL', 'eyeR', 'lidUL', 'lidUR', 'lidDL', 'lidDR', 'tongue', 'sock']
cols = [(.2, .5, .2), (1, 0, 0), (1, 0, 1), (1, .5, 0), (1, .5, 0), (0, 1, 1), (0, 1, 1), (0, 0, 1), (0, 0, 1), (1, .6, .6), (.8, .8, 0)]
for n, c in zip(order, cols): ob.data.materials.append(clay(n, c, 1, 0))
for p, f, vs in zip(ob.data.polygons, D['FPART'], D['F']): p.material_index = order.index('sock' if f == 'body' and any(D['TAG'][i][0] == 'socket' for i in vs) else f)
studio(res=(860, 660), samples=12); V2 = dict(eyei=(-12, 18, (.06, -.42, .34), .5, 90), eyeo=(75, 6, (.15, -.38, .33), .5, 90), eyec=(30, 5, (.1, -.39, .33), .6, 80))
for n in a[1].split(','): shoot(f'{ROOT}/renders/{a[0]}_{n}.png', *V2[n])
