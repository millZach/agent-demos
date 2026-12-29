"""Voxelise the distance field, mesh it, snap to the exact surface, add placeholder eyes and render clay views.
args: voxel tag views(comma) [detail]"""
import sys, time; sys.path.insert(0, '/path/to/gecko/work')
import numpy as np, bpy, openvdb
from bl import *; import gecko_sdf as G
a = args(); vox = float(a[0]); tag = a[1]; views = a[2].split(','); detail = len(a) > 3
t0 = time.time(); wipe()
def field_mesh(vox):
    lo, hi = np.array([-.38, -.58, -.01]), np.array([.38, .72, .47]); cs = vox * 4
    n = np.ceil((hi - lo) / vox).astype(int) + 1; nc = np.ceil((hi - lo) / cs).astype(int) + 2
    gi = np.stack(np.meshgrid(*[np.arange(k) for k in nc], indexing='ij'), -1).reshape(-1, 3)
    dc = G.chunked(G.sdf, lo + gi * cs).reshape(nc).astype(np.float32)
    from scipy.ndimage import zoom, map_coordinates
    # near the surface evaluate exactly, elsewhere the coarse value will do
    fi = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3)
    d = map_coordinates(dc, (fi / 4).T, order=1).astype(np.float32)
    m = np.abs(d) < vox * 6
    d[m] = G.chunked(G.sdf, lo + fi[m] * vox)
    g = openvdb.FloatGrid(1.0); g.copyFromArray(d.reshape(n)); v, q = g.convertToQuads(isovalue=0.0)
    return lo + v * vox, q
v, q = field_mesh(vox); print('mesh', len(v), len(q), round(time.time() - t0, 1))
v = G.project_all(G.sdf, v, 2)
print('snapped', round(time.time() - t0, 1))
if detail:
    import detail as D; v = D.apply(v); print('detail', round(time.time() - t0, 1))
ob = mesh_from('sculpt', v, q); ob.data.materials.append(clay('clay'))
# placeholder eyes and lids for judging the character
if tag.startswith('save'):
    np.savez(f'{ROOT}/work/sculpt.npz', v=v.astype(np.float32), q=q.astype(np.int32))
import eyes as Y
for o in Y.preview(): pass
sc = studio(res=(860, 660), samples=24)
for n in views:
    if n in VIEWS: shoot(f'{ROOT}/renders/{tag}_{n}.png', *VIEWS[n])
    elif n == 'face': shoot(f'{ROOT}/renders/{tag}_{n}.png', 14, 8, (0, -.36, .27), 1.35, 80)
    elif n == 'faceside': shoot(f'{ROOT}/renders/{tag}_{n}.png', 72, 8, (0, -.33, .27), 1.5, 80)
    elif n == 'foot': shoot(f'{ROOT}/renders/{tag}_{n}.png', 40, 35, (.2, -.17, .05), .9, 90)
print('done', round(time.time() - t0, 1))
if tag.startswith('save'): bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/work/sculpt.blend', compress=True)
