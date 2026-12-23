"""How much of the hole stays free, by depth. bl clearance.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
c = load('/root/work/alice/assets/earth.blend')['ERT_mouth']
P = []
for o in c.objects:
    co = np.zeros(len(o.data.vertices) * 3, F); o.data.vertices.foreach_get('co', co); P.append(co.reshape(-1, 3))
P = np.concatenate(P); r = np.hypot(P[:, 0], P[:, 1])
for a in np.arange(0, 7, .5):
    m = (P[:, 2] < -a) & (P[:, 2] >= -a - .5)
    if m.any(): print('CLEAR z', -a, -a - .5, 'min r', round(float(r[m].min()), 3), '1% r', round(float(np.percentile(r[m], 1)), 3), 'max r', round(float(r[m].max()), 3))
print('CLEAR lowest', P[:, 2].min())
