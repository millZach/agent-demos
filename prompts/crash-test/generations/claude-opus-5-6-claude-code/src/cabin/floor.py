"""height of the floor pan from parts/mech.blend -> cabin/floor.npz (x, y, z)"""
import sys; sys.path.insert(0, '/work/crash/cabin')
from pose import *
from mathutils.bvhtree import BVHTree
fresh(); c = load('mech'); vs, fs = [], []; print([o.name for o in c.all_objects if o.get('kind') and max(v.co.x for v in o.data.vertices) > 1.7 and min(v.co.x for v in o.data.vertices) < 4])
for o in c.all_objects:
    if o.name in ('floor_pan', 'firewall', 'gearbox', 'drive_shaft', 'gearbox_mount', 'center_bearing'):
        n = len(vs); vs += [v.co.copy() for v in o.data.vertices]; fs += [[n + i for i in p.vertices] for p in o.data.polygons]; print(o.name, o['kind'], o['thick'], [round(f([v.co[k] for v in o.data.vertices]), 3) for k in range(3) for f in (min, max)])
T = BVHTree.FromPolygons(vs, fs); X = np.arange(1.62, 4.12, .02); Y = np.arange(-.90, .901, .02); Z = np.full((len(X), len(Y)), np.nan)
for i, x in enumerate(X):
    for j, y in enumerate(Y):
        h = T.ray_cast(Vector((x, y, 1.1)), Vector((0, 0, -1)))
        if h[0]: Z[i, j] = h[0].z
np.savez(f'{ROOT}/cabin/floor.npz', X=X, Y=Y, Z=Z); np.set_printoptions(linewidth=220, precision=2); print('y', Y[::6]); [print(round(X[i], 2), Z[i, ::6]) for i in range(0, len(X), 6)]
