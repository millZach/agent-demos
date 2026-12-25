"""look at the low plants in a row"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
import green_plants as P, look, time
A = argv(); clean(); C = coll('row'); t = time.time(); L = [('fern', P.fern, 3, 1.5, 'fern'), ('lupine', P.lupine, 3, .55, 'lupine'), ('brush', P.brush, 3, 1.7, 'brush'), ('grass', P.grass, 4, .45, 'grass')]; x = 0
for n, f, m, w, k in L:
    for j in range(m): s = f(j + 1); o = obj(f'{n}{j}', mesh(f'{n}{j}', s, leaf_mat(k)), C); o.location = (x, (j % 2) * .5, 0); x += w; print(n, j, len(s['f']), 'tris', flush=True)
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(wood_mat('fl', (.06, .04, .028), (.15, .10, .07))); look.start(res=(1920, 800), spp=128); look.sky(az=230, el=45); look.camera((2.2, -3.6, 2.3), (2.4, 0, .25), lens=26, fstop=None); print('built', time.time() - t); look.render(os.path.abspath('out/plants.exr'))
