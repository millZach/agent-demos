"""How many tongue faces cross the skin in the bind pose (0 wanted). Run through blender.sh background."""
import pickle
from mathutils.bvhtree import BVHTree
D = pickle.load(open('/path/to/gecko/work/retopo.pkl', 'rb')); V = [tuple(v) for v in D['V']]
t = [f for f, p in zip(D['F'], D['FPART']) if p == 'tongue']; b = [f for f, p in zip(D['F'], D['FPART']) if p in ('body', 'mouth')]
hits = BVHTree.FromPolygons(V, t).overlap(BVHTree.FromPolygons(V, b)); print('REST tongue faces crossing', len({h[0] for h in hits}), 'stations', sorted({D['TAG'][v][1] for h in hits for v in t[h[0]]}))
